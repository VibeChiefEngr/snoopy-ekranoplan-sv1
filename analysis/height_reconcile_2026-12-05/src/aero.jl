# Aerodynamic model: lattice wrappers (wing + T-tail + ground), hull Munk moment, analytic cross-check model.
include("common.jl"); include("vlm.jl"); include("mass.jl")

# ---------------- assumptions (all SI / deg) ----------------
AL0_W  = -4.0      # deg  wing zero-lift angle vs the flat bottom datum (Clark Y 14 %, Re ~2e5; range -3.5..-5)
CM0_W  = -0.07     # -    wing section moment coefficient about c/4 (Clark Y, low Re), nose-down; applied as a pure couple
TAU_E  = 0.5       # -    elevator effectiveness d(alpha_eff)/d(delta_e) for a 30 % chord full-span flap
CD0    = 0.045     # -    parasite drag of the whole airplane (hull, floats, fin, tail, wing profile) at Re ~2e5, acting at CG height
ETA_T  = 1.0       # -    tail dynamic-pressure ratio (T-tail above the hull/wing wake; prop slipstream not modelled)
const DE_MAX = 20.0      # deg  assumed elevator throw each way
const CLMAX_W = 1.25     # -    wing C_Lmax in ground effect, flaps up, Clark Y at low Re (assumption)
const CLMAX_T = 0.9      # -    tail section C_Lmax (NACA 0010 at low Re, assumption)
EPS_HULL = 0.5     # -    downwash gradient at the rear hull for the Munk moment (assumption)

# design knobs that the "what should change in the CAD" sensitivity study varies (defaults = the CAD as built)
const MESH = Ref((24, 6, 16, 4))
const PARAMS = Dict{Symbol,Float64}(:wing_inc => 0.0, :tail_inc => TINC, :tail_k => 1.0, :tail_z => TZ)
reset_params!() = (PARAMS[:wing_inc] = 0.0; PARAMS[:tail_inc] = TINC; PARAMS[:tail_k] = 1.0; PARAMS[:tail_z] = TZ)
wing_spec(; ns=24, nc=6) = SurfSpec(:wing, SEMI, wing_xle, wing_chord, ns, nc, 0.0, PARAMS[:wing_inc], XTE_MAC, -AL0_W)
function tail_spec(; ns=16, nc=4)
    k = PARAMS[:tail_k]
    SurfSpec(:tail, TSEMI, tail_xle, y -> k * tail_chord(y), ns, nc, PARAMS[:tail_z], PARAMS[:tail_inc], TXLE + 0.25 * TCR, 0.0)
end

struct Aero
    Fx::Vector{Float64}; Fz::Vector{Float64}; My::Vector{Float64}      # per surface, unit rho=U=1, about the pivot (ground axes)
    alpha::Float64; h::Float64; piv::Tuple{Float64,Float64}            # pivot body (x,z); h = pivot height above the ground
end

const LATCACHE = Dict{Any,Lattice}()
function lattice(alpha_deg, h; piv=(XTE_MAC, 0.0), ground=true, which=:both, mesh=MESH[])
    key = (round(alpha_deg, digits=7), round(h, digits=9), piv, ground, which, mesh, PARAMS[:wing_inc], PARAMS[:tail_inc], PARAMS[:tail_k], PARAMS[:tail_z], AL0_W)
    length(LATCACHE) > 48 && empty!(LATCACHE)
    get!(LATCACHE, key) do
        specs = SurfSpec[]
        which in (:both, :wing) && push!(specs, wing_spec(ns=mesh[1], nc=mesh[2]))
        which in (:both, :tail) && push!(specs, tail_spec(ns=mesh[3], nc=mesh[4]))
        build_lattice(specs; alpha_deg=alpha_deg, pivot_body=piv, h=h, ground=ground)
    end
end
function aero(alpha_deg, h; de=0.0, piv=(XTE_MAC, 0.0), ground=true, which=:both, mesh=MESH[])
    L = lattice(alpha_deg, h; piv=piv, ground=ground, which=which, mesh=mesh)
    dt = which == :both ? [0.0, TAU_E * de] : (which == :tail ? [TAU_E * de] : [0.0])
    r = solve_lattice(L; dtilt_deg=dt, ref=(piv[1], h))
    Aero(r.Fx, r.Fz, r.My, alpha_deg, h, piv)
end
function clear_cache!(); empty!(LATCACHE); end

# moment about a body point r_b = (x, z) of the same rigid aircraft
function ground_pos(rb, a::Aero)
    x, z = rotxz(rb[1], rb[2], a.piv[1], a.piv[2], a.alpha * D2R)
    return (x, z - a.piv[2] + a.h)
end
function moment_about(a::Aero, rb; surf=:all)
    rg = ground_pos(rb, a); pg = (a.piv[1], a.h)
    Fx = surf == :all ? sum(a.Fx) : a.Fx[surf]; Fz = surf == :all ? sum(a.Fz) : a.Fz[surf]; My = surf == :all ? sum(a.My) : a.My[surf]
    dx = rg[1] - pg[1]; dz = rg[2] - pg[2]
    return My - (dz * Fx - dx * Fz)
end

# ---------------- hull (Munk) moment slope, DATCOM-style integral (per rad, + = nose up) ----------------
function cma_hull()
    xs = HULL_X; w = HULL_W; xle = XLE_R; xte = XLE_R + CR
    f(x) = x < xle ? 1.0 + 0.3 * x / xle : (x <= xte ? 1.0 : 1.0 - EPS_HULL)
    I = 0.0
    for k in 1:length(xs)-1
        dx = xs[k+1] - xs[k]; I += 0.5 * (w[k]^2 * f(xs[k]) + w[k+1]^2 * f(xs[k+1])) * dx
    end
    return I / (36.5 * SREF * MAC) * (180 / pi)
end
CMA_HULL = cma_hull()

# ---------------- analytic cross-check (textbook) ----------------
helm(A, sweep_half_deg) = 2pi * A / (2 + sqrt(A^2 * (1 + tan(sweep_half_deg * D2R)^2) + 4))
half_sweep(tanle, AR, lam) = atan(tanle - (4 * 0.5 / AR) * ((1 - lam) / (1 + lam))) / D2R
const A_W_FREE = helm(AR_W, half_sweep(TANLE, AR_W, CT / CR))
const A_T_FREE = helm(AR_T, half_sweep(TANT, AR_T, TCT / TCR))
phi_mccormick(h, b) = (16h / b)^2 / (1 + (16h / b)^2)                         # Wieselsberger/McCormick induced-drag factor
phi_hoerner(h, b) = (33 * (h / b)^1.5) / (1 + 33 * (h / b)^1.5)               # fit that matches our lattice better at h/b<0.2
a_w_ge(h_ac; phi=phi_mccormick) = (a0 = 2pi; a0 / (1 + phi(h_ac, SPAN) * (a0 / A_W_FREE - 1)))

# downwash at the tail per unit wing C_L from an equivalent horseshoe (span chosen so w at the wing centre = CL V/(pi AR)), with images
function dw_per_cl(h_te; ground=true, alpha_deg=6.0)
    s = SPAN / (2 * sqrt(2.0)); zw = h_te + 0.75 * MAC * sin(alpha_deg * D2R); xw = XAC_W
    a = alpha_deg * D2R
    xt, zt = rotxz(XAC_T, TZ, XTE_MAC, 0.0, a); zt = zt + h_te
    Γ = SREF / (4 * s)                  # per unit CL, V=1: L = rho V Γ (2s)
    u = 0.0; v = 0.0; w = 0.0
    for g in (ground ? (1, -1) : (1,))
        z(zz) = g * zz
        for (A, B) in (((xw, -s, z(zw)), (xw, s, z(zw))), ((xw + LWAKE, -s, z(zw)), (xw, -s, z(zw))), ((xw, s, z(zw)), (xw + LWAKE, s, z(zw))))
            r = segvel(xt, 0.0, zt, A[1], A[2], A[3], B[1], B[2], B[3]); w += g * Γ * r[3]
        end
    end
    return -w        # downwash positive
end
function datcom_eps_alpha()
    A = AR_W; lam = CT / CR
    KA = 1 / A - 1 / (1 + A^1.7); Kl = (10 - 3lam) / 7
    ht = TZ - 0.0; lH = LT
    KH = (1 - ht / SPAN) / (2lH / SPAN)^(1 / 3)
    cs = cos(half_sweep(TANLE, AR_W, lam) * D2R * 0 + atan(TANLE - (4 * 0.25 / AR_W) * ((1 - lam) / (1 + lam))))
    return 4.44 * (KA * Kl * KH * sqrt(cs))^1.19
end

"""Analytic neutral point (x, m) at TE height h_te: lifting-line slopes with Wieselsberger-type ground factor, horseshoe downwash at the tail."""
function analytic_np(h_te; ground=true, phi=phi_mccormick, hull=true, alpha_deg=6.0)
    hac = h_te + 0.75 * MAC * sin(alpha_deg * D2R)
    aw = ground ? a_w_ge(hac; phi=phi) : A_W_FREE
    # tail: lift slope (tail is far from the ground), downwash gradient from the horseshoe model
    eps = dw_per_cl(h_te; ground=ground, alpha_deg=alpha_deg) * aw
    at = ETA_T * A_T_FREE * ST / SREF
    num = aw * XAC_W + at * (1 - eps) * XAC_T
    den = aw + at * (1 - eps)
    xnp = num / den
    if hull; xnp -= CMA_HULL / den * MAC; end
    return (x=xnp, aw=aw, eps=eps, at=at, den=den)
end
