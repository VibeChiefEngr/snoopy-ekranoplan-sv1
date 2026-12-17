# PFCS attitude hold: height authority  theta_c = theta_ff + bank_ff + flare_bias + K_HP*(h_ref - h) + K_HD*(hdot_ref - hdot) + I_h
#                     attitude authority theta_c = FACS theta_hold (recovery, touchdown).   Roll: phi_c -> p_c.   Output: q_c, p_c (deg/s, rad/s)
const QCMD_MAX = Ref(20.0)    # deg/s pitch-rate command limit ([ardupilot] qcmd_max_dps -> PTCH2SRV_RMAX_UP/DN)
function pfcs_attitude_hold(O::FacsOut, B::IsmBus, G, thff, t)
    phi = B.phi_est; th = B.theta_est
    if O.height_auth
        href = O.h_ref + O.hdot_ref * (t - O.t_ref)          # reference extrapolated between 20 Hz FACS frames
        thc = thff + thff * (1 / max(cos(phi), 0.5) - 1) + O.flare_bias_deg + G.K_HP * (href - B.h_est) + G.K_HD * (O.hdot_ref - B.hdot_est) + O.ihi_deg
    else
        thc = O.theta_hold_deg
    end
    thc = clamp(thc, G.PTCH_MIN, G.PTCH_MAX)
    qff = G0 * tan(phi) / max(B.v_est, 5) * sin(phi) * cos(th)
    qn = clamp(G.K_TH * (thc - rad2deg(th)) + rad2deg(qff), -QCMD_MAX[], QCMD_MAX[]); pd = rad2deg(th)
    pd > G.PTCH_MAX && (qn = min(qn, 2.0 * (G.PTCH_MAX - pd))); pd < G.PTCH_MIN && (qn = max(qn, 2.0 * (G.PTCH_MIN - pd)))
    pcmd = deg2rad(clamp(G.K_PHI * (O.phi_cmd_deg - rad2deg(phi)), -G.RRATE, G.RRATE))
    (thc, qn, pcmd)
end
