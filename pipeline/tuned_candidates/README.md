# Tuned-gain candidates (Julia controls_tuning, geometry-derived plant, Dyad A2 servo)
Each folder = one flown, labelled candidate: `tuned.parm` / `tuned_sets.txt` (ArduPlane RLL/PTCH rate PID + SGT_* Lua gains), loops_bode.csv, controls_tuning.json, params.json (mass/CG/linkage/split used), sitl_turns.json and the SITL physics/telemetry logs of the validation flights.
ASSUMPTION in every candidate: aero_what_if Cn_beta = +0.05 (raw VLM Cn_beta -0.007 gives a RHP zero in aileron->roll-rate, untunable; an OpenFOAM sideslip run is needed to replace the what-if).
