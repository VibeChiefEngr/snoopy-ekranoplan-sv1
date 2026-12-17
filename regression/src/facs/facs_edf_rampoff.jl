# FACS EDF ramp-off director (port of snoopy_edf_rampoff.lua). The state machine itself (Ramp / RampState / ramp_step!) lives in
# plant/takeoff/edf_rampoff.jl and is shared with the planar takeoff plant (T2/T6a); this module owns the per-vehicle configuration:
#   SV1: speed-only trigger 8.0 m/s (height trigger optional: rampoff_h_enable / SNER_H_EN)
# [v10d 2026-12-14] optional per-vehicle SNER_DEB / SNER_DEBM / SNER_RAMP (rampoff_deb_s, rampoff_deb_integrating, rampoff_ramp_s); absent = legacy 0.15 s continuous hold, 0.40 s ramp
facs_edf_rampoff_cfg(vc) = Ramp(v_on=Float64(vc["rampoff_v_on"]), h_on=(vc["rampoff_h_enable"] ? Float64(vc["rampoff_h_on"]) : Inf),
                                t_deb=Float64(get(vc, "rampoff_deb_s", 0.15)), deb_int=Bool(get(vc, "rampoff_deb_integrating", false)), t_ramp=Float64(get(vc, "rampoff_ramp_s", 0.40)))
"Replay check on a T2 trace: first row where the FACS trigger condition holds (V >= v_on or h_w >= h_on)."
function facs_edf_rampoff_trigger(R, t, V, h)
    j = findfirst(i -> V[i] >= R.v_on || h[i] >= R.h_on, eachindex(t)); j === nothing ? NaN : t[j]
end
