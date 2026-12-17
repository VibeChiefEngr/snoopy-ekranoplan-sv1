# FACS executive (20 Hz): turn director / heading hold -> height hold | recovery attitude | flare director -> airspeed hold
Base.@kwdef mutable struct FacsState
    HT::Float64 = NaN; HTd::Float64 = 0.0; ihi::Float64 = 0.0; iv::Float64 = 0.0; bleed_t::Float64 = 0.0
    tph::Int = 0; t_ph::Float64 = 0.0; settle::Float64 = 0.0; done::Bool = false; bank::Float64 = 0.0
    t_turn::Float64 = NaN; t_roll::Float64 = NaN; t_desc::Float64 = NaN; t_done::Float64 = NaN; V_entry::Float64 = NaN
    td::Bool = false; t_td::Float64 = NaN; th_hold::Float64 = NaN; t_fl::Float64 = NaN
    hrm::HrmState = HrmState()   # [2026-12-16 GEA] adaptive cruise-height manager state
    vcs::Float64 = NaN     # [2026-12-16 GEA] slew-limited airspeed command (speed-height mixing: SHM_VCMD_RATE)
end
function facs_step!(F::FacsState, O::FacsOut, B::IsmBus, FD::FlightDirectorCmd, M::ModeMgr, G, K, tab, t, dt)
    if F.bleed_t > 0; F.ihi *= exp(-dt / 0.3); F.iv *= exp(-dt / 0.3); F.bleed_t -= dt end
    mode = M.mode; O.flare_bias_deg = 0.0; O.elev_release = 0.0
    if mode == :CRUISE_HEADING_HOLD
        hc, vc, phi, thrf = facs_turn_director!(F, B, FD, G, K, t, dt)
        hc = hrm_step!(F.hrm, B, FD, M, F, K, hc, t, dt)      # [2026-12-16 GEA] adaptive cruise height (no-op unless HRM_ENABLE = 1 and FD commands the nominal cruise)
        facs_height_hold!(F, O, B, G, hc, t, dt)
    elseif mode == :RECOVERY_HEIGHT_PITCH
        hrm_step!(F.hrm, B, FD, M, F, K, FD.h_cmd, t, dt)    # keeps the manager's fault/exit bookkeeping running (output unused outside cruise)
        hc, vc, phi, thrf = FD.h_cmd, FD.v_cmd, 0.0, NaN
        O.height_auth = false; O.theta_hold_deg = _lin(tab[1], tab[2], K["H_SAFE"]) + K["REC_DTH"]; F.HT = B.h_est; F.ihi = 0.0; O.ihi_deg = 0.0
    else   # LANDING_FLARE
        hc, vc, phi, thrf = FD.h_cmd, FD.v_cmd, 0.0, NaN
        facs_flare_director!(F, O, B, G, K, t, dt)
    end
    O.phi_cmd_deg = phi
    vr = Float64(get(K, "SHM_VCMD_RATE", 0.0))         # [2026-12-16 GEA] airspeed-command slew limit (m/s^2): a speed change ramps instead of stepping the throttle (smaller thrust-moment height kick); 0 = legacy
    # mixing only in straight IGE cruise with a trusted pitot (binding is a ground-effect cruise effect; pop-up turns fly OGE and degraded airspeed keeps
    # the legacy T4/T7e/T9-verified behaviour)
    pit_ok = !(B.synth_airspeed || B.pitot_lost || B.pitot_lost_latched) && F.tph == 0 && mode == :CRUISE_HEADING_HOLD
    if vr > 0 && pit_ok; isnan(F.vcs) && (F.vcs = vc); F.vcs += clamp(vc - F.vcs, -vr * dt, vr * dt); vc = F.vcs else F.vcs = vc end
    O.v_ref = (mode == :CRUISE_HEADING_HOLD && pit_ok) ? vc : NaN
    O.thr_cmd = facs_airspeed_hold!(F, B, FD, G, vc, thrf, dt)
    O
end
