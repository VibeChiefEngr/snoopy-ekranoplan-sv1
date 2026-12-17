# GEA core: smoothing filters + reference shaping for the adaptive cruise height  [2026-12-16 GEA, owner t1344u "introduce some smoothing filters"]
# Pure scalar code, no suite dependencies: this file is the Julia reference that the ArduPilot Lua port mirrors line by line
# (tools/snoopy_fc.lua.in: gea_* functions; parity: tools/test_lua_sil.lua on golden vectors from tools/autocode_arkfpv.jl).
#   (b) ToF spray / outlier filter: median of the last MED_N accepted ToF innovations (r = z - h_pred). Taking the median of the innovation,
#       not of the raw range, rejects single-sample spray/glint spikes inside the RM gate without adding ramp lag (each innovation is already
#       referenced to its own inertial prediction). The filtered innovation then feeds the existing complementary observer (IMU-propagated,
#       triple pole omega = est_omega; baro-aided in the pitot-lost fallback), i.e. the low-pass / complementary blend.
#   (c) Sea-state and turbulence estimates: an unbiased symmetric variance EWMA (tau TVAR) gives sigma; crest = KPK * sqrt(max(sigma^2 - sigma_n^2, 0));
#       then an envelope (fast attack TATK, slow decay TDCY) on the crest / RMS signal itself. The old asymmetric EWMA on e^2 sat high in the
#       e^2 distribution (biased ~1.36x for a sine on top of KPK/sqrt(2)); the envelope keeps the fast attack without that bias and holds
#       through wave groups (less entry/exit chatter).
#   (a) Height-reference shaping: the manager's decrement dh follows a 2nd-order (acceleration-limited) S-curve - continuous velocity,
#       |acceleration| <= ACC, |velocity| <= RATE, braking curve v = sqrt(2 a e) so it stops on the target without overshoot (clamped).
#       Urgent climbs (sea state / gust exits) keep the legacy fast ramp (RATE_UP) and sensor faults still drop dh to 0 at once.
const GEA_REC = Ref{Any}(nothing)   # golden-vector recorder for the Lua estimator parity (tools/autocode_arkfpv.jl); nothing = off
gea_ewa(x, u, dt, tau) = x + (u - x) * (1 - exp(-dt / tau))
gea_env(x, u, dt, tatk, tdcy) = gea_ewa(x, u, dt, u > x ? tatk : tdcy)
gea_med3(a, b, c) = max(min(a, b), min(max(a, b), c))
Base.@kwdef mutable struct GeaEst
    MED_N::Int = 3; SPK::Float64 = 0.020; r1::Float64 = 0.0; r2::Float64 = 0.0; nb::Int = 0
    Ts_tof::Float64 = 0.02; wv2::Float64 = 0.0; wcr::Float64 = 0.0; WV_TVAR::Float64 = 0.5; WV_TATK::Float64 = 0.05; WV_TDCY::Float64 = 4.0; WV_SIGN::Float64 = 0.0066; WV_KPK::Float64 = 2.0
    Ts_pit::Float64 = 0.01; vlp::Float64 = NaN; gu2::Float64 = 0.0; gur::Float64 = 0.0; GU_TLP::Float64 = 2.0; GU_TVAR::Float64 = 0.5; GU_TATK::Float64 = 0.05; GU_TDCY::Float64 = 5.0; GU_SIGN::Float64 = 0.148
end
function gea_est_init(T, Ts_tof, Ts_pit)
    g(k, d) = Float64(get(T, k, d))
    GeaEst(MED_N = round(Int, g("est_tof_med_n", 3.0)), SPK = g("est_tof_spike_m", 0.020), Ts_tof = Ts_tof, WV_TVAR = g("est_wave_tvar_s", 0.5), WV_TATK = g("est_wave_env_tatk_s", 0.05), WV_TDCY = g("est_wave_env_tdcy_s", 4.0),
           WV_SIGN = g("est_wave_tof_sigma_m", 0.0066), WV_KPK = g("est_wave_kpk", 2.0), Ts_pit = Ts_pit, GU_TLP = g("est_gust_hp_s", 2.0), GU_TVAR = g("est_gust_tvar_s", 0.5),
           GU_TATK = g("est_gust_env_tatk_s", 0.05), GU_TDCY = g("est_gust_env_tdcy_s", 5.0), GU_SIGN = g("est_gust_vfast_sigma_mps", 0.148))
end
"(b) accepted raw innovation r -> filtered innovation (median of the last 3 once 3 exist; MED_N <= 1 = off)"
function gea_innov_filter!(E::GeaEst, r)
    E.MED_N <= 1 && return r
    m = E.nb >= 2 ? gea_med3(r, E.r1, E.r2) : r
    E.r2 = E.r1; E.r1 = r; E.nb = min(E.nb + 1, 2); m
end
"(c) sea state from the filtered accepted innovation: returns (crest envelope, raw sigma)"
function gea_wave_update!(E::GeaEst, rm)
    E.wv2 = gea_ewa(E.wv2, rm^2, E.Ts_tof, E.WV_TVAR)
    cr = E.WV_KPK * sqrt(max(E.wv2 - E.WV_SIGN^2, 0.0))
    E.wcr = gea_env(E.wcr, cr, E.Ts_tof, E.WV_TATK, E.WV_TDCY)
    (E.wcr, sqrt(E.wv2))
end
"(c) turbulence from the fast airspeed (accepted pitot sample): returns (RMS envelope, raw sigma)"
function gea_gust_update!(E::GeaEst, vfast)
    isnan(E.vlp) && (E.vlp = vfast); E.vlp = gea_ewa(E.vlp, vfast, E.Ts_pit, E.GU_TLP); u = vfast - E.vlp
    E.gu2 = gea_ewa(E.gu2, u^2, E.Ts_pit, E.GU_TVAR)
    E.gur = gea_env(E.gur, sqrt(max(E.gu2 - E.GU_SIGN^2, 0.0)), E.Ts_pit, E.GU_TATK, E.GU_TDCY)
    (E.gur, sqrt(E.gu2))
end
"(a) decrement shaping; returns (dh, dhd). urgent = sea-state/gust exit (legacy fast ramp); shape = 0 -> legacy ramp everywhere"
function gea_shape(dh, dhd, tgt, urgent, shape, rate_dn, rate_up, acc_dn, acc_up, dt)
    if urgent || shape < 0.5
        s = clamp(tgt - dh, -rate_up * dt, rate_dn * dt); return (dh + s, s / dt)
    end
    e = tgt - dh
    abs(e) < 1e-9 && abs(dhd) < 1e-9 && return (tgt, 0.0)
    vmax = e > 0 ? rate_dn : rate_up; a = e > 0 ? acc_dn : acc_up
    vdes = (e > 0 ? 1.0 : -1.0) * min(vmax, sqrt(2a * abs(e)))
    dhd += clamp(vdes - dhd, -a * dt, a * dt)
    st = dhd * dt
    ((e > 0 && st >= e) || (e < 0 && st <= e)) && return (tgt, 0.0)
    (dh + st, dhd)
end
