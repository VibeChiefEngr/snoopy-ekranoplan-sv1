# PFCS SAS: ArduPlane-style pitch-rate PID and roll-rate PI (unscaled outputs; OSM applies dynamic-pressure scaling).
# One PFCS-frame command transport (scripting -> rate controller); integrators bleed (tau 0.3 s) for 1 s after a mode transition.
function pfcs_sas!(P, G, qn, pcmd, B::IsmBus, dt)
    P.qcmd = deg2rad(P.qn_prev); P.qn_prev = qn
    if P.bleed_t > 0; P.Iqs *= exp(-dt / 0.3); P.Ips *= exp(-dt / 0.3); P.bleed_t -= dt end
    err = P.qcmd - B.q_est; P.Iqs = clamp(P.Iqs + G.Iq / KAP * err * dt, -0.3 / KAP, 0.3 / KAP)
    dd = (err - P.dprev) / dt; P.dprev = err; P.dfilt += (dd - P.dfilt) * (1 - exp(-2pi * 20 * dt))
    perr = pcmd - B.p_est; P.Ips = clamp(P.Ips + G.Ip / KAP * perr * dt, -0.3 / KAP, 0.3 / KAP)
    (G.FFq / KAP * P.qcmd + G.Pq / KAP * err + P.Iqs + G.Dq / KAP * P.dfilt, G.FFp / KAP * pcmd + G.Pp / KAP * perr + P.Ips)
end
