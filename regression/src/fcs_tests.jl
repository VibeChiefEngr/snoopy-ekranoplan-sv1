# Test drivers for the Modular architecture (LAW = :modular): commands go through the FlightDirectorCmd only.
#   T4  Large (IGE, no pop-up) / Medium 20 deg / Tight 30 deg turn classes   T6b  mode_req LAND + power cut   T7f  2 s ToF loss -> RECOVERY mode
ay_rms(R, nm, idx) = (a = col(R, nm, "ay"); isempty(idx) ? NaN : sqrt(mean(a[idx] .^ 2)))
function turn_case(Vh::Veh, cls::Symbol, outdir; sens=nothing, tag="T4")
    hc = CRUISE_H[]
    function sched!(FD, t, s, x, aux, hm)
        if t >= 2.0 && isnan(FD.psi_cmd); FD.psi_cmd = s[:bus].psi_est + pi; FD.turn_class = cls end
    end
    stop(t, x, aux, s) = (F = s[:facs]; F.done && t - F.t_done > 6.0)
    R, nm, s, _ = fly(Vh, calm_env(), cls == :large ? 90.0 : 50.0; sched! = sched!, stop = stop, sens=sens)
    savetrace(outdir, "$(Vh.name)_$(tag)_$(cls)", R, nm)
    F = s[:facs]; t = col(R, nm, "t"); h = col(R, nm, "h_w"); V = col(R, nm, "V"); phi = col(R, nm, "phi_deg"); psi = col(R, nm, "psi_deg")
    gap = col(R, nm, "gap_float_min"); be = col(R, nm, "beta_deg"); k = findall(>(0.5), t)
    iturn = isnan(F.t_turn) ? nothing : findfirst(>=(F.t_turn), t); idesc = isnan(F.t_desc) ? nothing : findfirst(>=(F.t_desc), t)
    iend = idesc === nothing ? length(t) : idesc
    speed_loss = iturn === nothing ? NaN : V[iturn] - minimum(V[iturn:iend])
    banked = iturn === nothing ? Int[] : [j for j in iturn:iend if abs(phi[j]) > 2.0]
    tt = [j for j in banked if abs(phi[j]) >= 0.9 * abs(F.bank)]
    psid = length(tt) > 2 ? abs((psi[tt[end]] - psi[tt[1]]) / (t[tt[end]] - t[tt[1]])) : NaN
    rec = NaN
    if idesc !== nothing
        inb = 0.0
        for j in idesc:length(t); inb = abs(h[j] - hc) < 0.015 ? inb + (t[2] - t[1]) : 0.0; if inb >= 1.0; rec = t[j] - 1.0 - t[idesc]; break end end
    end
    hchg = iturn === nothing ? 0.0 : abs(psi[end] - psi[iturn])
    Dict("class" => string(cls), "bank_deg" => abs(F.bank), "min_tip_clear_mm" => 1000 * minimum(gap[k]), "turn_radius_m" => length(tt) > 2 ? mean(V[tt]) / deg2rad(psid) : NaN,
         "speed_loss" => speed_loss, "recovery_s" => isnan(rec) ? 99.0 : rec, "peak_h_m" => maximum(h), "clf_clmax_max" => maximum(col(R, nm, "CLf_over_CLmax")[k]),
         "nz_max" => maximum(col(R, nm, "nz")[k]), "heading_change_deg" => hchg, "completed" => F.done && hchg > 150, "V_entry" => F.V_entry,
         "ay_rms_turn" => ay_rms(R, nm, banked), "ay_rms_all" => ay_rms(R, nm, k), "ay_peak" => maximum(abs.(col(R, nm, "ay")[k])),
         "beta_max_turn_deg" => isempty(banked) ? NaN : maximum(abs.(be[banked])), "duration_s" => t[end], "turn_time_s" => (isnan(F.t_roll) || isnan(F.t_turn)) ? NaN : F.t_roll - F.t_turn,
         "servo" => servo_metrics(R, nm))
end
function test_T4_sik(Vh::Veh, outdir)
    r = Dict(c => turn_case(Vh, c, outdir) for c in (:large, :medium, :tight)); v = values(r)
    m = Dict{String,Any}("min_tip_clear_mm" => minimum(x["min_tip_clear_mm"] for x in v), "speed_loss_max" => maximum(x["speed_loss"] for x in v),
        "recovery_max_s" => maximum(x["recovery_s"] for x in v), "clf_clmax_max" => maximum(x["clf_clmax_max"] for x in v),
        "servo_sat_pct" => maximum(x["servo"]["servo_sat_pct"] for x in v), "el_cmd_rate_rms_dps" => maximum(x["servo"]["el_cmd_rate_rms_dps"] for x in v),
        "ail_peak_frac" => maximum(x["servo"]["ail_peak_frac"] for x in v), "rud_peak_frac" => maximum(x["servo"]["rud_peak_frac"] for x in v),
        "ay_rms_max" => maximum(x["ay_rms_turn"] for x in v), "both_completed" => all(x["completed"] for x in v),
        "turn_radius_20_m" => r[:medium]["turn_radius_m"], "turn_radius_30_m" => r[:tight]["turn_radius_m"], "large_peak_h_mm" => 1000 * r[:large]["peak_h_m"])
    for c in (:large, :medium, :tight), (kk, kn) in (("min_tip_clear_mm", "tip_clear_mm"), ("ay_rms_turn", "ay_rms"), ("recovery_s", "recovery_s"), ("turn_radius_m", "radius_m"), ("speed_loss", "speed_loss"), ("bank_deg", "bank_deg"))
        m["$(c)_$(kn)"] = r[c][kk]
    end
    Dict("metrics" => m, "detail" => Dict(string(c) => r[c] for c in keys(r)))
end
function t6b_metrics(R, nm, t_cut)
    t = col(R, nm, "t"); Fw = col(R, nm, "F_water"); itd = findfirst(>(0.5), Fw)
    itd === nothing && return Dict("metrics" => Dict("td_sink_mps" => NaN, "td_pitch_deg" => NaN, "post_td_pitch_min_deg" => NaN, "nose_dig" => true, "td_bounce_mm" => NaN, "relift" => true), "detail" => Dict("note" => "no touchdown"))
    hcg = col(R, nm, "h_cg"); th = col(R, nm, "theta_deg"); V = col(R, nm, "V"); bow = col(R, nm, "bow_contact")
    sink = -(hcg[itd] - hcg[max(itd - 2, 1)]) / (t[itd] - t[max(itd - 2, 1)]); post = itd:length(t)
    hw = col(R, nm, "h_w"); de = col(R, nm, "de_deg"); icut = isfinite(t_cut) ? findfirst(>=(t_cut), t) : 1
    rev = 0.0; mn = hw[icut]; for j in icut:itd; mn = min(mn, hw[j]); rev = max(rev, hw[j] - mn) end      # largest climb-back after any descent (swing)
    rise = maximum(hw[icut:itd]) - hw[icut]; ilast = findall(>=(t[end] - 1.0), t)
    dtl = t[2] - t[1]; run = 0.0; mx = 0.0
    for j in post; Fw[j] <= 1e-6 ? (run += dtl; mx = max(mx, run)) : (run = 0.0) end
    Dict("metrics" => Dict("td_sink_mps" => sink, "td_pitch_deg" => th[itd], "post_td_pitch_min_deg" => minimum(th[post]), "nose_dig" => any(bow[post] .> 0.5),
        "td_V_mps" => V[itd], "t_cut_to_td_s" => t[itd] - t_cut, "min_bow_gap_mm" => 1000 * minimum(col(R, nm, "gap_bow")[post]),
        "td_bounce_mm" => 1000 * max(0.0, maximum(hcg[post]) - hcg[itd]), "airborne_after_td_s" => mx, "relift" => mx > 0.10, "post_td_window_s" => t[end] - t[itd],
        "flare_h_reversal_mm" => 1000 * rev, "flare_h_rise_after_cut_mm" => 1000 * rise, "runout_elev_abs_max_deg" => maximum(abs.(de[ilast])), "runout_elev_cmd_abs_max_deg" => 25.0 * maximum(abs.(col(R, nm, "n_el_cmd")[ilast])), "runout_elev_up_max_deg" => max(0.0, -minimum(de[post]))), "detail" => Dict())
end
function test_T6b_sik(Vh::Veh, outdir; t_cut=1.0)
    sched!(FD, t, s, x, aux, hm) = (t >= t_cut && (FD.mode_req = :LAND; FD.power_cut = true); nothing)
    stop(t, x, aux, s) = ((aux.Fw > 0.5 && !haskey(s, :t_c)) && (s[:t_c] = t); haskey(s, :t_c) && t - s[:t_c] > 3.0)   # 3 s after first water contact
    R, nm, s, _ = fly(Vh, calm_env(), 14.0; sched! = sched!, stop = stop)
    savetrace(outdir, "$(Vh.name)_T6b", R, nm)
    r = t6b_metrics(R, nm, t_cut); F = s[:facs]
    r["metrics"]["settle_lead_s"] = isnan(F.t_td) ? NaN : t_cut + r["metrics"]["t_cut_to_td_s"] - F.t_td
    r
end
function recovery_case(Vh::Veh, outdir)
    R, nm, s, _ = fly(Vh, calm_env(), 12.0; sens=SensorCfg(seed=51, tof_events=[(3.0, 5.0, 2.0, 0.0)]))
    savetrace(outdir, "$(Vh.name)_T7f_tof_loss", R, nm)
    t = col(R, nm, "t"); md = col(R, nm, "mode"); h = col(R, nm, "h_w"); k = findall(>(1.0), t)
    rc = mode_code(:RECOVERY_HEIGHT_PITCH); ir = findfirst(==(rc), md); ib = ir === nothing ? nothing : findnext(==(mode_code(:CRUISE_HEADING_HOLD)), md, ir)
    Dict("min_float_gap_mm" => 1000 * minimum(col(R, nm, "gap_float_min")[k]), "entered_recovery" => ir !== nothing, "stuck_in_recovery" => ib === nothing,
         "t_enter_s" => ir === nothing ? NaN : t[ir], "t_back_s" => ib === nothing ? NaN : t[ib], "h_max_dev_mm" => 1000 * maximum(abs.(h[k] .- CRUISE_H[])), "servo" => servo_metrics(R, nm))
end
