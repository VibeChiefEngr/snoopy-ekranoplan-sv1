# Speed-height mixing (SV1 reference, standalone): airspeed-command slew + command/deviation split of the elevator feed-forward.
# Mirrors the simulator FACS airspeed path and PFCS gust alleviation for the adaptive cruise height work (2026-12-16).
lin_clamped(xs, ys, x) = (x <= xs[1] ? ys[1] : x >= xs[end] ? ys[end] : (i = searchsortedlast(xs, x); w = (x - xs[i]) / (xs[i+1] - xs[i]); ys[i] * (1 - w) + ys[i+1] * w))
"(vc, vcs, v_ref) = shm_vcmd(vcs, K, vc, pit_ok, cruise, dt): slew-limit the airspeed command at SHM_VCMD_RATE (m/s^2) in straight cruise with a trusted pitot"
function shm_vcmd(vcs, K, vc, pit_ok, cruise, dt)
    vr = Float64(get(K, "SHM_VCMD_RATE", 0.0))
    if vr > 0 && pit_ok; isnan(vcs) && (vcs = vc); vcs += clamp(vc - vcs, -vr * dt, vr * dt); vc = vcs else vcs = vc end
    (vc, vcs, (cruise && pit_ok) ? vc : NaN)
end
"elevator feed-forward (deg) = trim schedule at h_ref + speed schedule; with SHM_SPLIT the deviation from v_ref uses K_VSDE and the commanded part SHM_K_DC"
function shm_de_ff(T, K, href, va, vref)
    de0 = lin_clamped(T["h_m"], T["de0_deg"], href)
    dV = clamp(va - T["V_REF"], -2.5, 2.5); kde = T["K_VSDE"] * dV
    if Float64(get(K, "SHM_SPLIT", 0.0)) > 0.5 && !isnan(vref)
        kde = T["K_VSDE"] * clamp(va - vref, -2.5, 2.5) + Float64(get(K, "SHM_K_DC", 1.0)) * clamp(vref - T["V_REF"], -2.5, 2.5)
    end
    de0 + kde / T["DV_TAB"] * (lin_clamped(T["h_m"], T["de1_deg"], href) - de0)
end
