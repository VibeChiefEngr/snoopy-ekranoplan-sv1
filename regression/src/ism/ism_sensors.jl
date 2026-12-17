# ISM part 1 - LRU sensor models. Each LRU samples the 400 Hz truth history on its own clock; transport latency = ring-buffer lookback.
#   IMU/EGI 400 Hz (attitude, gyro + bias, accel + bias) | ToF 50 Hz, 30 ms latency, water glint | MS4525DO pitot 100 Hz, 10 ms + 15 ms lag | GPS 10 Hz, 100 ms
Base.@kwdef mutable struct IsmCfg
    seed::Int = 7
    tof_hz::Float64 = 50.0; tof_lat::Float64 = 0.030; tof_sigma::Float64 = 0.004; tof_p_glint::Float64 = 0.004; glint_lo::Float64 = 0.04; glint_hi::Float64 = 0.15
    tof_events::Vector{NTuple{4,Float64}} = NTuple{4,Float64}[]
    pitot_hz::Float64 = 100.0; pitot_lat::Float64 = 0.010; pitot_tau::Float64 = 0.015; pitot_sigma::Float64 = 0.25
    pitot_events::Vector{NTuple{4,Float64}} = NTuple{4,Float64}[]
    gps_hz::Float64 = 10.0; gps_lat::Float64 = 0.100; gps_sigma::Float64 = 0.15; gps_pos_sigma::Float64 = 1.0     # [ASSUMED] 1 m (1 sigma) GPS horizontal position
    baro_hz::Float64 = 25.0; baro_sigma::Float64 = 0.05     # [ASSUMED] barometer height rel. launch, 25 Hz, 0.05 m noise (coarse: useless at mm level, bounds IMU drift when the ToF is lost)
    att_sigma_deg::Float64 = 0.3; gyro_sigma_dps::Float64 = 0.4; gyro_bias_dps::Float64 = 0.3; acc_sigma::Float64 = 0.15; acc_bias::Float64 = 0.05; psi_sigma_deg::Float64 = 1.0
end
"sens = nothing -> ideal LRUs (real rates + latencies, no noise/faults); sens::SensorCfg -> noise + scripted faults from that config."
function ismcfg(sens, T)
    g(k, d) = Float64(get(T, k, d))
    b = (tof_hz=g("tof_hz", 50), tof_lat=g("tof_latency_s", 0.030), pitot_hz=g("pitot_hz", 100), pitot_lat=g("pitot_latency_s", 0.010),
         pitot_tau=g("pitot_lag_s", 0.015), gps_hz=g("gps_hz", 10), gps_lat=g("gps_latency_s", 0.100))
    sens === nothing && return IsmCfg(; b..., tof_sigma=0.0, tof_p_glint=0.0, pitot_sigma=0.0, gps_sigma=0.0, att_sigma_deg=0.0, gyro_sigma_dps=0.0,
                                      gyro_bias_dps=0.0, acc_sigma=0.0, acc_bias=0.0, psi_sigma_deg=0.0, gps_pos_sigma=0.0, baro_sigma=0.0)
    IsmCfg(; b..., seed=sens.seed, tof_sigma=sens.tof_sigma, tof_p_glint=sens.tof_p_glint, glint_lo=sens.tof_glint_lo, glint_hi=sens.tof_glint_hi,
           tof_events=sens.tof_events, pitot_sigma=sens.pitot_sigma, pitot_events=sens.pitot_events, gps_sigma=sens.gps_sigma,
           att_sigma_deg=sens.att_sigma_deg, gyro_sigma_dps=sens.gyro_sigma_dps, gyro_bias_dps=sens.gyro_bias_dps, acc_sigma=sens.az_sigma,
           acc_bias=sens.az_bias, psi_sigma_deg=sens.psi_sigma_deg)
end
struct Truth; h::Float64; phi::Float64; th::Float64; psi::Float64; p::Float64; q::Float64; r::Float64; Va::Float64; Vg::Float64; ay::Float64; a_up::Float64; vN::Float64; vE::Float64; N::Float64; E::Float64; end
Truth(h, phi, th, psi, p, q, r, Va, Vg, ay, a_up) = Truth(h, phi, th, psi, p, q, r, Va, Vg, ay, a_up, Vg * cos(psi), Vg * sin(psi), 0.0, 0.0)
const TRUTH_N = 96
const IBITC = Ref(Dict{String,Any}())    # [ibit] section of control_tuned.toml (range checks, battery, IBIT tolerances)
mutable struct LruState
    c::IsmCfg; rng::Xoshiro; dt::Float64; ring::Vector{Truth}; ri::Int
    t_tof::Float64; t_pit::Float64; t_gps::Float64; vlag::Float64; bg::NTuple{3,Float64}; ba::Float64; rng2::Xoshiro; t_baro::Float64    # rng2: separate stream for the GPS position/velocity + baro so the legacy noise sequence (rng) is unchanged
end
function LruState(c::IsmCfg, dt, tr0::Truth)
    rng = Xoshiro(c.seed); b = c.gyro_bias_dps .* (2 .* rand(rng, 3) .- 1) .* (pi / 180)
    LruState(c, rng, dt, fill(tr0, TRUTH_N), 1, 0.0, 0.0, 0.0, tr0.Va, (b[1], b[2], b[3]), c.acc_bias * (2 * rand(rng) - 1), Xoshiro(c.seed + 7919), 0.0)
end
lookback(L::LruState, lat) = L.ring[mod1(L.ri - round(Int, lat / L.dt), TRUTH_N)]
function lru_sample!(L::LruState, t, tr::Truth)
    c = L.c; rng = L.rng; d2r = pi / 180
    L.ri = L.ri % TRUTH_N + 1; L.ring[L.ri] = tr
    phi = tr.phi + c.att_sigma_deg * d2r * randn(rng); th = tr.th + c.att_sigma_deg * d2r * randn(rng); psi = tr.psi + c.psi_sigma_deg * d2r * randn(rng)
    p = tr.p + L.bg[1] + c.gyro_sigma_dps * d2r * randn(rng); q = tr.q + L.bg[2] + c.gyro_sigma_dps * d2r * randn(rng); r = tr.r + L.bg[3] + c.gyro_sigma_dps * d2r * randn(rng)
    ay = tr.ay + c.acc_sigma * randn(rng); a_up = tr.a_up + L.ba + c.acc_sigma * randn(rng)
    tof_new = false; tof = NaN
    if t >= L.t_tof - 1e-9
        L.t_tof += 1 / c.tof_hz; tof_new = true; d = lookback(L, c.tof_lat)
        if !inwin(c.tof_events, t, 2)
            tof = d.h / max(cos(d.th) * cos(d.phi), 0.5) + c.tof_sigma * randn(rng) + glintval(c.tof_events, t)
            if c.tof_p_glint > 0 && rand(rng) < c.tof_p_glint
                tof += (rand(rng) < 0.5 ? -1 : 1) * (c.glint_lo + (c.glint_hi - c.glint_lo) * rand(rng))
            end
            tof = max(tof, 0.0)
        end
    end
    pit_new = false; va = NaN
    if t >= L.t_pit - 1e-9
        L.t_pit += 1 / c.pitot_hz; pit_new = true; d = lookback(L, c.pitot_lat)
        L.vlag += (d.Va - L.vlag) * (1 - exp(-(1 / c.pitot_hz) / c.pitot_tau))
        inwin(c.pitot_events, t, 2) || (va = L.vlag + c.pitot_sigma * randn(rng))
    end
    gps_new = false; vg = NaN; gn = NaN; ge = NaN; gvn = NaN; gve = NaN
    if t >= L.t_gps - 1e-9
        L.t_gps += 1 / c.gps_hz; gps_new = true; g = lookback(L, c.gps_lat); vg = g.Vg + c.gps_sigma * randn(rng)
        r2 = L.rng2; gn = g.N + c.gps_pos_sigma * randn(r2); ge = g.E + c.gps_pos_sigma * randn(r2); gvn = g.vN + c.gps_sigma * randn(r2); gve = g.vE + c.gps_sigma * randn(r2)
    end
    baro_new = false; hb = NaN
    if t >= L.t_baro - 1e-9; L.t_baro += 1 / c.baro_hz; baro_new = true; hb = tr.h + c.baro_sigma * randn(L.rng2) end
    (phi=phi, th=th, psi=psi, p=p, q=q, r=r, ay=ay, a_up=a_up, tof_new=tof_new, tof=tof, pit_new=pit_new, va=va, gps_new=gps_new, vg=vg, gn=gn, ge=ge, gvn=gvn, gve=gve, baro_new=baro_new, hb=hb)
end
