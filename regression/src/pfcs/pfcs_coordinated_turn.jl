# PFCS coordinated turn: ball-in-center from the IMU lateral specific force a_y (no truth sideslip), yaw-rate damping about the
# coordinated-turn rate, plus aileron->rudder mix (ArduPlane KFF_RDDRMIX).  K_AY = K_BETA * m / (q S |CY_beta|) * K_AY_SCALE at cruise.
function pfcs_coordinated_turn(P, G, K, B::IsmBus, n_ail)
    rc = G0 / max(B.v_est, 5) * sin(B.phi_est)
    clamp(-P.K_AY * B.ay_est + G.K_YR * (rc - B.r_est) + K["KFF_RDDRMIX"] * n_ail, -1, 1)
end
