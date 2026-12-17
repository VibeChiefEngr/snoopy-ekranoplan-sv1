# T8: Dyad physical-system sync + worst-case servo / BEC / propulsion / battery / endurance check (2026-12-12). PRIVATE.
# Physical side mirrors the Dyad library SnoopySystems (dyad/t8_power/snoopy_t8_power.dyad + snoopy_propulsion*.dyad +
# snoopy_actuators.dyad, compiled on build host A by tools/dyad_t8_check.sh). This file is the quasi-static Julia twin of
# those equations, driven by the REAL closed-loop traces of this run (T2 takeoff, figure-8 mission, T4 30 deg pop-up,
# T5 gusts/waves, T6b flare). Plain Julia stdlib only, deterministic. SI units inside; reported in A, V, deg/s, min.
#
# Hardware of record (datasheets / BOM files, tags as in the Dyad library):
#   pack (NOMINAL) CNHL Black Ver.2.0 3S 1300 mAh 130C, 113 g        electrical/v6.4 E01, control_tuned.toml batt_cells = 3
#   pack (ALT)     CNHL 4S 3300 mAh 40C, ~345 g                     cad/bom/hardware_bom_rev2.csv hw34 (legacy rev-2.1 1:30 airframe)
#   ESC            ARK 4IN1 Rev 3.1: 50 A cont / 75 A burst per ch (airflow), 25-30 A little airflow   E04 / refs/esc_hw.md
#   tail pusher    single tail motor + prop, ESC current limit 23 A (Dyad SnoopyTailDrive)
#   bow EDFs       2x AEO-XF3011B + M1306-8000KV: 15.2 A @ 11.1 V, 17.6 A @ 12.6 V (2S/3S unit)   E16
#   servos         4x EMAX ES08MA II: 1.6 kgf.cm / 0.12 s/60 @ 4.8 V, 2.0 kgf.cm / 0.10 s/60 @ 6 V, stall 0.7 A [ASSUMED]  E12-E15
#   servo BEC      Pololu D24V50F5, 5 V, 5 A typ continuous                                      E08
const T8_RHO = 1.225
# ---------------------------------------------------------------- parameters (identical to the Dyad components)
const OCV_SOC = [0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
const OCV_TBL = [3.30, 3.55, 3.65, 3.73, 3.75, 3.83, 3.87, 3.92, 3.97, 4.03, 4.10, 4.15]
Base.@kwdef struct T8Pack; name::String; n::Int; Q_As::Float64; C_rating::Float64; m_kg::Float64; R_int::Float64; R_lead::Float64; cp::Float64 = 1000.0 end
const PACK3S = T8Pack(name="CNHL Black Ver.2.0 3S 1300 mAh 130C", n=3, Q_As=4680.0, C_rating=130.0, m_kg=0.113, R_int=0.018, R_lead=0.005)
const PACK4S = T8Pack(name="CNHL 4S 3300 mAh 40C (hw34)", n=4, Q_As=11880.0, C_rating=40.0, m_kg=0.345, R_int=0.020, R_lead=0.005)
const ESC_KSW = 1.0 * (1 / 0.95 - 1)            # SnoopyEscT8: d_max 1, R_on 0, eta_nom 0.95  -> k_sw
const ESC_IEPS = 0.01
const TAILM = (Ke=1 / 178.02, Kt=1 / 178.02, R=0.074, I0=1.2, ws=10.0, Ilim=23.0, Imax=42.0)  # SnoopyTailMotor + ESC current limit (23.0 = limit compiled into the Dyad T8 bench; the live limit is ILIM[], below)
const PTAIL = (D=0.2032, J=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
              Ct=0.92 .* [0.1135, 0.1029, 0.0893, 0.0728, 0.0534, 0.0321, 0.0099, -0.0123, -0.0345, -0.0567],
              Cp=[0.0428, 0.0433, 0.0422, 0.0391, 0.0335, 0.0255, 0.0153, 0.0051, -0.0051, -0.0153], neps=1.0)
const EDFP = (V=[0.0, 7.4, 8.4, 11.1, 12.6], I=[0.0, 8.1, 9.7, 15.2, 17.6], T=[0.0, 0.83356525, 1.01008495, 1.93191005, 2.06920315],
              A=7.07e-4, tau=0.15, Rl=0.0105, Vmax=12.6)
const ILIM = Ref(parse(Float64, get(ENV, "SNOOPY_T8_ILIM", "23.0")))   # live tail current limit [A]
const BEC = (eta=0.88, Vc=0.5, P_av=4.7, Ilim=5.0)
const SERVO = let Va = 4.8, Vb = 6.0, Vs = 5.0, ts = 0.1569064 + (Vs - Va) / (Vb - Va) * (0.196133 - 0.1569064), t60 = 0.12 + (Vs - Va) / (Vb - Va) * (0.10 - 0.12)
    (tau_s=ts, w_nl=pi / 3 / t60, b=ts / (pi / 3 / t60), I_typ=0.2, I_stall=0.7, I_idle=0.006, J=1.1e-4, slew_dps=269.2)
end
# control channels (SnoopyElevatorE1bLive / SnoopyRudderLive / SnoopyAileronS274Live / SnoopyFlapS274Live)
const CH_ALPHA, CH_DELTA, ETA_LINK = -0.45, -0.90, 0.85
const CHAN = Dict(
    "elevator" => (c=0.0394, S=2 * 0.37449 * 0.0394, Js=2 * 0.0123 * 0.0394^2 / 3, law=:parallel, ra=0.0070, rh=0.013),
    "rudder"   => (c=0.0653, S=0.1485 * 0.0653, Js=0.0098 * 0.0653^2 / 3, law=:linear, ra=0.012, rh=0.013),
    "aileron"  => (c=0.03795, S=2 * 0.246 * 0.03795, Js=2 * 0.0089 * 0.03795^2 / 3, law=:table, ra=0.0, rh=0.0),
    "flap"     => (c=0.03795, S=2 * 0.12525 * 0.03795, Js=2 * 0.0059 * 0.03795^2 / 3, law=:linear, ra=0.013, rh=0.013))
const AIL_SERVO = [-40.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0, 40.0]
const AIL_DA = [-31.08, -23.52, -15.67, -7.78, 0.0, 7.575, 14.875, 21.84, 28.405]

# linear interpolation with linear extrapolation at both ends (snoopy_interp1)
function t8_interp(x, xs, ys)
    n = length(xs); i = x <= xs[1] ? 1 : x >= xs[n] ? n - 1 : searchsortedlast(xs, x)
    i = clamp(i, 1, n - 1); ys[i] + (ys[i+1] - ys[i]) * (x - xs[i]) / (xs[i+1] - xs[i])
end
ocv(P::T8Pack, soc) = P.n * t8_interp(clamp(soc, 0.0, 1.0), OCV_SOC, OCV_TBL)
esc_in(d, iout) = d * iout + ESC_KSW * sqrt(iout^2 + ESC_IEPS^2)

# ---------------------------------------------------------------- tail drive (motor + prop), quasi-static
function prop_TQ(w, V)
    n = w / (2pi); J = V / (sqrt(n^2 + PTAIL.neps^2) * PTAIL.D)
    T = t8_interp(J, PTAIL.J, PTAIL.Ct) * T8_RHO * n * abs(n) * PTAIL.D^4
    Q = t8_interp(J, PTAIL.J, PTAIL.Cp) * T8_RHO * n * abs(n) * PTAIL.D^5 / (2pi)
    T, Q
end
"Motor equilibrium at duty d on bus v: d v = R i + Ke w, Kt (i - I0 tanh(w/ws)) = Q(w). Returns (w, i)."
function tail_eq_duty(d, v, V)
    d <= 1e-4 && return (0.0, 0.0)
    f(w) = (Q = prop_TQ(w, V)[2]; i = Q / TAILM.Kt + TAILM.I0 * tanh(w / TAILM.ws); d * v - TAILM.R * i - TAILM.Ke * w)
    lo, hi = 0.0, d * v / TAILM.Ke
    for _ in 1:60; m = 0.5(lo + hi); f(m) > 0 ? (lo = m) : (hi = m) end
    w = 0.5(lo + hi); (w, prop_TQ(w, V)[2] / TAILM.Kt + TAILM.I0 * tanh(w / TAILM.ws))
end
"Tail drive at throttle thr (ESC current limit as a duty reduction, SnoopyTailDriveT8). Returns (T, i_motor, i_batt, rpm, d)."
function tail_thr(thr, v, V)
    d = clamp(thr, 0.0, 1.0); w, i = tail_eq_duty(d, v, V)
    if i > ILIM[]                                  # solve the speed where i = I_lim, then the duty that gives it
        g(w) = prop_TQ(w, V)[2] / TAILM.Kt + TAILM.I0 * tanh(w / TAILM.ws) - ILIM[]
        lo, hi = 0.0, w
        for _ in 1:60; m = 0.5(lo + hi); g(m) < 0 ? (lo = m) : (hi = m) end
        w = 0.5(lo + hi); i = ILIM[]; d = (TAILM.Ke * w + TAILM.R * i) / v
    end
    (prop_TQ(w, V)[1], i, esc_in(d, i), w * 30 / pi, d)
end
"Tail drive operating point for a thrust demand, independent of the bus: speed where T(w) = T_req (capped at the ESC-firmware
current-limit speed). Returns (T, i_motor, u_motor, rpm, deficit); the ESC duty is then u/v on bus v."
function tail_need(Treq, V)
    Treq <= 1e-3 && return (0.0, 0.0, 0.0, 0.0, 0.0)
    imot(w) = prop_TQ(w, V)[2] / TAILM.Kt + TAILM.I0 * tanh(w / TAILM.ws)
    lo, hi = 0.0, 3500.0
    for _ in 1:50; m = 0.5(lo + hi); imot(m) < ILIM[] ? (lo = m) : (hi = m) end
    wl = 0.5(lo + hi); Tl = prop_TQ(wl, V)[1]
    if Tl <= Treq
        w = wl; def = Treq - Tl
    else
        lo, hi = 0.0, wl
        for _ in 1:50; m = 0.5(lo + hi); prop_TQ(m, V)[1] < Treq ? (lo = m) : (hi = m) end
        w = 0.5(lo + hi); def = 0.0
    end
    i = imot(w); (prop_TQ(w, V)[1], i, TAILM.R * i + TAILM.Ke * w, w * 30 / pi, def)
end
"Tail drive delivering thrust T_req on bus v. Returns (T, i_m, i_b, rpm, d, deficit)."
function tail_T(Treq, v, V; need=tail_need(Treq, V))
    need[2] == 0.0 && return (0.0, 0.0, 0.0, 0.0, 0.0, need[5])
    d = need[3] / v
    if d > 1.0                                       # bus too low for this speed: full duty, report the shortfall
        f = tail_thr(1.0, v, V); return (f..., max(need[5], Treq - f[1]))
    end
    (need[1], need[2], esc_in(d, need[2]), need[4], d, need[5])
end
# ---------------------------------------------------------------- EDF (SnoopyEDF datasheet points), per fan
edf_I(x) = max(0.0, t8_interp(x, EDFP.V, EDFP.I))
function edf_T(x, V)
    T0 = max(0.0, t8_interp(x, EDFP.V, EDFP.T)); T0 - V * sqrt(T8_RHO * EDFP.A * (T0 + 1e-4))
end
"Steady EDF motor voltage at duty d on bus v (x = d v - R_lead i(x))."
function edf_x_ss(d, v)
    x = d * v
    for _ in 1:30; x = d * v - EDFP.Rl * edf_I(x) end
    x
end
# ---------------------------------------------------------------- bus solve
bec_I(v, Pservo) = (Pin = (BEC.P_av + Pservo) / BEC.eta; Pin * v / (v^2 + BEC.Vc^2))
"Solve the battery terminal voltage v for a load function I(v) (bisection on n OCV - R I(v) - v = 0)."
function bus_solve(P::T8Pack, soc, Iload)
    E = ocv(P, soc); R = P.R_int + P.R_lead; lo, hi = 0.3E, E
    for _ in 1:50; m = 0.5(lo + hi); (E - R * Iload(m) - m) > 0 ? (lo = m) : (hi = m) end
    v = 0.5(lo + hi); (v, Iload(v))
end

# ---------------------------------------------------------------- servo channels (quasi-static SnoopyServo law)
"Servo-shaft angle (rad) for a surface deflection delta (rad) per linkage, and d(delta)/d(theta)."
function servo_map(ch, delta)
    c = CHAN[ch]
    if c.law == :parallel
        s = clamp(c.rh / c.ra * sin(delta), -0.999, 0.999); th = asin(s)
        return th, (c.ra * cos(th)) / (c.rh * cos(delta))
    elseif c.law == :linear
        k = c.ra / c.rh; return delta / k, k
    else
        dd = rad2deg(delta); thd = t8_interp(dd, AIL_DA, AIL_SERVO); h = 0.5
        k = (t8_interp(thd + h, AIL_SERVO, AIL_DA) - t8_interp(thd - h, AIL_SERVO, AIL_DA)) / (2h)
        return deg2rad(thd), k
    end
end
"Per-channel servo time history: surface rate, servo shaft speed, required torque, supply current, margins."
function servo_channel(ch, t, delta_deg, V, aloc_deg)
    c = CHAN[ch]; n = length(t); S = SERVO
    dl = deg2rad.(delta_deg); th = similar(dl); k = similar(dl)
    for i in 1:n; th[i], k[i] = servo_map(ch, dl[i]) end
    dt(i) = max(t[min(i + 1, n)] - t[max(i - 1, 1)], 1e-6)
    rate = [(dl[min(i + 1, n)] - dl[max(i - 1, 1)]) / dt(i) for i in 1:n]             # surface rate rad/s
    w = [(th[min(i + 1, n)] - th[max(i - 1, 1)]) / dt(i) for i in 1:n]                 # servo shaft rad/s
    acc = [(w[min(i + 1, n)] - w[max(i - 1, 1)]) / dt(i) for i in 1:n]
    I = zeros(n); tau = zeros(n); dsat = zeros(n); spd_margin = fill(Inf, n)
    for i in 1:n
        q = 0.5 * T8_RHO * V[i]^2
        H = q * c.S * c.c * (CH_ALPHA * deg2rad(aloc_deg[i]) + CH_DELTA * dl[i])          # hinge moment on the surface(s)
        tau_load = -H * k[i] / ETA_LINK                                                  # torque the servo must supply
        tau[i] = tau_load + (S.J + c.Js * k[i]^2) * acc[i]
        d = (tau[i] + S.b * w[i]) / S.tau_s; dsat[i] = abs(d)
        dcl = clamp(d, -1.0, 1.0); taum = S.tau_s * dcl - S.b * w[i]
        Im = S.I_typ * abs(w[i]) / S.w_nl + S.I_stall * abs(taum) / S.tau_s
        I[i] = S.I_idle + abs(dcl) * Im
        abs(w[i]) > 0.2 * S.w_nl && (spd_margin[i] = S.w_nl * max(0.0, 1 - abs(tau[i]) / S.tau_s) / abs(w[i]))
    end
    (rate_dps=rad2deg.(rate), w_dps=rad2deg.(w), tau=tau, I=I, dsat=dsat, spd_margin=spd_margin, delta_deg=delta_deg)
end

# ---------------------------------------------------------------- trace loading
function t8_csv(path)
    lines = readlines(path); h = split(lines[1], ',')
    cols = Dict(String(k) => Float64[] for k in h)
    for ln in lines[2:end]
        f = split(ln, ','); length(f) == length(h) || continue
        for (j, k) in enumerate(h); v = tryparse(Float64, f[j]); push!(cols[String(k)], v === nothing ? NaN : v) end
    end
    cols
end
"One airborne/water 6-DOF segment -> profile arrays (tail thrust demand from the plant's own thrust table)."
function t8_seg6(Vh, path, tag; cut_power_off=false)
    d = t8_csv(path); n = length(d["t"])
    if cut_power_off                          # repeated cycles stop at the power cut (the flare/water run-out is flown once, by T6b)
        j = findfirst(i -> d["t"][i] > 5.0 && d["thr"][i] < 1e-3, 1:n); j === nothing || (n = j - 1; for k in keys(d); d[k] = d[k][1:n] end)
    end
    (tag=tag, t=d["t"] .- d["t"][1], V=d["V"], Treq=(haskey(d, "T_tail") ? d["T_tail"] : [thrust(Vh, d["V"][i], d["thr"][i]) for i in 1:n]), edf_u=zeros(n), takeoff=false,
     de=d["de_deg"], da=d["da_deg"], dr=d["dr_deg"], alpha=d["alpha_deg"], beta=d["beta_deg"], thr=d["thr"])
end
"Planar takeoff segment (T2): open tail throttle (full), bow EDFs at edf_u; servo load from the elevator only."
function t8_segT2(path, tag)
    d = t8_csv(path); n = length(d["t"])
    (tag=tag, t=d["t"] .- d["t"][1], V=d["V"], Treq=fill(NaN, n), edf_u=d["edf_u"], takeoff=true, de=d["de_deg"], da=zeros(n), dr=zeros(n),
     alpha=d["theta_deg"], beta=zeros(n), thr=ones(n), I_edf_plant=d["I_edf"])
end

# ---------------------------------------------------------------- run a profile through the power chain
"Simulate a list of segments on pack P from SOC0. tail_ref: per-sample 3S thrust to reproduce (4S identical-thrust runs)."
function t8_fly(P::T8Pack, segs, soc0; tail_ref=nothing, x_ref=nothing, record=true)
    soc = soc0; xedf = 0.0; E_heat = 0.0; E_out = 0.0; E_loss = 0.0; E_del = 0.0; tt = 0.0; k = 0; ILIM0_ = ILIM[]
    R = (t=Float64[], seg=String[], soc=Float64[], v=Float64[], vcell=Float64[], I=Float64[], It_m=Float64[], It_b=Float64[], Iedf=Float64[], Ibec=Float64[],
         Iserv=Float64[], Treq=Float64[], Ttail=Float64[], deficit=Float64[], Tedf=Float64[], xedf=Float64[], xedf_cmd=Float64[])
    for s in segs
        n = length(s.t); sv = s.servo
        for i in 1:n
            k += 1; dt = i < n ? s.t[i+1] - s.t[i] : (n > 1 ? s.t[n] - s.t[n-1] : 0.01)
            Ps = 5.0 * sv[i]; ue = clamp(s.edf_u[i], 0.0, 1.0); Vi = max(s.V[i], 0.0)
            # EDF: first-order spool on the motor voltage (tau 0.15 s); 4S runs reproduce the 3S motor voltage (same thrust)
            xcmd(v) = x_ref === nothing ? (ue > 0 ? edf_x_ss(ue, v) : 0.0) : x_ref[k]
            local tail_res
            fullthr = s.takeoff && tail_ref === nothing
            Tq = fullthr ? 0.0 : (tail_ref === nothing ? s.Treq[i] : tail_ref[k]); nd = fullthr ? nothing : tail_need(Tq, Vi)
            Iload = function (v)
                tail_res = fullthr ? (tail_thr(1.0, v, Vi)..., 0.0) : tail_T(Tq, v, Vi; need=nd)
                xd = xedf + (dt / (EDFP.tau + dt)) * (xcmd(v) - xedf)
                ie = edf_I(xd); de = v > 0 ? min(1.0, (xd + EDFP.Rl * ie) / v) : 0.0
                tail_res[3] + 2 * esc_in(de, ie) * (xd > 1e-3) + bec_I(v, Ps)
            end
            v, I = bus_solve(P, soc, Iload)
            xc = xcmd(v); xedf = xedf + (dt / (EDFP.tau + dt)) * (xc - xedf)
            ie = edf_I(xedf); ibec = bec_I(v, Ps)
            soc -= I * dt / P.Q_As
            E_heat += I^2 * P.R_int * dt; E_loss += I^2 * (P.R_int + P.R_lead) * dt; E_out += v * I * dt
            E_del += (ocv(P, soc) * I) * dt
            if record
                push!(R.t, tt); push!(R.seg, s.tag); push!(R.soc, soc); push!(R.v, v); push!(R.vcell, v / P.n); push!(R.I, I)
                push!(R.It_m, tail_res[2]); push!(R.It_b, tail_res[3]); push!(R.Iedf, ie); push!(R.Ibec, ibec); push!(R.Iserv, sv[i])
                push!(R.Treq, s.takeoff ? tail_res[1] : s.Treq[i]); push!(R.Ttail, tail_res[1]); push!(R.deficit, tail_res[6]); push!(R.Tedf, edf_T(xedf, Vi)); push!(R.xedf, xedf); push!(R.xedf_cmd, xc)
            end
            tt += dt
        end
    end
    ILIM[] = ILIM0_
    (R=R, soc=soc, t=tt, E_heat=E_heat, E_out=E_out, E_loss=E_loss, E_ocv=E_del)
end
"Attach the total servo current history to a segment (4 channels; flap held at 0 deg, retracted)."
function t8_servo!(seg)
    n = length(seg.t)
    ch = Dict("elevator" => servo_channel("elevator", seg.t, seg.de, seg.V, seg.alpha),
              "aileron" => servo_channel("aileron", seg.t, seg.da, seg.V, seg.alpha),
              "rudder" => servo_channel("rudder", seg.t, seg.dr, seg.V, seg.beta),
              "flap" => servo_channel("flap", seg.t, zeros(n), seg.V, seg.alpha))
    tot = [sum(ch[c].I[i] for c in keys(ch)) for i in 1:n]
    merge(seg, (servo=tot, ch=ch))
end
"Endurance: repeat cycle segments after the opening segments until SOC <= soc_end (cap 120 min). Returns (minutes, curve)."
function t8_endurance(P, opening, cycle, soc_end; tail_scale=nothing)
    soc = 1.0; t = 0.0; curve = Tuple{Float64,Float64,Float64}[]
    r = t8_fly(P, opening, soc; record=true); soc = r.soc; t = r.t
    for j in eachindex(r.R.t); j % 50 == 1 && push!(curve, (r.R.t[j] / 60, r.R.soc[j], r.R.vcell[j])) end
    tcyc = 0
    while soc > soc_end && t < 7200
        rc = t8_fly(P, cycle, soc; record=true); tcyc += 1
        for j in eachindex(rc.R.t)
            rc.R.soc[j] <= soc_end && (t += rc.R.t[j]; soc = rc.R.soc[j]; push!(curve, (t / 60, soc, rc.R.vcell[j])); return (t / 60, curve, tcyc))
            j % 50 == 1 && push!(curve, ((t + rc.R.t[j]) / 60, rc.R.soc[j], rc.R.vcell[j]))
        end
        t += rc.t; soc = rc.soc
    end
    (t / 60, curve, tcyc)
end
"Constant-load cruise endurance from SOC 1 to soc_end (1 s steps)."
function t8_cruise(P, Treq, V, Pservo, soc_end)
    soc = 1.0; t = 0.0; curve = Tuple{Float64,Float64,Float64}[]; Ifirst = NaN; tail1 = nothing
    while soc > soc_end && t < 7200
        local tr
        nd = tail_need(Treq, V)
        v, I = bus_solve(P, soc, vv -> (tr = tail_T(Treq, vv, V; need=nd); tr[3] + bec_I(vv, Pservo)))
        isnan(Ifirst) && (Ifirst = I; tail1 = tr)
        t % 10 == 0 && push!(curve, (t / 60, soc, v / P.n))
        soc -= I / P.Q_As; t += 1
    end
    push!(curve, (t / 60, soc, NaN))
    (t / 60, curve, Ifirst, tail1)
end

# ---------------------------------------------------------------- Dyad sync (compile status + parity vs the compiled bench)
function t8_dyad_sync()
    dd = joinpath(SUITE, "plant", "data", "dyad_t8")
    stp = joinpath(dd, "dyad_t8_status.json"); ptp = joinpath(dd, "dyad_t8_bench_points.csv")
    st = isfile(stp) ? parsejson(read(stp, String)) : Dict{String,Any}("compiled" => false, "note" => "no Dyad compile record (run tools/dyad_t8_check.sh on the Dyad seat build host A)")
    rows = Any[]; errmax = NaN; ILIM_live = ILIM[]
    if isfile(ptp)
        ILIM[] = TAILM.Ilim   # bench encodes 23 A
        d = t8_csv_str(ptp); errmax = 0.0
        for r in d
            P = r["pack"] == "4S" ? PACK4S : PACK3S
            thr_t, thr_e, V, soc, Ps = parse.(Float64, (r["thr_tail"], r["thr_edf"], r["V_mps"], r["SOC"], r["P_servo_W"]))
            local tr
            v, I = bus_solve(P, soc, vv -> (tr = tail_thr(thr_t, vv, V); xe = thr_e > 0 ? edf_x_ss(thr_e, vv) : 0.0; ie = edf_I(xe);
                                            de = min(1.0, (xe + EDFP.Rl * ie) / vv); tr[3] + 2 * esc_in(de, ie) * (xe > 1e-3) + bec_I(vv, Ps)))
            xe = thr_e > 0 ? edf_x_ss(thr_e, v) : 0.0
            jl = (V_bus=v, I_bat=I, T_tail=tr[1], I_tail=tr[2], I_edf=edf_I(xe))
            dy = (V_bus=parse(Float64, r["V_bus"]), I_bat=parse(Float64, r["I_bat"]), T_tail=parse(Float64, r["T_tail_N"]), I_tail=parse(Float64, r["I_tail_motor"]), I_edf=parse(Float64, r["I_edf_each"]))
            e = maximum(abs(getfield(jl, f) - getfield(dy, f)) / max(abs(getfield(dy, f)), f in (:I_edf, :T_tail, :I_tail) ? 1.0 : 1e-3) for f in fieldnames(typeof(jl)))
            errmax = max(errmax, 100e)
            push!(rows, Dict("pack" => r["pack"], "thr_tail" => thr_t, "thr_edf" => thr_e, "V" => V, "SOC" => soc, "dyad" => Dict(String(k) => v for (k, v) in pairs(dy)), "julia" => Dict(String(k) => v for (k, v) in pairs(jl)), "max_rel_err_pct" => 100e))
        end
    end
    ILIM[] = ILIM_live
    compiled = Bool(get(st, "compiled", false)) && Bool(get(st, "solved", false))
    (status=st, parity=rows, parity_err_pct=errmax, missing=compiled ? 0.0 : (isfile(stp) ? 2.0 : 1.0))
end
function t8_csv_str(path)
    lines = readlines(path); h = split(lines[1], ','); out = Dict{String,String}[]
    for ln in lines[2:end]; f = split(ln, ','); length(f) == length(h) && push!(out, Dict(String(h[j]) => String(f[j]) for j in eachindex(h))) end
    out
end

# ---------------------------------------------------------------- the test
function test_T8(Vh::Veh, vn, outdir)
    tr(f) = joinpath(outdir, "traces", "$(vn)_$(f).csv")
    has(f) = isfile(tr(f))
    # worst-case closed-loop profile pieces from this run
    to_nom = t8_servo!(t8_segT2(tr("T2_nom"), "T2 assisted takeoff (SOC 100 %)"))
    to_con = t8_servo!(t8_segT2(tr("T2_cons"), "T2 assisted hump (SOC 30 %, 7x5)"))
    air = Any[]
    has("mission_figure8") && push!(air, t8_servo!(t8_seg6(Vh, tr("mission_figure8"), "figure-8 mission (2x360 deg 30 deg pop-up turns)"; cut_power_off=true)))
    push!(air, t8_servo!(t8_seg6(Vh, tr("T4_tight"), "T4 30 deg pop-up turn")))
    for (f, lab) in (("T5_long_1.5_H4.0", "T5 +1.5 m/s long. gust"), ("T5_long_-1.5_H4.0", "T5 -1.5 m/s long. gust"), ("T5_vert_1.5_H0.5", "T5 +1.5 m/s vert. gust"),
                     ("T5_vert_-1.5_H0.5", "T5 -1.5 m/s vert. gust"), ("T5_waves_25mm_L1.5", "T5 25 mm waves"))
        has(f) && push!(air, t8_servo!(t8_seg6(Vh, tr(f), lab)))
    end
    flare = t8_servo!(t8_seg6(Vh, tr("T6b"), "T6b power-off flare"))
    turn = air[findfirst(s -> startswith(s.tag, "T4"), air)]
    allsegs = vcat([to_nom, to_con], air, [flare])
    # ---- servos: rates, saturation, currents (all channels, all segments)
    slew = SERVO.slew_dps; maxrate = 0.0; nsat = 0; ntot = 0; nsat_trav = 0; spdm = Inf; taupk = 0.0; Ipk = 0.0; Isq = 0.0; tsum = 0.0; dsat_pk = 0.0
    chmax = Dict{String,Float64}()
    for s in allsegs
        n = length(s.t); dt = n > 1 ? (s.t[end] - s.t[1]) / (n - 1) : 0.01
        for (c, h) in s.ch
            c == "flap" && continue
            m = maximum(abs.(h.rate_dps)); maxrate = max(maxrate, m); chmax[c] = max(get(chmax, c, 0.0), m)
            spdm = min(spdm, minimum(h.spd_margin)); taupk = max(taupk, maximum(abs.(h.tau))); dsat_pk = max(dsat_pk, maximum(h.dsat))
        end
        for i in 1:n
            ntot += 1
            any(abs(s.ch[c].rate_dps[i]) >= 0.98slew for c in ("elevator", "aileron", "rudder")) && (nsat += 1)
            any(abs(x[i]) >= 0.99 * 25.0 for x in (s.de, s.da, s.dr)) && (nsat_trav += 1)
        end
        Ipk = max(Ipk, maximum(s.servo)); Isq += sum(s.servo .^ 2) * dt; tsum += n * dt
    end
    Irms = sqrt(Isq / tsum); Istall_all = 4 * (SERVO.I_idle + SERVO.I_stall)
    # ---- power: hump sag at SOC 30 % (conservative chain), takeoff at SOC 100 %, 30 deg turn at 20 % SoC (end of sortie)
    res = Dict{String,Any}()
    for (P, tag) in ((PACK3S, "3S"), (PACK4S, "4S"))
        ref = t8_fly(PACK3S, [to_con], 0.30)                         # 3S defines the thrust/EDF-voltage profile flown
        hump = tag == "3S" ? ref : t8_fly(P, [to_con], 0.30; tail_ref=ref.R.Ttail, x_ref=ref.R.xedf_cmd)
        ref100 = t8_fly(PACK3S, [to_nom], 1.0)
        tko = tag == "3S" ? ref100 : t8_fly(P, [to_nom], 1.0; tail_ref=ref100.R.Ttail, x_ref=ref100.R.xedf_cmd)
        trn = t8_fly(P, [turn], 0.20)
        sortie = t8_fly(P, vcat(air, [flare]), 1.0)
        # endurance (nominal cruise at the frozen 110 mm / 14 m/s trim; worst case = takeoff + repeated aggressive cycle)
        # nominal trim = the steady first second of the T5 longitudinal-gust run (wings level, 110 mm / 14 m/s, before the gust)
        ms = air[findfirst(s -> startswith(s.tag, "T5 +1.5 m/s long"), air)]; idx = [i for i in eachindex(ms.t) if ms.t[i] <= 1.0]
        Tcr = sum(ms.Treq[idx]) / length(idx); Pserv_cr = 5.0 * sum(ms.servo[idx]) / length(idx)
        cr = t8_cruise(P, Tcr, CRUISE_V[], Pserv_cr, 0.20)
        opening = tag == "3S" ? [to_nom] : Any[]
        if tag == "4S"   # 4S: same takeoff thrust profile as 3S, then the cycle
            wc = let r0 = t8_fly(P, [to_nom], 1.0; tail_ref=ref100.R.Ttail, x_ref=ref100.R.xedf_cmd), soc = r0.soc, t = r0.t, curve = [(0.0, 1.0, r0.R.vcell[1])], ncyc = 0
                while soc > 0.20 && t < 7200
                    rc = t8_fly(P, air, soc); hit = findfirst(<=(0.20), rc.R.soc)
                    if hit !== nothing; t += rc.R.t[hit]; soc = rc.R.soc[hit]; push!(curve, (t / 60, soc, rc.R.vcell[hit])); break end
                    t += rc.t; soc = rc.soc; ncyc += 1; push!(curve, (t / 60, soc, minimum(rc.R.vcell)))
                end
                (t / 60, curve, ncyc)
            end
        else
            wc = t8_endurance(P, opening, air, 0.20)
        end
        ch_pk = max(maximum(hump.R.It_m), maximum(hump.R.Iedf), maximum(sortie.R.It_m), maximum(tko.R.It_m), maximum(tko.R.Iedf))
        Ipk_pack = max(maximum(hump.R.I), maximum(tko.R.I), maximum(sortie.R.I))
        dT = sortie.E_heat / (P.m_kg * P.cp)
        Ebal = abs(sortie.E_ocv - sortie.E_out - sortie.E_loss) / sortie.E_out * 100
        res[tag] = Dict("pack" => P.name, "cells" => P.n, "mass_g" => 1000P.m_kg,
            "hump_vcell_min" => minimum(hump.R.vcell), "hump_I_pack_peak_A" => maximum(hump.R.I), "hump_I_edf_each_peak_A" => maximum(hump.R.Iedf),
            "hump_I_tail_motor_peak_A" => maximum(hump.R.It_m), "hump_T_tail_peak_N" => maximum(hump.R.Ttail), "hump_T_edf_each_peak_N" => maximum(hump.R.Tedf),
            "takeoff100_vcell_min" => minimum(tko.R.vcell), "takeoff100_I_edf_each_peak_A" => maximum(tko.R.Iedf), "takeoff100_I_pack_peak_A" => maximum(tko.R.I),
            "turn30_soc20_vcell_min" => minimum(trn.R.vcell), "turn30_I_pack_peak_A" => maximum(trn.R.I), "turn30_I_tail_peak_A" => maximum(trn.R.It_m),
            "sortie_I_pack_peak_A" => maximum(sortie.R.I), "sortie_tail_deficit_N" => maximum(sortie.R.deficit), "esc_ch_peak_A" => ch_pk,
            "pack_peak_A" => Ipk_pack, "pack_peak_C" => Ipk_pack / (P.Q_As / 3600),
            "cruise_T_N" => Tcr, "cruise_throttle_6dof" => sum(ms.thr[idx]) / length(idx), "cruise_P_servo_W" => Pserv_cr, "cruise_I_pack_A" => cr[3], "cruise_I_tail_motor_A" => cr[4][2], "cruise_tail_throttle" => cr[4][5], "cruise_P_W" => cr[3] * ocv(P, 1.0),
            "endurance_nom_min" => cr[1], "endurance_wc_min" => wc[1], "wc_cycles" => wc[3], "sortie_cycle_s" => sortie.t, "sortie_cycle_mAh" => (1.0 - sortie.soc) * P.Q_As / 3.6,
            "pack_dT_K_per_cycle" => dT, "energy_balance_err_pct" => Ebal, "edf_overvolt_if_full_throttle" => P.n * 4.2 > EDFP.Vmax + 0.05,
            "curve_nom" => cr[2], "curve_wc" => wc[2])
        if tag == "3S"
            # worst-case trace for fig5 (takeoff at SOC 100 % then one aggressive cycle) + hump at SOC 30 %
            wct = t8_fly(P, vcat([to_nom], air, [flare]), 1.0); R = wct.R
            open(joinpath(outdir, "traces", "$(vn)_T8_worstcase.csv"), "w") do io
                println(io, "t,seg,soc,v_bus,v_cell,I_pack,I_tail_motor,I_tail_batt,I_edf_each,I_bec,I_servo,T_req,T_tail,tail_deficit,T_edf_each")
                for j in eachindex(R.t)
                    println(io, join((round(R.t[j]; digits=3), replace(R.seg[j], "," => ";"), round(R.soc[j]; digits=5), round(R.v[j]; digits=4), round(R.vcell[j]; digits=4), round(R.I[j]; digits=3),
                        round(R.It_m[j]; digits=3), round(R.It_b[j]; digits=3), round(R.Iedf[j]; digits=3), round(R.Ibec[j]; digits=4), round(R.Iserv[j]; digits=4),
                        round(R.Treq[j]; digits=4), round(R.Ttail[j]; digits=4), round(R.deficit[j]; digits=4), round(R.Tedf[j]; digits=4)), ","))
                end
            end
            open(joinpath(outdir, "traces", "$(vn)_T8_hump_soc30.csv"), "w") do io
                println(io, "t,v_cell,I_pack,I_tail_motor,I_edf_each,I_edf_plant_total,T_tail,T_edf_each")
                for j in eachindex(hump.R.t); println(io, join(round.((hump.R.t[j], hump.R.vcell[j], hump.R.I[j], hump.R.It_m[j], hump.R.Iedf[j], to_con.I_edf_plant[j], hump.R.Ttail[j], hump.R.Tedf[j]); digits=4), ",")) end
            end
            # servo channel traces for the 30 deg turn + gust (fig5 panel)
            open(joinpath(outdir, "traces", "$(vn)_T8_servo.csv"), "w") do io
                println(io, "t,seg,el_rate_dps,ail_rate_dps,rud_rate_dps,I_el,I_ail,I_rud,I_flap,I_total")
                tt = 0.0
                for s in vcat([to_nom], air, [flare]), i in eachindex(s.t)
                    println(io, join((round(tt + s.t[i]; digits=3), replace(s.tag, "," => ";"), round(s.ch["elevator"].rate_dps[i]; digits=2), round(s.ch["aileron"].rate_dps[i]; digits=2), round(s.ch["rudder"].rate_dps[i]; digits=2),
                        round(s.ch["elevator"].I[i]; digits=4), round(s.ch["aileron"].I[i]; digits=4), round(s.ch["rudder"].I[i]; digits=4), round(s.ch["flap"].I[i]; digits=4), round(s.servo[i]; digits=4)), ","))
                    i == length(s.t) && (tt += s.t[end] + 0.02)
                end
            end
        end
        open(joinpath(outdir, "traces", "$(vn)_T8_endurance_$(tag).csv"), "w") do io
            println(io, "case,t_min,soc,v_cell")
            for (nm, c) in (("nominal_cruise", cr[2]), ("worst_case_sortie", wc[2])), p in c; println(io, nm, ",", join(round.(p; digits=4), ",")) end
        end
    end
    dy = t8_dyad_sync()
    r3 = res["3S"]; r4 = res["4S"]
    m = Dict{String,Any}(
        "dyad_compile_missing" => dy.missing, "dyad_parity_pct" => dy.parity_err_pct,
        "servo_rate_ratio" => maxrate / slew, "servo_rate_max_dps" => maxrate, "servo_rate_sat_pct" => 100nsat / ntot, "servo_travel_sat_pct" => 100nsat_trav / ntot,
        "servo_speed_margin_min" => spdm, "servo_torque_margin" => SERVO.tau_s / taupk,
        "bec_peak_A" => Ipk, "bec_rms_A" => Irms, "bec_all_stall_A" => Istall_all,
        "tail_deficit_N" => r3["sortie_tail_deficit_N"], "esc_ch_peak_A" => r3["esc_ch_peak_A"], "tail_motor_peak_A" => max(r3["hump_I_tail_motor_peak_A"], r3["turn30_I_tail_peak_A"]),
        "edf_each_peak_A" => max(r3["hump_I_edf_each_peak_A"], r3["takeoff100_I_edf_each_peak_A"]), "pack_peak_A" => r3["pack_peak_A"], "pack_peak_C" => r3["pack_peak_C"],
        "vcell_min_hump" => r3["hump_vcell_min"], "vcell_min_turn" => r3["turn30_soc20_vcell_min"], "pack_dT_K" => r3["pack_dT_K_per_cycle"],
        "endurance_nom_min" => r3["endurance_nom_min"], "endurance_wc_min" => r3["endurance_wc_min"], "cruise_I_A" => r3["cruise_I_pack_A"],
        "energy_balance_pct" => r3["energy_balance_err_pct"],
        "info_4s_vcell_min_hump" => r4["hump_vcell_min"], "info_4s_endurance_nom_min" => r4["endurance_nom_min"], "info_4s_endurance_wc_min" => r4["endurance_wc_min"],
        "info_4s_pack_peak_C" => r4["pack_peak_C"], "info_4s_mass_delta_g" => r4["mass_g"] - r3["mass_g"])
    strip_curves(d) = Dict(k => v for (k, v) in d if !startswith(k, "curve"))
    Dict("metrics" => m, "detail" => Dict("packs" => Dict(k => strip_curves(v) for (k, v) in res), "servo_rate_max_by_channel_dps" => chmax,
        "servo" => Dict("tau_stall_Nm_5V" => SERVO.tau_s, "no_load_dps_5V" => rad2deg(SERVO.w_nl), "slew_limit_dps" => slew, "peak_required_torque_Nm" => taupk, "peak_duty" => dsat_pk),
        "dyad" => Dict("status" => dy.status, "parity" => dy.parity, "parity_max_err_pct" => dy.parity_err_pct),
        "segments" => [s.tag for s in allsegs],
        "assumptions" => ["Tail thrust demand = the 6-DOF plant's own propulsor table at the flown throttle, capped at what the tail drive delivers at its configured current limit; delivered by the Dyad tail-drive model (datasheet motor and prop, current limit as configured). Mass basis = frozen Option A roll-up.",
                          "Takeoff: tail at full throttle, bow EDFs at the T2 plant edf_u schedule; EDF current from the AEO datasheet points (SnoopyEDF), spool tau 0.15 s.",
                          "Battery: OCV(SOC) table x cells, R_int 6 mohm/cell (3S) / 5 mohm/cell (4S) + 5 mohm leads [ASSUMED]; adiabatic bagged-pack heating (cp 1000 J/kg/K).",
                          "Servos: quasi-static SnoopyServo law (ES08MA II at 5.0 V: 0.163 N m stall, 514 deg/s no-load), thin-airfoil hinge moments Ch_alpha -0.45 / Ch_delta -0.90 with live V/alpha/beta, eta_link 0.85, stall 0.7 A [ASSUMED]; flap held retracted.",
                          "4S runs fly the identical 3S thrust/EDF-voltage profile (EDF duty capped so the 2S/3S M1306 never sees > 12.6 V); the +232 g pack mass is NOT flown (would shift the frozen Option A mass/CG).",
                          "Avionics 4.7 W at 5 V (FC 2.5, RunCam 1.4, RP1 0.5, sensors 0.3) through a lumped 0.88-efficient converter, plus servo power."]))
end
