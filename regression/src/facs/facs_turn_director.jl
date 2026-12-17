# FACS turn director + heading hold.
#   :large  - gentle IGE turn, NO pop-up: step up to LARGE_H (tip clearance rule), bank LARGE_BANK (8-10 deg), roll out on heading, step back down
#   :medium - 20 deg pop-up (snoopy_popup.lua state machine: speed up, climb to H_TURN, bank when phimax(h) allows, roll out, descend)
#   :tight  - 30 deg pop-up
phimax_rule(h) = (a = (h + 0.041) / 0.544; a >= 1 ? 90.0 : max(0.0, rad2deg(asin(max(-1, a))) - 10.8))
wrap180(a) = mod(a + 180, 360) - 180
function facs_turn_director!(F, B::IsmBus, FD::FlightDirectorCmd, G, K, t, dt)
    hc = FD.h_cmd; vc = FD.v_cmd; phi = 0.0; thrf = NaN
    h = B.h_est; V = B.v_est; psi = rad2deg(B.psi_est); phid = rad2deg(B.phi_est)
    err = isnan(FD.psi_cmd) ? 0.0 : wrap180(rad2deg(FD.psi_cmd) - psi)
    pm = h < 1.15 ? phimax_rule(h) : 45.0
    psidot = rad2deg(G0 * tan(abs(B.phi_est)) / max(V, 5)); lead = psidot * (abs(phid) / G.RRATE) * 0.5 + 2.0
    vt = vc + K["V_TURN_DELTA"]; ph = F.tph
    if ph == 0
        lim = min(pm, K["PSI_HOLD_PHI"]); phi = clamp(K["K_PSI"] * err, -lim, lim)
        if abs(err) > 20 && FD.turn_class != :none && !F.done
            F.tph = FD.turn_class == :large ? 11 : 1; F.t_ph = t
            F.bank = (FD.turn_class == :large ? K["LARGE_BANK"] : FD.turn_class == :medium ? K["MEDIUM_BANK"] : K["TIGHT_BANK"]) * sign(err)
        end
    elseif ph == 1; hc = FD.h_cmd + 0.02; vc = vt; (V >= vt - 0.3 || t - F.t_ph > 3.0) && (F.tph = 2; F.t_ph = t)
    elseif ph == 2; hc = K["H_TURN"]; vc = vt; V < vt && (thrf = 1.0)
        (phimax_rule(h) >= 0.6 * abs(F.bank) || h > 1.15) && (F.tph = 3; F.t_ph = t; F.V_entry = V; F.t_turn = t)
    elseif ph == 3; hc = K["H_TURN"]; vc = vt; phi = clamp(F.bank, -pm, pm); abs(err) <= lead && (F.tph = 4; F.t_roll = t)
    elseif ph == 4; hc = K["H_TURN"]; vc = vt; abs(phid) < 3 && (F.tph = 5; F.t_desc = t; F.ihi = 0.0; F.iv = 0.0; F.bleed_t = 1.0)
    elseif ph == 5; F.settle = abs(h - FD.h_cmd) < 0.03 ? F.settle + dt : 0.0; F.settle > 0.5 && (F.tph = 0; F.done = true; F.t_done = t)
    elseif ph == 11; hc = K["LARGE_H"]; (h >= K["LARGE_H"] - 0.008 || t - F.t_ph > 6.0) && (F.tph = 12; F.t_ph = t; F.V_entry = V; F.t_turn = t)
    elseif ph == 12; hc = K["LARGE_H"]; phi = clamp(F.bank, -pm, pm); abs(err) <= lead && (F.tph = 13; F.t_roll = t)
    elseif ph == 13; hc = K["LARGE_H"]; abs(phid) < 2 && (F.tph = 14; F.t_desc = t)
    elseif ph == 14; F.settle = abs(h - FD.h_cmd) < 0.015 ? F.settle + dt : 0.0; F.settle > 1.0 && (F.tph = 0; F.done = true; F.t_done = t)
    end
    (hc, vc, phi, thrf)
end
