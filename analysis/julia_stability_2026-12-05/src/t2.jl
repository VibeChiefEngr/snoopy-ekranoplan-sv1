include("stab.jl")
mp = massprops(config_rows(:v4))
@printf("v4: m=%.1f g xcg=%.1f mm (%.1f%%) zcg=%.1f Iyy=%.4f\n", mp.m*1000, mp.x*1000, 100pct_mac(mp.x), mp.z*1000, mp.Iyy)
for (g, lab) in ((false,"OGE"),)
    c = centres(1.0; ground=false); @printf("%s: x_theta=%.1f%% x_h=%.1f%% CLa=%.3f CLh=%.3g\n", lab, 100pct_mac(c.xth), 100pct_mac(c.xh), c.CLa, c.CLh)
end
for hc in (0.1,0.15,0.2,0.3,0.5,1.0)
    h = hc*MAC
    c = centres(h); cw = centres(h; which=:wing)
    n = np_cg(mp, h)
    ts = tail_slopes(h)
    @printf("h/c=%.2f: x_theta=%.1f%% x_h=%.1f%% SSM=%.3f | wing-alone x_th=%.1f x_h=%.1f | NP_cg=%.1f%% | CLa=%.2f CLh=%.2f(/m*c) | eps=%.3f\n", hc, 100pct_mac(c.xth), 100pct_mac(c.xh), (c.xth-c.xh)/MAC, 100pct_mac(cw.xth), 100pct_mac(cw.xh), 100pct_mac(n.x), c.CLa, c.CLh_per_c, ts.eps)
end
t = @elapsed tr = trim(10.0, 0.15*MAC, mp)
println(tr, " time=", t)
ev = eigen_at(tr, mp; return_all=true)
println(round.(ev.λ, digits=3)); println("resid=", ev.resid)
