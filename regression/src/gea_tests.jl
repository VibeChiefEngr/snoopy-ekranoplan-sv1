# T10 - adaptive cruise height + speed-height mixing  [2026-12-16 GEA]  (GEA-REQ-001..010, analysis/ge_adaptive_height_2026-12-16)
#   a) changing sea-state run (calm -> 25 mm -> calm -> 8 mm waves, spec sensors): entry, partial lowering, exit latency, re-entry, clearance
#   b) sensor-fault fallback at low cruise: ToF dropout, ToF +40 mm bias step (RM re-seed), pitot dropout
#   c) gusts at low cruise: admissible gust (G_MIN) with M_CLR kept, full 1.5 m/s design gust no-strike
#   d) speed-step binding (+/-10 % airspeed command steps at 110 and 85 mm), legacy mixing as INFO
#   e) energy / range: calm adaptive vs calm fixed-110 vs rough adaptive vs rough fixed-110
#   f) closed-loop height damping at 85 and 110 mm (10 mm steps), open-loop modes (central difference) as INFO
const T10_H_NOM = Ref(0.110)
"piecewise sea state along N: segments (N_start, amplitude m); amplitude ramps over one wavelength at each boundary"
function seastate_env(segs; lam = 6.0)
    function A(N)
        a = 0.0
        for (i, (n0, amp)) in enumerate(segs)
            N < n0 && break
            prev = i == 1 ? 0.0 : segs[i-1][2]; a = prev + (amp - prev) * clamp((N - n0) / lam, 0, 1)
        end
        a
    end
    Env((t, N, E, h) -> (0.0, 0.0, 0.0), (N, E, t) -> A(N) * sin(2pi * N / lam))
end
const T10_SEA = [(0.0, 0.0), (250.0, 0.025), (450.0, 0.0), (650.0, 0.008)]   # calm -> 25 mm step -> calm -> 8 mm (partial lowering)
hrm_set!(on) = (get!(TUNE[], "ge_adaptive", Dict{String,Any}())["HRM_ENABLE"] = on ? 1 : 0)
function with_tune(f, sec, kv)
    d = get!(TUNE[], sec, Dict{String,Any}()); old = Dict(k => get(d, k, nothing) for k in keys(kv)); merge!(d, kv)
    try f() finally for (k, v) in old; v === nothing ? delete!(d, k) : (d[k] = v) end end
end
function energy_Whkm(R, nm; t0 = 8.0)
    t = col(R, nm, "t"); k = findall(>=(t0), t); T = col(R, nm, "T_tail"); V = col(R, nm, "V"); N = col(R, nm, "N"); E = col(R, nm, "E")
    dt = t[2] - t[1]; W = sum(T[k] .* V[k]) * dt; d = hypot(N[k[end]] - N[k[1]], E[k[end]] - E[k[1]])
    (Whkm = W / 3600 / (d / 1000), lowfrac = mean(col(R, nm, "hrm_dh")[k] .> 0.002), d_m = d)
end
cl_zeta(os) = os < 1e-3 ? 1.0 : -log(os) / sqrt(pi^2 + log(os)^2)
function test_T10(Vh::Veh, outdir)
    m = Dict{String,Any}(); d = Dict{String,Any}(); hn = CRUISE_H[]; T10_H_NOM[] = hn
    K = merge(get(TUNE[], "ge_adaptive", Dict{String,Any}()), get(TUNE[], "ge_adaptive_" * Vh.name, Dict{String,Any}()))
    hlow = Float64(get(K, "HRM_H_LOW", 0.085)); m["h_low_mm"] = 1000hlow
    dlow = min(0.010, 0.5 * (hn - hlow))   # "is low" threshold on the decrement: 10 mm, or half the available decrement when H_LOW is close to H_NOM
    # ---- a) changing sea state (spec sensors)
    R, nm, _, _ = fly(Vh, seastate_env(T10_SEA), 68.0; h0 = hn, V0 = CRUISE_V[], sens = SensorCfg(seed = 71))
    savetrace(outdir, "$(Vh.name)_T10a_seastate", R, nm)
    t = col(R, nm, "t"); N = col(R, nm, "N"); hc = col(R, nm, "H_cmd"); dh = col(R, nm, "hrm_dh"); gap = col(R, nm, "gap_float_min"); k1 = findall(>(1.0), t)
    i25 = findfirst(>=(250.0), N); iex = findfirst(j -> j >= i25 && dh[j] < 0.001, eachindex(t)); icalm = findfirst(>=(450.0 + 6.0), N)
    ire = icalm === nothing ? nothing : findfirst(j -> j >= icalm && dh[j] > dlow, eachindex(t))
    seg(a, b) = findall(j -> a <= N[j] < b, eachindex(t))
    m["sea_enter_s"] = (i = findfirst(>(0.002), dh); i === nothing ? 99.0 : t[i])
    m["sea_low_frac"] = mean(dh[k1] .> 0.002); m["sea_min_gap_mm"] = 1000 * minimum(gap[k1])
    m["sea_exit_latency_s"] = iex === nothing ? 99.0 : t[iex] - t[i25]
    m["sea_reentered"] = ire !== nothing; m["sea_not_reentered"] = ire === nothing; m["sea_reentry_s"] = ire === nothing ? 99.0 : t[ire] - t[icalm]
    m["sea_min_cmd_mm"] = 1000 * minimum(hc[k1]); m["sea_cmd_below_low"] = minimum(hc[k1]) < hlow - 1e-4
    m["sea_low_at_step"] = dh[i25] > dlow; m["sea_not_low_at_step"] = !(dh[i25] > dlow)
    m["sea_mean_cmd_calm_mm"] = 1000 * mean(hc[seg(80.0, 250.0)]); m["sea_mean_cmd_25mm_mm"] = 1000 * mean(hc[seg(270.0, 450.0)]); m["sea_mean_cmd_8mm_mm"] = 1000 * mean(hc[seg(720.0, 1e9)])
    m["sea_min_gap_25mm_mm"] = 1000 * minimum(gap[seg(250.0, 450.0)])
    # ---- b) sensor faults at low cruise (spec sensors; fault at t = 12 s, low since ~4.5 s)
    function fault_case(tag, sens; tf = 12.0, Tend = 40.0)
        Rf, nmf, _, _ = fly(Vh, calm_env(), Tend; h0 = hn, V0 = CRUISE_V[], sens = sens); savetrace(outdir, "$(Vh.name)_T10b_$tag", Rf, nmf)
        tt = col(Rf, nmf, "t"); dd = col(Rf, nmf, "hrm_dh"); kk = findall(>(1.0), tt); i0 = findfirst(>=(tf), tt)
        low_at_fault = dd[i0] > dlow; ix = findfirst(j -> j >= i0 && dd[j] < 0.001, eachindex(tt))
        relow = findfirst(j -> j >= i0 && tt[j] < tf + Float64(get(K, "HRM_T_REENTRY_FAULT", 20.0)) - 0.5 && dd[j] > 0.002 && (ix === nothing || j > ix), eachindex(tt))
        (gap = 1000 * minimum(col(Rf, nmf, "gap_float_min")[kk]), exit_s = ix === nothing ? 99.0 : tt[ix] - tf, low = low_at_fault, relow = relow !== nothing)
    end
    fd = fault_case("tofdrop", SensorCfg(seed = 72, tof_events = [(12.0, 14.0, 2.0, 0.0)]))
    fb = fault_case("tofbias", SensorCfg(seed = 73, tof_events = [(12.0, 15.0, 1.0, 0.040)]))
    fp = fault_case("pitotdrop", SensorCfg(seed = 74, pitot_events = [(12.0, 16.0, 2.0, 0.0)]))
    m["fault_tofdrop_min_gap_mm"] = fd.gap; m["fault_tofdrop_exit_s"] = fd.exit_s
    m["fault_tofbias_min_gap_mm"] = fb.gap; m["fault_tofbias_exit_s"] = fb.exit_s
    m["fault_pitot_min_gap_mm"] = fp.gap; m["fault_pitot_exit_s"] = fp.exit_s
    m["fault_exit_max_s"] = max(fd.exit_s, fb.exit_s, fp.exit_s); m["fault_min_gap_mm"] = min(fd.gap, fb.gap, fp.gap)
    m["fault_all_low_at_fault"] = fd.low && fb.low && fp.low; m["fault_not_low_at_fault"] = !(fd.low && fb.low && fp.low); m["fault_reentry_in_lockout"] = fd.relow || fb.relow || fp.relow
    # ---- c) gusts while low (spec sensors), gust at N = 150 m (t ~ 10.7 s, low since ~4.5 s)
    gmin = Float64(get(K, "HRM_G_MIN", 0.5))
    function lowgust(a)
        Rg, nmg, _, _ = fly(Vh, gust_env(:long, a, 4.0; Ng = 150.0), 16.0; h0 = hn, V0 = CRUISE_V[], sens = SensorCfg(seed = 75))
        savetrace(outdir, "$(Vh.name)_T10c_lgust_$(a)", Rg, nmg)
        tt = col(Rg, nmg, "t"); kk = findall(>(1.0), tt); NN = col(Rg, nmg, "N"); ig = findfirst(>=(150.0), NN)
        (gap = 1000 * minimum(col(Rg, nmg, "gap_float_min")[kk]), cmd_at_gust = 1000 * col(Rg, nmg, "H_cmd")[ig])
    end
    ga = [lowgust(s * gmin) for s in (-1.0, 1.0)]; gd = [lowgust(s * 1.5) for s in (-1.0, 1.0)]
    m["lowgust_adm_min_gap_mm"] = minimum(x.gap for x in ga); m["lowgust_design_min_gap_mm"] = minimum(x.gap for x in gd)
    m["lowgust_cmd_at_gust_mm"] = maximum(x.cmd_at_gust for x in vcat(ga, gd))
    # ---- d) speed-step binding (+/-10 % airspeed command), ideal sensors; legacy mixing as INFO
    function sstep(h0, dv)
        sched!(FD, t, s, x, aux, hm) = (FD.h_cmd = h0; FD.v_cmd = (2.0 <= t < 10.0) ? CRUISE_V[] + dv : CRUISE_V[]; nothing)
        Rs, nms, _, _ = fly(Vh, calm_env(), 18.0; h0 = h0, V0 = CRUISE_V[], sched! = sched!)
        tt = col(Rs, nms, "t"); kk = findall(>(1.5), tt)
        (dh = 1000 * maximum(abs.(col(Rs, nms, "h_w")[kk] .- h0)), gap = 1000 * minimum(col(Rs, nms, "gap_float_min")[kk]), R = Rs, nm = nms)
    end
    dv = 0.1 * CRUISE_V[]
    ss = [sstep(h, s * dv) for h in (hn, hlow), s in (1.0, -1.0)]
    savetrace(outdir, "$(Vh.name)_T10d_speedstep_up_$(round(Int, 1000hn))", ss[1, 1].R, ss[1, 1].nm)
    m["speedstep_dh_mm"] = maximum(x.dh for x in ss); m["speedstep_dh_110_mm"] = maximum(x.dh for x in ss[1, :]); m["speedstep_dh_85_mm"] = maximum(x.dh for x in ss[2, :])
    m["speedstep_min_gap_mm"] = minimum(x.gap for x in ss)
    off = Dict{String,Any}("SHM_SPLIT" => 0.0, "SHM_K_TDE" => 0.0, "SHM_VCMD_RATE" => 0.0)
    leg = with_tune("speed_height_mix", off) do
        with_tune("speed_height_mix_" * Vh.name, off) do
            [sstep(h, s * dv) for h in (hn, hlow), s in (1.0, -1.0)]
        end
    end
    m["info_speedstep_dh_legacy_mm"] = maximum(x.dh for x in leg); m["info_speedstep_dh_legacy_110_mm"] = maximum(x.dh for x in leg[1, :]); m["info_speedstep_dh_legacy_85_mm"] = maximum(x.dh for x in leg[2, :])
    de0 = trim_level(Vh, hn, CRUISE_V[]).de
    function hfix(V; lo = 0.03, hi = 0.6)
        g(h) = trim_level(Vh, h, V).de - de0; glo, ghi = g(lo), g(hi); sign(glo) == sign(ghi) && return NaN
        for _ in 1:50; mm = 0.5(lo + hi); gm = g(mm); (sign(gm) == sign(glo)) ? (lo = mm; glo = gm) : (hi = mm) end; 0.5(lo + hi)
    end
    m["info_binding_cf_dh_per_1pct_mm"] = 1000 * (hfix(1.01 * CRUISE_V[]) - hn)
    hp = hfix(1.1 * CRUISE_V[]); m["info_binding_cf_h_at_+10pct_mm"] = isnan(hp) ? 999.0 : 1000hp
    hm = hfix(0.9 * CRUISE_V[]); m["info_binding_cf_h_at_-10pct_mm"] = isnan(hm) ? 0.0 : 1000hm
    # ---- e) energy / range (spec sensors, 60 s straight)
    function erun(env, on, tag)
        hrm_set!(on)
        Re, nme, _, _ = try fly(Vh, env, 60.0; h0 = hn, V0 = CRUISE_V[], sens = SensorCfg(seed = 76)) finally hrm_set!(true) end
        savetrace(outdir, "$(Vh.name)_T10e_$tag", Re, nme); energy_Whkm(Re, nme)
    end
    rough = seastate_env([(0.0, 0.025)])
    ec_a = erun(calm_env(), true, "calm_adapt"); ec_f = erun(calm_env(), false, "calm_fixed"); er_a = erun(rough, true, "rough_adapt"); er_f = erun(rough, false, "rough_fixed")
    m["energy_calm_adapt_Whkm"] = ec_a.Whkm; m["energy_calm_fixed_Whkm"] = ec_f.Whkm; m["energy_rough_adapt_Whkm"] = er_a.Whkm; m["energy_rough_fixed_Whkm"] = er_f.Whkm
    m["range_gain_calm_pct"] = 100 * (ec_f.Whkm / ec_a.Whkm - 1); m["range_gain_rough_pct"] = 100 * (er_f.Whkm / er_a.Whkm - 1)
    m["low_frac_calm"] = ec_a.lowfrac; m["low_frac_rough"] = er_a.lowfrac
    # ---- f) closed-loop damping at 85 / 110 mm (ideal sensors, manager inactive: FD commands below H_NOM_MIN or steps of 10 mm)
    function zstep(h1)
        steps = [(0.0, h1), (3.0, h1 - 0.010), (7.0, h1)]
        sched!(FD, t, s, x, aux, hm) = (FD.h_cmd = steps[searchsortedlast(first.(steps), t + 1e-9)][2]; FD.low_ok = false; nothing)
        Rz, nmz, _, _ = fly(Vh, calm_env(), 11.0; h0 = h1, V0 = CRUISE_V[], sched! = sched!)
        tt = col(Rz, nmz, "t"); h = col(Rz, nmz, "h_w"); zs = Float64[]
        for (t0, t1, from, to) in ((3.0, 7.0, h1, h1 - 0.010), (7.0, 11.0, h1 - 0.010, h1))
            w = findall(x -> t0 <= x < t1, tt); sg = sign(to - from); push!(zs, cl_zeta(max(0.0, maximum(sg .* (h[w] .- to))) / abs(to - from)))
        end
        minimum(zs)
    end
    m["zeta_cl_85"] = zstep(hlow); m["zeta_cl_110"] = zstep(hn); abs(hlow - 0.085) > 1e-4 && (m["info_zeta_cl_at_85mm"] = zstep(0.085)); m["zeta_cl_min"] = min(m["zeta_cl_85"], m["zeta_cl_110"])
    for (h, nmh) in ((0.085, "85"), (hn, "110"))
        r = lin_lon_cd(Vh, h, CRUISE_V[])
        m["info_openloop_lon_min_zeta_central_$nmh"] = isempty(r.osc) ? NaN : minimum(x.zeta for x in r.osc)
        m["info_openloop_lon_max_real_central_$nmh"] = isempty(r.real) ? NaN : maximum(r.real)
    end
    Dict("metrics" => m, "detail" => d)
end
"open-loop longitudinal modes, central differences (the suite's lin_modes uses a forward step in D = downward, which lands on the h < node side of a GE table node)"
function lin_lon_cd(Vh, h0, V0; step = 1e-6)
    tr = trim_level(Vh, h0, V0); al = tr.alpha
    x0 = [0.0, 0.0, -(h0 + Vh.ZCG * cos(al)), V0 * cos(al), 0.0, V0 * sin(al), 0.0, al, 0.0, 0.0, 0.0, 0.0]
    uc = (tr.de, 0.0, 0.0, tr.T); f(x) = deriv(Vh, x, uc, 0.0, calm_env())[1]; idx = [3, 4, 6, 8, 11]; J = zeros(5, 5)
    for (j, k) in enumerate(idx); dx = zeros(12); dx[k] = step; J[:, j] = (f(x0 + dx) - f(x0 - dx))[idx] / (2step) end
    ev = eigvals(J)
    (osc = [(zeta = -real(l) / abs(l), wn = abs(l)) for l in ev if imag(l) > 1e-6], real = [real(l) for l in ev if abs(imag(l)) <= 1e-6])
end
