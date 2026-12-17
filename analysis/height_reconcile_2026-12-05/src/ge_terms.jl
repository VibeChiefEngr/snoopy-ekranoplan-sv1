# Julia lattice (wing-only, mirror image) -> tables used by the corrected quasi-static model:
#   K(h_ac/c)  lift ratio at fixed alpha_eff,  xcp shift,  eps/CL at the tail quarter-chord line (tail-area weighted), tail lift slope.
include("stab.jl")
OUT = joinpath(ROOT, "outputs"); mkpath(OUT)
ag = 5.0                                   # geometric attitude of the flat bottom [deg]; camber tilt (-AL0_W = 4 deg) is applied in the BC as in the stability study
function eps_tail(alpha, h; ground=true)
    L = lattice(alpha, h; which=:wing, ground=ground, piv=(XTE_MAC, 0.0))
    r = solve_lattice(L; dtilt_deg=[0.0], ref=(XTE_MAC, h)); G = r.Γ
    a = alpha * D2R
    ys = range(-0.98 * TSEMI, 0.98 * TSEMI, length=41)
    num = 0.0; den = 0.0; prof = Float64[]
    for y in ys
        c = tail_chord(y); x = tail_xle(y) + 0.25c
        xx, zz = rotxz(x, TZ, XTE_MAC, 0.0, a); P = (xx, y, zz + h)
        w = 0.0
        for j in 1:length(G)
            w += G[j] * ring_vel(P, L.A, L.B, L.C, L.D, L.last[j], ground, j)[3]
        end
        push!(prof, -w); num += -w * c; den += c
    end
    return (eps = num / den, prof = prof, ys = collect(ys), CL = sum(r.Fz) / SQ)
end
open(joinpath(OUT, "ge_terms_julia.csv"), "w") do io
    println(io, "hTE_over_c,hAC_over_c,CLwing,K_lift_ratio,xcp_minus_xac_over_c,eps_per_CL_tail,d_eps_per_CL_d_hc")
    f = aero(ag, 1.0; which=:wing, ground=false); CLf = sum(f.Fz) / SQ
    ef = eps_tail(ag, 1.0; ground=false)
    @printf("free: CL=%.4f eps/CL=%.4f (Dyad closed form 0.1017)\n", CLf, ef.eps / ef.CL)
    # tail alone lift slope (lattice, free air), per rad on tail area
    tp = aero(ag + 0.5, 1.0; which=:tail, ground=false); tm = aero(ag - 0.5, 1.0; which=:tail, ground=false)
    at = (sum(tp.Fz) - sum(tm.Fz)) / (2 * 0.5 * D2R) / (0.5 * ST)
    @printf("tail alone lift slope (lattice, free) = %.3f /rad on S_t\n", at)
    for hc in [0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.70, 1.0, 1.5, 2.0]
        h = hc * MAC
        a = aero(ag, h; which=:wing); CL = sum(a.Fz) / SQ
        M = moment_about(a, (XAC_W, 0.0)); xcp = (-M / sum(a.Fz)) / MAC
        e = eps_tail(ag, h); dh = 0.03h
        ep = eps_tail(ag, h + dh); em = eps_tail(ag, h - dh)
        d = ((ep.eps / ep.CL) - (em.eps / em.CL)) / (2dh) * MAC
        hac = hc + 0.75 * sin(ag * D2R)
        @printf("hTE/c=%.3f hAC/c=%.3f K=%.3f xcp=%+.3f eps/CL=%.4f d(eps/CL)/dhc=%.3f\n", hc, hac, CL / CLf, xcp, e.eps / e.CL, d)
        @printf(io, "%.3f,%.4f,%.5f,%.4f,%.4f,%.5f,%.4f\n", hc, hac, CL, CL / CLf, xcp, e.eps / e.CL, d)
    end
    println(io, "# tail lift slope (lattice, free, per rad on S_t) = $(at)")
end
