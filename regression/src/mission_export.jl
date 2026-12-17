# Standard mission + trajectory export for the Blender flight-replay pipeline (runs/<id>/trajectories/*.csv).
# Columns (exact): t,x,y,z,phi,theta,psi,V,mode,h_agl   -- SI: s, m, rad, m/s.  Frame: ENU, origin = takeoff start on the water:
#   x = East, y = North, z = CG height above the mean water surface (up); phi/theta/psi = aerospace Euler (roll right +, pitch up +,
#   heading from North, clockwise +); V = true airspeed; h_agl = wing (flat-bottom TE) height above the local water; mode = string label.
const TRAJ_HDR = "t,x,y,z,phi,theta,psi,V,mode,h_agl"
fnum(v) = isfinite(v) ? string(round(v; digits=5)) : "nan"
function write_traj(path, rows)
    open(path, "w") do io
        println(io, TRAJ_HDR)
        for r in rows; println(io, join((fnum(r[1]), fnum(r[2]), fnum(r[3]), fnum(r[4]), fnum(r[5]), fnum(r[6]), fnum(r[7]), fnum(r[8]), r[9], fnum(r[10])), ",")) end
    end
end
"Mode label per trace row from the logged Mode Manager code, FACS phase and water force; turn direction from the bank sign of each turn block."
function traj_labels(R, nm)
    md = col(R, nm, "mode"); ph = col(R, nm, "facs_phase"); Fw = col(R, nm, "F_water"); phi = col(R, nm, "phi_deg")
    lab = fill("CRUISE", length(md)); j = 1; itd = findfirst(>(0.5), Fw)
    while j <= length(md)
        if md[j] == mode_code(:CRUISE_HEADING_HOLD) && ph[j] != 0
            k = j; while k < length(md) && ph[k+1] != 0 && md[k+1] == md[j]; k += 1 end
            s = sum(phi[j:k]); lab[j:k] .= s < 0 ? "TURN_L" : "TURN_R"; j = k + 1
        else
            md[j] == mode_code(:RECOVERY_HEIGHT_PITCH) && (lab[j] = "RECOVERY")
            md[j] == mode_code(:LANDING_FLARE) && (lab[j] = (itd !== nothing && j >= itd) ? "WATER_REST" : "FLARE"); j += 1
        end
    end
    lab
end
function traj_rows(R, nm; t0=0.0, x0=0.0, y0=0.0, lab=traj_labels(R, nm))
    t = col(R, nm, "t"); N = col(R, nm, "N"); E = col(R, nm, "E"); hc = col(R, nm, "h_cg"); hw = col(R, nm, "h_w")
    ph = col(R, nm, "phi_deg"); th = col(R, nm, "theta_deg"); ps = col(R, nm, "psi_deg"); V = col(R, nm, "V")
    [(t0 + t[i], x0 + E[i], y0 + N[i], hc[i], deg2rad(ph[i]), deg2rad(th[i]), deg2rad(ps[i]), V[i], lab[i], hw[i]) for i in eachindex(t)]
end
"Export the standard replay clips (T4 Large 8 deg, T4 Tight 30 deg, T6b flare) from the traces of this run."
function export_test_trajectories(outdir, vn)
    td = joinpath(outdir, "trajectories"); mkpath(td); out = String[]
    for (src, dst) in (("$(vn)_T4_large", "T4_large8deg_$(vn)"), ("$(vn)_T4_tight", "T4_tight30deg_$(vn)"), ("$(vn)_T6b", "T6b_flare_$(vn)"))
        p = joinpath(outdir, "traces", src * ".csv"); isfile(p) || continue
        d, h = readdlm(p, ',', Float64; header=true); nm = vec(String.(h))
        write_traj(joinpath(td, dst * ".csv"), traj_rows(d, nm)); push!(out, dst * ".csv")
    end
    out
end
const MISSION_D_CUT = Ref(75.0)   # m from the launch point at power cut on the homing leg; flare + 7 s run-out covers ~72 m, so the boat comes to rest ~3 m short of launch and taxis the rest
"""
Standard sortie (closed loop, Modular architecture): water takeoff -> figure-8 (360 deg LEFT + 360 deg RIGHT, tight 30 deg pop-up turns) ->
[2026-12-13] homing turn + pure-pursuit leg back toward the launch point -> power-off flare -> zero-bounce water landing -> run-out ->
kinematic water taxi back to the launch point -> rest (owner: the mission must end where it started so he can pick it up).
Original: power-off flare -> zero-bounce water landing -> rest.  Takeoff (hump, liftoff, EDF ramp-off) = the calibrated planar takeoff plant of T2
(same as the gated T2 run, 3-DOF: no roll/yaw), spliced at the first crossing of the cruise height into the 6-DOF plant, which then captures
110 mm / 14 m/s from the splice speed and flies the rest of the sortie with the full ISM/Mode Manager/FACS/PFCS/OSM multi-rate loop.
"""
function mission_figure8(Vh::Veh, vc, mass, outdir; pitot_loss=false, tag="mission_figure8", turn_class=:tight, d_cut=Float64(get(get(TUNE[], "modular_" * Vh.name, Dict{String,Any}()), "MISSION_D_CUT", MISSION_D_CUT[])), v_taxi=0.8)   # [2026-12-14] per-vehicle homing-leg power-cut distance ([modular_<vehicle>] MISSION_D_CUT)
    tdir = joinpath(outdir, "trajectories"); mkpath(tdir)
    p2 = joinpath(outdir, "traces", "$(Vh.name)_T2_nom.csv"); isfile(p2) || test_T2(vc, mass, outdir)
    d2, h2 = readdlm(p2, ',', Float64; header=true); n2 = vec(String.(h2)); c2(k) = d2[:, findfirst(==(k), n2)]
    t2 = c2("t"); x2 = c2("x"); V_2 = c2("V"); hw2 = c2("h_w"); th2 = c2("theta_deg")
    isp = findfirst(i -> hw2[i] >= CRUISE_H[] && t2[i] > 0.5, eachindex(t2)); isp === nothing && error("mission: takeoff never reached the cruise height")
    rows = [(t2[i], 0.0, x2[i], hw2[i] + Vh.ZCG * cosd(th2[i]), 0.0, deg2rad(th2[i]), 0.0, V_2[i], "TAKEOFF", hw2[i]) for i in 1:isp-1]
    tsp, xsp, Vsp = t2[isp], x2[isp], V_2[isp]
    # ---- 6-DOF sortie from the splice: mission flight director
    st = Dict{Symbol,Any}(:ph => :capture, :t_ph => 0.0, :psi_u => 0.0, :psi_p => 0.0, :goal => 0.0, :lab => Tuple{Float64,String}[(0.0, "TAKEOFF")])
    w(a) = mod(a + pi, 2pi) - pi
    Nh, Eh = -xsp, 0.0                                     # launch point in the 6-DOF frame (origin = takeoff splice)
    home_brg(x) = atan(Eh - x[2], Nh - x[1])              # heading (from North, clockwise) to the launch point
    home_dist(x) = hypot(Nh - x[1], Eh - x[2])
    function sched!(FD, t, s, x, aux, hm)
        B = s[:bus]; F = s[:facs]; st[:psi_u] += w(B.psi_est - st[:psi_p]); st[:psi_p] = B.psi_est
        FD.h_cmd = CRUISE_H[]; FD.v_cmd = CRUISE_V[]
        ph = st[:ph]
        if ph == :capture
            FD.low_ok = false          # [2026-12-16 GEA] capture the nominal 110 mm / 14 m/s first; the adaptive low cruise is permitted after capture
            if t > 3.0 && abs(B.v_est - CRUISE_V[]) < 0.3 && abs(B.h_est - CRUISE_H[]) < 0.01 || t > 12.0
                st[:ph] = :cruise1; st[:t_ph] = t; push!(st[:lab], (t, "CRUISE")); FD.low_ok = true
            end
        elseif ph in (:cruise1, :cruise2)
            if t - st[:t_ph] > 2.0
                dir = ph == :cruise1 ? -1.0 : 1.0; st[:dir] = dir; st[:goal] = st[:psi_u] + dir * 2pi
                F.done = false; FD.turn_class = turn_class; FD.psi_cmd = B.psi_est + dir * 2pi / 3
                st[:ph] = ph == :cruise1 ? :left : :right; st[:t_ph] = t; push!(st[:lab], (t, dir < 0 ? "TURN_L" : "TURN_R"))
            end
        elseif ph in (:left, :right)
            if pitot_loss && ph == :right && !haskey(st, :t_loss) && t - st[:t_ph] > 3.0          # [2026-12-14] T9: pitot lost (clogged, permanent) mid-way through the second (right) loop
                st[:t_loss] = t; s[:ism].L.c.pitot_events = [(t, 1e9, 2.0, 0.0)]
            end
            rem = st[:goal] - st[:psi_u]
            if !F.done
                F.tph == 0 && t - st[:t_ph] > 1.0 || (FD.psi_cmd = w(B.psi_est + clamp(rem, -2pi / 3, 2pi / 3)))
            else
                FD.psi_cmd = w(st[:goal]); st[:ph] = ph == :left ? :cruise2 : :cruise3; st[:t_ph] = t; push!(st[:lab], (t, "CRUISE"))
            end
        elseif ph == :cruise3
            if t - st[:t_ph] > 3.0          # [2026-12-13 closed loop] turn back toward the launch point instead of landing straight ahead
                brg = home_brg(x); st[:goal] = st[:psi_u] + w(brg - B.psi_est)
                F.done = false; FD.turn_class = turn_class; FD.psi_cmd = w(B.psi_est + clamp(st[:goal] - st[:psi_u], -2pi / 3, 2pi / 3))
                st[:ph] = :home_turn; st[:t_ph] = t; push!(st[:lab], (t, st[:goal] < st[:psi_u] ? "TURN_L" : "TURN_R"))
            end
        elseif ph == :home_turn
            brg = home_brg(x); st[:goal] = st[:psi_u] + w(brg - B.psi_est); rem = st[:goal] - st[:psi_u]
            if !F.done
                F.tph == 0 && t - st[:t_ph] > 1.0 || (FD.psi_cmd = w(B.psi_est + clamp(rem, -2pi / 3, 2pi / 3)))
            else
                FD.psi_cmd = brg; st[:ph] = :home_leg; st[:t_ph] = t; push!(st[:lab], (t, "CRUISE"))
            end
        elseif ph == :home_leg               # pure-pursuit heading hold on the launch point (GPS-ideal position), land short of it
            FD.psi_cmd = home_brg(x)
            home_dist(x) <= d_cut + Float64(get(get(TUNE[], "ge_adaptive", Dict{String,Any}()), "HRM_APPROACH_DIST", 30.0)) && (FD.low_ok = false)   # [2026-12-16 GEA] landing approach from the nominal 110 mm
            if home_dist(x) <= d_cut
                FD.mode_req = :LAND; FD.power_cut = true; st[:ph] = :flare; st[:t_cut] = t; st[:d_at_cut] = home_dist(x); push!(st[:lab], (t, "FLARE"))
            end
        end
        nothing
    end
    stop(t, x, aux, s) = ((aux.Fw > 0.5 && !haskey(st, :t_c)) && (st[:t_c] = t); haskey(st, :t_c) && t - st[:t_c] > 7.0)    # 7 s run-out: back to (near) rest on the water
    BURST_B0[] = (isfinite(BURST_S) && TAIL_ACTIVE[]) ? max(BURST_S - tsp, 0.0) : 0.0   # BURST-CAP patch: the takeoff burst (counted from tail start) has already used tsp seconds of the budget
    R, nm, s, _ = fly_sik(Vh, calm_env(), 260.0; h0=CRUISE_H[], V0=Vsp, Vref=CRUISE_V[], sched! = sched!, stop = stop, home=(Nh, Eh), sens = pitot_loss ? SensorCfg(seed=61) : nothing)
    PLs = s[:pl]; tcut = pitot_loss ? PLs.t_cut : get(st, :t_cut, NaN)
    burst_sum = (maxrun_s=BURST.maxrun, tcap_s=BURST.tcap, ncap=BURST.ncap, b0_s=BURST_B0[]); BURST_B0[] = isfinite(BURST_S) ? BURST_S : 0.0
    savetrace(outdir, "$(Vh.name)_$(tag)", R, nm)
    t = col(R, nm, "t"); Fw = col(R, nm, "F_water"); itd = findfirst(>(0.5), Fw)
    lab = Vector{String}(undef, length(t)); L = st[:lab]
    for i in eachindex(t)
        k = findlast(l -> l[1] <= t[i] + 1e-9, L); lab[i] = L[k][2]
        lab[i] == "FLARE" && itd !== nothing && i >= itd && (lab[i] = "WATER_REST")
        lab[i] in ("TURN_L", "TURN_R") && col(R, nm, "facs_phase")[i] == 0 && t[i] - L[k][1] > 1.0 && (lab[i] = "CRUISE")
    end
    pitot_loss && (lab = traj_labels(R, nm))
    append!(rows, traj_rows(R, nm; t0=tsp, x0=0.0, y0=xsp, lab=lab))
    # ---- [2026-12-13] water taxi back to the launch point (KINEMATIC segment, not a 6-DOF result): turn on the spot toward
    # the launch point (30 deg/s), taxi at v_taxi on the water at the rest attitude, stop and rest 3 s where it started.
    rest = rows[end]; d_rest = hypot(rest[2], rest[3]); tt = rest[1]; dtt = 0.05
    psi0 = rest[7]; psih = atan(-rest[2], -rest[3]); dpsi = mod(psih - psi0 + pi, 2pi) - pi; nturn = max(1, ceil(Int, abs(dpsi) / deg2rad(30) / dtt))
    for k in 1:nturn; tt += dtt; push!(rows, (tt, rest[2], rest[3], rest[4], 0.0, rest[6], psi0 + dpsi * k / nturn, 0.0, "WATER_TAXI", rest[10])) end
    ntax = max(1, ceil(Int, d_rest / v_taxi / dtt))
    for k in 1:ntax; tt += dtt; f = 1 - k / ntax; push!(rows, (tt, rest[2] * f, rest[3] * f, rest[4], 0.0, rest[6], psi0 + dpsi, k == ntax ? 0.0 : v_taxi, "WATER_TAXI", rest[10])) end
    for k in 1:round(Int, 3.0 / dtt); tt += dtt; push!(rows, (tt, 0.0, 0.0, rest[4], 0.0, rest[6], psi0 + dpsi, 0.0, "WATER_REST", rest[10])) end
    fn = "$(tag)_$(Vh.name).csv"; write_traj(joinpath(tdir, fn), rows)
    # ---- summary
    k = findall(i -> t[i] > 0.5 && (itd === nothing || i < itd), eachindex(t)); gap = col(R, nm, "gap_float_min"); phi = col(R, nm, "phi_deg")
    tm = t6b_metrics(R, nm, tcut)["metrics"]
    ul = st[:psi_u]
    Dict("csv" => fn, "duration_s" => rows[end][1], "takeoff_splice_t_s" => tsp, "takeoff_splice_V_mps" => Vsp, "n_rows" => length(rows),
         "min_float_gap_mm" => 1000 * minimum(gap[k]), "min_float_gap_before_flare_mm" => 1000 * minimum(gap[i] for i in k if t[i] < (isnan(tcut) ? Inf : tcut)), "V_end_mps" => col(R, nm, "V")[end], "max_bank_deg" => maximum(abs.(phi)), "max_h_agl_m" => maximum(col(R, nm, "h_w")),
         "heading_unwrapped_end_deg" => rad2deg(ul), "completed" => (get(st, :ph, :x) == :flare || !isnan(PLs.t_cut)) && itd !== nothing && hypot(rows[end][2], rows[end][3]) < 0.5,
         "td_sink_mps" => tm["td_sink_mps"], "td_bounce_mm" => tm["td_bounce_mm"], "td_pitch_deg" => tm["td_pitch_deg"], "nose_dig" => tm["nose_dig"],
         "flare_h_reversal_mm" => get(tm, "flare_h_reversal_mm", NaN), "runout_elev_abs_max_deg" => get(tm, "runout_elev_abs_max_deg", NaN),
         "segments" => [Dict("t" => l[1] + tsp, "label" => l[2]) for l in L], "turn_class" => string(turn_class),
         "closed_loop" => true, "burst_maxrun_s" => burst_sum.maxrun_s, "burst_capped_s" => burst_sum.tcap_s, "burst_ncap" => burst_sum.ncap, "burst_b0_s" => burst_sum.b0_s, "rest_dist_to_launch_m" => d_rest, "dist_at_power_cut_m" => pitot_loss ? PLs.d_cut_at : get(st, :d_at_cut, NaN), "relift" => tm["relift"], "t_cut_s" => tcut + tsp, "t_loss_s" => get(st, :t_loss, NaN) + tsp, "t_engage_s" => PLs.t_eng + tsp,
         "pl_phases" => [Dict("t" => p[1] + tsp, "phase" => string(p[2])) for p in PLs.plog], "pl_statustext" => [Dict("t" => m[1] + tsp, "sev" => m[2], "text" => m[3]) for m in PLs.msgs], "taxi_s" => d_rest / v_taxi, "end_dist_to_launch_m" => hypot(rows[end][2], rows[end][3]),
         "extent_EN_m" => (minimum(r[2] for r in rows), maximum(r[2] for r in rows), minimum(r[3] for r in rows), maximum(r[3] for r in rows)))
end

"""
T9 pitot loss mid-mission -> safe return (optional, PL_ENABLE = 1; 2026-12-14): the standard sortie (takeoff, tight left + right 360 deg turns) with a permanent pitot loss (NaN = clogged/iced) 3 s into the
right loop, noisy sensors (seed 61). The ISM holds/blends the airspeed, the FACS pitot-lost director settles, turns home, flies the straight leg at PL_V_RTL, cuts power at PL_D_CUT and flares.
Metrics: engagement + warning, phase order, float gap and true airspeed after the loss, touchdown quality and the rest point distance to the launch point (6-DOF rest, before the kinematic taxi).
"""
function test_T9(Vh::Veh, vc, mass, outdir)
    m = mission_figure8(Vh, vc, mass, outdir; pitot_loss=true, tag="mission_pitotloss")
    p = joinpath(outdir, "traces", "$(Vh.name)_mission_pitotloss.csv"); d, h = readdlm(p, ',', Float64; header=true); nm = vec(String.(h)); col(k) = d[:, findfirst(==(k), nm)]
    t = col("t"); V = col("V"); gap = col("gap_float_min"); Fw = col("F_water"); clm = col("CLf_over_CLmax"); nzv = col("nz"); plp = col("pl_phase"); vest = col("V_est")
    tl = m["t_loss_s"] - m["takeoff_splice_t_s"]; itd = findfirst(>(0.5), Fw); ie = itd === nothing ? length(t) : itd
    ka = [i for i in 1:ie if t[i] >= tl]; ph = [x["phase"] for x in m["pl_phases"]]
    seq_ok = ph == ["SETTLE", "TURN", "RETURN", "LAND"] || ph == ["SETTLE", "RETURN", "LAND"]
    ncrit = count(x -> x["sev"] == 2, m["pl_statustext"]); VMIN = Float64(get(get(TUNE[], "modular", Dict()), "PL_VMIN", 10.2))
    ka_pre = [i for i in ka if t[i] < m["t_cut_s"] - m["takeoff_splice_t_s"]]; vmin = minimum(V[ka_pre])      # stall margin judged up to the power cut (the power-off flare decelerates by design)
    met = Dict{String,Any}("not_engaged" => isnan(m["t_engage_s"]), "engage_latency_s" => m["t_engage_s"] - m["t_loss_s"], "warn_missing" => ncrit != 1, "phase_seq_bad" => !seq_ok,
        "min_gap_after_loss_mm" => 1000 * minimum(gap[ka_pre]), "min_gap_mission_mm" => m["min_float_gap_mm"], "v_min_after_loss_mps" => vmin, "v_min_flare_mps" => minimum(V[ka]), "v_min_ratio" => vmin / VMIN,
        "clf_clmax_max" => maximum(clm[ka]), "nz_max" => maximum(nzv[ka]), "v_est_err_max_mps" => maximum(abs.(vest[ka] .- V[ka])),
        "rest_dist_to_launch_m" => m["rest_dist_to_launch_m"], "dist_at_cut_m" => m["dist_at_power_cut_m"], "td_sink_mps" => m["td_sink_mps"], "td_bounce_mm" => m["td_bounce_mm"],
        "relift" => m["relift"], "nose_dig" => m["nose_dig"], "not_completed" => !m["completed"], "n_statustext" => length(m["pl_statustext"]), "duration_s" => m["duration_s"])
    Dict("metrics" => met, "detail" => Dict("mission" => m))
end
