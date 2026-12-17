include("stab.jl")
using Plots; gr()
default(size=(900, 560), dpi=130, legend=:best, framestyle=:box, grid=true)
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
mp = massprops(config_rows(:v4)); mpl = massprops(config_rows(:lw_design)); mpb = massprops(config_rows(:v4_optB))
log = open(joinpath(OUT, "sensitivity.txt"), "w")
both(args...) = (println(args...); println(log, args...))
bothf(fmt, args...) = (s = Printf.format(Printf.Format(fmt), args...); print(s); print(log, s))

both("=== 1. mesh convergence (v4 CG) ===")
for (lab, m) in (("coarse 16x4/10x3", (16, 4, 10, 3)), ("baseline 24x6/16x4", (24, 6, 16, 4)), ("fine 40x8/24x6", (40, 8, 24, 6)))
    MESH[] = m; clear_cache!()
    for hc in (0.15, 0.5)
        sc = static_cg(mp, hc * MAC)
        bothf("%-20s h/c=%.2f  NP_cg=%6.1f%%  x_h=%6.1f%%  margin=%+.3f  CLa=%.3f  CLh/c=%.3f\n", lab, hc, 100pct_mac(sc.np), 100pct_mac(sc.xh), sc.margin, sc.CLa, sc.CLh_c)
    end
    sc = static_cg(mp, 1.0; ground=false); bothf("%-20s OGE        NP_cg=%6.1f%%  CLa=%.3f\n", lab, 100pct_mac(sc.np), sc.CLa)
end
MESH[] = (24, 6, 16, 4); clear_cache!()

both("\n=== 2. assumption sensitivity: v4, V=10.5 m/s, h/c=0.20 (trim) and NP ===")
function snap(lab)
    clear_cache!()
    tr = trim(10.5, 0.2 * MAC, mp); ev = eigen_at(tr, mp)
    nps = [100pct_mac(np_cg(mp, hc * MAC).x) for hc in (0.1, 0.3, 0.7)]; npo = 100pct_mac(np_cg(mp, 1.0; ground=false).x)
    sc = static_cg(mp, 0.2 * MAC)
    bothf("%-34s alpha=%5.2f de=%+6.2f T=%.2f CLt=%+.2f | NP_cg(h/c .1/.3/.7/OGE)= %.1f/%.1f/%.1f/%.1f%%  Irodov(0.2)=%+.3f  maxRe=%+.3f\n", lab, tr.alpha, tr.de, tr.T, tr.CLt, nps[1], nps[2], nps[3], npo, sc.margin, maximum(real.(ev.λ)))
end
snap("baseline")
global AL0_W = -3.0; snap("wing alpha_L0 = -3 deg"); global AL0_W = -5.0; snap("wing alpha_L0 = -5 deg"); global AL0_W = -4.0
global CM0_W = -0.04; snap("wing Cm0 = -0.04"); global CM0_W = -0.10; snap("wing Cm0 = -0.10"); global CM0_W = -0.07
global TAU_E = 0.4; snap("elevator effectiveness 0.4"); global TAU_E = 0.6; snap("elevator effectiveness 0.6"); global TAU_E = 0.5
global CD0 = 0.060; snap("CD0 = 0.060"); global CD0 = 0.035; snap("CD0 = 0.035"); global CD0 = 0.045
cm0 = CMA_HULL; global CMA_HULL = 0.0; snap("no hull Munk moment"); global CMA_HULL = 2cm0; snap("hull Munk x2"); global CMA_HULL = cm0
PARAMS[:tail_k] = 0.85; snap("tail area x0.85 (eff. loss)"); PARAMS[:tail_k] = 1.0
PARAMS[:tail_z] = TZ - 0.10; snap("tail 100 mm lower (more downwash)"); PARAMS[:tail_z] = TZ
PARAMS[:tail_k] = 0.85; PARAMS[:tail_z] = TZ - 0.10; global CMA_HULL = 2cm0; snap("PESSIMISTIC: tail x0.85, 100 mm low, hull x2")
PARAMS[:tail_k] = 1.0; PARAMS[:tail_z] = TZ; global CMA_HULL = cm0; clear_cache!()

both("\n=== 3. heave-oscillation sensitivity to the thrust model and unmodelled damping (v4, 10 m/s) ===")
for hc in (0.15, 0.3)
    tr = trim(10.0, hc * MAC, mp)
    for (lab, Vz) in (("thrust lapses to 0 at 22 m/s", 22.0), ("at 15 m/s", 15.0), ("at 40 m/s", 40.0), ("constant thrust", 1e9))
        ev = eigen_at(tr, mp; Vzero=Vz); c = classify(ev.λ)
        bothf("h/c=%.2f  %-28s slow pair %s  real %s  maxRe=%+.3f\n", hc, lab, c.rest[1] === nothing ? "-" : @sprintf("%+.3f%+.2fi", real(first(filter(z -> imag(z) > 0, c.rest))), imag(first(filter(z -> imag(z) > 0, c.rest)))), string(round.(real.(filter(z -> abs(imag(z)) < 1e-6, c.rest)), digits=3)), maximum(real.(ev.λ)))
    end
end

both("\n=== 4. design knobs (what to change in the CAD), v4 mass & CG ===")
both("--- tail incidence sweep (CAD = -4 deg): elevator needed at V=10.5, h/c=0.20 and the incidence for zero elevator ---")
its = collect(-6.0:1.0:1.0); des = Float64[]; de9 = Float64[]; de12 = Float64[]
for it in its
    PARAMS[:tail_inc] = it; clear_cache!()
    push!(des, trim(10.5, 0.2 * MAC, mp).de); push!(de9, trim(9.0, 0.3 * MAC, mp).de); push!(de12, trim(12.0, 0.2 * MAC, mp).de)
    bothf("tail incidence %+.1f deg: de(10.5 m/s, h/c .2)=%+6.2f  de(9 m/s, h/c .3)=%+6.2f  de(12 m/s, h/c .2)=%+6.2f\n", it, des[end], de9[end], de12[end])
end
PARAMS[:tail_inc] = TINC; clear_cache!()
itz(des_) = begin k = findfirst(i -> des_[i] > 0 && des_[i+1] <= 0, 1:length(its)-1); k === nothing ? NaN : its[k] + (0 - des_[k]) * (its[k+1] - its[k]) / (des_[k+1] - des_[k]) end
i0 = itz(des); both(@sprintf("=> tail incidence for zero elevator at 10.5 m/s, h/c=0.20: %.2f deg (CAD -4.0); at 9 m/s h/c=.3: %.2f; at 12 m/s h/c=.2: %.2f", i0, itz(de9), itz(de12)))
i0_lw = NaN; i0_b = NaN
for (mpx, nm) in ((mpl, "LW design"), (mpb, "v4+OptB"))
    d = Float64[]
    for it in its; PARAMS[:tail_inc] = it; clear_cache!(); push!(d, trim(10.5, 0.2 * MAC, mpx).de); end
    both(@sprintf("   %s: tail incidence for zero elevator at 10.5 m/s, h/c=0.2 = %.2f deg", nm, itz(d)))
end
PARAMS[:tail_inc] = TINC; clear_cache!()

both("--- wing incidence vs hull datum (CAD = 0): trim attitude and clearance at V=10 m/s ---")
for wi in (0.0, 1.0, 2.0, 3.0)
    PARAMS[:wing_inc] = wi; clear_cache!()
    for hc in (0.15, 0.30)
        tr = trim(10.0, hc * MAC, mp)
        bothf("wing incidence %+.1f deg  h/c=%.2f: hull attitude=%5.2f deg  de=%+6.2f  clearance=%+5.1f mm (%s)  L/D=%.1f\n", wi, hc, tr.alpha, tr.de, 1000tr.clr, tr.clr_who, tr.LD)
    end
end
PARAMS[:wing_inc] = 0.0; clear_cache!()

both("--- tail size (area scale k on chords; CAD = 1.0): pitch NP, Irodov margin, elevator trim, eigen ---")
for k in (0.70, 0.85, 1.0, 1.15)
    PARAMS[:tail_k] = k; clear_cache!()
    s15 = static_cg(mp, 0.15 * MAC); s50 = static_cg(mp, 0.5 * MAC); s70 = static_cg(mp, 0.7 * MAC); so = static_cg(mp, 1.0; ground=false)
    tr = trim(10.5, 0.2 * MAC, mp); ev = eigen_at(tr, mp)
    bothf("tail x%.2f (V_H=%.2f): NP_cg h/c .15=%.1f OGE=%.1f%% | Irodov margin h/c .15=%+.3f .5=%+.3f .7=%+.3f | de(10.5, .2)=%+.2f | maxRe=%+.3f\n", k, VH * k, 100pct_mac(s15.np), 100pct_mac(so.np), s15.margin, s50.margin, s70.margin, tr.de, maximum(real.(ev.λ)))
end
PARAMS[:tail_k] = 1.0; clear_cache!()
close(log)
println("done sens")
