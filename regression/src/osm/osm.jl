# OSM (100 Hz): dynamic-pressure gain scaling, control mixing/limits, saturation flags + counters, SERVO 94/95 arbitration.
# Physical side (in scheduler.jl): DroneCAN transport delay + ES08MA II dead time, first-order servo (tau 19.3 ms), 269 deg/s slew, travel limits.
const SCALING_SPEED = Ref(13.0)
Base.@kwdef mutable struct OsmState
    Vsf::Float64 = NaN; frames::Int = 0; sat_el::Int = 0; sat_ail::Int = 0; sat_rud::Int = 0; conflicts::Int = 0; handover_frames::Int = 0; owner9495::Symbol = :popup
end
# SERVO 94/95 (scripting outputs shared by snoopy_edf_rampoff.lua and snoopy_popup.lua): exactly one owner per mode
const SERVO9495_OWNER = Dict(:STARTUP_PREFLIGHT => :edf_rampoff, :WATER_TAXI_TAKEOFF => :edf_rampoff, :LIFTOFF_TRANSITION => :edf_rampoff,
                             :CRUISE_HEADING_HOLD => :popup, :RECOVERY_HEIGHT_PITCH => :popup, :LANDING_FLARE => :popup)
"Grant SERVO 94/95 to the mode's owner (EDF ramp-off keeps it until its ramp finishes); simultaneous writes are conflicts."
function osm_arbitrate!(S::OsmState, mode, req_edf, req_popup)
    own = SERVO9495_OWNER[mode]
    own == :popup && req_edf != 0 && (own = :edf_rampoff; S.handover_frames += 1)     # rampoff keeps the channel until its ramp has finished
    req_edf != 0 && req_popup != 0 && (S.conflicts += 1)                               # both scripts writing in the same frame = conflict
    S.owner9495 = own; own == :edf_rampoff ? req_edf : req_popup
end
function osm_step!(S::OsmState, G, n_q, n_p, n_r, n_ff, n_ga, Va, dt, mode)
    isnan(S.Vsf) && (S.Vsf = Va); S.Vsf += (Va - S.Vsf) * (1 - exp(-dt / G.TVS))
    scal = clamp(SCALING_SPEED[] / max(S.Vsf, 5), 0.5, 2.0)^2   # ArduPlane SCALING_SPEED ([ardupilot] scaling_speed), ~1/q
    el_u = scal * n_q + n_ff + n_ga; ail_u = scal * n_p; rud_u = n_r
    S.frames += 1; abs(el_u) >= 1 && (S.sat_el += 1); abs(ail_u) >= 1 && (S.sat_ail += 1); abs(rud_u) >= 1 && (S.sat_rud += 1)
    osm_arbitrate!(S, mode, 0.0, 0.0)                             # in flight: rampoff idle (0), popup holds no EDF demand
    (clamp(el_u, -1, 1), clamp(ail_u, -1, 1), clamp(rud_u, -1, 1))
end
"EDF arming interlock: SERVO 94/95 forced to 0 (SERVOn_MIN) unless the EDFs are armed; otherwise normal ownership arbitration."
osm_edf_output(S::OsmState, mode, armed::Bool, req_edf, req_popup) = armed ? osm_arbitrate!(S, mode, req_edf, req_popup) : 0.0
"Physical actuator chain per surface: DroneCAN transport + servo dead time FIFO (nd ticks), first-order servo tau, slew limit (normalised units/s)."
mutable struct ServoChain; buf::Vector{Float64}; s::Float64; tau::Float64; rate::Float64; end
ServoChain(nd::Int, tau, rate) = ServoChain(fill(0.0, nd), 0.0, tau, rate)
function servo_chain_step!(C::ServoChain, cmd_now, bi, dt)
    c = C.buf[bi]; C.buf[bi] = cmd_now
    C.s += clamp((c - C.s) / C.tau, -C.rate, C.rate) * dt
    C.s
end
