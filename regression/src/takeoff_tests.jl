# T2 (takeoff / hump / climb-out with bow-EDF ramp-off) and T6a (one bow EDF fails mid-hump), on the calibrated planar
# takeoff plant in plant/takeoff/ (v4 aero + hydrostatics + Savitsky planing + fixed CAD EDF jets + EDF ramp-off state machine identical
# to snoopy_edf_rampoff.lua). Mass / Iyy / CG come from the mass JSON.
let TK = joinpath(SUITE, "plant", "takeoff")
    include(joinpath(TK, "takeoff_sim.jl")); include(joinpath(TK, "edf_rampoff.jl"))
end
const EDF_UMAX = Ref(1.0)      # [2026-12-14 sv1-warns] EDF ESC output ceiling (duty) from vc["edf_max_duty"], default 1.0; set at the start of every takeoff test
const EDF_SCALE = Ref(1.0)     # 1 = both bow EDFs, 0.5 = one EDF failed, 0 = both off
edf_T(Vs, Ts, Te, V, u) = (u >= Ts[1] ? interp2(Vs, Ts, Te, V, u) : interp2(Vs, Ts, Te, V, Ts[1]) * (max(u, 0.0) / Ts[1])^2) * EDF_SCALE[]
const CHAINS = Dict(:nom => (soc=:s100, cs=1.0), :cons => (soc=:s30, cs=1.23))

function tk_cfg(vc, mass, ch)
    g = CHAINS[ch]
    Cfg(m=mass.m, Iyy=0.1717 * mass.m / 1.658, x_cg=mass.pct / 100, contra_scale=g.cs, soc=g.soc, edf_lines=true)   # bow EDF jets on the CAD thrust lines
end
tk_ramp(vc) = facs_edf_rampoff_cfg(vc)     # src/facs/facs_edf_rampoff.jl

function test_T2(vc, mass, outdir)
    res = Dict{String,Any}(); EDF_SCALE[] = 1.0; EDF_UMAX[] = Float64(get(vc, "edf_max_duty", 1.0))
    for ch in (:nom, :cons)
        C = tk_cfg(vc, mass, ch); R = tk_ramp(vc)
        Rr, tl, rc, ni, S, mAh, Wh = run3(C, R); m = metrics(Rr, tl, rc, ni, C); cm = climb_metrics(Rr, tl)
        writedlm(joinpath(outdir, "traces", "$(vc["name"])_T2_$(ch).csv"), vcat(["t" "x" "V" "h_w" "theta_deg" "q_dps" "F_water" "L_wing_air" "Fjet_vert" "Mjet" "T_total" "D_hull" "ax" "de_deg" "L_tail" "Fz" "edf_u" "jet_aero_delta" "I_edf" "edf_mAh"], Rr), ',')
        ok = [i for i in 1:size(Rr, 1) if Rr[i, 17] > 0.99 * EDF_UMAX[] && (isnan(tl) || Rr[i, 1] < tl)]      # both EDFs at full power, still on the water
        ipk = ok[argmax(Rr[ok, 12])]
        res[string(ch)] = Dict("peak_water_drag_t" => Rr[ipk, 1], "peak_water_drag_V" => Rr[ipk, 3], "peak_water_drag_N" => Rr[ipk, 12], "liftoff_t" => m.lift_t, "liftoff_V" => m.lift_V, "liftoff_x" => m.lift_x, "hump_V" => m.hump_V, "hump_t" => m.hump_t,
            "hump_margin_N" => m.hump_margin_N, "peak_water_pitch" => m.peak_pitch_water, "recontact_s" => m.recontact_s, "nose_in" => m.nosein,
            "h_plus1s" => m.h_p1, "h_plus2s" => m.h_p2, "suction_band_min_N" => cm.aero_band_min, "suction_min_N" => cm.aero_min, "theta_dip_deg" => cm.th_dip,
            "ramp_start_s" => S.t_on, "ramp_trigger" => S.why, "ramp_transitions" => S.ntr, "edf_mAh" => mAh, "edf_Wh" => Wh)
        md = mode_replay_takeoff(Rr[:, 1], Rr[:, 3], Rr[:, 4], Rr[:, 7]; h_cruise=CRUISE_H[]); OS = OsmState()
        for i in 1:size(Rr, 1); osm_arbitrate!(OS, md[i], Rr[i, 17] > 1e-3 ? Rr[i, 17] : 0.0, 0.0) end
        res[string(ch)]["servo9495_conflicts"] = OS.conflicts; res[string(ch)]["servo9495_handover_rows"] = OS.handover_frames
        res[string(ch)]["mode_sequence"] = join(unique(string.(md)), " > "); res[string(ch)]["facs_rampoff_trigger_t"] = facs_edf_rampoff_trigger(R, Rr[:, 1], Rr[:, 3], Rr[:, 4])
    end
    n, c = res["nom"], res["cons"]
    w(f, k) = f(n[k], c[k])
    mets = Dict("hump_margin_N_min" => w(min, "hump_margin_N"), "liftoff_t_max" => w(max, "liftoff_t"), "liftoff_x_max" => w(max, "liftoff_x"),
        "peak_water_pitch_max" => w(max, "peak_water_pitch"), "suction_peak_min" => w(min, "suction_band_min_N"), "recontact_s_max" => w(max, "recontact_s"),
        "nose_in_any" => (n["nose_in"] || c["nose_in"]), "edf_mAh_max" => w(max, "edf_mAh"),
        "servo9495_conflicts" => n["servo9495_conflicts"] + c["servo9495_conflicts"], "rampoff_replay_dt_s" => max(abs(n["facs_rampoff_trigger_t"] - n["ramp_start_s"]), abs(c["facs_rampoff_trigger_t"] - c["ramp_start_s"])))
    Dict("metrics" => mets, "detail" => res)
end

# ---------------- T6a: one bow EDF fails mid-hump (planar plant + 1-DOF yaw with rudder in the contra slipstream) ----------------
function run_oei(C, R::Ramp, t_fail, mode, P; T=10.0, dt=0.0005, Kp=4.0, Kd=0.8, de0=0.0)
    C.de_fn = t -> DE[]; rng = MersenneTwister(R.seed)
    st = rest_state(C); t = 0.0; tl = NaN; clear = NaN; rows = Vector{Vector{Float64}}(); recontact = 0.0; nosein = false; tact = NaN
    S = RampState(); nctl = round(Int, R.dt / dt); Q = 0.0; C.edf_u = 1.0
    psi = 0.0; r = 0.0; dr = 0.0; psimax = 0.0; drmax = 0.0; auth = NaN
    Izz = P.Izz; b = 1.0395; Sw = 0.24896; DRM = deg2rad(25)
    for i in 1:Int(T / dt)
        EDF_SCALE[] = t < t_fail ? 1.0 : (mode == :cut && t >= t_fail + 0.2 ? 0.0 : 0.5)
        Fx, Fz, My, d = forces(st, t, C)
        th = st[3]; q = st[6]
        if (i - 1) % nctl == 0; ramp_step!(S, R, t, d.V, d.h_w, rng) end
        S.u_fan += dt / R.tau_fan * (S.u_cmd - S.u_fan); C.edf_u = clamp(S.u_fan, 0, EDF_UMAX[])
        Q += 2 * edf_I(C.soc, d.V, C.thr_cap * C.edf_u) * EDF_SCALE[] * dt
        if isnan(tl)
            if d.F_water < 0.02 && t > 0.3; isnan(clear) && (clear = t); (t - clear >= 0.2) && (tl = clear) end
            d.F_water >= 0.02 && (clear = NaN)
        else
            t > tl + 0.5 && d.F_water > 0.05 && (recontact += dt)
        end
        isnan(tact) && (!isnan(tl) || rad2deg(th) > 7.0) && (tact = t)
        if isnan(tact); DE[] = deg2rad(-25.0)
        else
            bb = clamp((t - tact) / 0.3, 0, 1); dl = de0 - Kp * (th_sched(d.V) - th) + Kd * q
            DE[] = (1 - bb) * deg2rad(-25.0) + bb * clamp(dl, deg2rad(-25), deg2rad(25))
        end
        # ---- yaw DOF ----
        V = max(d.V, 0.3)
        fx = edf_fx
        Fas = EDF_SCALE[] == 0.5 ? d.Tedf * eta_edf * fx : 0.0          # healthy fan only (d.Tedf = one fan's thrust after failure)
        N_edf = Fas * P.y_edf
        Tcon = d.T - d.Tedf; Vt2 = V^2 + C.k_slip * 2 * max(Tcon, 0) / (rho * A_disc)
        qt = 0.5 * rho * ((1 - C.f_slip) * V^2 + C.f_slip * Vt2); qb = 0.5 * rho * V^2
        drc = clamp(-(3.0 * psi + 0.6 * r), -DRM, DRM); dr += (drc - dr) / 0.0193 * dt
        N_r = qt * Sw * b * P.Cn_dr * dr
        N_a = qb * Sw * b * P.Cn_r * (r * b / (2 * max(V, 2.0)))
        N_w = -0.07 * V * r * clamp(d.F_water / (C.m * g), 0, 1)              # hull-keel yaw damping [EST: 10 mm draft, 0.3 m wetted length]
        r += (N_edf + N_r + N_a + N_w) / Izz * dt; psi += r * dt
        if t >= t_fail && isnan(auth) && N_edf > 0; auth = qt * Sw * b * P.Cn_dr * DRM / N_edf end
        psimax = max(psimax, abs(psi)); drmax = max(drmax, abs(dr) / DRM)
        if i % 20 == 1; push!(rows, [t, st[1], d.V, d.h_w, rad2deg(th), d.F_water, d.Tedf, rad2deg(psi), rad2deg(dr), C.edf_u, EDF_SCALE[], Q / 3.6]) end
        if rad2deg(th) < -15 && d.F_water > 0.05 && isnan(tl); nosein = true; break end
        st = rk4(st, t, dt, C); t += dt
        (st[2] - C.z_cg * cos(st[3])) < -0.2 && break
        !isnan(tl) && t > tl + 1.5 && break
    end
    EDF_SCALE[] = 1.0
    (rows=reduce(hcat, rows)', tl=tl, nosein=nosein, psimax=rad2deg(psimax), drmax=drmax, auth=auth, mAh=Q / 3.6, ramp=S)
end

function test_T6a(vc, mass, t2, P, outdir)
    EDF_UMAX[] = Float64(get(vc, "edf_max_duty", 1.0))
    t_fail = t2["detail"]["nom"]["peak_water_drag_t"]       # hydrodynamic hump (peak water drag) with both EDFs still at full power
    out = Dict{String,Any}("t_fail" => t_fail)
    for mode in (:continue, :cut)
        C = tk_cfg(vc, mass, :nom); R = tk_ramp(vc)
        o = run_oei(C, R, t_fail, mode, P)
        writedlm(joinpath(outdir, "traces", "$(vc["name"])_T6a_$(mode).csv"), vcat(["t" "x" "V" "h_w" "theta_deg" "F_water" "T_edf" "psi_deg" "dr_deg" "edf_u" "edf_scale" "edf_mAh"], o.rows), ',')
        out[string(mode)] = Dict("liftoff_t" => o.tl, "nose_in" => o.nosein, "yaw_excursion_deg" => o.psimax, "rudder_peak_frac" => o.drmax, "rudder_authority_ratio" => o.auth)
    end
    c = out["continue"]
    Dict("metrics" => Dict("yaw_excursion_deg" => c["yaw_excursion_deg"], "rudder_authority_ratio" => c["rudder_authority_ratio"],
                           "oei_liftoff_t" => isnan(c["liftoff_t"]) ? 99.0 : c["liftoff_t"], "nose_in_any" => (c["nose_in"] || out["cut"]["nose_in"]),
                           "cut_both_liftoff_t" => out["cut"]["liftoff_t"], "nominal_liftoff_t" => t2["detail"]["nom"]["liftoff_t"]), "detail" => out)
end
