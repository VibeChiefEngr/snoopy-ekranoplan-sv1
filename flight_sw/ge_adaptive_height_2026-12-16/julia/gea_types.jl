# Minimal stand-ins for the simulator bus / state types the height manager reads (SV1 reference, standalone).
# Only the fields used by hrm_step! are declared; units SI, angles in rad.
Base.@kwdef mutable struct IsmBus
    phi_est::Float64 = 0.0; v_est::Float64 = 14.0; tof_ok::Bool = true; imu_ok::Bool = true; synth_airspeed::Bool = false
    pitot_lost::Bool = false; pitot_lost_latched::Bool = false; n_tof_reseed::Int = 0; tof_rej_rate::Float64 = 0.0
    wave_amp_est::Float64 = 0.0; gust_u_rms::Float64 = 0.0
end
Base.@kwdef mutable struct FlightDirectorCmd
    low_ok::Bool = true; power_cut::Bool = false
end
Base.@kwdef mutable struct ModeState
    mode::Symbol = :CRUISE_HEADING_HOLD
end
Base.@kwdef mutable struct TurnState
    tph::Int = 0            # turn-director phase, 0 = idle (straight)
end
