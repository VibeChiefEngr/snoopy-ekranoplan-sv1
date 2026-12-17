# FACS airspeed hold: throttle PI on the ISM airspeed (synthetic airspeed during pitot failover); power cut / touchdown latch -> 0
function facs_airspeed_hold!(F, B::IsmBus, FD::FlightDirectorCmd, G, Vc, thrf, dt)
    (FD.power_cut || F.td) && return 0.0
    ev = Vc - B.v_est; F.iv = clamp(F.iv + G.I_V * ev * dt, -30, 40)
    isnan(thrf) ? clamp(G.THR_TRIM + G.K_V * ev + F.iv, 0, 100) / 100 : thrf
end
