# FACS flare director (LANDING_FLARE), simplified 2026-12-12 for PDR:
#   1) constant-tau flare: the height reference decays exponentially toward FLARE_AIM (below first water contact), hdot_ref = -(HT - AIM)/TAU
#      (>= FLARE_SINK_MIN), so the commanded sink shrinks smoothly with height; the height integrator is frozen (no trim jump at power cut);
#   2) pitch-up flare bias ramped in over FLARE_TBIAS after the cut (time-based: no height feedback through the bias);
#   3) touchdown latch (h_est < H_TD or an accel spike near the water): throttle latched off, height loop off, pitch held at the
#      touchdown attitude relaxing toward TH_PLANT_DEG for REL_DELAY, then the elevator servo is released to centre (SERVO trim, REL_TO_TRIM = 1) over REL_T (OSM blend), so nothing fights the water.
function facs_flare_director!(F, O::FacsOut, B::IsmBus, G, K, t, dt)
    isnan(F.t_fl) && (F.t_fl = t; F.HT = B.h_est)
    if !F.td
        aim = K["FLARE_AIM"]
        F.HTd = F.HT > aim ? -max((F.HT - aim) / K["FLARE_TAU"], K["FLARE_SINK_MIN"]) : 0.0
        F.HT = max(aim, F.HT + F.HTd * dt)
        O.h_ref = F.HT; O.hdot_ref = F.HTd; O.t_ref = t; O.ihi_deg = F.ihi; O.height_auth = true; O.theta_hold_deg = NaN; O.elev_release = 0.0
        O.flare_bias_deg = K["FLARE_DEG"] * clamp((t - F.t_fl) / K["FLARE_TBIAS"], 0.0, 1.0)
        if B.h_est < K["H_TD"] || (B.az_est > K["AZ_TD"] && B.h_est < 0.06)
            F.td = true; F.t_td = t; F.th_hold = rad2deg(B.theta_est)
        end
    end
    if F.td
        F.th_hold += clamp(K["TH_PLANT_DEG"] - F.th_hold, -K["TH_RELAX_DPS"] * dt, K["TH_RELAX_DPS"] * dt)   # de-rotate to the planing attitude: kills residual lift
        O.height_auth = false; O.flare_bias_deg = 0.0; O.theta_hold_deg = F.th_hold
        O.elev_release = clamp((t - F.t_td - K["REL_DELAY"]) / K["REL_T"], 0.0, 1.0)
    end
end
