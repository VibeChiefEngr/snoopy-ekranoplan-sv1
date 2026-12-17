include("common.jl"); include("vlm.jl")
# Validation of the lattice: (1) free-air CL_alpha of a rectangular AR 6 wing and of the Snoopy wing, (2) induced-drag ratio in ground
# effect vs Wieselsberger / McCormick, (3) mesh convergence.
function rect_spec(b, AR, ns, nc)
    c = b / AR
    SurfSpec(:rect, b / 2, y -> 0.0, y -> c, ns, nc, 0.0, 0.0, 0.0, 0.0)
end
function wingspec(; ns=20, nc=5, tilt=0.0)
    SurfSpec(:wing, SEMI, wing_xle, wing_chord, ns, nc, 0.0, 0.0, 0.0, tilt)
end
function run_rect(b, AR, alpha, h; ground=true, ns=24, nc=6)
    sp = rect_spec(b, AR, ns, nc)
    L = build_lattice([sp]; alpha_deg=alpha, pivot_body=(0.0, 0.0), h=h, ground=ground)
    r = solve_lattice(L; ref=(0.0, h))
    S = b * b / AR
    return (CL=r.Fz[1] / (0.5S), CD=r.Fx[1] / (0.5S))
end
function validate()
    println("--- free-air rectangular AR=6, b=1 m ---")
    r1 = run_rect(1.0, 6.0, 4.0, 10.0; ground=false); r2 = run_rect(1.0, 6.0, 2.0, 10.0; ground=false)
    a = (r1.CL - r2.CL) / (2 * D2R)
    @printf("CL_alpha = %.3f /rad  (lifting-line 4.53, Helmbold; VLM literature ~4.3)\n", a)
    CL = r1.CL; e = CL^2 / (pi * 6.0 * r1.CD)
    @printf("CL=%.3f CDi=%.5f  e=%.3f (near-field force)\n", CL, r1.CD, e)
    println("--- induced drag ratio at equal CL (ground / free), rect AR 6 ---")
    # Wieselsberger: CDi/CDi_free = (16 h/b)^2/(1+(16 h/b)^2), h = height of the quarter chord line
    for hb in (0.09, 0.18, 0.34)
        # set alpha so CL is about 0.5 in both cases: use alpha=4 deg both and compare CDi/CL^2 ratio
        hq = hb * 1.0
        rg = run_rect(1.0, 6.0, 4.0, hq; ground=true)
        rf = run_rect(1.0, 6.0, 4.0, 10.0; ground=false)
        ratio = (rg.CD / rg.CL^2) / (rf.CD / rf.CL^2)
        wiesel = (16hb)^2 / (1 + (16hb)^2); hoer = 33hb^1.5 / (1 + 33hb^1.5)
        @printf("h/b=%.2f  lattice %.3f   (16h/b)^2 form %.3f   33(h/b)^1.5 form %.3f   (CL ground %.3f, free %.3f)\n", hb, ratio, wiesel, hoer, rg.CL, rf.CL)
    end
    println("--- Snoopy wing alone, free air: mesh convergence ---")
    for (ns, nc) in ((12, 3), (20, 5), (28, 6), (40, 8))
        L = build_lattice([wingspec(ns=ns, nc=nc)]; alpha_deg=4.0, pivot_body=(XTE_MAC, 0.0), h=10.0, ground=false)
        r4 = solve_lattice(L; ref=(XTE_MAC, 10.0))
        L = build_lattice([wingspec(ns=ns, nc=nc)]; alpha_deg=2.0, pivot_body=(XTE_MAC, 0.0), h=10.0, ground=false)
        r2 = solve_lattice(L; ref=(XTE_MAC, 10.0))
        a = (r4.Fz[1] - r2.Fz[1]) / (0.5SREF) / (2D2R)
        xcp = XTE_MAC - (r4.My[1] - r2.My[1]) / (r4.Fz[1] - r2.Fz[1])      # x of incremental lift = wing AC
        @printf("ns=%2d nc=%d  N=%4d  CL_alpha=%.3f /rad  x_ac=%.4f m (%.1f%% MAC)\n", ns, nc, ns * nc, a, xcp, 100 * (xcp - XMAC_LE) / MAC)
    end
    println("Helmbold wing-alone slope, AR $(round(AR_W,digits=3)), 15 deg LE sweep: ",
        round(2pi * AR_W / (2 + sqrt(AR_W^2 * (1 + tan(atan(TANLE) - 0.0)^2) + 4)), digits=3), " /rad")
end
validate()
