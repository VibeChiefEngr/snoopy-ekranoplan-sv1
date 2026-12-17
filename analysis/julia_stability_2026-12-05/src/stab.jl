include("aero.jl")

const SQ = 0.5 * SREF
cm_unit_to_coef(M) = M / (SQ * MAC)

# ---------------- static centres (Irodov): fixed-height pitch centre x_theta, height centre x_h (TE-pivot, ground-fixed reference) ----------------
"""x_theta, x_h, derivatives at TE height h_te (m). which=:both|:wing|:tail, ground=true|false. Per-rad / per-m derivatives are unit (rho=U=1)."""
function centres(h_te; alpha=6.0, ground=true, which=:both, hull=true, de=0.0)
    da = 0.5; dh = max(0.03 * h_te, 1e-3)
    ap = aero(alpha + da, h_te; de=de, ground=ground, which=which); am = aero(alpha - da, h_te; de=de, ground=ground, which=which)
    hp = aero(alpha, h_te + dh; de=de, ground=ground, which=which); hm = aero(alpha, max(h_te - dh, 1e-3); de=de, ground=ground, which=which)
    hm_h = max(h_te - dh, 1e-3)
    dFa = (sum(ap.Fz) - sum(am.Fz)) / (2da * D2R); dMa = (sum(ap.My) - sum(am.My)) / (2da * D2R)
    dFh = (sum(hp.Fz) - sum(hm.Fz)) / (h_te + dh - hm_h); dMh = (sum(hp.My) - sum(hm.My)) / (h_te + dh - hm_h)
    if hull && which != :tail; dMa += CMA_HULL * SQ * MAC; end
    xp = XTE_MAC
    return (xth=xp - dMa / dFa, xh=xp - dMh / dFh, CLa=dFa / SQ, CLh=dFh / SQ, Cma_te=dMa / (SQ * MAC), CLh_per_c=dFh / SQ * MAC)
end

# short-period neutral point: rotate about the CG at constant CG height (what the fast pitch motion feels)
function np_cg(mp::MassProps, h_te; alpha=6.0, ground=true, hull=true)
    hcg = hcg_from_te(mp, alpha, h_te)
    da = 0.5
    ap = aero(alpha + da, hcg; piv=(mp.x, mp.z), ground=ground); am = aero(alpha - da, hcg; piv=(mp.x, mp.z), ground=ground)
    dF = (sum(ap.Fz) - sum(am.Fz)) / (2da * D2R); dM = (sum(ap.My) - sum(am.My)) / (2da * D2R)   # pivot = CG
    if hull; dM += CMA_HULL * SQ * MAC; end
    return (x=mp.x - dM / dF, CLa=dF / SQ)
end
function hcg_from_te(mp::MassProps, alpha_deg, h_te)
    a = alpha_deg * D2R
    zrel = (0.0 - mp.z) * cos(a) - (XTE_MAC - mp.x) * sin(a)       # TE point height relative to the CG after pitching by alpha about the CG
    return h_te - zrel
end
function te_from_cg(mp::MassProps, alpha_deg, hcg)
    a = alpha_deg * D2R
    return hcg + (0.0 - mp.z) * cos(a) - (XTE_MAC - mp.x) * sin(a)
end

# tail lift slope alone and downwash gradient from the lattice
function tail_slopes(h_te; alpha=6.0, ground=true)
    da = 0.5
    tp = aero(alpha + da, h_te; which=:tail, ground=ground); tm = aero(alpha - da, h_te; which=:tail, ground=ground)
    a_alone = (sum(tp.Fz) - sum(tm.Fz)) / (2da * D2R) / SQ              # per rad, referenced to S (includes St/S)
    bp = aero(alpha + da, h_te; ground=ground); bm = aero(alpha - da, h_te; ground=ground)
    a_comb = (bp.Fz[2] - bm.Fz[2]) / (2da * D2R) / SQ
    return (a_alone=a_alone, eps=1 - a_comb / a_alone)
end

# ---------------- clearance ----------------
function clearance(alpha_deg, h_te)
    a = alpha_deg * D2R
    best = Inf; who = "float"
    for x in range(FLT_X0, FLT_X1, length=12)
        xx, zz = rotxz(x, FLT_ZB, XTE_MAC, 0.0, a); c = zz + h_te
        if c < best; best = c; who = "float"; end
    end
    for k in eachindex(HULL_X)
        HULL_ZB[k] > 0.05 && continue
        xx, zz = rotxz(HULL_X[k], HULL_ZB[k], XTE_MAC, 0.0, a); c = zz + h_te
        if c < best; best = c; who = "keel@x=" * string(round(Int, 1000 * HULL_X[k])); end
    end
    return (c=best, who=who)
end

# ---------------- trim ----------------
struct Trim
    V::Float64; hc::Float64; h_te::Float64; alpha::Float64; de::Float64; T::Float64; D::Float64; CL::Float64; CLw::Float64; CLt::Float64
    LD::Float64; clr::Float64; clr_who::String; ok::Bool; flags::String
end

function trim(V, h_te, mp::MassProps; ground=true, verbose=false)
    W = mp.m * G0; q = 0.5 * RHO * V^2; ZT = ZT_NAC - mp.z
    function resid(al, de)
        a = aero(al, h_te; de=de, ground=ground)
        Fz = 2q * sum(a.Fz); Di = 2q * sum(a.Fx); Mcg = 2q * moment_about(a, (mp.x, mp.z))
        D = Di + q * SREF * CD0; T = D / cos(al * D2R)
        M = Mcg + q * SREF * MAC * (CM0_W + CMA_HULL * al * D2R) - T * ZT
        return [Fz + T * sin(al * D2R) - W, M], (Fz=Fz, D=D, T=T, a=a)
    end
    x = [6.0, 0.0]; ok = false
    for it in 1:30
        f, _ = resid(x[1], x[2])
        if abs(f[1]) < 1e-5 * W && abs(f[2]) < 1e-6 * q * SREF * MAC; ok = true; break; end
        J = zeros(2, 2); d = 0.1
        f1, _ = resid(x[1] + d, x[2]); f2, _ = resid(x[1], x[2] + d)
        J[:, 1] = (f1 - f) / d; J[:, 2] = (f2 - f) / d
        dx = -(J \ f)
        s = min(1.0, 8.0 / maximum(abs.(dx)))
        x += s * dx
        x[1] = clamp(x[1], -5.0, 25.0); x[2] = clamp(x[2], -60.0, 60.0)
    end
    f, r = resid(x[1], x[2])
    a = r.a
    CL = r.Fz / (q * SREF); CLw = 2q * a.Fz[1] / (q * SREF); CLt = 2q * a.Fz[2] / (q * ST)
    cl = clearance(x[1], h_te)
    flags = String[]
    abs(x[2]) > DE_MAX && push!(flags, "elevator>$(Int(DE_MAX))deg")
    CLw / 1.0 > CLMAX_W && push!(flags, "wing_stall")
    abs(CLt) > CLMAX_T && push!(flags, "tail_stall")
    cl.c < 0 && push!(flags, "hull_in_water")
    ok || push!(flags, "no_trim")
    Trim(V, h_te / MAC, h_te, x[1], x[2], r.T, r.D, CL, CLw, CLt, CL * q * SREF / r.D, cl.c, cl.who, ok, join(flags, ","))
end

# ---------------- linearised longitudinal dynamics about the trim ----------------
"""5 states [V, gamma, q, theta, h_cg]; aero from the lattice (rotation about the CG, constant-CG-height derivatives), stick fixed, throttle fixed."""
function eigen_at(tr::Trim, mp::MassProps; ground=true, Vzero=22.0, return_all=false)
    W = mp.m * G0; ZT = ZT_NAC - mp.z
    al0 = tr.alpha; hcg0 = hcg_from_te(mp, al0, tr.h_te); V0 = tr.V
    ts = tail_slopes(tr.h_te; alpha=al0, ground=ground)
    lg = XAC_T - mp.x
    aTS = ETA_T * ts.a_alone
    CLq = 2 * aTS * lg / MAC; Cmq = -2 * aTS * (lg / MAC) * (lg / MAC)
    CLad = 2 * aTS * ts.eps * LT / MAC; Cmad = -2 * aTS * ts.eps * (lg / MAC) * (LT / MAC)
    T0 = tr.T
    function coefs(al, hcg)
        a = aero(al, hcg; de=tr.de, piv=(mp.x, mp.z), ground=ground)
        CL = sum(a.Fz) / SQ; Cdi = sum(a.Fx) / SQ; Cm = sum(a.My) / (SQ * MAC) + CM0_W + CMA_HULL * al * D2R
        return CL, Cdi + CD0, Cm
    end
    function rhs(x)
        V, γ, q, θ, h = x
        al = (θ - γ) / D2R; qb = 0.5 * RHO * V^2
        CL, CD, Cm = coefs(al, h)
        T = T0 * (Vzero - V) / (Vzero - V0)
        Lq = qb * SREF * CL; Dq = qb * SREF * CD
        c2v = MAC / (2V)
        γd0 = (T * sin(θ - γ) + Lq + qb * SREF * CLq * q * c2v) / (mp.m * V) - G0 * cos(γ) / V
        αd = q - γd0
        γd = (T * sin(θ - γ) + Lq + qb * SREF * (CLq * q + CLad * αd) * c2v) / (mp.m * V) - G0 * cos(γ) / V
        Vd = (T * cos(θ - γ) - Dq) / mp.m - G0 * sin(γ)
        M = qb * SREF * MAC * (Cm + (Cmq * q + Cmad * αd) * c2v) - T * ZT
        return [Vd, γd, M / mp.Iyy, q, V * sin(γ)]
    end
    x0 = [V0, 0.0, 0.0, al0 * D2R, hcg0]
    f0 = rhs(x0)
    steps = [0.01, 0.2D2R * 0.25, 0.002, 0.25D2R, max(2e-4, 0.01 * hcg0)]
    J = zeros(5, 5)
    for k in 1:5
        xp = copy(x0); xm = copy(x0); xp[k] += steps[k]; xm[k] -= steps[k]
        J[:, k] = (rhs(xp) - rhs(xm)) / (2steps[k])
    end
    λ = eigvals(J)
    return return_all ? (λ=λ, J=J, resid=f0, CLq=CLq, Cmq=Cmq, Cmad=Cmad, eps=ts.eps, aTS=aTS) : (λ=λ, resid=f0)
end

function classify(λ)
    λs = sort(λ; by=z -> -abs(z))
    cplx = filter(z -> abs(imag(z)) > 1e-6, λs)
    sp = isempty(cplx) ? nothing : cplx[1]
    rest = [z for z in λs if sp === nothing || !(abs(z - sp) < 1e-9 || abs(z - conj(sp)) < 1e-9)]
    return (sp=sp, rest=rest)
end

# exact static derivatives about the CG (rotation about the CG at constant CG height; height derivative at constant attitude)
function static_cg(mp::MassProps, h_te; alpha=6.0, ground=true, hull=true)
    hcg = hcg_from_te(mp, alpha, h_te)
    da = 0.5; dh = max(0.03 * h_te, 1e-3)
    pv = (mp.x, mp.z)
    ap = aero(alpha + da, hcg; piv=pv, ground=ground); am = aero(alpha - da, hcg; piv=pv, ground=ground)
    hp = aero(alpha, hcg + dh; piv=pv, ground=ground); hm = aero(alpha, hcg - dh; piv=pv, ground=ground)
    Fa = (sum(ap.Fz) - sum(am.Fz)) / (2da * D2R); Ma = (sum(ap.My) - sum(am.My)) / (2da * D2R)
    Fh = (sum(hp.Fz) - sum(hm.Fz)) / (2dh); Mh = (sum(hp.My) - sum(hm.My)) / (2dh)
    hull && (Ma += CMA_HULL * SQ * MAC)
    xnp = mp.x - Ma / Fa
    xh = Fh == 0 ? NaN : mp.x - Mh / Fh
    return (np=xnp, xh=xh, CLa=Fa / SQ, CLh_c=Fh / SQ * MAC, margin=(xnp - xh) / MAC, Cma=Ma / (SQ * MAC))
end
