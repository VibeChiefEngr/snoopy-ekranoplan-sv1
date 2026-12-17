# Multi-rate frame scheduler (aerospace-style: the more flight-critical, the faster).  ARK FPV STM32H743, ArduPilot SCHED_LOOP_RATE = 400.
#   400 Hz : plant RK4 + ISM (IMU/EGI every tick; ToF / pitot / GPS on their own clocks with latency)
#   100 Hz : PFCS + OSM -> DroneCAN transport (7.5 ms) + ES08MA II dead time (15 ms) FIFO -> servo (tau 19.3 ms, 269 deg/s)
#    20 Hz : Mode Manager + FACS (flight director, references, throttle)
const SIKNAMES = vcat(TRNAMES, ["ay_est", "mode", "facs_phase"], ["T_tail", "burst_b", "burst_capped", "pl_phase", "va_conf", "pitot_lost", "pos_n_est", "pos_e_est"], ["h_cmd_fd", "hrm_dh", "hrm_floor", "hrm_on", "hrm_reason", "wave_est", "gust_u_est", "water_cg", "tof_rej_rate", "thr_cmd", "wave_sig", "gust_sig", "hrm_dhd"])
sikk() = get(TUNE[], "modular", Dict{String,Any}())
function sik_gains(Vh, V0, tr)
    G = Ctl(); G.TH_TRIM = rad2deg(tr.alpha); G.THR_TRIM = 100 * tr.thr; G.de_trim = tr.de; apply_gainset!(G)
    for (k, v) in merge(get(TUNE[], "gains", Dict{String,Any}()), get(TUNE[], "gains_" * Vh.name, Dict{String,Any}())); hasfield(Ctl, Symbol(k)) && setfield!(G, Symbol(k), Float64(v)) end   # [2026-12-14] per-vehicle override section [gains_<vehicle>]
    G.V_REF = V0; G.DEMAX_DEG = rad2deg(Vh.DE_MAX); G
end
function fly_sik(Vh::Veh, env::Env, Tend; h0=CRUISE_H[], V0=CRUISE_V[], sched! = (FD, t, s, x, aux, hm) -> nothing, stop = (t, x, aux, s) -> false, sens=nothing, ctl_mod! = nothing, Vref=V0, probe=nothing, home=(0.0, 0.0))
    T = TUNE[]; SC = get(T, "scheduler", Dict{String,Any}()); K = merge(sikk(), get(T, "modular_" * Vh.name, Dict{String,Any}())); ST = merge(get(T, "sensors", Dict{String,Any}()), get(T, "sensors_" * Vh.name, Dict{String,Any}()))   # [2026-12-14] per-vehicle override sections [sensors_<vehicle>], [modular_<vehicle>]
    sg(k, d) = Float64(get(SC, k, d))
    fphys = sg("physics_hz", 400); dt = 1 / fphys
    npf = round(Int, fphys / sg("pfcs_hz", 100)); nfa = round(Int, fphys / sg("facs_hz", 20)); nlog = round(Int, fphys / sg("log_hz", 50))
    nd = max(1, round(Int, (sg("actuator_transport_s", 0.0075) + sg("servo_deadtime_s", 0.015)) / dt))
    tau = sg("servo_tau_s", 0.0193); rate = deg2rad(sg("servo_slew_dps", 269.2)) / deg2rad(25)
    tr = trim_level(Vh, h0, V0); al = tr.alpha
    x = [0.0, 0.0, -(h0 + Vh.ZCG * cos(al)), V0 * cos(al), 0.0, V0 * sin(al), 0.0, al, 0.0, 0.0, 0.0, 0.0]
    G = sik_gains(Vh, Vref, tr); tab = thff_table(Vh, Vref)
    # [2026-12-16 GEA] adaptive cruise height + speed-height mixing config ([ge_adaptive]/[speed_height_mix] + per-vehicle sections) merged into K (keys HRM_*, SHM_*)
    for sec in ("ge_adaptive", "ge_adaptive_" * Vh.name, "speed_height_mix", "speed_height_mix_" * Vh.name); merge!(K, get(T, sec, Dict{String,Any}())) end
    K["_thr0"] = tr.thr; K["_T0"] = tr.T; K["_dTdthr"] = (thrust(Vh, Vref, min(tr.thr + 0.05, 1.0)) - thrust(Vh, Vref, max(tr.thr - 0.05, 0.0))) / (min(tr.thr + 0.05, 1.0) - max(tr.thr - 0.05, 0.0))
    K["_zT"] = Vh.z_T; K["_S"] = Vh.A.S; K["_c"] = Vh.A.c; K["_Cmde"] = derv(Vh.A, h0 / Vh.A.c, "Cm_de")    # Vref = FACS/PFCS reference speed (mission: start slow, capture cruise)
    hc0 = h0 / Vh.A.c; P = PfcsState(); P.K_AY = G.K_BETA * Vh.m / (0.5 * RHO * Vref^2 * Vh.A.S * abs(derv(Vh.A, hc0, "CY_b"))) * Float64(get(K, "K_AY_SCALE", 1.0))
    FD = FlightDirectorCmd(h_cmd=h0, v_cmd=Vref); F = FacsState(HT=h0, iv=0.0); M = ModeMgr(H_CRIT=Float64(get(K, "H_CRIT", 0.030)))
    O = FacsOut(h_ref=h0, thr_cmd=tr.thr); OS = OsmState(); PL = PitotRtlState(home_n=Float64(home[1]), home_e=Float64(home[2]))
    _, aux = deriv(Vh, x, (tr.de, 0.0, 0.0, tr.T), 0.0, env)
    I = Ism(ismcfg(sens, ST), dt, Truth(aux.hC, 0.0, al, 0.0, 0.0, 0.0, 0.0, V0, V0, 0.0, 0.0, V0, 0.0, x[1], x[2]), h0, V0, ST); B = I.B
    s = Dict{Symbol,Any}(:facs => F, :mode => M, :bus => B, :fd => FD, :osm => OS, :pfcs => P, :pl => PL, :ism => I, :statustext => PL.msgs)
    CE = ServoChain(nd, tau, rate); CA = ServoChain(nd, tau, rate); CR = ServoChain(nd, tau, rate); bi = 1
    ce_now = 0.0; ca_now = 0.0; cr_now = 0.0; s_el = 0.0; s_ail = 0.0; s_rud = 0.0; thr_s = tr.thr
    rows = Vector{Vector{Float64}}(); t = 0.0; k = 0; hdot_prev = 0.0; burst_reset!(); Tb_log = tr.T   # BURST-CAP patch
    while t < Tend - 1e-9
        # ---- 400 Hz: truth -> ISM
        R = rotm(x[7], x[8], x[9]); vned = R * x[4:6]; hdot = -vned[3]; a_up = k == 0 ? 0.0 : (hdot - hdot_prev) / dt; hdot_prev = hdot
        ism_tick!(I, t, Truth(aux.hC, x[7], x[8], x[9], x[10], x[11], x[12], aux.Va, hypot(vned[1], vned[2]), aux.ay, a_up, vned[1], vned[2], x[1], x[2]))
        # ---- 20 Hz: flight director (test scheduler / future planner) -> Mode Manager -> FACS
        if k % nfa == 0
            sched!(FD, t, s, x, aux, B.h_est)
            pitot_rtl_step!(PL, FD, O, B, M, F, K, t, nfa * dt)     # pitot-lost safe-return director (no-op unless PL_ENABLE = 1 and the ISM has latched a pitot loss)
            mode_step!(M, F, P, B, FD, t, nfa * dt)
            facs_step!(F, O, B, FD, M, G, K, tab, t, nfa * dt)
            s[:phase] = Float64(F.tph)
            probe === nothing || probe(t, s, FD, B, M, F, O, G, K, tab, nfa * dt)
        end
        # ---- 100 Hz: PFCS -> OSM
        if k % npf == 0
            n_q, n_p, n_r, n_ff, n_ga = pfcs_step!(P, O, B, G, K, tab, t, npf * dt)
            ce_now, ca_now, cr_now = osm_step!(OS, G, n_q, n_p, n_r, n_ff, n_ga, B.v_est, npf * dt, M.mode)
        end
        if k % nlog == 0
            push!(rows, [t, x[1], x[2], -x[3], aux.hC, minimum(aux.gaps[1:4]), minimum(aux.gaps), rad2deg(x[8]), rad2deg(x[7]), rad2deg(x[9]),
                         aux.Va, rad2deg(aux.al), rad2deg(aux.be), rad2deg(tr.de - s_el * Vh.DE_MAX), rad2deg(s_ail * Vh.DA_MAX), rad2deg(s_rud * Vh.DR_MAX),
                         thr_s, O.h_ref, aux.CLmargin, aux.nz, aux.Fw, aux.bow ? 1.0 : 0.0, aux.gaps[7], P.thc, Float64(F.tph), aux.hL, aux.hR,
                         ce_now, ca_now, cr_now, B.tof_raw, B.h_est, B.hdot_est, hdot, B.v_est, B.v_raw, B.tof_raw, B.tof_ok ? 1.0 : 0.0,
                         aux.ay, B.ay_est, mode_code(M.mode), Float64(F.tph), Tb_log, BURST.b, BURST.capped ? 1.0 : 0.0, O.pl_phase, B.va_conf, B.pitot_lost ? 1.0 : 0.0, B.pos_n, B.pos_e,
                         FD.h_cmd, F.hrm.dh, F.hrm.floor, F.hrm.on ? 1.0 : 0.0, Float64(F.hrm.reason), B.wave_amp_est, B.gust_u_rms, env.water(x[1], x[2], t), B.tof_rej_rate, O.thr_cmd, B.wave_sig, B.gust_sig, F.hrm.dhd])
        end
        # ---- 400 Hz: DroneCAN + servo dead-time FIFO, ES08MA II servo, ESC lag, plant
        s_el = servo_chain_step!(CE, ce_now, bi, dt); s_ail = servo_chain_step!(CA, ca_now, bi, dt); s_rud = servo_chain_step!(CR, cr_now, bi, dt); bi = bi % nd + 1
        thr_s += dt * (O.thr_cmd - thr_s) / 0.08
        de = clamp(tr.de - s_el * Vh.DE_MAX, -Vh.DE_UP, Vh.DE_DN)
        Tb_log = thrust_burst!(Vh, aux.Va, thr_s, dt)   # BURST-CAP patch
        x, aux = rk4(Vh, x, (de, s_ail * Vh.DA_MAX, s_rud * Vh.DR_MAX, Tb_log), t, dt, env)
        t += dt; k += 1
        (aux.hC > 5 || aux.Va < 2.5 || stop(t, x, aux, s)) && break
    end
    s[:servo9495_conflicts] = OS.conflicts; s[:mode_log] = M.log
    (reduce(hcat, rows)', SIKNAMES, s, tr)
end
