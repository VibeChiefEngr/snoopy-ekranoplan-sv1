# ISM part 2 - Redundancy Management checks + complementary estimator -> IsmBus (runs every 400 Hz EGI tick)
#   ToF : range check, innovation/rate gate vs inertial prediction (water glint), N-reject re-seed, dropout hold (> 0.5 s -> tof_ok = false, hdot bleeds)
#   Pitot: NaN/stale detection, spike (sample-to-sample jump) rejection, pitot-vs-synthetic consistency latch, EKF3-style synthetic airspeed (GPS - held wind)
#   IMU : gyro/accel range sanity; accel-bias state estimated by the height observer
Base.@kwdef mutable struct IsmState
    h::Float64 = NaN; hd::Float64 = 0.0; ba::Float64 = 0.0; kh::Float64 = 0.1; kv::Float64 = 0.3; kb::Float64 = 0.3
    G0::Float64 = 0.030; G1::Float64 = 0.2; G2::Float64 = 0.06; TLAT::Float64 = 0.03; TOF_MIN::Float64 = 0.002; TOF_MAX::Float64 = 2.0
    tsince::Float64 = 0.0; nrej::Int = 0; NREJ::Int = 10; T_INVALID::Float64 = 0.5; HD_DECAY::Float64 = 0.6
    Va::Float64 = NaN; Vfast::Float64 = NaN; VFTAU::Float64 = 0.04; VATAU::Float64 = 0.25; pit_dt::Float64 = 0.01; VA_JUMP::Float64 = 3.0; va_prev::Float64 = NaN; tva::Float64 = 0.0; TVA::Float64 = 0.15
    wind::Float64 = 0.0; Vg::Float64 = NaN; t_incons::Float64 = 0.0; VA_INCONS::Float64 = 4.0; T_INCONS::Float64 = 1.0; pitot_bad::Bool = false
        # pitot-lost fallback (2026-12-14): T_HOLD > 0 enables the decaying-confidence hold -> synthetic blend (0 = legacy: immediate synthetic switch, V1 unchanged)
    T_HOLD::Float64 = 0.0; DEB::Float64 = 0.10; lost::Bool = false; latched::Bool = false; t_lost::Float64 = 0.0; t_det::Float64 = 0.0; Va_hold::Float64 = NaN; Vsyn::Float64 = NaN
    GPS_LAT::Float64 = 0.0; wn::Float64 = 0.0; we::Float64 = 0.0; vgn::Float64 = NaN; vge::Float64 = 0.0; BARO_AID::Bool = false; hb_ref::Float64 = NaN; hb::Float64 = NaN
    VA_MAX::Float64 = 45.0; tgps::Float64 = 0.0; T_GPS::Float64 = 0.5
    # [2026-12-16 GEA] sea state (ToF innovation variance, asymmetric EWMA: fast attack / slow decay), ToF reject rate, turbulence (high-passed fast airspeed)
    #   + (smoothing filters, src/gea_core.jl) median-of-3 innovation spray filter, unbiased variance + fast-attack/slow-decay envelopes
    Ts_tof::Float64 = 0.02; rejr::Float64 = 0.0; REJ_TAU::Float64 = 2.0; nres::Int = 0; E::GeaEst = GeaEst()
    GYRO_MAX::Float64 = deg2rad(500); ACC_MAX::Float64 = 8 * 9.81; F_AY::Float64 = 15.0; ay_f::Float64 = 0.0; az_f::Float64 = 0.0
end
function ism_init(c::IsmCfg, h0, V0, T)
    w = Float64(get(T, "est_omega", 2.5)); Ts = 1 / c.tof_hz
    S = IsmState(h=h0, Va=V0, Vfast=V0, VFTAU=Float64(get(T, "est_vfast_tau_s", 0.04)), Vg=V0, kh=3w * Ts, kv=3w^2 * Ts, kb=w^3 * Ts, TLAT=Float64(get(T, "est_tlat_s", c.tof_lat)), VATAU=Float64(get(T, "est_vatau_s", 0.25)), T_HOLD=Float64(get(T, "pitot_hold_s", 0.0)), DEB=Float64(get(T, "pitot_lost_debounce_s", 0.10)), BARO_AID=Float64(get(T, "baro_aid", 0.0)) > 0.5, vgn=V0, GPS_LAT=c.gps_lat, pit_dt=1 / c.pitot_hz,
             TOF_MIN=Float64(get(IBITC[], "tof_min_m", 0.002)), TOF_MAX=Float64(get(IBITC[], "tof_max_m", 2.0)), VA_MAX=Float64(get(IBITC[], "va_max_mps", 45.0)), T_GPS=Float64(get(IBITC[], "gps_stale_s", 0.5)))
    g(k, d) = Float64(get(T, k, d))          # [2026-12-16 GEA] sea-state / turbulence estimator settings ([sensors] est_wave_* / est_gust_*)
    S.Ts_tof = Ts; S.REJ_TAU = g("est_tof_rej_tau_s", 2.0); S.E = gea_est_init(T, Ts, 1 / c.pitot_hz)
    S
end
function ism_step!(S::IsmState, B::IsmBus, raw, dt)
    # ---- IMU sanity + AHRS pass-through (attitude/rates from the EGI) + ball / vertical-accel filters
    B.imu_ok = max(abs(raw.p), abs(raw.q), abs(raw.r)) < S.GYRO_MAX && abs(raw.a_up) < S.ACC_MAX && abs(raw.ay) < S.ACC_MAX
    B.phi_est, B.theta_est, B.psi_est, B.p_est, B.q_est, B.r_est = raw.phi, raw.th, raw.psi, raw.p, raw.q, raw.r
    a = 1 - exp(-2pi * S.F_AY * dt); S.ay_f += (raw.ay - S.ay_f) * a; S.az_f += (raw.a_up - S.az_f) * a; B.ay_est = S.ay_f; B.az_est = S.az_f
    # ---- complementary height estimator (triple pole: h, hdot, accel bias) with ToF RM
    acc = raw.a_up - S.ba
    S.h += S.hd * dt + 0.5 * acc * dt^2; S.hd += acc * dt; S.tsince += dt
    if raw.tof_new
        B.tof_raw = raw.tof
        if !isnan(raw.tof) && S.TOF_MIN <= raw.tof <= S.TOF_MAX
            z = raw.tof * cos(raw.th) * cos(raw.phi) + S.hd * S.TLAT; r = z - S.h
            acc_ok = abs(r) <= S.G0 + S.G1 * abs(S.hd) + S.G2 * S.tsince
            rm = acc_ok ? gea_innov_filter!(S.E, r) : r                # [GEA] (b) median-of-3 spray filter on the accepted innovation
            susp = acc_ok && abs(r - rm) > S.E.SPK                     # an accepted sample the median suppressed by > SPK counts as suspect for the reject rate (keeps fault-detection timing)
            S.rejr += ((acc_ok && !susp ? 0.0 : 1 / S.Ts_tof) - S.rejr) * (1 - exp(-S.Ts_tof / S.REJ_TAU))     # [GEA] ToF reject rate (1/s)
            if acc_ok      # gate / reject counting / re-seed stay on the RAW innovation (fault detection timing unchanged)
                B.wave_amp_est, B.wave_sig = gea_wave_update!(S.E, rm)  # [GEA] (c) sea state: unbiased variance -> crest -> envelope
                GEA_REC[] === nothing || push!(GEA_REC[], (1.0, r, rm, B.wave_amp_est, B.wave_sig))
                S.h += S.kh * rm; S.hd += S.kv * rm; S.ba -= S.kb * rm; S.tsince = 0.0; S.nrej = 0
            else
                S.nrej += 1; B.n_glint_rej += 1
                S.nrej >= S.NREJ && (S.h = z; S.hd = 0.0; S.tsince = 0.0; S.nrej = 0; S.nres += 1)
            end
        end
    end
    S.ba = clamp(S.ba, -0.5, 0.5)
    B.tof_ok = S.tsince <= S.T_INVALID
    B.tof_ok || (S.hd *= exp(-dt / S.HD_DECAY))
    S.h = max(S.h, 0.0); B.h_est = S.h; B.hdot_est = S.hd
    B.tof_rej_rate = S.rejr; B.n_tof_reseed = S.nres
    # ---- airspeed RM + synthetic failover
    S.tgps += dt
    if raw.gps_new && !isnan(raw.vg)
        S.Vg = raw.vg; B.vg_est = raw.vg; S.tgps = 0.0; S.vgn = raw.gvn; S.vge = raw.gve; B.pos_n = raw.gn + raw.gvn * S.GPS_LAT; B.pos_e = raw.ge + raw.gve * S.GPS_LAT     # latency-compensated GPS position (100 ms x ground velocity)
    end
    B.gps_ok = S.tgps <= S.T_GPS
    if raw.pit_new
        B.v_raw = raw.va
        spike = !isnan(raw.va) && !isnan(S.va_prev) && abs(raw.va - S.va_prev) > S.VA_JUMP
        oor = !isnan(raw.va) && !(0.0 <= raw.va <= S.VA_MAX)             # range check: out-of-range sample = invalid
        oor && (B.n_pitot_rej += 1)
        (isnan(raw.va) || oor) || (S.va_prev = raw.va)
        if !isnan(raw.va) && !oor && !spike && !S.pitot_bad
            S.tva = 0.0; S.Va += (raw.va - S.Va) * (1 - exp(-S.pit_dt / S.VATAU)); S.Vfast += (raw.va - S.Vfast) * (1 - exp(-S.pit_dt / S.VFTAU))
            B.gust_u_rms, B.gust_sig = gea_gust_update!(S.E, S.Vfast)   # [GEA] (c) turbulence: high-passed fast airspeed -> unbiased RMS -> envelope
            GEA_REC[] === nothing || push!(GEA_REC[], (2.0, S.Vfast, B.gust_u_rms, B.gust_sig, 0.0))
            S.wind += ((S.Vg - S.Va) - S.wind) * (1 - exp(-S.pit_dt / 3.0))
            ak = 1 - exp(-S.pit_dt / 3.0); S.wn += ((S.vgn - S.Va * cos(B.psi_est)) - S.wn) * ak; S.we += ((S.vge - S.Va * sin(B.psi_est)) - S.we) * ak     # wind VECTOR (N/E) so the synthetic airspeed survives a turn
            S.t_incons = abs(S.Va - (S.Vg - S.wind)) > S.VA_INCONS ? S.t_incons + S.pit_dt : 0.0
            S.t_incons > S.T_INCONS && (S.pitot_bad = true)
        else
            S.tva += S.pit_dt; spike && (B.n_pitot_rej += 1)
        end
    end
    synth = S.tva > S.TVA || S.pitot_bad
    if S.T_HOLD > 0
        # hold the last valid airspeed with a confidence that decays linearly to 0 over T_HOLD, blended into the synthetic airspeed (GPS ground velocity - held wind vector, 0.3 s smoothing): never zero, no jump
        if synth
            if !S.lost; S.lost = true; S.t_lost = 0.0; S.Va_hold = S.Va; S.Vsyn = S.Va end
            S.t_lost += dt
            vs = (S.vgn - S.wn) * cos(B.psi_est) + (S.vge - S.we) * sin(B.psi_est)
            S.Vsyn += (vs - S.Vsyn) * (1 - exp(-dt / 0.3)); c = clamp(1 - S.t_lost / S.T_HOLD, 0.0, 1.0)
            S.Va = c * S.Va_hold + (1 - c) * S.Vsyn; S.Vfast = S.Va; B.va_conf = c
        else
            S.lost = false; B.va_conf = 1.0
        end
    else
        synth && (S.Va += ((S.Vg - S.wind) - S.Va) * (1 - exp(-dt / 0.3)); S.Vfast = S.Va)
    end
    S.t_det = synth ? S.t_det + dt : 0.0; S.t_det >= S.DEB && (S.latched = true)       # debounced latch: stays set (a flaky/iced pitot is not trusted again in this flight)
    B.synth_airspeed = synth; B.pitot_ok = !synth; B.v_est = S.Va; B.v_fast = S.Vfast; B.pitot_lost = synth; B.pitot_lost_latched = S.latched
    # ---- baro + IMU aided height (pitot-lost fusion mode): while the ToF is invalid the IMU-only height drifts with the accel bias, so pull it toward the (zeroed-at-launch) baro height
    if raw.baro_new && !isnan(raw.hb); isnan(S.hb_ref) && (S.hb_ref = raw.hb - S.h); S.hb = raw.hb - S.hb_ref; B.h_baro = S.hb end
    B.hfb_mode = S.BARO_AID && S.latched
    if B.hfb_mode && !B.tof_ok && raw.baro_new && !isnan(S.hb)      # same triple-pole observer as the ToF update, driven by the baro (25 Hz, omega 1.5 rad/s): bounds the accel-bias drift
        r = S.hb - S.h; Tb = 1 / 25.0; wb = 1.5; S.h += 3wb * Tb * r; S.hd += 3wb^2 * Tb * r; S.ba = clamp(S.ba - wb^3 * Tb * r, -0.5, 0.5); S.h = max(S.h, 0.0); B.h_est = S.h; B.hdot_est = S.hd
    end
    B
end
mutable struct Ism; L::LruState; S::IsmState; B::IsmBus; end
function Ism(c::IsmCfg, dt, tr0::Truth, h0, V0, T)
    B = IsmBus(h_est=h0, v_est=V0, v_fast=V0, vg_est=V0, phi_est=tr0.phi, theta_est=tr0.th, psi_est=tr0.psi)
    Ism(LruState(c, dt, tr0), ism_init(c, h0, V0, T), B)
end
ism_tick!(I::Ism, t, tr::Truth) = ism_step!(I.S, I.B, lru_sample!(I.L, t, tr), I.L.dt)
