# Mode Manager (FACS rate, 20 Hz): flight-mode logic, explicit integrator bleed/reset on transitions, rate- vs attitude- vs height-authority.
const MODES = (:STARTUP_PREFLIGHT, :WATER_TAXI_TAKEOFF, :LIFTOFF_TRANSITION, :CRUISE_HEADING_HOLD, :RECOVERY_HEIGHT_PITCH, :LANDING_FLARE)
mode_code(m::Symbol) = Float64(findfirst(==(m), MODES))
# which loop owns the pitch axis in each mode (PFCS reads FacsOut.height_auth / theta_hold_deg)
const AUTHORITY = Dict(:STARTUP_PREFLIGHT => :none, :WATER_TAXI_TAKEOFF => :rate, :LIFTOFF_TRANSITION => :attitude, :CRUISE_HEADING_HOLD => :height,
                       :RECOVERY_HEIGHT_PITCH => :attitude, :LANDING_FLARE => :height_then_attitude)
Base.@kwdef mutable struct ModeMgr
    mode::Symbol = :CRUISE_HEADING_HOLD; t_enter::Float64 = 0.0; t_ok::Float64 = 0.0
    log::Vector{Tuple{Float64,Symbol}} = Tuple{Float64,Symbol}[]
    H_CRIT::Float64 = 0.030; H_OK::Float64 = 0.060; T_OK::Float64 = 1.0; T_LOSS::Float64 = 0.5; t_bad::Float64 = 0.0
    # boot interlocks (PREFLIGHT/IBIT -> TAKEOFF): all three must be true; default false = fail-safe
    ibit_pass::Bool = false; edf_armed::Bool = false; batt_ok::Bool = false; n_blocked::Int = 0
end
function mode_step!(M::ModeMgr, F, P, B::IsmBus, FD::FlightDirectorCmd, t, dt)
    new = M.mode
    M.t_bad = B.tof_ok ? 0.0 : M.t_bad + dt          # ToF-invalid persistence (the ISM already waited T_INVALID = 0.5 s)
    if M.mode == :CRUISE_HEADING_HOLD
        if FD.mode_req == :LAND; new = :LANDING_FLARE
        elseif M.t_bad >= M.T_LOSS || B.h_est < M.H_CRIT; new = :RECOVERY_HEIGHT_PITCH end
    elseif M.mode == :RECOVERY_HEIGHT_PITCH
        M.t_ok = (B.tof_ok && B.h_est > M.H_OK) ? M.t_ok + dt : 0.0
        if FD.mode_req == :LAND; new = :LANDING_FLARE elseif M.t_ok >= M.T_OK; new = :CRUISE_HEADING_HOLD end
    elseif M.mode == :STARTUP_PREFLIGHT
        if FD.mode_req == :TAKEOFF
            (M.ibit_pass && M.edf_armed && M.batt_ok) ? (new = :WATER_TAXI_TAKEOFF) : (M.n_blocked += 1)
        end
    end
    new == M.mode && return M.mode
    # ---- transition actions: integrators bleed (tau 0.3 s) instead of jumping; reference model re-seeded at the current estimate
    F.bleed_t = 1.0; P.bleed_t = 1.0
    new == :CRUISE_HEADING_HOLD && (F.HT = B.h_est; F.HTd = 0.0; F.ihi = 0.0)
    new == :LANDING_FLARE && (F.ihi = 0.0)
    new == :RECOVERY_HEIGHT_PITCH && (F.ihi = 0.0; F.tph = 0)
    push!(M.log, (t, new)); M.mode = new; M.t_enter = t; M.t_ok = 0.0
    M.mode
end
"Takeoff-phase replay of the mode logic on a planar T2 trace (t, V, h_w, F_water): returns mode per row."
function mode_replay_takeoff(t, V, h, Fw; h_cruise=0.100)
    m = Symbol[]; cur = :STARTUP_PREFLIGHT
    for j in eachindex(t)
        cur == :STARTUP_PREFLIGHT && t[j] >= 0.0 && (cur = :WATER_TAXI_TAKEOFF)
        cur == :WATER_TAXI_TAKEOFF && Fw[j] <= 1e-6 && h[j] > 0.0 && (cur = :LIFTOFF_TRANSITION)
        cur == :LIFTOFF_TRANSITION && h[j] >= 0.9 * h_cruise && (cur = :CRUISE_HEADING_HOLD)
        push!(m, cur)
    end
    m
end
"Battery sanity for takeoff ([ibit] config): per-cell resting voltage inside [vmin, vmax] and SoC >= soc_min."
function batt_sane(v, soc, C=IBITC[])
    vpc = v / Int(get(C, "batt_cells", 3))
    Float64(get(C, "batt_vmin_cell", 3.7)) <= vpc <= Float64(get(C, "batt_vmax_cell", 4.25)) && soc >= Float64(get(C, "batt_soc_min", 60.0))
end
