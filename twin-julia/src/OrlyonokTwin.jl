"""
OrlyonokTwin - longitudinal 3-DOF digital-twin seed for the 1:30 A-90 Orlyonok model.

Plain ModelingToolkit (v11), acausal mechanical port + causal signal blocks, laid out
so each @mtkmodel maps 1:1 onto a Dyad `component` (see README "Dyad porting").

Axes and units (SI): earth x forward along track, z = CG height above MEAN water (up +).
Body axes: x_b forward along wing chord, z_b UP (note: not the aero-standard z-down).
theta = pitch (nose-up +), u,w = body-axis velocities, q = pitch rate (nose-up +).
Elevator delta_e: trailing-edge DOWN positive (CL_de > 0, Cm_de < 0).
Heights in the aero tables are trailing-edge clearance / MAC (lowest TE point, tip TE).
"""
module OrlyonokTwin

using ModelingToolkit, SciCompDSL, OrdinaryDiffEq, CSV, DataFrames, DataInterpolations
using ModelingToolkit: t_nounits as t, D_nounits as D
using ModelingToolkitStandardLibrary.Blocks: RealInput, RealOutput

export load_tables!, ge_lookup, BodyPort, RigidBody, Gravity, GEAero, Thrust, Elevator,
       HeightHold, Orlyonok, build_model, CONST, set_replay!, replay_in, wave_eta, gust_w

# ----------------------------------------------------------------------------------
# Geometry / constants (from ../analysis/ge-vlm/geometry.py; see README for sources)
# ----------------------------------------------------------------------------------
const CONST = (
    MAC = 0.32716,     # m, wing mean aerodynamic chord
    S = 0.33844,       # m^2, wing reference area
    xle_mac = 0.0654,  # m, MAC LE aft of root LE
    x_te_tip = 0.4001, # m, tip TE aft of root LE (lowest TE point when pitched up)
    rho = 1.225, g = 9.81,
)

# ----------------------------------------------------------------------------------
# GE tables: CL, CDi, Cm(about MAC LE) on (log h, alpha) grid per configuration
# ----------------------------------------------------------------------------------
struct GETable
    logh::Vector{Float64}; alpha::Vector{Float64}   # alpha in rad
    CL::Matrix{Float64}; CDi::Matrix{Float64}; Cm::Matrix{Float64}
end
const TABLES = Dict{Int,GETable}()
const CFGID = Dict("W" => 1, "WT" => 2, "WEPT" => 3)

function load_tables!(path = joinpath(@__DIR__, "..", "data", "ge_tables.csv"))
    df = CSV.read(path, DataFrame)
    for (name, id) in CFGID
        d = df[df.cfg .== name, :]
        hs = sort(unique(d.h)); as = sort(unique(d.alpha_deg))
        M(col) = [d[(d.h .== h) .& (d.alpha_deg .== a), col][1] for h in hs, a in as]
        TABLES[id] = GETable(log.(hs), deg2rad.(as), M(:CL), M(:CDi), M(:Cm_le))
    end
    return TABLES
end

@inline function _bilin(T::GETable, A::Matrix{Float64}, lh, a)
    lh = clamp(lh, T.logh[1], T.logh[end]); a = clamp(a, T.alpha[1], T.alpha[end])
    i = clamp(searchsortedlast(T.logh, lh), 1, length(T.logh) - 1)
    j = clamp(searchsortedlast(T.alpha, a), 1, length(T.alpha) - 1)
    fx = (lh - T.logh[i]) / (T.logh[i+1] - T.logh[i]); fy = (a - T.alpha[j]) / (T.alpha[j+1] - T.alpha[j])
    (1 - fx) * (1 - fy) * A[i, j] + fx * (1 - fy) * A[i+1, j] + (1 - fx) * fy * A[i, j+1] + fx * fy * A[i+1, j+1]
end

"""ge_lookup(cfg, k, hbar, alpha, kge): k = 1 CL, 2 CDi, 3 Cm_LE. hbar = h_TE/MAC, alpha in rad.
kge scales the ground-effect increment over free air (1 = VLM as computed)."""
function ge_lookup(cfg, k, hbar, alpha, kge)
    T = TABLES[round(Int, cfg)]
    A = k == 1 ? T.CL : (k == 2 ? T.CDi : T.Cm)
    lh = log(max(hbar, 1e-3))
    v_ge = _bilin(T, A, lh, alpha); v_free = _bilin(T, A, T.logh[end], alpha)
    v_free + kge * (v_ge - v_free)
end
@register_symbolic ge_lookup(cfg, k, hbar, alpha, kge)

# ---- exogenous inputs: replayed log signals, wave surface, vertical gust ----------
const REPLAY = Ref{Any}(nothing)
"""set_replay!(t, elevator, throttle): logged inputs for open-loop replay."""
set_replay!(tt, de, thr) = (REPLAY[] = (LinearInterpolation(de, tt; extrapolation = ExtrapolationType.Constant),
                                        LinearInterpolation(thr, tt; extrapolation = ExtrapolationType.Constant)); nothing)
replay_in(k, tt) = REPLAY[] === nothing ? 0.0 : REPLAY[][round(Int, k)](tt)
@register_symbolic replay_in(k, tt)

"wave surface elevation [m] at track position x (standing sinusoid, crest-to-trough 2A)"
wave_eta(x, A, L) = A * sin(2pi * x / L)
"1-cosine vertical gust (earth-up +) [m/s]"
gust_w(tt, A, t0, T) = (tt >= t0) & (tt <= t0 + T) ? A / 2 * (1 - cos(2pi * (tt - t0) / T)) : 0.0
@register_symbolic gust_w(tt, A, t0, T)

# ----------------------------------------------------------------------------------
# Acausal connector: rigid-body state as potentials, body-axis loads as flows
# ----------------------------------------------------------------------------------
@connector BodyPort begin      # same shape as a planar-mechanics Frame: (x, z, phi; fx, fz, tau)
    x(t); z(t); theta(t)
    Fx(t), [connect = Flow]; Fz(t), [connect = Flow]; My(t), [connect = Flow]
end
# body-axis velocities seen through a port (x fwd, z up)
_u(p) = D(p.x) * cos(p.theta) + D(p.z) * sin(p.theta)
_w(p) = -D(p.x) * sin(p.theta) + D(p.z) * cos(p.theta)
_q(p) = D(p.theta)

"Rigid body, longitudinal 3-DOF, body axes x fwd / z up. Loads arrive through the port flows."
@mtkmodel RigidBody begin
    @parameters begin
        m = 3.161        # kg, rev 2.1 core all-up (cad/cad_out_rev2/mass_estimate.md)
        Iyy = 0.49       # kg m^2 (k_y = 0.39 m; cad/src/rev2/inertia2.py, mesh inertia of the printed parts + point masses)
    end
    @components begin
        port = BodyPort()
    end
    @variables begin
        x(t) = 0.0; z(t) = 0.05; theta(t) = 0.0; u(t) = 15.0; w(t) = 0.0; q(t) = 0.0
    end
    @equations begin
        port.x ~ x; port.z ~ z; port.theta ~ theta
        D(x) ~ u * cos(theta) - w * sin(theta)
        D(z) ~ u * sin(theta) + w * cos(theta)
        D(theta) ~ q
        m * D(u) ~ port.Fx + m * q * w
        m * D(w) ~ port.Fz - m * q * u
        Iyy * D(q) ~ port.My
    end
end

@mtkmodel Gravity begin
    @parameters begin
        m = 3.161; g = 9.81
    end
    @components begin
        port = BodyPort()
    end
    @equations begin   # flow convention: port flow = minus the load applied to the body
        port.Fx ~ m * g * sin(port.theta)
        port.Fz ~ m * g * cos(port.theta)
        port.My ~ 0
    end
end

"Quasi-steady ground-effect aerodynamics from VLM tables + parasite drag + tail damping + elevator."
@mtkmodel GEAero begin
    @parameters begin
        cfg = 2               # 1 = wing alone, 2 = wing + T-tail, 3 = wing + floats(gap .025c) + T-tail
        kge = 1.0             # GE increment scale (refit parameter)
        Cx0 = 0.043           # parasite drag: rev 1 build-up 0.037 + larger T-tail/nacelle 0.0017 + wand 0.2 N (0.0043 at 15 m/s)
        S = 0.33844; c = 0.32716; rho = 1.225
        X_cg = 0.520          # CG aft of MAC LE [MAC] (rev 2.1: x_cg 843.6 mm, MAC LE 673.4 mm, MAC 327.2 mm)
        d_te = 0.1645         # m, tip TE (x 1008 mm) aft of CG (843.6 mm) (=> h_TE = z - d_te sin(theta))
        Cmq = -23.2           # per rad of q c/(2V): rev 2 tail: a_t 3.74 (Helmbold AR 5.7), S_t 0.1347 m^2, V_H 1.11, arm 0.913 m
        CLde = 0.744; Cmde = -1.88   # per rad elevator (tau 0.5 on tail; arm tail AC - CG = 0.824 m = 2.52 MAC)
        gA = 0.0; gt0 = 1.0; gT = 0.5   # vertical gust amplitude [m/s], start [s], duration [s]
        wave_aero = 0.0; wA = 0.0; wL = 2.0   # aero sees the wave surface (0/1), wave amp [m], length [m]
        par_on = 0.0; KPARh = 1.41; Tpar = 0.0  # optional EDF-assist: lift = KPARh*Tpar/hbar (Table 8.1, df/h=0.2)
    end
    @components begin
        port = BodyPort()
        de = RealInput()       # elevator [rad]
    end
    @variables begin
        wg(t); ua(t); wa(t); V(t); alpha(t); h_te(t); hbar(t); qbar(t)
        CL(t); CD(t); Cm(t); L(t); Dr(t)
    end
    @equations begin
        wg ~ gust_w(t, gA, gt0, gT)
        ua ~ _u(port) - wg * sin(port.theta)
        wa ~ _w(port) - wg * cos(port.theta)
        V ~ sqrt(ua^2 + wa^2)
        alpha ~ atan(-wa, ua)
        h_te ~ port.z - d_te * sin(port.theta) - wave_aero * wA * sin(2pi * port.x / wL)
        hbar ~ h_te / c
        qbar ~ 0.5 * rho * V^2
        CL ~ ge_lookup(cfg, 1, hbar, alpha, kge) + CLde * de.u
        CD ~ Cx0 + ge_lookup(cfg, 2, hbar, alpha, kge)
        Cm ~ ge_lookup(cfg, 3, hbar, alpha, kge) + X_cg * ge_lookup(cfg, 1, hbar, alpha, kge) +
             Cmq * _q(port) * c / (2V) + Cmde * de.u
        L ~ qbar * S * CL + par_on * KPARh * Tpar / max(hbar, 0.03)
        Dr ~ qbar * S * CD
        # lift normal to the relative wind, drag along it; port flow = -applied load
        port.Fx ~ -(-Dr * ua / V - L * wa / V)
        port.Fz ~ -(-Dr * wa / V + L * ua / V)
        port.My ~ -(qbar * S * c * Cm)
    end
end

"Propeller/EDF thrust along body x through the CG, first-order spool lag."
@mtkmodel Thrust begin
    @parameters begin
        Tmax = 12.0    # N (3 kg model; cruise needs ~2.5 N)
        tau = 0.15     # s
        dz = 0.301     # m, tail-nacelle thrust line above the CG (axis z 0.415 m, CG z 0.114 m): thrust makes a nose-down moment
    end
    @components begin
        port = BodyPort()
        thr = RealInput()   # throttle 0..1
    end
    @variables begin
        T(t) = 2.5
    end
    @equations begin
        tau * D(T) ~ Tmax * thr.u - T
        port.Fx ~ -T; port.Fz ~ 0; port.My ~ T * dz   # flow = minus load; load = -T dz (nose down)
    end
end

"Elevator servo, first-order lag, deflection limit applied in the controller."
@mtkmodel Elevator begin
    @parameters begin
        tau = 0.04
    end
    @components begin
        cmd = RealInput(); out = RealOutput()
    end
    @variables begin
        de(t) = 0.0
    end
    @equations begin
        tau * D(de) ~ cmd.u - de
        out.u ~ de
    end
end

"""
ArduPilot-style height hold: height PID -> pitch target (limited), pitch PD(+I) -> elevator,
airspeed PI -> throttle, plus the binding feed-forward (trim height rises Kff = 0.014 m per m/s
of extra speed, ge-vlm eq. 11.69), applied by lowering the effective height target.
openloop = 1 replays logged elevator/throttle instead (digital-twin replay).
"""
@mtkmodel HeightHold begin
    @parameters begin
        h_cmd0 = 0.050; h_step = 0.0; t_step = 1.0     # m, target TE height and a step
        V_ref = 15.0
        Kp_h = 1.0; Ki_h = 0.3; Kd_h = 0.1             # rad/m, rad/(m s), rad/(m/s)  (tuned: see tune_gains)
        Kp_th = 0.2; Ki_th = 0.3; Kd_th = 1.2          # elevator rad per rad pitch error, per rad s, per rad/s
        Kp_v = 0.25; Ki_v = 0.15                        # throttle per m/s
        Kff = 0.014                                     # m per m/s (binding feed-forward)
        th_trim = 0.08; de_trim = 0.0; thr_trim = 0.2
        th_lim = 0.14; de_lim = 0.35
        sensor_wave = 0.0; wA = 0.0; wL = 2.0           # rangefinder sees the wave surface
        d_te = 0.1645
        openloop = 0.0
    end
    @components begin
        body = BodyPort()          # measurement tap (no loads)
        de_cmd = RealOutput(); thr_cmd = RealOutput()
        Vmeas = RealInput()        # airspeed from the aero block (pitot)
    end
    @variables begin
        h_meas(t); h_tgt(t); e_h(t); th_cmd(t); hdot(t)
        Ih(t) = 0.0; Ith(t) = 0.0; Iv(t) = 0.0
    end
    @equations begin
        body.Fx ~ 0; body.Fz ~ 0; body.My ~ 0
        h_meas ~ body.z - d_te * sin(body.theta) - sensor_wave * wA * sin(2pi * body.x / wL)
        hdot ~ D(body.z)    # (EKF vertical speed in reality)
        h_tgt ~ h_cmd0 + ifelse(t > t_step, h_step, 0.0) - Kff * (Vmeas.u - V_ref)
        e_h ~ h_tgt - h_meas
        D(Ih) ~ e_h
        th_cmd ~ max(min(th_trim + Kp_h * e_h + Ki_h * Ih - Kd_h * hdot, th_trim + th_lim), th_trim - th_lim)
        D(Ith) ~ th_cmd - body.theta
        de_cmd.u ~ (1 - openloop) * max(min(de_trim - (Kp_th * (th_cmd - body.theta) + Ki_th * Ith - Kd_th * D(body.theta)), de_lim), -de_lim) +
                   openloop * replay_in(1, t)
        D(Iv) ~ V_ref - Vmeas.u
        thr_cmd.u ~ (1 - openloop) * max(min(thr_trim + Kp_v * (V_ref - Vmeas.u) + Ki_v * Iv, 1.0), 0.0) +
                    openloop * replay_in(2, t)
    end
end

"Assembled aircraft: body + gravity + GE aero + thrust + elevator servo + height-hold."
@mtkmodel Orlyonok begin
    @components begin
        body = RigidBody()
        grav = Gravity()
        aero = GEAero()
        prop = Thrust()
        elev = Elevator()
        ctrl = HeightHold()
    end
    @equations begin
        connect(body.port, grav.port, aero.port, prop.port, ctrl.body)
        connect(ctrl.de_cmd, elev.cmd)
        connect(elev.out, aero.de)
        connect(ctrl.thr_cmd, prop.thr)
        ctrl.Vmeas.u ~ aero.V
    end
end

function build_model()
    isempty(TABLES) && load_tables!()
    @named plane = Orlyonok()
    sys = mtkcompile(plane)
    return plane, sys
end

end # module
