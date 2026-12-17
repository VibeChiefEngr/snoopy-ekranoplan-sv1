# T0 IBIT (Initiated Built-In Test): first test of every regression run. Deterministic, no plant integration except the
# instantaneous control-derivative sign check. Exercises the SAME code the flight tests use: osm_step!/osm_arbitrate!/osm_edf_output,
# ServoChain (DroneCAN + dead time + tau + slew), ism LRU models + ism_step! RM checks, mode_step! boot interlocks, batt_sane.
#   T0a surfaces : command sign -> body-axis angular-acceleration sign (6-DOF derivatives), full-deflection sweep, dead time, slew, travel
#   T0b SERVO 94/95: ownership over a boot -> takeoff -> liftoff -> cruise timeline (0 conflicts) + conflict detector self-test
#   T0c ISM      : LRU rates (IMU 400 / pitot 100 / ToF 50 / GPS 10 Hz), nominal health, fault-flag trips (stale + out-of-range), synthetic airspeed
#   T0d Mode Mgr : PREFLIGHT/IBIT -> TAKEOFF interlocks (IBIT pass, EDF armed, battery V/SoC), EDF output interlock while disarmed
function ibit_surfaces(Vh::Veh, outdir)
    T = TUNE[]; SC = get(T, "scheduler", Dict{String,Any}()); C = IBITC[]
    fphys = Float64(get(SC, "physics_hz", 400)); dt = 1 / fphys; npf = round(Int, fphys / Float64(get(SC, "pfcs_hz", 100)))
    tdead = Float64(get(SC, "actuator_transport_s", 0.0075)) + Float64(get(SC, "servo_deadtime_s", 0.015))
    nd = max(1, round(Int, tdead / dt)); tau = Float64(get(SC, "servo_tau_s", 0.0193)); slew = Float64(get(SC, "servo_slew_dps", 269.2))
    full = Float64(get(C, "surface_full_deg", 25.0)); ffl = Float64(get(C, "flap_full_deg", 30.0))
    # ---- sign: OSM command -> surface deflection -> angular acceleration at the cruise trim point
    h0, V0 = CRUISE_H[], CRUISE_V[]; tr = trim_level(Vh, h0, V0); al = tr.alpha
    x = [0.0, 0.0, -(h0 + Vh.ZCG * cos(al)), V0 * cos(al), 0.0, V0 * sin(al), 0.0, al, 0.0, 0.0, 0.0, 0.0]
    G = sik_gains(Vh, V0, tr); env = calm_env()
    function acc(el, ail, rud)
        xd = deriv(Vh, x, (clamp(tr.de - el * Vh.DE_MAX, -Vh.DE_UP, Vh.DE_DN), ail * Vh.DA_MAX, rud * Vh.DR_MAX, tr.T), 0.0, env)[1]
        (xd[10], xd[11], xd[12])
    end
    a0 = acc(0.0, 0.0, 0.0); sgn = Dict{String,Any}(); nerr = 0
    for (nm, ax, f) in (("elevator", 2, u -> (u, 0.0, 0.0)), ("aileron", 1, u -> (0.0, u, 0.0)), ("rudder", 3, u -> (0.0, 0.0, u)))
        OS = OsmState(); OS.Vsf = V0
        for u in (0.3, -0.3)
            cmd = nm == "elevator" ? osm_step!(OS, G, u, 0.0, 0.0, 0.0, 0.0, V0, 0.01, :CRUISE_HEADING_HOLD) :
                  nm == "aileron" ? osm_step!(OS, G, 0.0, u, 0.0, 0.0, 0.0, V0, 0.01, :CRUISE_HEADING_HOLD) : osm_step!(OS, G, 0.0, 0.0, u, 0.0, 0.0, V0, 0.01, :CRUISE_HEADING_HOLD)
            c = nm == "elevator" ? cmd[1] : nm == "aileron" ? cmd[2] : cmd[3]
            d = acc(f(c)...)[ax] - a0[ax]
            ok = sign(d) == sign(u) && sign(c) == sign(u); ok || (nerr += 1)
            sgn["$(nm)_$(u > 0 ? "pos" : "neg")"] = Dict("osm_cmd" => c, "d_rate_dot_rad_s2" => d, "ok" => ok)
        end
    end
    # ---- full-deflection sweep through the physical actuator chain (PFCS-rate command updates, 400 Hz chain)
    stim(t) = t < 0.10 ? 0.0 : t < 0.60 ? 1.0 : t < 1.20 ? -1.0 : 0.0
    sw = Dict{String,Any}(); rows = Vector{Vector{Float64}}(); surf = [("elevator", full), ("aileron", full), ("rudder", full), ("flap", ffl)]
    chains = [ServoChain(nd, tau, deg2rad(slew) / deg2rad(fd)) for (_, fd) in surf]; S = [Float64[] for _ in surf]
    tt = Float64[]; cmd = 0.0; bi = 1; n = round(Int, 1.6 / dt)
    for k in 0:n-1
        t = k * dt; k % npf == 0 && (cmd = stim(t))
        push!(tt, t); for (j, Cc) in enumerate(chains); push!(S[j], servo_chain_step!(Cc, cmd, bi, dt)) end; bi = bi % nd + 1
        k % 4 == 0 && push!(rows, vcat(t, cmd, [S[j][end] * surf[j][2] for j in eachindex(surf)]))
    end
    writedlm(joinpath(outdir, "traces", "$(Vh.name)_T0_actuator_sweep.csv"), vcat(reshape(["t", "cmd", "elevator_deg", "aileron_deg", "rudder_deg", "flap_deg"], 1, :), reduce(hcat, rows)'), ',')
    ks = round(Int, 0.10 / dt)
    for (j, (nm, fd)) in enumerate(surf)
        s = S[j]; km = findfirst(i -> abs(s[i]) > 1e-9, ks+1:length(s)); dead = km === nothing ? Inf : (km - 1) * dt   # tick index of first motion after the step
        up = s[round(Int, 0.595 / dt)]; dn = s[round(Int, 1.195 / dt)]
        rate = maximum(abs.(diff(s))) / dt * fd
        i10 = findfirst(i -> s[i] <= 0.8, round(Int, 0.6 / dt):length(s)); i90 = findfirst(i -> s[i] <= -0.8, round(Int, 0.6 / dt):length(s))
        sw[nm] = Dict("deadtime_s" => dead, "deadtime_spec_s" => tdead, "deadtime_err_s" => abs(dead - tdead), "travel_pos_ratio" => up, "travel_neg_ratio" => -dn,
                      "travel_pos_deg" => up * fd, "travel_neg_deg" => -dn * fd, "slew_dps" => rate, "slew_spec_dps" => slew, "slew_ratio" => rate / slew,
                      "swing_10_90_s" => (i10 === nothing || i90 === nothing) ? NaN : (i90 - i10) * dt, "sign_ok" => up > 0 && dn < 0,
                      "plant_sign" => nm == "flap" ? "N/A: no flap in the 6-DOF plant (actuator chain + output mapping only)" : "checked")
        sw[nm]["sign_ok"] || (nerr += 1)
    end
    (sign=sgn, sweep=sw, nerr=nerr, elev_travel_dn_deg=rad2deg(Vh.DE_DN))
end
function ibit_servo9495()
    OS = OsmState(); seq = Tuple{Symbol,Float64,Float64}[]
    for k in 0:799
        t = k * 0.01
        m = t < 1 ? :STARTUP_PREFLIGHT : t < 4 ? :WATER_TAXI_TAKEOFF : t < 5 ? :LIFTOFF_TRANSITION : :CRUISE_HEADING_HOLD
        re = t < 1 ? 0.0 : t < 4 ? 1.0 : t < 4.8 ? 0.5 * (1 + cos(pi * (t - 4) / 0.8)) : 0.0     # rampoff owns 94/95 until its ramp ends
        rp = (6.0 <= t < 7.0) ? 0.3 : 0.0                                                    # popup EDF assist only in cruise
        push!(seq, (m, re, rp)); osm_arbitrate!(OS, m, re, rp)
    end
    T = OsmState(); osm_arbitrate!(T, :CRUISE_HEADING_HOLD, 0.4, 0.3)       # self-test: both writers in the same frame MUST be counted
    (conflicts=OS.conflicts, handover=OS.handover_frames, detector_ok=T.conflicts == 1)
end
function ism_rig(; Tend=3.0, cfg! = c -> nothing, inject = (raw, t) -> raw, h=CRUISE_H[], V=CRUISE_V[], ST_extra=Dict{String,Any}(), truth = nothing)
    ST = merge(get(TUNE[], "sensors", Dict{String,Any}()), ST_extra); dt = 1 / Float64(get(get(TUNE[], "scheduler", Dict()), "physics_hz", 400))
    c = ismcfg(nothing, ST); cfg!(c); tr = Truth(h, 0.0, 0.05, 0.0, 0.0, 0.0, 0.0, V, V, 0.0, 0.0)
    I = Ism(c, dt, tr, h, V, ST); n = Dict("imu" => 0, "tof" => 0, "pitot" => 0, "gps" => 0); log = NamedTuple[]
    for k in 0:round(Int, Tend / dt)-1
        t = k * dt; trk = truth === nothing ? tr : truth(t); raw = inject(lru_sample!(I.L, t, trk), t); ism_step!(I.S, I.B, raw, dt); B = I.B
        n["imu"] += 1; raw.tof_new && (n["tof"] += 1); raw.pit_new && (n["pitot"] += 1); raw.gps_new && (n["gps"] += 1)
        push!(log, (t=t, tof_ok=B.tof_ok, pitot_ok=B.pitot_ok, synth=B.synth_airspeed, imu_ok=B.imu_ok, gps_ok=B.gps_ok, h=B.h_est, v=B.v_est, conf=B.va_conf, lat=B.pitot_lost_latched, lost=B.pitot_lost, hfb=B.hfb_mode))
    end
    (n=n, log=log, Tend=Tend, h=h, V=V)
end
function ibit_ism(outdir, vn)
    ST = get(TUNE[], "sensors", Dict{String,Any}()); tol = Float64(get(IBITC[], "lru_rate_tol_pct", 1.0))
    nom = ism_rig(); spec = Dict("imu" => Float64(get(get(TUNE[], "scheduler", Dict()), "physics_hz", 400)), "tof" => Float64(get(ST, "tof_hz", 50)), "pitot" => Float64(get(ST, "pitot_hz", 100)), "gps" => Float64(get(ST, "gps_hz", 10)))
    rates = Dict(k => nom.n[k] / nom.Tend for k in keys(spec)); rerr = maximum(abs(rates[k] - spec[k]) / spec[k] * 100 for k in keys(spec))
    lg = [r for r in nom.log if r.t > 0.5]
    flags_bad = any(r -> !(r.tof_ok && r.pitot_ok && r.imu_ok && r.gps_ok) || r.synth, lg)
    est_err = maximum(r -> max(abs(r.h - nom.h), abs(r.v - nom.V)), lg)
    win(f) = (raw, t) -> (1.0 <= t < 2.0 ? f(raw) : raw)
    cases = [
        ("tof_stale", c -> (c.tof_events = [(1.0, 2.0, 2.0, 0.0)]), (r, t) -> r, r -> !r.tof_ok),
        ("tof_out_of_range", c -> (c.tof_events = [(1.0, 2.0, 1.0, 3.0)]), (r, t) -> r, r -> !r.tof_ok),
        ("pitot_stale", c -> (c.pitot_events = [(1.0, 2.0, 2.0, 0.0)]), (r, t) -> r, r -> r.synth),
        ("pitot_out_of_range", c -> nothing, win(r -> merge(r, (va=r.pit_new ? 95.0 : r.va,))), r -> r.synth),
        ("gps_stale", c -> nothing, win(r -> merge(r, (gps_new=false, vg=NaN))), r -> !r.gps_ok),
        ("imu_stale_nan", c -> nothing, win(r -> merge(r, (q=NaN,))), r -> !r.imu_ok),
        ("imu_out_of_range", c -> nothing, win(r -> merge(r, (p=deg2rad(600.0),))), r -> !r.imu_ok)]
    res = Dict{String,Any}(); missed = 0; tl = Dict{String,Float64}(); vfb = NaN
    frows = Vector{Vector{Float64}}()
    for (ci, (nm, cf, inj, tripped)) in enumerate(cases)
        R = ism_rig(cfg! = cf, inject = inj)
        it = findfirst(r -> r.t >= 1.0 && tripped(r), R.log); pre = any(r -> r.t < 1.0 && r.t > 0.5 && tripped(r), R.log)
        rec = it === nothing ? false : !tripped(R.log[end])
        lat = it === nothing ? Inf : R.log[it].t - 1.0
        ok = it !== nothing && !pre && lat <= 1.0; ok || (missed += 1); tl[nm] = lat
        res[nm] = Dict("tripped" => it !== nothing, "latency_s" => lat, "false_trip_before" => pre, "recovered_after" => rec, "ok" => ok)
        nm == "pitot_stale" && (vfb = maximum(abs(r.v - R.V) for r in R.log if 1.2 <= r.t < 2.0))
        for r in R.log[1:20:end]; push!(frows, [ci, r.t, r.tof_ok, r.pitot_ok, r.synth, r.imu_ok, r.gps_ok, r.h, r.v]) end
    end
    writedlm(joinpath(outdir, "traces", "$(vn)_T0_ism_faults.csv"), vcat(reshape(["case", "t", "tof_ok", "pitot_ok", "synth", "imu_ok", "gps_ok", "h_est", "v_est"], 1, :), reduce(hcat, frows)'), ',')
    (rates=rates, rate_err_pct=rerr, rate_tol=tol, flags_bad=flags_bad, est_err=est_err, cases=res, missed=missed, lat=tl, synth_err=vfb, case_order=[c[1] for c in cases])
end
function ibit_boot(ibit_pass)
    C = IBITC[]; nc = Int(get(C, "batt_cells", 3))
    cases = [("nominal", ibit_pass, true, 4.15nc, 95.0, true), ("ibit_failed", false, true, 4.15nc, 95.0, false), ("edf_disarmed", ibit_pass, false, 4.15nc, 95.0, false),
             ("batt_low_voltage", ibit_pass, true, 3.55nc, 95.0, false), ("batt_low_soc", ibit_pass, true, 3.9nc, 40.0, false),
             ("batt_overvoltage_4S_in_3S", ibit_pass, true, 4.2 * (nc + 1), 100.0, false)]
    res = Dict{String,Any}(); leaks = 0; blocked_nom = false
    for (nm, ib, arm, v, soc, expect) in cases
        M = ModeMgr(mode=:STARTUP_PREFLIGHT); M.ibit_pass = ib; M.edf_armed = arm; M.batt_ok = batt_sane(v, soc, C)
        F = FacsState(); P = PfcsState(); B = IsmBus(h_est=0.0, v_est=0.0); FD = FlightDirectorCmd(mode_req=:TAKEOFF)
        for k in 1:20; mode_step!(M, F, P, B, FD, k * 0.05, 0.05) end
        went = M.mode == :WATER_TAXI_TAKEOFF
        (went && !expect) && (leaks += 1); (nm == "nominal" && !went) && (blocked_nom = true)
        res[nm] = Dict("ibit_pass" => ib, "edf_armed" => arm, "batt_V" => v, "batt_soc" => soc, "batt_ok" => M.batt_ok, "takeoff_entered" => went, "expected" => expect, "ok" => went == expect, "blocked_requests" => M.n_blocked)
    end
    OS = OsmState(); e_max = 0.0
    for (m, re) in ((:STARTUP_PREFLIGHT, 1.0), (:WATER_TAXI_TAKEOFF, 1.0), (:CRUISE_HEADING_HOLD, 0.5)); e_max = max(e_max, abs(osm_edf_output(OS, m, false, re, 0.0))) end
    armed_ok = osm_edf_output(OsmState(), :WATER_TAXI_TAKEOFF, true, 1.0, 0.0) == 1.0
    (cases=res, leaks=leaks, blocked_nom=blocked_nom, edf_disarmed_max=e_max, edf_armed_passes=armed_ok)
end
function test_T0(Vh::Veh, vc, outdir)
    a = ibit_surfaces(Vh, outdir); b = ibit_servo9495(); c = ibit_ism(outdir, Vh.name)
    sw = a.sweep
    m = Dict{String,Any}("sign_errors" => a.nerr, "travel_ratio_min" => minimum(min(x["travel_pos_ratio"], x["travel_neg_ratio"]) for x in values(sw)),
        "deadtime_err_ms_max" => 1000 * maximum(x["deadtime_err_s"] for x in values(sw)), "slew_ratio_max" => maximum(x["slew_ratio"] for x in values(sw)),
        "slew_ratio_min" => minimum(x["slew_ratio"] for x in values(sw)),
        "servo9495_conflicts" => b.conflicts, "conflict_detector_failed" => !b.detector_ok,
        "lru_rate_err_pct" => c.rate_err_pct, "nominal_health_flag_bad" => c.flags_bad, "nominal_est_err" => c.est_err,
        "fault_trips_missed" => c.missed, "tof_trip_latency_s" => max(c.lat["tof_stale"], c.lat["tof_out_of_range"]), "synth_airspeed_err_mps" => c.synth_err,
        "rate_imu_hz" => c.rates["imu"], "rate_tof_hz" => c.rates["tof"], "rate_pitot_hz" => c.rates["pitot"], "rate_gps_hz" => c.rates["gps"])
    tolms = 1000 * Float64(get(IBITC[], "deadtime_tol_s", 0.0025)); tmin = Float64(get(IBITC[], "travel_min_ratio", 0.99))
    ibit_pass = m["sign_errors"] == 0 && m["travel_ratio_min"] >= tmin && m["deadtime_err_ms_max"] <= tolms + 1e-9 && m["slew_ratio_max"] <= 1.0 + 1e-6 &&
                b.conflicts == 0 && b.detector_ok && c.rate_err_pct <= c.rate_tol && !c.flags_bad && c.missed == 0
    d = ibit_boot(ibit_pass)
    u = ibit_pitot_fallback(); m["pitot_fb_unit_fail"] = u.fails
    m["ibit_pass"] = ibit_pass; m["nominal_boot_blocked"] = d.blocked_nom; m["interlock_leaks"] = d.leaks; m["edf_disarmed_output_max"] = d.edf_disarmed_max
    m["edf_armed_passthrough_failed"] = !d.edf_armed_passes
    Dict("metrics" => m, "detail" => Dict("surface_sign" => a.sign, "actuator_sweep" => sw, "servo9495" => Dict("conflicts" => b.conflicts, "handover_frames" => b.handover, "detector_ok" => b.detector_ok),
         "ism" => Dict("rates_hz" => c.rates, "faults" => c.cases, "fault_order" => c.case_order), "boot" => d.cases, "pitot_fallback" => u.cases))
end

"""
Pitot-lost fallback unit tests (mode logic): ISM hold -> synthetic blend, debounced latch, wind-vector synthetic through a turn, baro-aided height, and the FACS safe-return director
(NOMINAL -> SETTLE -> TURN -> RETURN -> LAND, disabled, landing-in-progress, no-GPS).  Returns (fails, cases).
"""
function ibit_pitot_fallback()
    cases = Dict{String,Any}(); fails = Ref(0)
    chk(nm, ok, info=Dict{String,Any}()) = (cases[nm] = merge(Dict{String,Any}("ok" => ok), info); ok || (fails[] += 1); ok)
    ext = Dict{String,Any}("pitot_hold_s" => 2.5, "pitot_lost_debounce_s" => 0.10, "baro_aid" => 1.0)
    V = 14.0
    # U1: permanent loss at 1.0 s -> confidence decays 1 -> 0 over 2.5 s (monotone), v_est continuous and never near zero, latch + flag
    R = ism_rig(Tend=6.0, V=V, cfg! = c -> (c.pitot_events = [(1.0, 99.0, 2.0, 0.0)]), ST_extra=ext); lg = R.log
    cf = [r.conf for r in lg if 1.2 <= r.t <= 3.6]; mono = all(diff(cf) .<= 1e-9); vmin = minimum(r.v for r in lg if r.t > 0.5); dvmax = maximum(abs.(diff([r.v for r in lg if r.t > 0.5])))
    c_end = lg[end].conf; lat1 = findfirst(r -> r.lat, lg)
    chk("hold_blend_decay", mono && c_end == 0.0 && cf[1] > 0.9 && vmin > 0.95 * V && dvmax < 0.05 && lat1 !== nothing && lg[lat1].t - 1.0 < 0.5 && lg[end].lost,
        Dict{String,Any}("conf_start" => cf[1], "conf_end" => c_end, "v_min" => vmin, "dv_step_max" => dvmax, "latch_latency_s" => lat1 === nothing ? NaN : lg[lat1].t - 1.0))
    # U2: dropout 1-2 s then the pitot returns: latch stays set (not trusted), flag clears, confidence returns to 1, no stale hold left in v_est
    R = ism_rig(Tend=5.0, V=V, cfg! = c -> (c.pitot_events = [(1.0, 2.0, 2.0, 0.0)]), ST_extra=ext); lg = R.log
    chk("latch_after_recovery", lg[end].lat && !lg[end].lost && lg[end].conf == 1.0 && abs(lg[end].v - V) < 0.3, Dict{String,Any}("v_end" => lg[end].v))
    # U3: legacy (pitot_hold_s = 0, V1): confidence stays 1.0, immediate synthetic (unchanged behaviour)
    R = ism_rig(Tend=3.0, V=V, cfg! = c -> (c.pitot_events = [(1.0, 99.0, 2.0, 0.0)])); chk("legacy_unchanged", all(r.conf == 1.0 for r in R.log) && R.log[end].lost)
    # U4: wind-vector synthetic survives a 180 deg turn: 3 m/s tailwind northbound (Va 14, Vg 17); pitot lost at 1.0 s; turn to south at 1.5-2.5 s (Va 14, Vg 11)
    function tru(t); psi = t < 10.5 ? 0.0 : t < 11.5 ? pi * (t - 10.5) : pi
        vN = t < 10.5 ? 17.0 : t < 11.5 ? 14.0 * cos(psi) + 3.0 : -11.0; vE = t < 10.5 || t >= 11.5 ? 0.0 : 14.0 * sin(psi); Truth(0.11, 0.0, 0.05, psi, 0.0, 0.0, 0.0, 14.0, hypot(vN, vE), 0.0, 0.0, vN, vE, 0.0, 0.0) end
    R = ism_rig(Tend=14.0, V=14.0, cfg! = c -> (c.pitot_events = [(10.0, 99.0, 2.0, 0.0)]), ST_extra=merge(ext, Dict{String,Any}("pitot_hold_s" => 0.5)), truth=tru)
    # (the rig starts with V0 = 14 and Vg = V0: wind estimate settles from the 17 m/s ground speed with the 3 s filter, so test the late synthetic after the turn)
    ve = [r.v for r in R.log if r.t > 12.5]; chk("wind_vector_through_turn", maximum(abs.(ve .- 14.0)) < 1.5, Dict{String,Any}("v_after_turn_min" => minimum(ve), "v_after_turn_max" => maximum(ve)))
    # U5: baro + IMU height: ToF lost 1-4 s with a 0.3 m/s^2 accel-bias step; the aided height error is bounded and < half of the unaided one
    tofl(c) = (c.tof_events = [(1.0, 4.0, 2.0, 0.0)]; c.pitot_events = [(1.0, 99.0, 2.0, 0.0)])
    bias(raw, t) = merge(raw, (a_up = raw.a_up + (t >= 1.0 ? 0.3 : 0.0),))
    Ra = ism_rig(Tend=4.0, cfg! = tofl, inject = bias, ST_extra=ext); Rn = ism_rig(Tend=4.0, cfg! = tofl, inject = bias, ST_extra=merge(ext, Dict{String,Any}("baro_aid" => 0.0)))
    ea = maximum(abs(r.h - Ra.h) for r in Ra.log if 1.5 <= r.t <= 3.9); en = maximum(abs(r.h - Rn.h) for r in Rn.log if 1.5 <= r.t <= 3.9)
    chk("baro_aided_height", ea < 0.25 && ea < 0.5 * en && any(r.hfb for r in Ra.log), Dict{String,Any}("err_aided_m" => ea, "err_unaided_m" => en))
    # U6..U10: safe-return director mode logic on a stub bus
    K = Dict{String,Any}("PL_ENABLE" => 1.0, "PL_V_RTL" => 13.0, "PL_DH" => 0.010, "PL_SETTLE_S" => 2.5, "PL_D_CUT" => 62.0, "PL_TURN_CLASS" => 1.0, "PL_DH_OFF_DIST" => 15.0)
    function drive(K, B, FD; T=12.0, dt=0.05, hook = (k, t, R, B, FD, F) -> nothing, M=ModeMgr(), latch_t=1.0)
        R = PitotRtlState(); O = FacsOut(); F = FacsState(); seq = Symbol[]
        for k in 0:round(Int, T / dt)
            t = k * dt; B.pitot_lost_latched = t >= latch_t; hook(k, t, R, B, FD, F)
            pitot_rtl_step!(R, FD, O, B, M, F, K, t, dt); (isempty(seq) || seq[end] != R.phase) && push!(seq, R.phase)
        end
        (R=R, O=O, F=F, seq=seq)
    end
    mk(; pn=100.0, pe=0.0, psi=0.0) = (IsmBus(h_est=0.11, v_est=14.0, psi_est=psi, pos_n=pn, pos_e=pe, gps_ok=true), FlightDirectorCmd(h_cmd=0.110, v_cmd=14.0, psi_cmd=NaN))
    B, FD = mk(); r0 = drive(merge(K, Dict{String,Any}("PL_ENABLE" => 0.0)), B, FD)
    chk("disabled_noop", r0.R.phase == :NOMINAL && FD.v_cmd == 14.0 && FD.h_cmd == 0.110 && isempty(r0.R.msgs))
    B, FD = mk(); stage = Dict{Symbol,Any}()
    hook1 = (k, t, R, B, FD, F) -> begin
        R.phase == :TURN && t - R.t_ph > 0.2 && !haskey(stage, :turn) && (stage[:turn] = (FD.turn_class, abs(pl_wrap(FD.psi_cmd - B.psi_est)), t))
        if R.phase == :TURN && t - R.t_ph > 2.0; B.psi_est = pi; F.tph = 0 end                      # stub: turn completed (heading south)
        R.phase == :RETURN && t - R.t_ph > 0.2 && !haskey(stage, :ret) && (stage[:ret] = (FD.psi_cmd, FD.turn_class))
        R.phase == :RETURN && t - R.t_ph > 3.0 && (B.pos_n = 60.0)                                      # stub: reached the cut distance
    end
    r1 = drive(K, B, FD; hook=hook1, T=20.0)
    msgs2 = count(m -> m[2] == 2, r1.R.msgs)
    chk("sequence_settle_turn_return_land", r1.seq == [:NOMINAL, :SETTLE, :TURN, :RETURN, :LAND] && FD.mode_req == :LAND && FD.power_cut && abs(r1.R.d_cut_at - 60.0) < 1e-9 &&
        haskey(stage, :turn) && stage[:turn][1] == :medium && stage[:turn][2] <= 2pi / 3 + 1e-9 && abs(pl_wrap(stage[:ret][1] - pi)) < 1e-6 && stage[:ret][2] == :none, Dict{String,Any}("seq" => string.(r1.seq)))
    chk("warning_once_critical", msgs2 == 1 && r1.R.msgs[1][3] == "PITOT LOST: HOLD/SYNTH ASPD, RTL ENGAGED" && length(r1.R.msgs[1][3]) <= 50, Dict{String,Any}("msgs" => [string(m) for m in r1.R.msgs[1:min(end, 4)]]))
    chk("speed_floor_stall_margin", FD.v_cmd >= 1.2 * Float64(get(K, "PL_VMIN", 10.2)) - 1e-9 && FD.v_cmd <= 13.0 + 1e-9, Dict{String,Any}("v_cmd" => FD.v_cmd, "v_floor" => 1.2 * 10.2))
    B, FD = mk(pn=-100.0, psi=0.0); r2 = drive(K, B, FD; T=6.0, hook=(k, t, R, B, FD, F) -> nothing)
    chk("small_heading_error_skips_turn", :TURN ∉ r2.seq && r2.seq[end] == :RETURN, Dict{String,Any}("seq" => string.(r2.seq)))
    B, FD = mk(); FD.mode_req = :LAND; FD.v_cmd = 12.0; r3 = drive(K, B, FD; T=4.0)
    chk("landing_in_progress_warn_only", r3.R.phase == :LAND && FD.v_cmd == 12.0 && FD.h_cmd == 0.110 && any(m -> occursin("LANDING IN PROGRESS", m[3]), r3.R.msgs))
    B, FD = mk(); B.gps_ok = false; r4 = drive(K, B, FD; T=8.0, hook=(k, t, R, B, FD, F) -> (R.phase == :TURN && (F.tph = 0)))
    chk("no_gps_no_crash_no_land", r4.R.phase != :LAND && isfinite(FD.v_cmd))
    (fails = fails[], cases = cases)
end
