# PFCS gust alleviation (uses the ISM fast airspeed v_fast, tau 40 ms): airspeed schedule between the V_REF and V_REF+2 trim tables.
#   K_VSCH -> pitch-attitude increment (energy coupling), K_VSDE -> immediate elevator increment (bypasses the attitude-loop lag)
# [2026-12-16 GEA speed-height mixing] command/deviation split of the elevator schedule (config [speed_height_mix], SHM_SPLIT = 1 enables it):
#   dde = K_VSDE * (V - V_cmd) + SHM_K_DC * (V_cmd - V_REF),  V_cmd = FACS slew-limited airspeed command (FacsOut.v_ref).
#   The planned (commanded) part of a speed change gets the exact plant trim schedule (K_DC = 1: no steady binding, no over-trim that the height loop has
#   to fight); deviations from the command (gusts, capture from a slow splice) keep the tuned high gain K_VSDE.  SHM_SPLIT = 0 -> legacy K_VSDE * (V - V_REF).
function pfcs_gust_alleviation!(P, G, tab, h_ref, th0, de0, Va, dt, K=nothing, vref=NaN)
    isnan(P.Vf) && (P.Vf = Va); P.Vf += (Va - P.Vf) * (G.TVF <= 0 ? 1.0 : 1 - exp(-dt / G.TVF))
    dV = clamp(P.Vf - G.V_REF, -2.5, 2.5)
    kde = G.K_VSDE * dV
    if K !== nothing && Float64(get(K, "SHM_SPLIT", 0.0)) > 0.5 && !isnan(vref)
        kde = G.K_VSDE * clamp(P.Vf - vref, -2.5, 2.5) + Float64(get(K, "SHM_K_DC", 1.0)) * clamp(vref - G.V_REF, -2.5, 2.5)
    end
    (G.K_VSCH * dV / G.DV_TAB * (_lin(tab[1], tab[4], h_ref) - th0), kde / G.DV_TAB * (_lin(tab[1], tab[5], h_ref) - de0))
end
# [2026-12-16 GEA] throttle -> elevator mixing: the thrust line sits z_T above the CG, so a throttle change pitches the craft (nose down for more thrust)
#   and starts a height excursion before the speed changes.  FF elevator (deg) = SHM_K_TDE * z_T * dT / (q S c Cm_de), dT from the throttle command
#   through a first-order ESC-lag model (SHM_TAU_ESC) and the trim-point thrust slope (computed by the scheduler from the prop table: K["_dTdthr"]).
function pfcs_thrust_moment_ff!(P, O, B, K, dt)
    k = Float64(get(K, "SHM_K_TDE", 0.0)); k == 0 && return 0.0
    isnan(P.thr_f) && (P.thr_f = K["_thr0"]); P.thr_f += (O.thr_cmd - P.thr_f) * (1 - exp(-dt / Float64(get(K, "SHM_TAU_ESC", 0.08))))
    V = max(B.v_est, 5.0); qSc = 0.5 * 1.225 * V^2 * K["_S"] * K["_c"]
    dT = (P.thr_f - K["_thr0"]) * K["_dTdthr"]
    P.dde_T = k * rad2deg(K["_zT"] * dT / (qSc * K["_Cmde"]))
    O.height_auth ? P.dde_T : 0.0
end
