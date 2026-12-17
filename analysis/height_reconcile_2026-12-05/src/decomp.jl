# Term-by-term decomposition of the lattice (mirror-image VLM) at the v4 CG: per-surface dFz/dh, dM/dh about the CG, at trim alpha (V=10 m/s).
include("stab.jl")
using Plots; gr()
mp = massprops(config_rows(:v4)); W = mp.m * G0; V = 10.0; rv2 = RHO * V^2
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
pm(x) = 100 * pct_mac(x)
function trim_alpha(hcg)
    f(a) = sum(aero(a, hcg; piv=(mp.x, mp.z)).Fz) * rv2 - W
    lo, hi = 0.0, 12.0
    for _ in 1:40; mid = (lo + hi) / 2; f(mid) > 0 ? (hi = mid) : (lo = mid); end
    return (lo + hi) / 2
end
hcs = [0.10, 0.15, 0.20, 0.30, 0.50, 0.70, 1.0]
open(joinpath(OUT, "lattice_decomp.csv"), "w") do io
    println(io, "h_over_c,alpha_deg,CL_total,CLwing,CLtail,dLw_dh_Npm,dLt_dh_Npm,dMw_dh_Nm_pm,dMt_dh_Nm_pm,dM_hull_dh,x_h_pctMAC,NP_cg_pctMAC,irodov_margin,eps_per_CL_tail_wake")
    for hc in hcs
        hte = hc * MAC
        # CG height from TE height at provisional alpha 6, then re-trim
        a = 6.0; hcg = hcg_from_te(mp, a, hte)
        for _ in 1:6; a = trim_alpha(hcg); hcg = hcg_from_te(mp, a, hte); end
        dh = 0.02 * hcg
        P = (mp.x, mp.z)
        ap = aero(a, hcg + dh; piv=P); am = aero(a, hcg - dh; piv=P); a0 = aero(a, hcg; piv=P)
        dL = [(ap.Fz[i] - am.Fz[i]) * rv2 / (2dh) for i in 1:2]
        Ms(r, i) = moment_about(r, P; surf=i)
        dM = [(Ms(ap, i) - Ms(am, i)) * rv2 / (2dh) for i in 1:2]
        CLw = a0.Fz[1] / SQ; CLt = a0.Fz[2] / SQ
        sc = static_cg(mp, hte; alpha=a); nc = np_cg(mp, hte; alpha=a)
        ts = tail_slopes(hte; alpha=a)
        @printf("h/c=%.2f a=%.2f CLw=%.3f CLt=%.3f | dLw/dh=%.1f dLt/dh=%.1f N/m | dMw/dh=%.2f dMt/dh=%.2f Nm/m | x_h=%.1f NP=%.1f margin=%.3f | eps_a=%.3f\n", hc, a, CLw, CLt, dL[1], dL[2], dM[1], dM[2], pm(sc.xh), pm(nc.x), (nc.x - sc.xh) / MAC, ts.eps)
        @printf(io, "%.2f,%.3f,%.4f,%.4f,%.4f,%.3f,%.3f,%.4f,%.4f,0,%.2f,%.2f,%.4f,%.4f\n", hc, a, CLw + CLt, CLw, CLt, dL[1], dL[2], dM[1], dM[2], pm(sc.xh), pm(nc.x), (nc.x - sc.xh) / MAC, ts.eps)
    end
end
