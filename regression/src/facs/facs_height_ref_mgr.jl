# FACS height-reference manager (20 Hz) - adaptive cruise height  [2026-12-16 GEA, owner pt1343u: "fly lower when the conditions are right"]
#   Sits between the flight director and the height hold: when the FD commands the nominal cruise height (110 mm) it lowers the command toward the
#   low-cruise height (85 mm) only while ALL entry conditions hold, and climbs back as soon as any of them degrades.
#   Floor (derived, never a fixed number alone):  h_floor = D_FLOAT + A_wave + S_G * g_adm + E_SENS + M_CLR
#       D_FLOAT  float keel depth below the wing reference incl. gust pitch allowance            (CAD points, T5 gust traces)
#       A_wave   ISM wave crest estimate = WV_KPK * sigma(ToF innovation), ToF noise removed  (ISM, live)
#       S_G      closed-loop heave per m/s of longitudinal gust (worst sign, 85-110 mm)        (tools/gea_study_A.jl)
#       g_adm    admissible unwarned gust = max(G_MIN, G_KPK * sigma_u), sigma_u = ISM gust RMS (live)
#       E_SENS   3-sigma height error = 3 * RSS(T7 estimator RMS, T7 hold RMS)
#       M_CLR    float clearance kept under that gust = the T5 gust clearance gate (25 mm)
#   h_low = clamp(h_floor, H_LOW, h_nom).  Config: [ge_adaptive] + [ge_adaptive_<vehicle>] (keys HRM_*), merged into K by the scheduler.
#   Entry (all, continuously for T_ENTER s; T_REENTRY s after an exit, T_REENTRY_FAULT after a sensor fault):
#     CRUISE mode, FD h_cmd = H_NOM (+/- H_NOM_TOL), FD low_ok, turn director idle, |phi| <= PHI_ENTER, V in [V_LO, V_HI],
#     ToF/IMU/pitot healthy (tof_ok, imu_ok, real pitot, ToF reject rate <= REJ_ENTER, no re-seed), A_wave <= A_ENTER, sigma_u*G_KPK <= G_ENTER,
#     h_floor <= h_nom - DH_MIN (worth going down).
#   Exit (any): the same tests with wider (hysteresis) limits *_EXIT.  Sensor fault (tof_ok/imu_ok false, pitot lost, ToF re-seed, reject rate > REJ_EXIT)
#     -> fail-safe: the decrement is dropped at once (command = nominal; the HT reference model climbs at UPMAX).
#   Rate limits: descend HRM_RATE_DN, climb HRM_RATE_UP (m/s) on the decrement.
#   [2026-12-16 smoothing, t1344u] the decrement follows a 2nd-order acceleration-limited S-curve (gea_shape, src/gea_core.jl: HRM_SHAPE, HRM_ACC_DN, HRM_ACC_UP)
#     for low-cruise entry and normal climb-back; sea-state / gust driven climbs (reasons 6, 7, 8 and a rising floor while low) and a power cut keep the legacy fast ramp; a sensor fault still drops dh to 0 at once.
Base.@kwdef mutable struct HrmState
    on::Bool = false; dh::Float64 = 0.0; dhd::Float64 = 0.0; t_ok::Float64 = 0.0; t_exit::Float64 = -1e9; t_fault::Float64 = -1e9
    nres0::Int = -1; floor::Float64 = NaN; reason::Int = 0; t_low::Float64 = 0.0; n_enter::Int = 0; n_exit::Int = 0; n_fault::Int = 0
end
hk(K, k, d) = Float64(get(K, k, d))
"reason codes (first failing test, 0 = all OK): 1 disabled/not cruise 2 FD inhibit 3 turn/bank 4 airspeed 5 sensor 6 waves 7 gust 8 floor 9 dwell"
function hrm_step!(H::HrmState, B::IsmBus, FD::FlightDirectorCmd, M, F, K, hc, t, dt)
    hk(K, "HRM_ENABLE", 0.0) < 0.5 && (H.on = false; H.dh = 0.0; H.dhd = 0.0; H.reason = 1; return hc)
    # eligibility: only while the FD commands the nominal cruise height (other commanded heights - test steps, turn heights - pass through untouched)
    if abs(hc - hk(K, "HRM_H_NOM", 0.110)) > hk(K, "HRM_H_NOM_TOL", 0.002) || M.mode != :CRUISE_HEADING_HOLD
        H.on && (H.on = false; H.t_exit = t; H.n_exit += 1); H.dh = 0.0; H.dhd = 0.0; H.t_ok = 0.0; H.reason = 1; return hc
    end
    hnom = hc
    g_adm = max(hk(K, "HRM_G_MIN", 0.5), hk(K, "HRM_G_KPK", 3.0) * B.gust_u_rms)
    H.floor = hk(K, "HRM_D_FLOAT", 0.030) + B.wave_amp_est + hk(K, "HRM_S_G", 0.034) * g_adm + hk(K, "HRM_E_SENS", 0.010) + hk(K, "HRM_M_CLR", 0.025)
    hlow = clamp(H.floor, hk(K, "HRM_H_LOW", 0.085), hnom)
    H.nres0 < 0 && (H.nres0 = B.n_tof_reseed)
    fault = !B.tof_ok || !B.imu_ok || B.synth_airspeed || B.pitot_lost_latched || B.n_tof_reseed != H.nres0 || B.tof_rej_rate > hk(K, "HRM_REJ_EXIT", 2.0)
    H.nres0 = B.n_tof_reseed
    sel(enter, kx) = H.on ? hk(K, kx * "_EXIT", 0.0) : hk(K, kx * "_ENTER", 0.0)
    r = 0
    if !FD.low_ok || FD.power_cut; r = 2
    elseif F.tph != 0 || abs(rad2deg(B.phi_est)) > sel(true, "HRM_PHI"); r = 3
    elseif !(hk(K, "HRM_V_LO", 13.0) - (H.on ? hk(K, "HRM_V_HYS", 0.3) : 0.0) <= B.v_est <= hk(K, "HRM_V_HI", 15.5) + (H.on ? hk(K, "HRM_V_HYS", 0.3) : 0.0)); r = 4
    elseif fault || (!H.on && B.tof_rej_rate > hk(K, "HRM_REJ_ENTER", 1.0)); r = 5
    elseif B.wave_amp_est > sel(true, "HRM_A"); r = 6
    elseif hk(K, "HRM_G_KPK", 3.0) * B.gust_u_rms > sel(true, "HRM_G"); r = 7
    elseif H.floor > hnom - hk(K, "HRM_DH_MIN", 0.005); r = 8 end
    if fault && (H.on || H.dh > 0)
        H.n_fault += 1; H.t_fault = t; H.dh = 0.0; H.dhd = 0.0                      # fail-safe: straight back to the nominal command
    end
    if r == 0 && !H.on
        H.t_ok += dt
        hold = t - H.t_exit < hk(K, "HRM_T_REENTRY", 8.0) || t - H.t_fault < hk(K, "HRM_T_REENTRY_FAULT", 20.0)
        if H.t_ok >= hk(K, "HRM_T_ENTER", 3.0) && !hold; H.on = true; H.n_enter += 1 else r = 9 end
    elseif r != 0
        H.t_ok = 0.0
        H.on && (H.on = false; H.t_exit = t; H.n_exit += 1)
    end
    tgt = H.on ? hnom - hlow : 0.0
    urgent = r == 6 || r == 7 || r == 8 || FD.power_cut || (r == 0 && tgt < H.dh)   # sea-state / gust driven climbs (incl. a rising floor while low): legacy fast ramp
    H.dh, H.dhd = gea_shape(H.dh, H.dhd, tgt, urgent, hk(K, "HRM_SHAPE", 0.0), hk(K, "HRM_RATE_DN", 0.020), hk(K, "HRM_RATE_UP", 0.30), hk(K, "HRM_ACC_DN", 0.02), hk(K, "HRM_ACC_UP", 1.0), dt)
    dmax = max(hnom - hk(K, "HRM_H_LOW", 0.085), 0.0); (H.dh <= 0.0 || H.dh >= dmax) && (H.dhd = 0.0); H.dh = clamp(H.dh, 0.0, dmax)
    H.reason = r; H.dh > 0.002 && (H.t_low += dt)
    hc - H.dh
end
