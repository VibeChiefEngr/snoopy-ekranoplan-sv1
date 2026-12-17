# Signal buses between the aerospace-style layers  ISM -> Mode Manager -> FACS -> PFCS -> OSM  (SI units; angles rad unless *_deg)
"ISM output: the ONLY view of the vehicle the control laws get (estimates + LRU health / fault flags)."
Base.@kwdef mutable struct IsmBus
    h_est::Float64 = NaN; hdot_est::Float64 = 0.0; v_est::Float64 = NaN; v_fast::Float64 = NaN; vg_est::Float64 = NaN
    phi_est::Float64 = 0.0; theta_est::Float64 = 0.0; psi_est::Float64 = 0.0
    p_est::Float64 = 0.0; q_est::Float64 = 0.0; r_est::Float64 = 0.0
    ay_est::Float64 = 0.0; az_est::Float64 = 0.0           # lateral specific force (ball) and vertical accel, m/s^2
    tof_ok::Bool = true; pitot_ok::Bool = true; imu_ok::Bool = true; gps_ok::Bool = true; synth_airspeed::Bool = false
    pitot_lost::Bool = false; pitot_lost_latched::Bool = false; va_conf::Float64 = 1.0     # pitot-lost fallback (ISM): momentary loss, debounced latch, confidence in the held airspeed
    pos_n::Float64 = NaN; pos_e::Float64 = NaN; h_baro::Float64 = NaN; hfb_mode::Bool = false     # GPS position (sim N/E frame), baro height rel. launch, baro-aided height fusion mode
    tof_raw::Float64 = NaN; v_raw::Float64 = NaN; n_glint_rej::Int = 0; n_pitot_rej::Int = 0
    # [2026-12-16 GEA] sea-state / turbulence / ToF-consistency estimates for the adaptive cruise height (FACS height-reference manager)
    wave_amp_est::Float64 = 0.0; wave_sig::Float64 = 0.0; gust_u_rms::Float64 = 0.0; gust_sig::Float64 = 0.0; tof_rej_rate::Float64 = 0.0; n_tof_reseed::Int = 0
end
"Flight director command: today written by the test scheduler, later by a path planner (valid=false -> hold last)."
Base.@kwdef mutable struct FlightDirectorCmd
    h_cmd::Float64 = 0.110; psi_cmd::Float64 = NaN; v_cmd::Float64 = 14.0
    mode_req::Symbol = :NONE; valid::Bool = true
    turn_class::Symbol = :none          # :large (IGE, no pop-up) | :medium (20 deg pop-up) | :tight (30 deg pop-up)
    power_cut::Bool = false
    low_ok::Bool = true                 # [2026-12-16 GEA] planner permission for the adaptive low cruise (cleared e.g. before the landing approach)
end
"FACS -> PFCS (outer-loop references, held between 20 Hz frames)."
Base.@kwdef mutable struct FacsOut
    h_ref::Float64 = 0.1; hdot_ref::Float64 = 0.0; t_ref::Float64 = 0.0; ihi_deg::Float64 = 0.0
    phi_cmd_deg::Float64 = 0.0; thr_cmd::Float64 = 0.5
    height_auth::Bool = true; theta_hold_deg::Float64 = NaN; flare_bias_deg::Float64 = 0.0
    pl_phase::Float64 = 0.0          # pitot-lost director phase code (0 nominal, 1 settle, 2 turn, 3 return, 4 land)
    elev_release::Float64 = 0.0       # 0..1: blend the elevator to centre (de = 0), on the water after touchdown
    v_ref::Float64 = NaN                 # [2026-12-16 GEA] slew-limited airspeed command (FACS) -> PFCS speed-height mixing
end
seth!(F::FlightDirectorCmd, h) = (F.h_cmd = h)
