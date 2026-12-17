# T1 (mass/CG/static stability), T3 (IGE-OGE height steps), T4 (pop-up turns), T5 (gusts + waves), T6b (power-off flare)
col(R, names, n) = R[:, findfirst(==(n), names)]
savetrace(outdir, nm, R, names) = writedlm(joinpath(outdir, "traces", nm * ".csv"), vcat(reshape(names, 1, :), R), ',')

# ---------------------------------------------------------------- T1
function cm_total(Vh, h, al, de, x_cg; V=CRUISE_V[])
    A = Vh.A; CLw, CD, Cm0, _ = wingcoef(A, h, al, x_cg; V=V); hc = h / A.c
    (CLw + derv(A, hc, "CL_de") * de, Cm0 + derv(A, hc, "Cm_de") * de + CLw * (x_cg - 0.45), CD)
end
function lin_modes(Vh, h0, V0)
    tr = trim_level(Vh, h0, V0); al = tr.alpha
    x0 = [0.0, 0.0, -(h0 + Vh.ZCG * cos(al)), V0 * cos(al), 0.0, V0 * sin(al), 0.0, al, 0.0, 0.0, 0.0, 0.0]
    uc = (tr.de, 0.0, 0.0, tr.T); env = calm_env()
    f(x) = deriv(Vh, x, uc, 0.0, env)[1]
    function jac(idx)
        n = length(idx); J = zeros(n, n); f0 = f(x0)
        for (j, k) in enumerate(idx); dx = zeros(12); dx[k] = 1e-6; J[:, j] = (f(x0 + dx) - f0)[idx] / 1e-6 end
        J
    end
    modes(J) = [(zeta = -real(l) / abs(l), wn = abs(l), re = real(l)) for l in eigvals(J) if imag(l) > 1e-6]
    lon = modes(jac([3, 4, 6, 8, 11])); lat = modes(jac([5, 7, 10, 12]))
    reals_lon = [real(l) for l in eigvals(jac([3, 4, 6, 8, 11])) if abs(imag(l)) <= 1e-6]
    (lon=lon, lat=lat, lon_real=reals_lon)
end
function test_T1(Vh::Veh, corners, outdir; h0=CRUISE_H[], V0=CRUISE_V[])
    rows = Dict{String,Any}[]
    for cg in corners
        x = cg / 100; tr = trim_level(Vh, h0, V0; x_cg=x); al, de = tr.alpha, tr.de
        da = 1e-4; dh = 1e-4 * Vh.A.c
        CL1, Cm1, _ = cm_total(Vh, h0, al - da, de, x); CL2, Cm2, _ = cm_total(Vh, h0, al + da, de, x)
        CLa = (CL2 - CL1) / (2da); Cma = (Cm2 - Cm1) / (2da)
        CL3, Cm3, _ = cm_total(Vh, h0 - dh, al, de, x); CL4, Cm4, _ = cm_total(Vh, h0 + dh, al, de, x)
        CLh = (CL4 - CL3) / (2dh / Vh.A.c); Cmh = (Cm4 - Cm3) / (2dh / Vh.A.c)
        sm = -Cma / CLa; xa = x + sm; xh = x - Cmh / CLh
        CLt, _, CDt = cm_total(Vh, h0, al, de, x)
        push!(rows, Dict("cg_pct" => cg, "alpha_trim_deg" => rad2deg(al), "de_trim_deg" => rad2deg(de), "de_frac" => abs(de) / (de > 0 ? Vh.DE_DN : Vh.DE_UP),
            "thr_trim" => tr.thr, "T_trim_N" => tr.T, "static_margin" => sm, "x_np_mac" => xa, "x_h_mac" => xh, "height_stab_margin" => xa - xh,
            "CL_alpha" => CLa, "Cm_alpha" => Cma, "dCL_dhc" => CLh, "dCm_dhc" => Cmh, "L_over_D" => tr.T > 0 ? Vh.m * G0 / tr.T : NaN))
    end
    # trim vs height (nominal CG) + model-vs-CFD L/D at 10 m/s
    hsweep = Dict{String,Any}[]
    for h in (0.010, 0.030, 0.060, 0.085, 0.100, 0.164, 0.30), V in (10.0, 12.5)
        tr = trim_level(Vh, h, V)
        push!(hsweep, Dict("h_mm" => 1000h, "V" => V, "alpha_deg" => rad2deg(tr.alpha), "de_deg" => rad2deg(tr.de), "L_over_D" => Vh.m * G0 / tr.T, "thr" => tr.thr))
    end
    lm = lin_modes(Vh, h0, V0)
    nomi = findfirst(r -> r["cg_pct"] == 45, rows); nomi === nothing && (nomi = 2)
    mets = Dict("static_margin_min" => minimum(r["static_margin"] for r in rows), "static_margin_max" => maximum(r["static_margin"] for r in rows),
        "trim_elev_frac_max" => maximum(r["de_frac"] for r in rows), "height_stab_margin_min" => minimum(r["height_stab_margin"] for r in rows),
        "dCL_dhc" => rows[nomi]["dCL_dhc"], "dCm_dhc" => rows[nomi]["dCm_dhc"], "mass_kg" => Vh.m, "alpha_trim_deg" => rows[nomi]["alpha_trim_deg"],
        "de_trim_deg" => rows[nomi]["de_trim_deg"], "L_over_D_cruise" => rows[nomi]["L_over_D"],
        "openloop_lon_min_zeta" => isempty(lm.lon) ? NaN : minimum(m.zeta for m in lm.lon),
        "openloop_lat_min_zeta" => isempty(lm.lat) ? NaN : minimum(m.zeta for m in lm.lat),
        "openloop_lon_max_real" => isempty(lm.lon_real) ? NaN : maximum(lm.lon_real))
    Dict("metrics" => mets, "detail" => Dict("cg_corners" => rows, "trim_vs_height" => hsweep,
        "openloop_lon" => [Dict("zeta" => m.zeta, "wn" => m.wn) for m in lm.lon], "openloop_lat" => [Dict("zeta" => m.zeta, "wn" => m.wn) for m in lm.lat],
        "openloop_lon_real" => lm.lon_real))
end

# ---------------------------------------------------------------- servo metrics (all airborne tests)
function servo_metrics(R, nm; t0=0.5)
    t = col(R, nm, "t"); k = findall(>(t0), t); dtf = t[2] - t[1]
    ne = col(R, nm, "n_el_cmd")[k]; na = col(R, nm, "n_ail_cmd")[k]; nr = col(R, nm, "n_rud_cmd")[k]
    sat = mean((abs.(ne) .>= 0.999) .| (abs.(na) .>= 0.999) .| (abs.(nr) .>= 0.999))
    dne = diff(ne) ./ dtf; rate_hit = mean(abs.(dne) .>= 10.7)          # normalised servo slew limit 269 deg/s / 25 deg = 10.8 /s
    de = col(R, nm, "de_deg")[k]
    Dict("servo_sat_pct" => 100 * sat, "servo_rate_hit_pct" => 100 * rate_hit, "el_cmd_rate_rms_dps" => 25 * sqrt(mean(dne .^ 2)),
         "el_peak_deg" => maximum(abs.(de)), "el_peak_frac_of_travel" => maximum(abs.(ne)), "ail_peak_frac" => maximum(abs.(na)), "rud_peak_frac" => maximum(abs.(nr)))
end
# ---------------------------------------------------------------- T3 (T7a re-uses it with sensors)
# NOTE (design review 2026-12-12): the original sequence commanded 30 mm wing height, but the lowest float sits ~28 mm below the wing reference
# (float gap = h_w - 27.9 mm at 2.5 deg pitch), so 30 mm leaves ~2 mm of float clearance and can never meet the 5 mm clearance gate while also settling.
# The gated sequence therefore commands 40 mm (float gap ~12 mm); the original 30 mm sequence is still flown and reported as INFO.
const T3_STEPS = [(0.0, 0.060), (3.0, 0.040), (7.0, 0.060), (11.0, 0.100), (15.0, 0.164), (19.0, 0.040)]
const T3_STEPS_ORIG = [(0.0, 0.060), (3.0, 0.030), (7.0, 0.060), (11.0, 0.100), (15.0, 0.164), (19.0, 0.040)]
# sensor-in-the-loop sequence: lowest command 50 mm (float gap ~22 mm) = 3-sigma of the ~5 mm RMS hold jitter that ToF/IMU noise puts on the height loop
const T7_STEPS = [(0.0, 0.060), (3.0, 0.050), (7.0, 0.060), (11.0, 0.100), (15.0, 0.164), (19.0, 0.050)]
function height_steps(Vh::Veh, outdir, tag; steps=T3_STEPS, sens=nothing, band_min=0.003)
    sched!(C, t, s, x, aux, hm) = seth!(C, steps[searchsortedlast(first.(steps), t + 1e-9)][2])
    R, nm, _, _ = fly(Vh, calm_env(), 24.0; h0=0.060, sched! = sched!, sens=sens)
    savetrace(outdir, "$(Vh.name)_$(tag)", R, nm)
    t = col(R, nm, "t"); h = col(R, nm, "h_w")
    stp = Dict{String,Any}[]; rms_all = Float64[]
    for i in 2:length(steps)
        t0, h1 = steps[i]; hprev = steps[i-1][2]; t1 = i < length(steps) ? steps[i+1][1] : t[end]
        w = findall(x -> t0 <= x < t1, t); dH = h1 - hprev; sg = sign(dH)
        os = max(0.0, maximum(sg .* (h[w] .- h1))) / abs(dH)
        band = max(0.10 * abs(dH), band_min); out = findall(j -> abs(h[j] - h1) > band, w)
        ts = isempty(out) ? 0.0 : t[w[out[end]]] - t0 + (t[2] - t[1])
        z = os < 1e-3 ? 1.0 : -log(os) / sqrt(pi^2 + log(os)^2)
        wl = findall(x -> t1 - 1.5 <= x < t1, t); append!(rms_all, h[wl] .- h1)
        push!(stp, Dict("overshoot_mm" => 1000 * max(0.0, maximum(sg .* (h[w] .- h1))), "from_mm" => 1000hprev, "to_mm" => 1000h1, "overshoot_pct" => 100os, "settle_s" => ts, "zeta" => z, "settled" => ts < (t1 - t0) - 0.05))
    end
    gap = col(R, nm, "gap_float_min"); gall = col(R, nm, "gap_all_min"); k = findall(>(0.5), t)
    he = col(R, nm, "h_est"); hdE = col(R, nm, "hd_est"); hdT = col(R, nm, "hd_true")
    m = Dict("overshoot_max_pct" => maximum(s["overshoot_pct"] for s in stp), "settle_max_s" => maximum(s["settle_s"] for s in stp),
        "zeta_min" => minimum(s["zeta"] for s in stp), "overshoot_max_mm" => maximum(s["overshoot_mm"] for s in stp), "min_float_gap_mm" => 1000 * minimum(gap[k]), "min_hull_gap_mm" => 1000 * minimum(gall[k]),
        "peak_elev_deg" => maximum(abs.(col(R, nm, "de_deg"))), "hold_rms_mm" => 1000 * sqrt(mean(rms_all .^ 2)),
        "est_h_rms_mm" => 1000 * sqrt(mean((he[k] .- h[k]) .^ 2)), "est_hd_rms_mps" => sqrt(mean((hdE[k] .- hdT[k]) .^ 2)))
    merge!(m, servo_metrics(R, nm))
    (m, stp)
end
function test_T3(Vh::Veh, outdir)
    m, stp = height_steps(Vh, outdir, "T3")
    m0, _ = height_steps(Vh, outdir, "T3_orig30"; steps=T3_STEPS_ORIG)
    m["info_orig30_min_float_gap_mm"] = m0["min_float_gap_mm"]; m["info_orig30_settle_max_s"] = m0["settle_max_s"]
    Dict("metrics" => m, "detail" => Dict("steps" => stp))
end

# ---------------------------------------------------------------- T4  (snoopy_popup.lua state machine)
phimax_rule(h) = (a = (h + 0.041) / 0.544; a >= 1 ? 90.0 : max(0.0, rad2deg(asin(max(-1, a))) - 10.8))
function popup_turn(Vh::Veh, bank, outdir; H_TURN=0.80, V_TURN=14.0, sens=nothing, tag="T4")
    function sched!(C, t, s, x, aux, hm)
        ph = get(s, :phase, 0.0); Vm = aux.Va; psi = rad2deg(x[9])
        haskey(s, :t_st) || (s[:t_st] = 0.0; s[:psi0] = 0.0; s[:settle] = 0.0)
        tsec = t - s[:t_st]
        if ph == 0.0; C.Hc = 0.085; C.Vc = 12.5; C.phic = 0.0; t >= 2.0 && (s[:phase] = 1.0; s[:t_st] = t)
        elseif ph == 1.0; C.Hc = 0.105; C.Vc = V_TURN; (Vm >= V_TURN - 0.3 || tsec > 3.0) && (s[:phase] = 2.0; s[:t_st] = t)
        elseif ph == 2.0; C.Hc = H_TURN; C.Vc = V_TURN
            (phimax_rule(hm) >= 0.6 * bank || hm > 1.15) && (s[:phase] = 3.0; s[:t_st] = t; s[:psi0] = psi; s[:V_entry] = Vm; s[:t_turn] = t)
        elseif ph == 3.0; C.Hc = H_TURN; C.Vc = V_TURN
            turned = abs(psi - s[:psi0]); psid = rad2deg(G0 * tan(abs(x[7])) / max(Vm, 5)); lead = psid * (abs(rad2deg(x[7])) / C.RRATE) * 0.5 + 2
            turned >= 180 - lead && (s[:phase] = 4.0; s[:t_st] = t; s[:t_roll] = t)
        elseif ph == 4.0; C.Hc = H_TURN; C.Vc = V_TURN; abs(rad2deg(x[7])) < 3 && (s[:phase] = 5.0; s[:t_st] = t; s[:t_desc] = t; C.igam = 0.0; C.iv = 0.0; C.ih = 0.0; C.ihi = 0.0)
        elseif ph == 5.0; C.Hc = 0.085; C.Vc = 12.5
            s[:settle] = abs(hm - 0.085) < 0.03 ? s[:settle] + 0.02 : 0.0; s[:settle] > 0.5 && (s[:phase] = 6.0; s[:t_st] = t)
        else C.Hc = 0.085; C.Vc = 12.5 end
        pm = hm < 1.15 ? phimax_rule(hm) : 45.0
        C.phic = (get(s, :phase, 0.0) == 3.0) ? clamp(bank, -pm, pm) : 0.0
        get(s, :phase, 0.0) == 2.0 && Vm < V_TURN && (C.thr_force = 1.0)
        get(s, :phase, 0.0) != 2.0 && (C.thr_force = NaN)
    end
    stop(t, x, aux, s) = get(s, :phase, 0.0) == 6.0 && t - s[:t_st] > 8.0
    R, nm, s, _ = fly(Vh, calm_env(), 45.0; sched! = sched!, stop = stop, sens=sens)
    savetrace(outdir, "$(Vh.name)_$(tag)_bank$(round(Int, bank))", R, nm)
    t = col(R, nm, "t"); h = col(R, nm, "h_w"); V = col(R, nm, "V"); phi = col(R, nm, "phi_deg"); psi = col(R, nm, "psi_deg"); ph = col(R, nm, "phase")
    k = findall(>(0.5), t); gap = col(R, nm, "gap_float_min")
    tt = findall(j -> ph[j] == 3.0 && abs(phi[j]) >= 0.9 * bank, eachindex(t))
    psid = length(tt) > 2 ? abs((psi[tt[end]] - psi[tt[1]]) / (t[tt[end]] - t[tt[1]])) : NaN
    Rturn = length(tt) > 2 ? mean(V[tt]) / deg2rad(psid) : NaN
    iturn = findfirst(==(3.0), ph); idesc = findfirst(==(5.0), ph)
    iend = idesc === nothing ? length(t) : idesc
    speed_loss = iturn === nothing ? NaN : V[iturn] - minimum(V[iturn:iend])
    rec = NaN
    if idesc !== nothing
        inb = 0.0
        for j in idesc:length(t)
            inb = abs(h[j] - 0.085) < 0.015 ? inb + (t[2] - t[1]) : 0.0
            if inb >= 1.0; rec = t[j] - 1.0 - t[idesc]; break end
        end
    end
    completed = idesc !== nothing && abs(psi[end] - psi[iturn === nothing ? 1 : iturn]) > 150
    Dict("bank_deg" => bank, "min_tip_clear_mm" => 1000 * minimum(gap[k]), "turn_radius_m" => Rturn, "speed_loss" => speed_loss, "recovery_s" => isnan(rec) ? 99.0 : rec,
         "peak_h_m" => maximum(h), "clf_clmax_max" => maximum(col(R, nm, "CLf_over_CLmax")[k]), "nz_max" => maximum(col(R, nm, "nz")[k]),
         "heading_change_deg" => iturn === nothing ? 0.0 : abs(psi[end] - psi[iturn]), "completed" => completed, "V_entry" => iturn === nothing ? NaN : V[iturn],
         "duration_s" => t[end], "servo" => servo_metrics(R, nm))
end
function test_T4(Vh::Veh, outdir)
    LAW[] == :modular && return test_T4_sik(Vh, outdir)
    r20 = popup_turn(Vh, 20.0, outdir); r30 = popup_turn(Vh, 30.0, outdir)
    Dict("metrics" => Dict("min_tip_clear_mm" => min(r20["min_tip_clear_mm"], r30["min_tip_clear_mm"]), "speed_loss_max" => max(r20["speed_loss"], r30["speed_loss"]),
        "recovery_max_s" => max(r20["recovery_s"], r30["recovery_s"]), "clf_clmax_max" => max(r20["clf_clmax_max"], r30["clf_clmax_max"]),
        "servo_sat_pct" => max(r20["servo"]["servo_sat_pct"], r30["servo"]["servo_sat_pct"]), "el_cmd_rate_rms_dps" => max(r20["servo"]["el_cmd_rate_rms_dps"], r30["servo"]["el_cmd_rate_rms_dps"]),
        "ail_peak_frac" => max(r20["servo"]["ail_peak_frac"], r30["servo"]["ail_peak_frac"]), "rud_peak_frac" => max(r20["servo"]["rud_peak_frac"], r30["servo"]["rud_peak_frac"]),
        "turn_radius_20_m" => r20["turn_radius_m"], "turn_radius_30_m" => r30["turn_radius_m"], "both_completed" => r20["completed"] && r30["completed"]),
        "detail" => Dict("bank20" => r20, "bank30" => r30))
end

# ---------------------------------------------------------------- T5
function gust_env(kind, amp, H; Ng=25.0, blocked=true, lam=1.5)
    shape(N) = (x = N - Ng; 0 <= x <= 2H ? 0.5 * (1 - cos(pi * x / H)) : 0.0)
    if kind == :vert
        Env((t, N, E, h) -> (0.0, 0.0, -amp * shape(N) * (blocked ? 1 - exp(-pi * max(h + 0.015, 0.0) / H) : 1.0)), (N, E, t) -> 0.0)
    elseif kind == :long
        Env((t, N, E, h) -> (-amp * shape(N), 0.0, 0.0), (N, E, t) -> 0.0)
    else
        Env((t, N, E, h) -> (0.0, 0.0, 0.0), (N, E, t) -> (x = N - Ng; x <= 0 ? 0.0 : amp * clamp(x / lam, 0, 1) * sin(2pi * x / lam)))
    end
end
const T5_H0 = Ref(0.085); const T5_V0 = Ref(12.5)     # cruise hold height / speed for the gust cases (sweepable)
function gust_case(Vh::Veh, env, tag, outdir; Tend=7.0, gust_end_N=Inf, sens=nothing, grp="T5")
    R, nm, _, tr = fly(Vh, env, Tend; sens=sens, h0=T5_H0[], V0=T5_V0[])
    savetrace(outdir, "$(Vh.name)_$(grp)_$(tag)", R, nm)
    t = col(R, nm, "t"); h = col(R, nm, "h_w"); th = col(R, nm, "theta_deg"); N = col(R, nm, "N"); k = findall(>(1.0), t)
    ie = findfirst(>=(gust_end_N), N); rec = NaN
    if ie !== nothing
        inb = 0.0
        for j in ie:length(t); inb = abs(h[j] - T5_H0[]) < 0.010 ? inb + (t[2] - t[1]) : 0.0; if inb >= 0.5; rec = max(0.0, t[j] - 0.5 - t[ie]); break end end
        isnan(rec) && (rec = t[end] - t[ie])
    end
    Dict("min_float_gap_mm" => 1000 * minimum(col(R, nm, "gap_float_min")[k]), "min_hull_gap_mm" => 1000 * minimum(col(R, nm, "gap_all_min")[k]),
         "peak_pitch_dev_deg" => maximum(abs.(th[k] .- rad2deg(tr.alpha))), "recovery_s" => rec, "h_min_mm" => 1000 * minimum(h[k]), "h_max_mm" => 1000 * maximum(h[k]),
         "h_std_mm" => 1000 * std(h[k]), "servo" => servo_metrics(R, nm), "V_err_max" => maximum(abs.(col(R, nm, "V_est")[k] .- col(R, nm, "V")[k])), "V_dev_max" => maximum(abs.(col(R, nm, "V")[k] .- T5_V0[])))
end
function test_T5(Vh::Veh, outdir)
    d = Dict{String,Any}()
    for H in (0.5, 1.0, 2.0), a in (-1.5, 1.5)
        d["vert_$(a)_H$(H)"] = gust_case(Vh, gust_env(:vert, a, H), "vert_$(a)_H$(H)", outdir; gust_end_N=25.0 + 2H)
    end
    d["uniform_-1.5_H2.0"] = gust_case(Vh, gust_env(:vert, -1.5, 2.0; blocked=false), "uniform_-1.5_H2.0", outdir; gust_end_N=29.0)
    for a in (-1.5, 1.5); d["long_$(a)_H4.0"] = gust_case(Vh, gust_env(:long, a, 4.0), "long_$(a)_H4.0", outdir; gust_end_N=33.0) end
    for lam in (1.5, 6.0); d["waves_25mm_L$(lam)"] = gust_case(Vh, gust_env(:wave, 0.025, 0.0; lam=lam), "waves_25mm_L$(lam)", outdir; Tend=9.0) end
    # cruise-hold trade study (INFO): longitudinal +/-1.5 m/s gust at higher hold height / speed
    h00, v00 = T5_H0[], T5_V0[]
    for (nm, hh, vv) in (("h85_v12p5", 0.085, 12.5), ("h110_v14", 0.110, 14.0), ("h120_v14", 0.120, 14.0))
        T5_H0[] = hh; T5_V0[] = vv
        d["trade_$(nm)"] = Dict("min_float_gap_mm" => minimum(gust_case(Vh, gust_env(:long, a, 4.0), "trade_$(nm)_$a", outdir; gust_end_N=33.0)["min_float_gap_mm"] for a in (-1.5, 1.5)))
    end
    T5_H0[] = h00; T5_V0[] = v00
    vk = [k for k in keys(d) if startswith(k, "vert_")]; lk = [k for k in keys(d) if startswith(k, "long_")]; wk = [k for k in keys(d) if startswith(k, "waves_")]
    gk = vcat(vk, lk)
    Dict("metrics" => Dict("min_gap_vgust_mm" => minimum(d[k]["min_float_gap_mm"] for k in vk), "min_gap_lgust_mm" => minimum(d[k]["min_float_gap_mm"] for k in lk),
        "min_gap_waves_mm" => minimum(d[k]["min_float_gap_mm"] for k in wk), "peak_pitch_dev_deg" => maximum(d[k]["peak_pitch_dev_deg"] for k in gk),
        "recovery_max_s" => maximum(d[k]["recovery_s"] for k in gk), "min_gap_uniform_mm" => d["uniform_-1.5_H2.0"]["min_float_gap_mm"],
        "min_hull_gap_waves_mm" => minimum(d[k]["min_hull_gap_mm"] for k in wk),
        "servo_sat_pct" => maximum(d[k]["servo"]["servo_sat_pct"] for k in keys(d) if haskey(d[k], "servo")), "el_cmd_rate_rms_dps" => maximum(d[k]["servo"]["el_cmd_rate_rms_dps"] for k in keys(d) if haskey(d[k], "servo")),
        "info_lgust_h85_v12p5_mm" => d["trade_h85_v12p5"]["min_float_gap_mm"], "info_lgust_h110_v14_mm" => d["trade_h110_v14"]["min_float_gap_mm"], "info_lgust_h120_v14_mm" => d["trade_h120_v14"]["min_float_gap_mm"],
        "min_gap_tailwind_mm" => d["long_-1.5_H4.0"]["min_float_gap_mm"], "min_gap_headwind_mm" => d["long_1.5_H4.0"]["min_float_gap_mm"]), "detail" => d)
end

# ---------------------------------------------------------------- T6b
function test_T6b(Vh::Veh, outdir; t_cut=1.0, sink_cmd=0.10)
    LAW[] == :modular && return test_T6b_sik(Vh, outdir; t_cut=t_cut)
    function sched!(C, t, s, x, aux, hm)
        if t >= t_cut
            C.thr_force = 0.0; C.bypass_ref = true; C.HMIN = -1.0; C.thff_off = clamp((0.060 - hm) / 0.030, 0.0, 1.0) * 4.0; C.Hc = max(C.law == :retuned ? 0.035 : -0.03, 0.085 - sink_cmd * (t - t_cut))
            if aux.Fw > 0.5 && !haskey(s, :t_td); s[:t_td] = t end
            haskey(s, :t_td) && (C.thc_force = 6.0)
        end
    end
    stop(t, x, aux, s) = haskey(s, :t_td) && t - s[:t_td] > 2.0
    R, nm, s, _ = fly(Vh, calm_env(), 12.0; sched! = sched!, stop = stop)
    savetrace(outdir, "$(Vh.name)_T6b", R, nm)
    t6b_metrics(R, nm, t_cut)
end

# ---------------------------------------------------------------- T7  sensor-in-the-loop + fault injection (controller sees ONLY sensors.jl outputs through est_step!)
function stress_case(Vh::Veh, outdir)
    ev = [(3.0, 3.12, 1.0, 0.15), (4.0, 4.12, 1.0, -0.04), (5.3, 5.7, 2.0, 0.0), (5.7, 5.82, 1.0, 0.10), (7.0, 7.08, 1.0, -0.045)]
    # [2026-12-16 GEA] scripted command profile: the FD does not permit the adaptive low cruise here (low_ok = false), so the fault run and the clean
    # reference run fly the same command; the manager's own fault response at low cruise is verified in T10b
    sched!(C, t, s, x, aux, hm) = (seth!(C, t >= 5.0 ? CRUISE_H[] - 0.025 : CRUISE_H[]); hasproperty(C, :low_ok) && (C.low_ok = false); nothing)
    function run(cfg, tag)
        Ri, nmi, _, _ = fly(Vh, calm_env(), 11.0; sched! = sched!, sens=cfg); savetrace(outdir, "$(Vh.name)_T7d_$tag", Ri, nmi); (Ri, nmi)
    end
    R, nm = run(SensorCfg(seed=31, tof_events=ev), "fault"); R0, _ = run(SensorCfg(seed=31), "nofault")
    t = col(R, nm, "t"); h = col(R, nm, "h_w"); h0 = col(R0, nm, "h_w"); he = col(R, nm, "h_est"); k = findall(>(1.0), t)
    kd = findall(x -> 5.7 <= x <= 6.5, t); rec = findall(j -> t[j] >= 5.7 && abs(he[j] - h[j]) < 0.005, eachindex(t))
    Dict("min_float_gap_mm" => 1000 * minimum(col(R, nm, "gap_float_min")[k]), "max_dev_vs_clean_mm" => 1000 * maximum(abs.(h[k] .- h0[k])),
         "max_est_err_mm" => 1000 * maximum(abs.(he[k] .- h[k])), "est_err_post_dropout_mm" => 1000 * maximum(abs.(he[kd] .- h[kd])),
         "recover_after_dropout_s" => isempty(rec) ? NaN : t[rec[1]] - 5.7, "servo" => servo_metrics(R, nm))
end
function test_T7(Vh::Veh, outdir)
    ma, _ = height_steps(Vh, outdir, "T7a"; steps=T7_STEPS, sens=SensorCfg(seed=7), band_min=0.008)
    rb = LAW[] == :modular ? turn_case(Vh, :tight, outdir; sens=SensorCfg(seed=11), tag="T7b") : popup_turn(Vh, 30.0, outdir; sens=SensorCfg(seed=11), tag="T7b")
    gc = Dict{String,Any}()
    for a in (-1.5, 1.5); gc["long_$a"] = gust_case(Vh, gust_env(:long, a, 4.0), "long_$a", outdir; gust_end_N=33.0, sens=SensorCfg(seed=21), grp="T7c") end
    for lam in (1.5, 6.0); gc["waves_L$lam"] = gust_case(Vh, gust_env(:wave, 0.025, 0.0; lam=lam), "waves_L$lam", outdir; Tend=9.0, sens=SensorCfg(seed=22), grp="T7c") end
    st = stress_case(Vh, outdir)
    pc = Dict{String,Any}()
    for a in (-1.5, 1.5); pc["pitot_$a"] = gust_case(Vh, gust_env(:long, a, 4.0), "pitot_$a", outdir; gust_end_N=33.0, sens=SensorCfg(seed=41, pitot_events=[(1.0, 4.5, 2.0, 0.0)]), grp="T7e") end
    rf = LAW[] == :modular ? recovery_case(Vh, outdir) : nothing
    sv = [ma["servo_sat_pct"], rb["servo"]["servo_sat_pct"], st["servo"]["servo_sat_pct"], [v["servo"]["servo_sat_pct"] for v in values(gc)]..., [v["servo"]["servo_sat_pct"] for v in values(pc)]...]
    sr = [ma["el_cmd_rate_rms_dps"], rb["servo"]["el_cmd_rate_rms_dps"], st["servo"]["el_cmd_rate_rms_dps"], [v["servo"]["el_cmd_rate_rms_dps"] for v in values(gc)]..., [v["servo"]["el_cmd_rate_rms_dps"] for v in values(pc)]...]
    Dict("metrics" => Dict("hold_min_float_gap_mm" => ma["min_float_gap_mm"], "hold_settle_max_s" => ma["settle_max_s"], "hold_overshoot_max_pct" => ma["overshoot_max_pct"], "hold_rms_mm" => ma["hold_rms_mm"], "hold_overshoot_max_mm" => ma["overshoot_max_mm"], "hold_el_rate_rms_dps" => ma["el_cmd_rate_rms_dps"],
            "est_h_rms_mm" => ma["est_h_rms_mm"], "est_hd_rms_mps" => ma["est_hd_rms_mps"],
            "turn_min_tip_clear_mm" => rb["min_tip_clear_mm"], "turn_recovery_s" => rb["recovery_s"], "turn_completed" => rb["completed"],
            "lgust_min_gap_mm" => minimum(gc[k]["min_float_gap_mm"] for k in ("long_-1.5", "long_1.5")), "waves_min_gap_mm" => minimum(gc[k]["min_float_gap_mm"] for k in ("waves_L1.5", "waves_L6.0")),
            "stress_min_float_gap_mm" => st["min_float_gap_mm"], "stress_dev_vs_clean_mm" => st["max_dev_vs_clean_mm"], "stress_est_err_mm" => st["max_est_err_mm"], "stress_recover_s" => st["recover_after_dropout_s"],
            "pitot_min_gap_mm" => minimum(v["min_float_gap_mm"] for v in values(pc)), "pitot_V_err_max" => maximum(v["V_err_max"] for v in values(pc)), "pitot_V_dev_max" => maximum(v["V_dev_max"] for v in values(pc)),
            "servo_sat_pct_max" => maximum(sv), "el_cmd_rate_rms_max_dps" => maximum(sr),
            "tofloss_min_gap_mm" => rf === nothing ? NaN : rf["min_float_gap_mm"], "tofloss_entered_recovery" => rf === nothing ? false : rf["entered_recovery"],
            "tofloss_stuck" => rf === nothing ? true : rf["stuck_in_recovery"], "tofloss_h_dev_mm" => rf === nothing ? NaN : rf["h_max_dev_mm"]),
         "detail" => Dict("hold" => ma, "turn30" => rb, "gust_waves" => gc, "stress" => st, "pitot" => pc, "tof_loss" => rf))
end

