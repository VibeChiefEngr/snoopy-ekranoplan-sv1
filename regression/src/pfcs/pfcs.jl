# PFCS executive (100 Hz): trim FF -> gust alleviation -> attitude hold -> SAS -> coordinated turn  (outputs unscaled surface demands to OSM)
Base.@kwdef mutable struct PfcsState
    qn_prev::Float64 = 0.0; qcmd::Float64 = 0.0; Iqs::Float64 = 0.0; Ips::Float64 = 0.0; dprev::Float64 = 0.0; dfilt::Float64 = 0.0
    Vf::Float64 = NaN; bleed_t::Float64 = 0.0; K_AY::Float64 = 0.0; thc::Float64 = 0.0
    Vw::Float64 = NaN; thr_f::Float64 = NaN; dde_T::Float64 = 0.0     # [2026-12-16 GEA] speed-height mixing: washout state of the airspeed schedule, ESC-lag model of the throttle, thrust-moment FF (deg)
end
function pfcs_step!(P::PfcsState, O::FacsOut, B::IsmBus, G, K, tab, t, dt)
    href = O.height_auth ? O.h_ref : B.h_est
    th0, de0 = pfcs_trim_feedforward(tab, href)
    dth, dde = pfcs_gust_alleviation!(P, G, tab, href, th0, de0, B.v_fast, dt, K, O.height_auth ? O.v_ref : NaN)
    dde += pfcs_thrust_moment_ff!(P, O, B, K, dt)          # [2026-12-16 GEA] throttle -> elevator mixing (cancels the thrust-line pitching moment; 0 when SHM_K_TDE = 0)
    thc, qn, pcmd = pfcs_attitude_hold(O, B, G, th0 + dth, t); P.thc = thc
    n_q, n_p = pfcs_sas!(P, G, qn, pcmd, B, dt)
    n_r = pfcs_coordinated_turn(P, G, K, B, n_p)
    n_ff = G.K_FFE * (rad2deg(G.de_trim) - de0) / G.DEMAX_DEG; n_ga = -G.K_FFE * dde / G.DEMAX_DEG
    r = O.elev_release
    if r > 0                                                    # on the water after touchdown: blend the elevator to centre (de = 0)
        n_q *= (1 - r); n_ga *= (1 - r); n_ff = (1 - r) * n_ff + r * (get(K, "REL_TO_TRIM", 0.0) > 0 ? 0.0 : rad2deg(G.de_trim) / G.DEMAX_DEG)
    end
    (n_q, n_p, n_r, n_ff, n_ga)
end
