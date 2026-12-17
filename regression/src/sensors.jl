# Simulated sensor suite + Lua-portable estimator for Snoopy (Julia stdlib only; Random is a stdlib).
# Sensors (what the real airframe would carry; all numbers [ASSUMED] typical datasheet / SITL values, see config/control_tuned.toml [sensors]):
#   ToF/laser altimeter over water: 25 Hz, 2-frame latency, sigma 4 mm, random water-glint spikes, scripted glints and dropouts, slant range (1/cos th cos phi)
#   Pitot airspeed: sigma 0.25 m/s, first-order lag 0.15 s, scripted dropouts; GPS groundspeed 5 Hz (sigma 0.15 m/s) as fallback
#   IMU: attitude sigma 0.3 deg, gyro sigma 0.4 deg/s + constant bias, vertical accel sigma 0.15 m/s2 + bias; sideslip proxy (from lateral accel/yaw rate) sigma 0.3 deg
using Random
Base.@kwdef mutable struct SensorCfg
    seed::Int = 7
    tof_div::Int = 2; tof_lat::Int = 2; tof_sigma::Float64 = 0.004; tof_p_glint::Float64 = 0.004; tof_glint_lo::Float64 = 0.04; tof_glint_hi::Float64 = 0.15
    tof_events::Vector{NTuple{4,Float64}} = NTuple{4,Float64}[]    # (t0, t1, kind, value): kind 1 = additive glint bias (m), kind 2 = dropout (no return)
    pitot_sigma::Float64 = 0.25; pitot_tau::Float64 = 0.15; pitot_events::Vector{NTuple{4,Float64}} = NTuple{4,Float64}[]   # kind 2 = dropout
    gps_sigma::Float64 = 0.15; gps_div::Int = 10
    att_sigma_deg::Float64 = 0.3; gyro_sigma_dps::Float64 = 0.4; gyro_bias_dps::Float64 = 0.3; az_sigma::Float64 = 0.15; az_bias::Float64 = 0.05; beta_sigma_deg::Float64 = 0.3
    psi_sigma_deg::Float64 = 1.0
end
mutable struct SensorState
    cfg::SensorCfg; rng::Xoshiro; k::Int
    ring::Vector{Float64}; vlag::Float64; vg_hold::Float64
    bg::Vector{Float64}; baz::Float64
end
function SensorState(cfg::SensorCfg)
    rng = Xoshiro(cfg.seed)
    SensorState(cfg, rng, 0, Float64[], NaN, NaN, cfg.gyro_bias_dps .* (2 .* rand(rng, 3) .- 1) .* (pi / 180), cfg.az_bias * (2 * rand(rng) - 1))
end
inwin(ev, t, kind) = any(e -> e[3] == kind && e[1] <= t < e[2], ev)
glintval(ev, t) = sum((e[4] for e in ev if e[3] == 1 && e[1] <= t < e[2]); init=0.0)
"truth = (h, phi, th, psi, p, q, r, Va, Vg, be, a_up, hdot) per 50 Hz control frame; returns raw sensor readings."
function sensor_read!(S::SensorState, t, tr)
    c = S.cfg; rn() = randn(S.rng); S.k += 1; dt = 0.02
    slant = tr.h / max(cos(tr.th) * cos(tr.phi), 0.5)
    push!(S.ring, slant); length(S.ring) > c.tof_lat + 1 && popfirst!(S.ring)
    tof_new = (S.k % c.tof_div == 0); tof = NaN
    if tof_new
        z = S.ring[1] + c.tof_sigma * rn() + glintval(c.tof_events, t)
        if rand(S.rng) < c.tof_p_glint; z += (rand(S.rng) < 0.5 ? -1 : 1) * (c.tof_glint_lo + (c.tof_glint_hi - c.tof_glint_lo) * rand(S.rng)); z = max(z, 0.002) end
        tof = inwin(c.tof_events, t, 2) ? NaN : z
    end
    isnan(S.vlag) && (S.vlag = tr.Va)
    S.vlag += (tr.Va - S.vlag) * (1 - exp(-dt / c.pitot_tau))
    va = inwin(c.pitot_events, t, 2) ? NaN : S.vlag + c.pitot_sigma * rn()
    gps_new = (S.k % c.gps_div == 0); gps_new && (S.vg_hold = tr.Vg + c.gps_sigma * rn())
    d2r = pi / 180
    (tof=tof, tof_new=tof_new, va=va, vg=S.vg_hold, gps_new=gps_new,
     phi=tr.phi + c.att_sigma_deg * d2r * rn(), th=tr.th + c.att_sigma_deg * d2r * rn(), psi=tr.psi + c.psi_sigma_deg * d2r * rn(),
     p=tr.p + S.bg[1] + c.gyro_sigma_dps * d2r * rn(), q=tr.q + S.bg[2] + c.gyro_sigma_dps * d2r * rn(), r=tr.r + S.bg[3] + c.gyro_sigma_dps * d2r * rn(),
     a_up=tr.a_up + S.baz + c.az_sigma * rn(), be=tr.be + c.beta_sigma_deg * d2r * rn())
end

# ---------------------------------------------------------------- estimator (portable to Lua: scalars only)
Base.@kwdef mutable struct Est
    h::Float64 = NaN; hd::Float64 = 0.0; ba::Float64 = 0.0
    kh::Float64 = 0.3; kv::Float64 = 0.75; kb::Float64 = 0.6          # triple-pole observer gains per ToF sample (see make_est)
    G0::Float64 = 0.030; G1::Float64 = 0.2; G2::Float64 = 0.06          # glint gate: 30 mm + 0.2 s*|hd| + 60 mm/s * time since last accepted sample
    TLAT::Float64 = 0.04; tsince::Float64 = 0.0; nrej::Int = 0; NREJ::Int = 10; valid::Bool = true; T_INVALID::Float64 = 0.5; HD_DECAY::Float64 = 0.6
    Va::Float64 = NaN; wind_hold::Float64 = 0.0; va_ok::Bool = true; tva::Float64 = 0.0; TVA::Float64 = 0.15; Vg::Float64 = NaN
    phi::Float64 = 0.0; th::Float64 = 0.0; p::Float64 = 0.0; q::Float64 = 0.0; r::Float64 = 0.0; TATT::Float64 = 0.0; TRATE::Float64 = 0.0
    be::Float64 = 0.0; psi::Float64 = 0.0; init::Bool = false
end
function est_step!(E::Est, raw, dt)
    a = E.TATT <= 0 ? 1.0 : 1 - exp(-dt / E.TATT); b = E.TRATE <= 0 ? 1.0 : 1 - exp(-dt / E.TRATE)
    if !E.init; E.phi, E.th, E.p, E.q, E.r, E.be, E.psi = raw.phi, raw.th, raw.p, raw.q, raw.r, raw.be, raw.psi; E.init = true end
    E.phi += (raw.phi - E.phi) * a; E.th += (raw.th - E.th) * a; E.psi = raw.psi
    E.p += (raw.p - E.p) * b; E.q += (raw.q - E.q) * b; E.r += (raw.r - E.r) * b; E.be += (raw.be - E.be) * a
    # ---- height / vertical speed: inertial propagation + gated ToF correction
    acc = raw.a_up - E.ba
    if isnan(E.h) && raw.tof_new && !isnan(raw.tof); E.h = raw.tof * cos(E.th) * cos(E.phi) end
    isnan(E.h) && return nothing
    E.h += E.hd * dt + 0.5 * acc * dt^2; E.hd += acc * dt
    E.tsince += dt
    if raw.tof_new && !isnan(raw.tof)
        z = raw.tof * cos(E.th) * cos(E.phi) + E.hd * E.TLAT; r = z - E.h     # latency compensation: the sample describes t - TLAT
        gate = E.G0 + E.G1 * abs(E.hd) + E.G2 * E.tsince
        if abs(r) <= gate
            E.h += E.kh * r; E.hd += E.kv * r; E.ba -= E.kb * r; E.tsince = 0.0; E.nrej = 0
        else
            E.nrej += 1
            if E.nrej >= E.NREJ; E.h = z; E.hd = 0.0; E.tsince = 0.0; E.nrej = 0 end
        end
    end
    E.ba = clamp(E.ba, -0.5, 0.5)
    if E.tsince > E.T_INVALID; E.valid = false; E.hd *= exp(-dt / E.HD_DECAY) else E.valid = true end
    E.h = max(E.h, 0.0)
    # ---- airspeed: pitot, GPS-groundspeed-minus-held-wind fallback on dropout
    if raw.gps_new; E.Vg = raw.vg end
    if isnan(raw.va)
        E.tva += dt
        if E.tva > E.TVA && !isnan(E.Vg); E.Va += ((E.Vg - E.wind_hold) - E.Va) * (1 - exp(-dt / 0.3)); E.va_ok = false end
    else
        E.tva = 0.0; E.va_ok = true
        isnan(E.Va) && (E.Va = raw.va)
        E.Va += (raw.va - E.Va) * (1 - exp(-dt / EST_VATAU[]))
        isnan(E.Vg) || (E.wind_hold += ((E.Vg - E.Va) - E.wind_hold) * (1 - exp(-dt / 3.0)))
    end
    (h=E.h, hd=E.hd, Va=E.Va, be=E.be, phi=E.phi, th=E.th, p=E.p, q=E.q, r=E.r)
end

const EST_VATAU = Ref(0.25)
const EST_TLAT = Ref(0.04)
const EST_OMEGA = Ref(2.5)     # observer bandwidth (rad/s): kh = 3 w Ts, kv = 3 w^2 Ts, kb = w^3 Ts with Ts = 40 ms (25 Hz ToF)
function make_est(; Ts=0.04)
    w = EST_OMEGA[]; Est(kh=3w * Ts, kv=3w^2 * Ts, kb=w^3 * Ts, TLAT=EST_TLAT[])
end
