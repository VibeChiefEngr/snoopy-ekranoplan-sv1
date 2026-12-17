include("stab.jl")
using Plots; gr()
default(size=(900, 560), dpi=130, legend=:best, framestyle=:box, grid=true)
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
cfgs = [(:lw_design, "LW design 1363 g"), (:v4, "v4 hull 1534 g"), (:optB, "Option B 1587 g"), (:v4_optB, "v4 hull + Option B 1709 g")]
Vs = [9.0, 10.0, 11.0, 12.0]; hcs = [0.10, 0.15, 0.20, 0.30, 0.50]
function modes(λ)
    c = classify(λ)
    sp = c.sp
    wn = abs(sp); z = -real(sp) / wn
    rest = c.rest
    cp = filter(r -> abs(imag(r)) > 1e-6 && imag(r) > 0, rest)
    rl = filter(r -> abs(imag(r)) <= 1e-6, rest)
    return (wn_sp=wn, z_sp=z, slow_pair=isempty(cp) ? nothing : cp[1], reals=sort(real.(rl)), maxre=maximum(real.(λ)))
end
res = Dict()
open(joinpath(OUT, "trim_eigen_grid.csv"), "w") do io
    println(io, "config,mass_g,x_cg_mm,pct_MAC,V_mps,h_over_c,h_mm,alpha_deg,elevator_deg,thrust_N,drag_N,CL,CL_wing,CL_tail,L_over_D,min_clearance_mm,lowest_point,flags,SP_wn_rad_s,SP_zeta,slow_pair_re,slow_pair_wn,slow_pair_zeta,real_roots,max_real_part")
    for (c, lab) in cfgs
        mp = massprops(config_rows(c))
        for V in Vs, hc in hcs
            tr = trim(V, hc * MAC, mp)
            ev = eigen_at(tr, mp; return_all=true)
            m = modes(ev.λ)
            res[(c, V, hc)] = (tr=tr, ev=ev, m=m, mp=mp)
            sp = m.slow_pair
            @printf(io, "%s,%.1f,%.1f,%.1f,%.0f,%.2f,%.1f,%.2f,%.2f,%.3f,%.3f,%.3f,%.3f,%.3f,%.1f,%.1f,%s,\"%s\",%.2f,%.3f,%s,%s,%s,\"%s\",%.4f\n", c, mp.m * 1000, mp.x * 1000, 100pct_mac(mp.x), V, hc, 1000hc * MAC, tr.alpha, tr.de, tr.T, tr.D, tr.CL, tr.CLw, tr.CLt, tr.LD, 1000tr.clr, tr.clr_who, tr.flags,
                    m.wn_sp, m.z_sp, sp === nothing ? "" : @sprintf("%.4f", real(sp)), sp === nothing ? "" : @sprintf("%.3f", abs(sp)), sp === nothing ? "" : @sprintf("%.4f", -real(sp) / abs(sp)), join([@sprintf("%.3f", r) for r in m.reals], ";"), m.maxre)
        end
        println("trim+eigen done for ", c)
    end
end
# console summary for v4
for V in Vs, hc in hcs
    r = res[(:v4, V, hc)]
    @printf("v4 V=%4.1f h/c=%.2f: alpha=%5.2f de=%+6.2f T=%.2fN CL=%.2f CLt=%+.2f L/D=%.1f clr=%+5.1f mm (%s) %s | SP wn=%.1f z=%.2f slow=%s real=%s maxRe=%+.3f\n", V, hc, r.tr.alpha, r.tr.de, r.tr.T, r.tr.CL, r.tr.CLt, r.tr.LD, 1000r.tr.clr, r.tr.clr_who, r.tr.flags, r.m.wn_sp, r.m.z_sp,
            r.m.slow_pair === nothing ? "-" : @sprintf("%.3f%+.2fi", real(r.m.slow_pair), imag(r.m.slow_pair)), string(round.(r.m.reals, digits=3)), r.m.maxre)
end
# ---- plots ----
col = [:blue, :green, :orange, :red, :purple]
p = plot(xlabel="airspeed [m/s]", ylabel="trim elevator [deg, + = TE down]", title="Trim elevator, v4 (1534 g, CG 47.6 % MAC)")
for (k, hc) in enumerate(hcs); plot!(p, Vs, [res[(:v4, V, hc)].tr.de for V in Vs], lw=3, m=:o, c=col[k], label="h/c = $hc"); end
hline!(p, [DE_MAX, -DE_MAX], c=:black, ls=:dash, label="assumed throw")
savefig(p, joinpath(OUT, "trim_elevator.png"))
p = plot(xlabel="airspeed [m/s]", ylabel="trim thrust [N]", title="Trim thrust (contra rotor), h/c = 0.15")
for (k, (c, lab)) in enumerate(cfgs); plot!(p, Vs, [res[(c, V, 0.15)].tr.T for V in Vs], lw=3, m=:o, c=col[k], label=lab); end
savefig(p, joinpath(OUT, "trim_thrust.png"))
p = plot(xlabel="airspeed [m/s]", ylabel="hull attitude alpha [deg]", title="Trim attitude, v4")
for (k, hc) in enumerate(hcs); plot!(p, Vs, [res[(:v4, V, hc)].tr.alpha for V in Vs], lw=3, m=:o, c=col[k], label="h/c = $hc"); end
savefig(p, joinpath(OUT, "trim_alpha.png"))
p = plot(xlabel="airspeed [m/s]", ylabel="lowest hull/float point above water [mm]", title="Hull clearance at trim, v4")
for (k, hc) in enumerate(hcs); plot!(p, Vs, [1000res[(:v4, V, hc)].tr.clr for V in Vs], lw=3, m=:o, c=col[k], label="h/c = $hc"); end
hline!(p, [0.0], c=:black, label="")
savefig(p, joinpath(OUT, "trim_hull_clearance.png"))
# eigenvalue map v4 at 10 m/s
p = plot(xlabel="real part [1/s]", ylabel="imag part [rad/s]", title="Longitudinal eigenvalues, v4, 10 m/s (colour = h/c)", legend=:topleft)
for (k, hc) in enumerate(hcs)
    λ = res[(:v4, 10.0, hc)].ev.λ
    scatter!(p, real.(λ), imag.(λ), c=col[k], ms=6, label="h/c = $hc")
end
vline!(p, [0.0], c=:black, label="")
savefig(p, joinpath(OUT, "eigenvalues_v4_10mps.png"))
p = plot(xlabel="h / c", ylabel="largest real part [1/s]", title="Stability: largest eigenvalue real part (negative = stable)")
for (k, V) in enumerate(Vs); plot!(p, hcs, [res[(:v4, V, hc)].m.maxre for hc in hcs], lw=3, m=:o, label="v4, $V m/s"); end
hline!(p, [0.0], c=:black, label="")
savefig(p, joinpath(OUT, "eig_maxreal_vs_height.png"))
println("done trim")
