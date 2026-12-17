# FACS pitot-lost safe-return director (optional, PL_ENABLE = 1; 2026-12-14).  Runs at the FACS rate (20 Hz) AFTER the flight director / test scheduler and BEFORE the Mode Manager,
# so it owns the FlightDirectorCmd while engaged (placeholder for a future path planner).  Detection + airspeed hold/blend live in the ISM (ism_rm_estimator.jl):
#   B.pitot_lost_latched  = pitot invalid (NaN / out of range / spike / inconsistent with GPS) for > DEB s; stays latched until reboot (a flaky or iced tube is not trusted again)
#   B.va_conf             = confidence in the held airspeed: 1 -> 0 linearly over pitot_hold_s (2.5 s), v_est = conf * held + (1 - conf) * synthetic (GPS ground velocity - held wind vector)
# Phases (all PL_* keys in [modular_<vehicle>]):
#   SETTLE  PL_SETTLE_S (= the hold window): keep heading, ramp speed to PL_V_RTL (>= 1.2 x Vmin), raise the height command by PL_DH (ground-effect margin while blind)
#   TURN    pop-up turn (PL_TURN_CLASS 0 large / 1 medium 20 deg / 2 tight 30 deg) onto the bearing to the launch point (GPS position), skipped if already within 20 deg
#   RETURN  straight pure-pursuit leg at PL_V_RTL; the height margin is ramped out PL_DH_OFF_DIST before the cut so the standard flare starts from the 110 mm cruise height
#   LAND    PL_D_CUT m from the launch point: power cut + the standard flare director (constant-tau gentle descent, zero-bounce touchdown), then water run-out
# If the loss happens while a landing is already in progress the director only warns (phase LAND, no change to the landing).
const PL_PHASE_CODE = Dict(:NOMINAL => 0.0, :SETTLE => 1.0, :TURN => 2.0, :RETURN => 3.0, :LAND => 4.0)
Base.@kwdef mutable struct PitotRtlState
    phase::Symbol = :NOMINAL; t_eng::Float64 = NaN; t_ph::Float64 = 0.0; v_cmd::Float64 = NaN; dh::Float64 = 0.0; psi_hold::Float64 = NaN
    home_n::Float64 = 0.0; home_e::Float64 = 0.0; last_msg::Float64 = -1e9; d_cut_at::Float64 = NaN; t_cut::Float64 = NaN; dist_eng::Float64 = NaN; landing_at_loss::Bool = false
    h_nom::Float64 = NaN; h_wr::Float64 = NaN; v_nom::Float64 = NaN; v_wr::Float64 = NaN     # nominal (scheduler) commands vs what this director wrote last frame
    msgs::Vector{Tuple{Float64,Int,String}} = Tuple{Float64,Int,String}[]       # STATUSTEXT-style log: (t, MAVLink severity 2 CRITICAL / 4 WARNING / 6 INFO, text <= 50 chars)
    plog::Vector{Tuple{Float64,Symbol}} = Tuple{Float64,Symbol}[]
end
pl_wrap(a) = mod(a + pi, 2pi) - pi
function pl_say!(R::PitotRtlState, t, sev, txt)
    push!(R.msgs, (t, sev, first(txt, 50))); R.last_msg = t
end
function pl_phase!(R::PitotRtlState, ph, t); R.phase = ph; R.t_ph = t; push!(R.plog, (t, ph)) end
function pitot_rtl_step!(R::PitotRtlState, FD::FlightDirectorCmd, O::FacsOut, B::IsmBus, M::ModeMgr, F::FacsState, K, t, dt)
    O.pl_phase = PL_PHASE_CODE[R.phase]
    Float64(get(K, "PL_ENABLE", 0.0)) > 0.5 || return nothing
    kk(k, d) = Float64(get(K, k, d))
    have_pos = B.gps_ok && !isnan(B.pos_n) && !isnan(B.pos_e)
    dn = R.home_n - B.pos_n; de = R.home_e - B.pos_e; dist = have_pos ? hypot(dn, de) : NaN; brg = have_pos ? atan(de, dn) : B.psi_est
    d_cut = kk("PL_D_CUT", 62.0)
    if R.phase == :NOMINAL
        B.pitot_lost_latched || return nothing
        R.t_eng = t; R.psi_hold = B.psi_est; R.dist_eng = dist; R.landing_at_loss = (FD.mode_req == :LAND || M.mode == :LANDING_FLARE)
        if R.landing_at_loss
            pl_say!(R, t, 2, "PITOT LOST: LANDING IN PROGRESS"); pl_phase!(R, :LAND, t)
        else
            pl_say!(R, t, 2, "PITOT LOST: HOLD/SYNTH ASPD, RTL ENGAGED"); pl_phase!(R, :SETTLE, t)
        end
        O.pl_phase = PL_PHASE_CODE[R.phase]
    end
    R.landing_at_loss && return nothing                                  # landing already running: warn only
    ph = R.phase
    # ---- speed: ramp to the RTL speed (never below PL_V_RTL, which is >= 1.2 x Vmin)
    vnom = (FD.v_cmd == R.v_wr) ? R.v_nom : FD.v_cmd; R.v_nom = vnom; isnan(R.v_cmd) && (R.v_cmd = vnom)
    vt = min(vnom, kk("PL_V_RTL", 13.0)); F.tph != 0 && (vt = max(vt, R.v_cmd))      # never slow down while a pop-up turn is in progress (stall margin at bank: 12.5 m/s mid-turn stalled, CL/CLmax 1.03)
    R.v_cmd += clamp(vt - R.v_cmd, -kk("PL_DV_RATE", 1.0) * dt, kk("PL_DV_RATE", 1.0) * dt); FD.v_cmd = R.v_cmd; R.v_wr = FD.v_cmd
    # ---- height: ground-effect margin while the airspeed is blind (the 110 mm cruise requirement itself is untouched)
    want_dh = (ph == :SETTLE || ph == :TURN || (ph == :RETURN && (isnan(dist) || dist > d_cut + kk("PL_DH_OFF_DIST", 15.0)))) ? kk("PL_DH", 0.010) : 0.0
    R.dh += clamp(want_dh - R.dh, -kk("PL_DH_RATE", 0.04) * dt, kk("PL_DH_RATE", 0.04) * dt); hnom = (FD.h_cmd == R.h_wr) ? R.h_nom : FD.h_cmd; R.h_nom = hnom; FD.h_cmd = hnom + R.dh; R.h_wr = FD.h_cmd
    if ph != :LAND; FD.mode_req = :NONE; FD.power_cut = false end
    if ph == :SETTLE
        F.tph == 0 && !isnan(FD.psi_cmd) && (FD.psi_cmd = R.psi_hold); F.tph == 0 && (FD.turn_class = :none)
        if t - R.t_ph >= kk("PL_SETTLE_S", 2.5) && F.tph == 0
            err = abs(pl_wrap(brg - B.psi_est))
            if err > deg2rad(20); F.done = false; pl_phase!(R, :TURN, t); pl_say!(R, t, 6, "PITOT LOST: RTL TURN")
            else pl_phase!(R, :RETURN, t); pl_say!(R, t, 6, "PITOT LOST: RTL LEG") end
        end
    elseif ph == :TURN
        FD.turn_class = (:large, :medium, :tight)[clamp(round(Int, kk("PL_TURN_CLASS", 1.0)), 0, 2) + 1]
        FD.psi_cmd = pl_wrap(B.psi_est + clamp(pl_wrap(brg - B.psi_est), -2pi / 3, 2pi / 3))
        if (F.tph == 0 && t - R.t_ph > 1.0) || t - R.t_ph > 40.0; pl_phase!(R, :RETURN, t); pl_say!(R, t, 6, "PITOT LOST: RTL LEG") end
    elseif ph == :RETURN
        FD.turn_class = :none; FD.psi_cmd = brg
        if have_pos && dist <= d_cut
            R.d_cut_at = dist; R.t_cut = t; pl_phase!(R, :LAND, t); pl_say!(R, t, 6, "PITOT LOST: RTL LAND, POWER CUT")
        end
    end
    if R.phase == :LAND && !R.landing_at_loss
        FD.mode_req = :LAND; FD.power_cut = true; FD.turn_class = :none; FD.psi_cmd = brg
    end
    if R.phase != :LAND && t - R.last_msg >= kk("PL_MSG_PERIOD", 5.0)
        pl_say!(R, t, 4, "PITOT LOST: RTL ACTIVE " * (isnan(dist) ? "NO GPS" : string(round(Int, dist)) * " m TO HOME"))
    end
    nothing
end
