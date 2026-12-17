include("stab.jl")
pm(x) = 100 * pct_mac(x)
using Plots; gr()
default(size=(900, 560), dpi=130, legend=:best, framestyle=:box, grid=true)
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
mp = massprops(config_rows(:v4)); mp_lw = massprops(config_rows(:lw_design)); mp_b = massprops(config_rows(:v4_optB))
hcs = [0.05, 0.075, 0.10, 0.125, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 1.00, 1.50, 2.00]
rows = []
for hc in hcs
    h = hc * MAC
    c = centres(h); cn = centres(h; hull=false); cw = centres(h; which=:wing, hull=false)
    n = np_cg(mp, h); nn = np_cg(mp, h; hull=false); sc = static_cg(mp, h)
    ts = tail_slopes(h)
    an = analytic_np(h); an_h = analytic_np(h; phi=phi_hoerner); an_nh = analytic_np(h; hull=false)
    push!(rows, (hc=hc, h_mm=1000h, xth=pm(c.xth), xh=pm(c.xh), ssm=(c.xth - c.xh) / MAC, xh_cg=pm(sc.xh), margin_cg=sc.margin, xth_nohull=pm(cn.xth), npcg=pm(n.x), npcg_nohull=pm(nn.x),
                 wing_xth=pm(cw.xth), wing_xh=pm(cw.xh), CLa=c.CLa, CLh_c=c.CLh_per_c, eps_vlm=ts.eps, eps_hs=an.eps,
                 an_mcc=pm(an.x), an_hoe=pm(an_h.x), an_nohull=pm(an_nh.x), aw_an=an.aw))
    @printf("h/c=%.3f  NP_theta=%6.1f NP_cg=%6.1f x_h=%6.1f SSM=%+.3f | wing x_th=%5.1f x_h=%5.1f | eps %.3f/%.3f | analytic %.1f/%.1f\n", hc, rows[end].xth, rows[end].npcg, rows[end].xh, rows[end].ssm, rows[end].wing_xth, rows[end].wing_xh, rows[end].eps_vlm, rows[end].eps_hs, rows[end].an_mcc, rows[end].an_hoe)
end
# out of ground effect
oge = let h = 1.0
    c = centres(h; ground=false); cn = centres(h; ground=false, hull=false); n = np_cg(mp, h; ground=false); nn = np_cg(mp, h; ground=false, hull=false)
    ts = tail_slopes(h; ground=false); an = analytic_np(h; ground=false); ann = analytic_np(h; ground=false, hull=false); cw = centres(h; ground=false, which=:wing, hull=false)
    (xth=pm(c.xth), xth_nohull=pm(cn.xth), npcg=pm(n.x), npcg_nohull=pm(nn.x), eps_vlm=ts.eps, eps_hs=an.eps, an=pm(an.x), an_nohull=pm(ann.x), CLa=c.CLa, wing_xac=pm(cw.xth), aw_an=an.aw)
end
@printf("OGE: NP_theta=%.1f (no hull %.1f) NP_cg=%.1f  eps_vlm=%.3f eps_horseshoe=%.3f eps_datcom=%.3f analytic=%.1f (no hull %.1f) wing AC=%.1f CLa=%.3f\n", oge.xth, oge.xth_nohull, oge.npcg, oge.eps_vlm, oge.eps_hs, datcom_eps_alpha(), oge.an, oge.an_nohull, oge.wing_xac, oge.CLa)
open(joinpath(OUT, "static_vs_height.csv"), "w") do io
    println(io, "h_over_c,h_mm,NP_theta_pctMAC,NP_cg_pctMAC,x_h_pctMAC,Irodov_margin_MAC,Irodov_margin_exact_MAC,x_h_about_CG_pctMAC,NP_theta_nohull,NP_cg_nohull,wing_alone_x_theta,wing_alone_x_h,CL_alpha,CL_h_per_MAC,eps_alpha_lattice,eps_alpha_horseshoe,NP_analytic_McCormick,NP_analytic_Hoerner,NP_analytic_nohull,a_w_analytic")
    for r in rows
        @printf(io, "%.3f,%.1f,%.2f,%.2f,%.2f,%.4f,%.4f,%.2f,%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,%.4f,%.4f,%.2f,%.2f,%.2f,%.3f\n", r.hc, r.h_mm, r.xth, r.npcg, r.xh, r.ssm, r.margin_cg, r.xh_cg, r.xth_nohull, r.npcg_nohull, r.wing_xth, r.wing_xh, r.CLa, r.CLh_c, r.eps_vlm, r.eps_hs, r.an_mcc, r.an_hoe, r.an_nohull, r.aw_an)
    end
    @printf(io, "OGE,,%.2f,%.2f,,,,,%.2f,%.2f,%.2f,,%.3f,,%.4f,%.4f,%.2f,,%.2f,%.3f\n", oge.xth, oge.npcg, oge.xth_nohull, oge.npcg_nohull, oge.wing_xac, oge.CLa, oge.eps_vlm, oge.eps_hs, oge.an, oge.an_nohull, oge.aw_an)
end
rows = filter(r -> r.hc >= 0.1, rows)   # h/c < 0.1: panel size (40 mm) vs height (12-24 mm) is too coarse, kept in the CSV only
x = [r.hc for r in rows]
# plot 1: neutral point vs h/c
p = plot(xlabel="h / c  (wing trailing-edge height / MAC)", ylabel="neutral point  [% MAC from MAC leading edge]", xscale=:log10, xlims=(0.09, 2.2), title="Neutral point vs ground-effect height (v4 hull, CG = $(round(pm(mp.x),digits=1)) % MAC)", ylims=(40, 155))
plot!(p, x, [r.xth for r in rows], lw=3, label="lattice: centre of pitch x_theta (Irodov, fixed height)")
plot!(p, x, [r.npcg for r in rows], lw=3, ls=:dash, label="lattice: short-period NP (rotation about CG)")
plot!(p, x, [r.an_mcc for r in rows], lw=2, label="analytic: lifting line + Wieselsberger/McCormick + image downwash")
plot!(p, x, [r.an_hoe for r in rows], lw=2, ls=:dot, label="analytic with Hoerner-type ground factor")
hline!(p, [oge.npcg], c=:black, ls=:dashdot, label="lattice out of ground effect ($(round(oge.npcg,digits=1)) %)")
hline!(p, [77.6], c=:gray, lw=2, label="hand estimate OGE 77.6 %"); hline!(p, [90.7], c=:gray, lw=2, ls=:dash, label="hand estimate in GE 90.7 %")
hline!(p, [pm(mp.x)], c=:red, lw=2, label="CG v4 = $(round(pm(mp.x),digits=1)) % MAC"); hline!(p, [53], c=:purple, ls=:dot, label="Dyad run (undersized tail) ~53 %")
savefig(p, joinpath(OUT, "np_vs_height.png"))
# plot 2: Irodov
p = plot(xlabel="h / c", ylabel="position [% MAC]", xscale=:log10, xlims=(0.09, 2.2), ylims=(0, 130), title="Irodov height stability: x_theta must stay aft of x_h (CG does not enter)")
plot!(p, x, [r.npcg for r in rows], lw=3, label="x_NP (neutral point, whole airplane, about CG)")
plot!(p, x, [r.xh_cg for r in rows], lw=3, label="x_h (centre of height, whole airplane, about CG)")
plot!(p, x, [r.xth for r in rows], lw=2, ls=:dot, label="classic x_theta (fixed trailing-edge height)")
plot!(p, x, [r.wing_xth for r in rows], lw=2, ls=:dash, label="x_theta wing alone"); plot!(p, x, [r.wing_xh for r in rows], lw=2, ls=:dash, label="x_h wing alone")
hline!(p, [pm(mp.x)], c=:red, label="CG v4")
savefig(p, joinpath(OUT, "irodov_xh_vs_xtheta.png"))
p = plot(xlabel="h / c", ylabel="margin  (x_NP - x_h) / MAC", xscale=:log10, xlims=(0.09, 2.2), title="Irodov margin (positive = height-stable)")
plot!(p, x, [r.margin_cg for r in rows], lw=3, m=:o, label="whole airplane, exact (NP about CG - x_h), v4"); plot!(p, x, [r.ssm for r in rows], lw=2, m=:d, ls=:dot, label="classic centres (x_theta - x_h)"); plot!(p, x, [(r.wing_xth - r.wing_xh) / 100 for r in rows], lw=2, ls=:dash, m=:s, label="wing alone"); hline!(p, [0.0], c=:black, label="")
savefig(p, joinpath(OUT, "irodov_margin_vs_height.png"))
# plot 3: epsilon
p = plot(xlabel="h / c", ylabel="d eps / d alpha at the tail", xscale=:log10, xlims=(0.09, 2.2), title="Downwash gradient at the T-tail")
plot!(p, x, [r.eps_vlm for r in rows], lw=3, label="lattice"); plot!(p, x, [r.eps_hs for r in rows], lw=2, label="horseshoe + image (analytic)")
hline!(p, [oge.eps_vlm], ls=:dash, c=:blue, label="lattice OGE"); hline!(p, [datcom_eps_alpha()], ls=:dash, c=:green, label="DATCOM-style OGE"); hline!(p, [0.40], c=:gray, label="hand estimate OGE 0.40"); hline!(p, [0.25], c=:gray, ls=:dash, label="hand estimate GE 0.25")
savefig(p, joinpath(OUT, "downwash_vs_height.png"))
println("done static")
