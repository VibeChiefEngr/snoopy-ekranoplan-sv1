# 6-DOF airborne plant for the Snoopy flight-controls regression suite (Julia stdlib only).
# Aero:   OpenFOAM RANS v6.4 tables CL/CD/Cm vs alpha at h/c 0.2/0.3/0.35/0.5 + free air (pipeline derivatives.json "tables"),
#         free-air blend above h/c 0.5 (same GAIN decay as the SITL physics model), PLUS the 2026-12-11/12 OpenFOAM
#         cruise ground-effect calibration: CL(h)/CL(164 mm) forced to the CFD ratio at h = 10/60/164 mm (corr(h), log-h interp).
#         The extra GE lift acts at x_ge (MAC fraction, derived from the CFD Cm(h10)-Cm(h60) change).
# Lateral/controls/damping: pipeline VLM + OpenFOAM sideslip derivatives (scheduled in h/c).
# Ground-effect roll: computed physically from the two half-wing heights (no separate roll-spring term).
# Water: earth-vertical spring-damper contact at floats/hull/tail/bow points with Coulomb-type friction (SITL physics model style).
using LinearAlgebra, DelimitedFiles
const G0 = 9.81; const RHO = 1.225
const ALPHA_OFF = Ref(0.0)   # rad, added to the table AoA (apples-to-apples CFD re-anchor 2026-12-13); 0 = legacy

struct Aero
    S::Float64; c::Float64; b::Float64
    hcs::Vector{Float64}; tabs::Vector{NTuple{6,Float64}}     # (CL0, CLa, Cm0, Cma, CD0, k)
    free::NTuple{6,Float64}; HC::Vector{Float64}; GAIN::Vector{Float64}
    dhc::Vector{Float64}; der::Vector{Dict{String,Float64}}   # scheduled derivatives
    corr_h::Vector{Float64}; corr_v::Vector{Float64}; x_ge::Float64
    kCL::Float64; kCD::Float64; CLMAX::Float64; A_STALL::Float64
    dCL0::Float64; dCm0::Float64     # [2026-12-13] additive CFD re-anchor (model reference S/MAC, Cm about 45 % MAC); 0 = legacy
    trend::Dict{String,Vector{Float64}}   # [2026-12-14] speed/height trend refit tables (empty = legacy); see aero_trend()
end
_t6(d) = (Float64(d["CL0"]), Float64(d["CLa"]), Float64(d["Cm0"]), Float64(d["Cma"]), Float64(d["CD0"]), Float64(d["k"]))
function _lin(xs, ys, x)
    x <= xs[1] && return ys[1]; x >= xs[end] && return ys[end]
    i = searchsortedlast(xs, x); w = (x - xs[i]) / (xs[i+1] - xs[i]); ys[i] * (1 - w) + ys[i+1] * w
end
_mix(a, b, w) = ntuple(i -> a[i] * (1 - w) + b[i] * w, 6)
function tabcoef(A::Aero, hc)
    hc = max(hc, A.hcs[1])
    if hc <= A.hcs[end]
        i = min(searchsortedlast(A.hcs, hc), length(A.hcs) - 1); w = (hc - A.hcs[i]) / (A.hcs[i+1] - A.hcs[i])
        return _mix(A.tabs[i], A.tabs[i+1], w)
    end
    g = _lin(log.(A.HC), A.GAIN, log(min(hc, A.HC[end])))
    ntuple(i -> A.free[i] + (A.tabs[end][i] - A.free[i]) * g, 6)
end
function make_aero(der::Dict, cfd_h_mm::Vector{Float64}, cfd_CL::Vector{Float64}; x_ge=0.32, kCL=1.0, kCD=1.0, alpha_ref=deg2rad(3.0), dCL0=0.0, dCm0=0.0, ge_h_mm=Float64[], ge_cr=Float64[], trend=Dict{String,Vector{Float64}}())
    T = der["tables"]; hcs = sort(parse.(Float64, collect(keys(T)))); tabs = [_t6(T[string(h)]) for h in hcs]
    # keys may be written "0.3497" etc.; map back exactly
    free = _t6(der["free"]); S = der["sim_model"]["S"]; c = der["sim_model"]["MAC"]; b = der["sim_model"]["b"]
    cl05 = tabs[end][1] + tabs[end][2] * deg2rad(1.5); clf = free[1] + free[2] * deg2rad(1.5); KL05 = cl05 / clf - 1
    HC = [0.5, 1.0, 2.0, 4.0, 8.0]; GAIN = [1.0, 0.1249 / 1.112 * 0.85 / KL05, 0.1249 / 2.112 * 0.5 / KL05, 0.1249 / 4.112 * 0.15 / KL05, 0.0]
    BH = der["by_hc"]; dhc = sort(parse.(Float64, collect(keys(BH))))
    ders = Dict{String,Float64}[]
    for h in dhc
        e = BH[string(h)]; d = Dict{String,Float64}()
        for grp in ("ctrl", "damp", "stab"), (k, v) in e[grp]; v isa Number && (d[k] = Float64(v)) end
        push!(ders, d)
    end
    CLMAX = Float64(der["limits"]["CLMAX"]); A_STALL = (CLMAX - free[1]) / free[2]
    A0 = Aero(S, c, b, hcs, tabs, free, HC, GAIN, dhc, ders, Float64[], Float64[], x_ge, kCL, kCD, CLMAX, A_STALL, 0.0, 0.0, Dict{String,Vector{Float64}}())
    # CFD GE calibration: corr(h) = [CL_cfd(h)/CL_cfd(164)] / [CL_tab(h)/CL_tab(164)] at alpha_ref
    cltab(hm) = (t = tabcoef(A0, hm / c); t[1] + t[2] * alpha_ref)
    href = cfd_h_mm[end] / 1000
    corr = [(cfd_CL[i] / cfd_CL[end]) / (cltab(cfd_h_mm[i] / 1000) / cltab(href)) for i in eachindex(cfd_h_mm)]
    # [2026-12-14] optional GE override: absolute cr(h) nodes (cr = 1 at and above the last node) from the 14 m/s CFD sweep (tools/refit_aero_trends.jl)
    !isempty(ge_h_mm) && (cfd_h_mm = ge_h_mm; corr = ge_cr)
    Aero(S, c, b, hcs, tabs, free, HC, GAIN, dhc, ders, cfd_h_mm ./ 1000, corr, x_ge, kCL, kCD, CLMAX, A_STALL, Float64(dCL0), Float64(dCm0), trend)
end
"[2026-12-14] Optional per-vehicle aero trend overrides from the vehicle config (absent keys = legacy behaviour): GE cr nodes + speed/height trend tables from the CFD sweep (#214-#218)."
function aero_overrides(vc)
    g(k) = Float64.(vc[k])
    tr = Dict{String,Vector{Float64}}()
    haskey(vc, "trend_h_mm") && (tr["h_mm"] = g("trend_h_mm"); tr["fCD_h"] = g("trend_fCD_h"); tr["dCm_h"] = g("trend_dCm_h"))
    haskey(vc, "trend_V_mps") && (tr["V_mps"] = g("trend_V_mps"); tr["fCL_V"] = g("trend_fCL_V"); tr["fCD_V"] = g("trend_fCD_V"); tr["dCm_V"] = g("trend_dCm_V"))
    (ge_h_mm = haskey(vc, "ge_h_mm") ? g("ge_h_mm") : Float64[], ge_cr = haskey(vc, "ge_cr") ? g("ge_cr") : Float64[], trend = tr)
end
function corrge(A::Aero, h)
    isempty(A.corr_h) && return 1.0
    h >= A.corr_h[end] && return 1.0
    _lin(log.(A.corr_h), A.corr_v, log(max(h, A.corr_h[1])))
end
derv(A::Aero, hc, k) = _lin(A.dhc, [d[k] for d in A.der], hc)

"Trend table lookup (1.0 / 0.0 if the table is absent): key_h is interpolated in log h (mm nodes in <key>_h_mm), key_V linearly in V (nodes trend_V_mps); clamped at the end nodes."
function aero_trend(A::Aero, key::String, h, V, dflt)
    isempty(A.trend) && return dflt
    if endswith(key, "_h") && haskey(A.trend, "h_mm") && haskey(A.trend, key)
        return _lin(log.(A.trend["h_mm"]), A.trend[key], log(max(1000h, 1e-3)))
    elseif endswith(key, "_V") && haskey(A.trend, "V_mps") && haskey(A.trend, key)
        return _lin(A.trend["V_mps"], A.trend[key], V)
    end
    dflt
end
"Wing-section coefficients at height h (m, wing bottom) and AoA alpha; returns (CL, CD, Cm_ref45, CLfree_over_CLmax). V (m/s) only matters for the 2026-12-14 speed-trend tables."
function wingcoef(A::Aero, h, alpha, x_cg; V=14.0)
    hc = max(h, 0.002) / A.c; t = tabcoef(A, hc); a = alpha + ALPHA_OFF[]   # [2026-12-13] CFD incidence re-anchor (suite.toml alpha_offset_deg)
    if a > A.A_STALL
        CLt = t[1] + t[2] * A.A_STALL - 2.5 * (a - A.A_STALL); CDx = 1.2 * (a - A.A_STALL)
    else
        CLt = t[1] + t[2] * a; CDx = 0.0
    end
    cr = corrge(A, h)
    CL = (CLt + A.dCL0) * cr * A.kCL * aero_trend(A, "fCL_V", h, V, 1.0)
    CLf = A.free[1] + A.free[2] * a
    CD = ((t[5] + t[6] * CLt^2) + 0.15 * max(0.0, CLf - 0.65)^2 + CDx) * A.kCD * aero_trend(A, "fCD_h", h, V, 1.0) * aero_trend(A, "fCD_V", h, V, 1.0)
    Cm = t[3] + t[4] * a + CLt * (cr - 1) * (x_cg - A.x_ge) + A.dCm0 + aero_trend(A, "dCm_h", h, V, 0.0) + aero_trend(A, "dCm_V", h, V, 0.0)
    (CL, CD, Cm, CLf / A.CLMAX)
end

Base.@kwdef mutable struct Veh
    name::String; m::Float64; Ixx::Float64; Iyy::Float64; Izz::Float64
    ZCG::Float64; x_cg::Float64 = 0.45; z_T::Float64 = 0.3113 - 0.0784
    pts::Vector{NTuple{3,Float64}}                 # body (x fwd, y right, z down) rel. CG; 1-4 floats, 5 hull, 6 tail, 7 bow
    A::Aero
    Vs::Vector{Float64}; Ts::Vector{Float64}; Tc::Matrix{Float64}   # contra thrust table (x 1.23 for 7x5)
    DE_MAX::Float64 = deg2rad(25); DE_UP::Float64 = deg2rad(25); DE_DN::Float64 = deg2rad(23.89)
    DA_MAX::Float64 = deg2rad(25); DR_MAX::Float64 = deg2rad(25)
    yh::Float64 = 0.2205                            # half-wing lift centroid (4/3pi of semispan)
    k_c::Float64 = 4000.0; c_c::Float64 = 60.0; mu_c::Float64 = 0.25
end
function load_contra(fn, scale)
    D = readdlm(fn, ','; skipstart=1); Vs = sort(unique(D[:, 1])); Ts = sort(unique(D[:, 2])); Tc = zeros(length(Vs), length(Ts))
    for r in 1:size(D, 1); Tc[findfirst(==(D[r, 1]), Vs), findfirst(==(D[r, 2]), Ts)] = D[r, 3] * scale end
    (Vs, Ts, Tc)
end
# ---- Tail thrust ceiling (2026-12-14): the tail thrust is capped at what the tail drive can deliver at its 23 A current limit
# (curves/tail_drive_lim23_V1.csv, generated from the T8 twin by tools/make_drive_cap.jl). ENV SNOOPY_DRIVE_CAP=0 = uncapped plant.
const _CURVE_DIR = joinpath(@__DIR__, "..", "curves")
const DRIVE_CAP_ENV = get(ENV, "SNOOPY_DRIVE_CAP", "1") != "0"
const DRIVE_CAP_ON = Ref(true)
const DRIVE_CURVE = (_pd = joinpath(_CURVE_DIR, "tail_drive_lim23_V1.csv"); (DRIVE_CAP_ENV && isfile(_pd)) ? readdlm(_pd, ','; skipstart=1) : zeros(0, 2))
function drive_cap(V)
    size(DRIVE_CURVE, 1) > 1 || return Inf
    vs = DRIVE_CURVE[:, 1]; ts = DRIVE_CURVE[:, 2]; Vc = clamp(V, vs[1], vs[end]); i = clamp(searchsortedlast(vs, Vc), 1, length(vs) - 1)
    ts[i] + (ts[i+1] - ts[i]) * (Vc - vs[i]) / (vs[i+1] - vs[i])
end
tail_cap(V) = DRIVE_CAP_ON[] ? drive_cap(V) : Inf
thrust(Vh::Veh, V, thr) = min(thrust_raw(Vh, V, thr), tail_cap(V))
tail_cap_t(V, tau) = tail_cap(V)
# Thrust burst-limiter interface (not fitted on SV1): pass-through; keeps the trace / summary columns.
mutable struct BurstL; b::Float64; capped::Bool; run::Float64; maxrun::Float64; tcap::Float64; ncap::Int; end
const BURST_S = Inf
const BURST = BurstL(0.0, false, 0.0, 0.0, 0.0, 0)
const BURST_B0 = Ref(0.0)
const TAIL_ACTIVE = Ref(false)
burst_reset!() = (BURST.b = BURST_B0[]; BURST.capped = false; BURST.run = 0.0; BURST.maxrun = 0.0; BURST.tcap = 0.0; BURST.ncap = 0; nothing)
thrust_burst!(Vh::Veh, V, thr, dt) = thrust(Vh, V, thr)
function thrust_raw(Vh::Veh, V, thr)
    thr <= 0.02 && return 0.0
    tv(j) = _lin(Vh.Vs, Vh.Tc[:, j], V)
    if thr < Vh.Ts[1]; return max(0.0, tv(1) * (thr / Vh.Ts[1])^2) end
    _lin(Vh.Ts, [tv(j) for j in eachindex(Vh.Ts)], thr)
end
function rotm(phi, th, psi)
    cf, sf, ct, st, cp, sp = cos(phi), sin(phi), cos(th), sin(th), cos(psi), sin(psi)
    [ct*cp  sf*st*cp-cf*sp  cf*st*cp+sf*sp;
     ct*sp  sf*st*sp+cf*cp  cf*st*sp-sf*cp;
     -st    sf*ct           cf*ct]
end

# environment: wind(t, N, E, h_w) -> NED wind vector; water(N, E, t) -> surface elevation (m, up)
struct Env; wind::Function; water::Function; end
calm_env() = Env((t, N, E, h) -> (0.0, 0.0, 0.0), (N, E, t) -> 0.0)

"State x = [N,E,D,u,v,w,phi,th,psi,p,q,r]; u = (de, da, dr, T). Returns (xdot, aux NamedTuple)."
function deriv(Vh::Veh, x, uc, t, env::Env)
    N, E, D, ub, vb, wb, phi, th, psi, p, q, r = x
    de, da, dr, T = uc
    A = Vh.A; R = rotm(phi, th, psi); pos = [N, E, D]
    hpt(pb) = (pe = pos + R * pb; -pe[3] - env.water(pe[1], pe[2], t))
    hC = hpt([0.0, 0.0, Vh.ZCG]); hL = hpt([0.0, -Vh.yh, Vh.ZCG]); hR = hpt([0.0, Vh.yh, Vh.ZCG])
    wN, wE, wD = env.wind(t, N, E, hC)
    va = [ub, vb, wb] - R' * [wN, wE, wD]
    Va = max(norm(va), 1.0); al = atan(va[3], va[1]); be = asin(clamp(va[2] / Va, -1.0, 1.0))
    qd = 0.5 * RHO * Va^2
    CLl, CDl, Cml, mgl = wingcoef(A, hL, al, Vh.x_cg; V=Va); CLr, CDr, Cmr, mgr = wingcoef(A, hR, al, Vh.x_cg; V=Va)
    hc = max(hC, 0.002) / A.c
    dv(k) = derv(A, hc, k)
    ph = p * A.b / (2Va); qh = q * A.c / (2Va); rh = r * A.b / (2Va)
    CLw = 0.5 * (CLl + CLr)
    CL = CLw + dv("CL_de") * de
    CD = 0.5 * (CDl + CDr)
    Cm = 0.5 * (Cml + Cmr) + dv("Cm_de") * de + dv("Cm_q") * qh + CLw * (Vh.x_cg - 0.45)
    CY = dv("CY_b") * be + dv("CY_dr") * dr + dv("CY_p") * ph + dv("CY_r") * rh
    Cl = dv("Cl_b") * be + dv("Cl_p") * ph + dv("Cl_r") * rh + dv("Cl_da") * da + dv("Cl_dr") * dr
    Cn = dv("Cn_b") * be + dv("Cn_p") * ph + dv("Cn_r") * rh + dv("Cn_da") * da + dv("Cn_dr") * dr
    L = qd * A.S * CL; Dg = qd * A.S * CD; Y = qd * A.S * CY
    Fb = [L * sin(al) - Dg * cos(al) + T, Y, -L * cos(al) - Dg * sin(al)]
    Mb = [qd * A.S * A.b * Cl + 0.5 * qd * A.S * (CLl - CLr) * Vh.yh,
          qd * A.S * A.c * Cm - Vh.z_T * T,
          qd * A.S * A.b * Cn]
    Fb += R' * [0.0, 0.0, Vh.m * G0]
    # water contact
    gaps = zeros(length(Vh.pts)); Fw = 0.0; bow = false
    om = [p, q, r]; vbv = [ub, vb, wb]
    for (i, pt) in enumerate(Vh.pts)
        pb = [pt[1], pt[2], pt[3]]; pe = pos + R * pb
        gap = -pe[3] - env.water(pe[1], pe[2], t); gaps[i] = gap
        if gap < 0
            ve = R * (vbv + cross(om, pb)); vup = -ve[3]
            Fn = Vh.k_c * (-gap) + Vh.c_c * max(-vup, 0.0)
            vh = [ve[1], ve[2]]; nv = max(norm(vh), 0.05)
            Fe = [-Vh.mu_c * Fn * vh[1] / nv, -Vh.mu_c * Fn * vh[2] / nv, -Fn]
            Fbi = R' * Fe; Fb += Fbi; Mb += cross(pb, Fbi); Fw += Fn
            i == 7 && (bow = true)
        end
    end
    m = Vh.m
    ud = r * vb - q * wb + Fb[1] / m; vd = p * wb - r * ub + Fb[2] / m; wd = q * ub - p * vb + Fb[3] / m
    pd = (Mb[1] - (Vh.Izz - Vh.Iyy) * q * r) / Vh.Ixx
    qdd = (Mb[2] - (Vh.Ixx - Vh.Izz) * p * r) / Vh.Iyy
    rd = (Mb[3] - (Vh.Iyy - Vh.Ixx) * p * q) / Vh.Izz
    ve = R * vbv
    phid = p + (q * sin(phi) + r * cos(phi)) * tan(th); thd = q * cos(phi) - r * sin(phi); psid = (q * sin(phi) + r * cos(phi)) / cos(th)
    xd = [ve[1], ve[2], ve[3], ud, vd, wd, phid, thd, psid, pd, qdd, rd]
    (xd, (Va=Va, al=al, be=be, hC=hC, hL=hL, hR=hR, CL=CL, CLmargin=max(mgl, mgr), L=L, D=Dg, gaps=gaps, Fw=Fw, bow=bow, nz=-(Fb[3] - (R'*[0.0,0.0,m*G0])[3]) / (m * G0), ay=(Fb[2] - (R'*[0.0,0.0,m*G0])[2]) / m))
end
function rk4(Vh, x, uc, t, dt, env)
    k1, aux = deriv(Vh, x, uc, t, env); k2, _ = deriv(Vh, x + dt / 2 * k1, uc, t + dt / 2, env)
    k3, _ = deriv(Vh, x + dt / 2 * k2, uc, t + dt / 2, env); k4, _ = deriv(Vh, x + dt * k3, uc, t + dt, env)
    (x + dt / 6 * (k1 + 2k2 + 2k3 + k4), aux)
end

"Level-flight trim at wing height h (m), airspeed V: returns (alpha, de, T, thr)."
function trim_level(Vh::Veh, h, V; x_cg=Vh.x_cg)
    A = Vh.A; W = Vh.m * G0; qd = 0.5 * RHO * V^2
    function res(z)
        al, de, T = z
        CLw, CD, Cm0, _ = wingcoef(A, h, al, x_cg; V=V); hc = h / A.c
        CL = CLw + derv(A, hc, "CL_de") * de
        Cm = Cm0 + derv(A, hc, "Cm_de") * de + CLw * (x_cg - 0.45)
        L = qd * A.S * CL; D = qd * A.S * CD
        [L + T * sin(al) - W, T * cos(al) - D, qd * A.S * A.c * Cm - Vh.z_T * T]
    end
    z = [0.05, 0.0, 1.5]
    for it in 1:50
        f = res(z); J = zeros(3, 3)
        for j in 1:3; dz = zeros(3); dz[j] = 1e-6; J[:, j] = (res(z + dz) - f) / 1e-6 end
        z -= J \ f; norm(f) < 1e-10 && break
    end
    al, de, T = z
    lo, hi = 0.0, 1.0
    for it in 1:60; mid = 0.5 * (lo + hi); thrust(Vh, V, mid) < T ? (lo = mid) : (hi = mid) end
    (alpha=al, de=de, T=T, thr=0.5 * (lo + hi))
end
