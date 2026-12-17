# FACS height hold: HT reference model (first order KR, height-scheduled descent limit, climb limit, floor HMIN) + slow height integrator (FACS rate)
function facs_height_hold!(F, O::FacsOut, B::IsmBus, G, Hc, t, dt)
    isnan(F.HT) && (F.HT = B.h_est)
    dn = clamp(G.DN0 + G.DN1 * (F.HT - G.HMIN), G.DN0, G.DNMAX)
    F.HTd = clamp(G.KR * (max(Hc, G.HMIN) - F.HT), -dn, G.UPMAX); F.HT += F.HTd * dt
    eh = F.HT - B.h_est
    B.tof_ok && abs(eh) < 0.02 && (F.ihi = clamp(F.ihi + G.K_HI * eh * dt, -G.IMAX, G.IMAX))
    O.h_ref = F.HT; O.hdot_ref = F.HTd; O.t_ref = t; O.ihi_deg = F.ihi; O.height_auth = true; O.theta_hold_deg = NaN
end
