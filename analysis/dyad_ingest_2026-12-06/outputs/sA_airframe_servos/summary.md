# Stage A2 - airframe servos (EMAX ES08MA II at 5.0 V): summary

| channel | split | -3 dB bandwidth [Hz] 13 m/s, a0 | 45 deg lag [Hz] 13 m/s, a0 | bandwidth range, all load cases [Hz] | torque SF 10 / 13 / 16 m/s (worst alpha) | SF rule >= 3 |
|---|---|---|---|---|---|---|
| aileron | S274 | 8.77 | 3.14 | 8.53-9.02 | 11.15 / 6.78 / 4.62 | PASS |
| aileron | S337 | 8.58 | 3.11 | 8.39-8.76 | 14.96 / 9.08 / 6.18 | PASS |
| flap | S274 | 7.73 | 3.22 | 7.54-8.22 | 11.77 / 6.97 / 4.60 | PASS |
| flap | S337 | 8.09 | 3.36 | 7.71-8.86 | 7.82 / 4.63 / 3.06 | PASS |
| elevator | both | 9.37 | 3.26 | 8.03-9.92 | 4.64 / 2.75 / 1.81 | FAIL |
| rudder | both | 8.76 | 3.13 | 7.76-9.14 | 8.52 / 5.04 / 3.33 | PASS |

**FAIL:**

- Torque SF elevator at 13 m/s, alpha 8 deg: 2.75 < 3.0 (required 0.0595 N.m vs stall 0.1634 N.m)
- Torque SF elevator at 16 m/s, alpha 0 deg: 2.10 < 3.0 (required 0.0777 N.m vs stall 0.1634 N.m)
- Torque SF elevator at 16 m/s, alpha 8 deg: 1.81 < 3.0 (required 0.0902 N.m vs stall 0.1634 N.m)

Bandwidth is the -3 dB point relative to the 0.1 Hz gain of the 2 deg describing-function response (surface deflection / command, including the 50 Hz hold, 5 ms latency, deadband and the aero-load droop); the 0.1 Hz gain itself is in `bode_metrics.csv`. Torque SF = stall torque at the servo / servo torque needed to hold full deflection (worse of the two directions and of alpha 0 / 8 deg).

## Servo model (SnoopyServoES08MA2 at the 5.0 V BEC)

- Stall torque 0.1634 N.m = 1.667 kgf.cm, no-load 0.1167 s/60 deg = 514.3 deg/s [DERIVED, linear in voltage between the 4.8 V and 6.0 V datasheet points].
- P gain Kp = 4.611 duty/rad (full drive at 12.4 deg servo error) [DERIVED: critically damped unloaded loop with J_out = 0.00011 kg.m2 [ASSUMED]]; small-signal double pole at 82.8 rad/s (time constant 12.1 ms).
- Slew check (gain not faster than the datasheet slew): the 2 deg small-signal step peaks at 0.118 of the no-load speed (rule <= 1): PASS. Check run at 0 m/s: max speed 514.3 deg/s vs no-load 514.3 deg/s; 60 deg servo step reaches 90% in 0.113 s from first motion (datasheet 0.117 s for 60 deg); 2 deg step rise 10-90% 0.0395 s (analytic 0.0406 s), delay to 10% 0.0220 s (analytic 0.0214 s incl. 15 ms mean hold + latency), overshoot 0.00%; peak current during the slew 0.67 A.
- Static-load check: simulated load torque at the end of every full-deflection step vs the static linkage/hinge-moment equations at the same servo angle: max relative difference 2.8e-09.

## 1 - steps (command at t = 0.31 s, mid-frame: mean 15 ms hold + latency)

13 m/s, alpha 0 (all load cases in `step_metrics.csv`; final error = command - final surface angle, from the deadband, the P-loop droop under the hinge moment and, for the ailerons, rod twist):

| channel | split | step [deg] | delay to 10% [ms] | rise 10-90% [ms] | overshoot [%] | settling 2% [ms] | final error [deg] |
|---|---|---|---|---|---|---|---|
| aileron | S274 | 2 | 23.5 | 36.5 | 0.09 | 80.0 | 0.295 |
| aileron | S337 | 2 | 23.5 | 36.5 | 0.05 | 79.5 | 0.263 |
| flap | S274 | 2 | 21.5 | 37.5 | 0.01 | 78.5 | 0.195 |
| flap | S337 | 2 | 21.5 | 36.5 | 0.06 | 75.1 | 0.239 |
| elevator | both | 2 | 21.5 | 33.5 | 0.26 | 69.5 | 0.333 |
| rudder | both | 2 | 21.5 | 36.0 | 0.11 | 74.5 | 0.231 |
| aileron | S274 | 5 | 23.5 | 36.5 | 0.09 | 80.0 | 0.636 |
| aileron | S337 | 5 | 23.5 | 36.5 | 0.05 | 79.5 | 0.555 |
| flap | S274 | 5 | 21.5 | 37.5 | 0.01 | 78.5 | 0.344 |
| flap | S337 | 5 | 21.5 | 36.5 | 0.06 | 75.1 | 0.459 |
| elevator | both | 5 | 21.5 | 33.5 | 0.26 | 69.5 | 0.710 |
| rudder | both | 5 | 21.5 | 36.0 | 0.11 | 74.5 | 0.449 |
| aileron | S274 | 15 | 25.0 | 39.5 | 0.04 | 84.0 | 1.716 |
| aileron | S337 | 15 | 24.5 | 40.5 | 0.02 | 86.0 | 1.483 |
| flap | S274 | 15 | 22.5 | 38.0 | 0.01 | 80.0 | 0.843 |
| flap | S337 | 15 | 22.5 | 36.5 | 0.06 | 76.5 | 1.191 |
| elevator | both | 15 | 22.5 | 35.0 | 0.24 | 72.0 | 1.970 |
| rudder | both | 15 | 22.5 | 37.5 | 0.11 | 77.0 | 1.177 |

Worst load case (16 m/s, alpha 8): final error range 0.342-3.480 deg; rise 10-90% range 31.0-39.5 ms.

## 2 - small-signal Bode (2 deg amplitude, 0.1-20 Hz, flap about 15 deg)

| channel | split | V [m/s] | alpha [deg] | 0.1 Hz gain [dB] | -3 dB BW [Hz] | 45 deg lag [Hz] | lag 1 / 2 / 5 / 10 Hz [deg] |
|---|---|---|---|---|---|---|---|
| aileron | S274 | 10 | 0 | -1.06 | 8.55 | 3.09 | 16.2 / 30.0 / 69.7 / 128.7 |
| aileron | S337 | 10 | 0 | -0.94 | 8.40 | 3.08 | 16.4 / 30.1 / 70.0 / 128.8 |
| flap | S274 | 10 | 0 | -0.27 | 7.54 | 3.07 | 13.8 / 29.2 / 70.2 / 129.2 |
| flap | S337 | 10 | 0 | -0.40 | 7.71 | 3.17 | 13.6 / 27.4 / 69.6 / 129.2 |
| elevator | both | 10 | 0 | -1.23 | 8.81 | 3.14 | 15.9 / 29.5 / 69.0 / 128.3 |
| rudder | both | 10 | 0 | -0.91 | 8.48 | 3.07 | 16.5 / 30.3 / 70.2 / 129.9 |
| aileron | S274 | 10 | 8 | -1.04 | 8.53 | 3.09 | 16.3 / 30.0 / 69.8 / 128.8 |
| aileron | S337 | 10 | 8 | -0.93 | 8.39 | 3.08 | 16.4 / 30.2 / 70.0 / 128.8 |
| flap | S274 | 10 | 8 | -0.27 | 7.55 | 3.11 | 13.8 / 28.2 / 70.0 / 129.2 |
| flap | S337 | 10 | 8 | -0.40 | 7.76 | 3.23 | 13.6 / 27.2 / 69.3 / 129.3 |
| elevator | both | 10 | 8 | -0.71 | 8.03 | 3.16 | 13.7 / 29.0 / 68.7 / 128.3 |
| rudder | both | 10 | 8 | -0.39 | 7.76 | 3.07 | 16.0 / 30.1 / 70.2 / 129.9 |
| aileron | S274 | 13 | 0 | -1.49 | 8.77 | 3.14 | 15.9 / 29.5 / 69.0 / 127.8 |
| aileron | S337 | 13 | 0 | -1.32 | 8.58 | 3.11 | 16.1 / 29.8 / 69.4 / 128.1 |
| flap | S274 | 13 | 0 | -0.44 | 7.73 | 3.22 | 13.6 / 27.2 / 69.2 / 128.4 |
| flap | S337 | 13 | 0 | -0.66 | 8.09 | 3.36 | 13.4 / 26.8 / 67.5 / 128.6 |
| elevator | both | 13 | 0 | -1.69 | 9.37 | 3.26 | 14.9 / 28.4 / 67.2 / 126.3 |
| rudder | both | 13 | 0 | -1.18 | 8.76 | 3.13 | 16.0 / 29.7 / 69.2 / 128.8 |
| aileron | S274 | 13 | 8 | -1.46 | 8.74 | 3.13 | 15.9 / 29.6 / 69.1 / 128.0 |
| aileron | S337 | 13 | 8 | -1.30 | 8.56 | 3.11 | 16.1 / 29.8 / 69.5 / 128.2 |
| flap | S274 | 13 | 8 | -0.44 | 7.79 | 3.27 | 13.6 / 27.1 / 68.7 / 128.7 |
| flap | S337 | 13 | 8 | -0.66 | 8.26 | 3.37 | 13.4 / 26.8 / 66.6 / 128.7 |
| elevator | both | 13 | 8 | -1.17 | 8.50 | 3.31 | 12.9 / 26.9 / 66.6 / 126.3 |
| rudder | both | 13 | 8 | -0.66 | 8.00 | 3.15 | 14.1 / 29.2 / 69.0 / 128.7 |
| aileron | S274 | 16 | 0 | -1.99 | 9.02 | 3.19 | 15.5 / 29.0 / 68.1 / 126.7 |
| aileron | S337 | 16 | 0 | -1.76 | 8.76 | 3.15 | 15.8 / 29.4 / 68.7 / 127.3 |
| flap | S274 | 16 | 0 | -0.66 | 8.06 | 3.36 | 13.4 / 26.7 / 67.3 / 128.0 |
| flap | S337 | 16 | 0 | -0.98 | 8.71 | 3.44 | 13.1 / 26.2 / 65.1 / 127.1 |
| elevator | both | 16 | 0 | -2.24 | 9.92 | 3.41 | 13.9 / 27.1 / 65.2 / 123.8 |
| rudder | both | 16 | 0 | -1.50 | 9.14 | 3.21 | 15.3 / 28.9 / 68.0 / 127.3 |
| aileron | S274 | 16 | 8 | -1.96 | 8.98 | 3.18 | 15.5 / 29.1 / 68.3 / 127.0 |
| aileron | S337 | 16 | 8 | -1.73 | 8.73 | 3.14 | 15.8 / 29.5 / 68.8 / 127.4 |
| flap | S274 | 16 | 8 | -0.66 | 8.22 | 3.37 | 13.4 / 26.7 / 66.4 / 128.1 |
| flap | S337 | 16 | 8 | -0.98 | 8.86 | 3.44 | 13.1 / 26.2 / 65.0 / 126.3 |
| elevator | both | 16 | 8 | -1.72 | 9.18 | 3.50 | 12.5 / 25.0 / 64.3 / 123.8 |
| rudder | both | 16 | 8 | -0.98 | 8.32 | 3.24 | 13.1 / 27.8 / 67.4 / 127.3 |

Rate-limited amplitude (`rate_limited_amplitude.csv`): max sinusoid amplitude = surface no-load rate (reduced by the alpha hinge load) / (2 pi f), capped at the travel. At 20 Hz, 16 m/s, alpha 8: aileron S274 3.1 deg, aileron S337 3.1 deg, flap S274 3.6 deg, flap S337 3.3 deg, elevator 3.5 deg, rudder 3.6 deg; the 2 deg Bode amplitude stays below the rate limit over the whole band.

Servo inertia sensitivity (elevator, 13 m/s, alpha 0):

| J_out scale | gain | J_out [kg.m2] | Kp [1/rad] | -3 dB BW [Hz] | 45 deg lag [Hz] | lag at 5 Hz [deg] |
|---|---|---|---|---|---|---|
| 1.0 | nominal | 0.00011 | 4.611 | 9.37 | 3.26 | 67.2 |
| 0.5 | re-derived (critical damping) | 5.5e-05 | 9.221 | 14.74 | 4.48 | 49.8 |
| 0.5 | fixed at nominal | 5.5e-05 | 4.611 | 8.32 | 3.32 | 65.3 |
| 2.0 | re-derived (critical damping) | 0.00022 | 2.305 | 5.68 | 2.25 | 93.9 |
| 2.0 | fixed at nominal | 0.00022 | 4.611 | 9.97 | 3.14 | 71.7 |

## 3 - torque safety factor and saturation

| channel | split | V [m/s] | alpha [deg] | required servo torque [N.m] (dir) | SF | result | torque-saturated time in full step [ms] | final surface angle, full step [deg] |
|---|---|---|---|---|---|---|---|---|
| aileron | S274 | 10 | 0 | 0.0147 (-) | 11.15 | PASS | 50.9 | 23.36 |
| aileron | S337 | 10 | 0 | 0.0109 (-) | 14.96 | PASS | 50.4 | 23.58 |
| flap | S274 | 10 | 0 | 0.0123 (+) | 13.34 | PASS | 40.9 | 29.00 |
| flap | S337 | 10 | 0 | 0.0184 (+) | 8.86 | PASS | 41.4 | 28.57 |
| elevator | both | 10 | 0 | 0.0304 (+) | 5.38 | PASS | 36.4 | 22.95 |
| rudder | both | 10 | 0 | 0.0165 (+) | 9.88 | PASS | 35.9 | 23.80 |
| aileron | S274 | 10 | 8 | 0.0144 (-) | 11.36 | PASS | 50.9 | 23.37 |
| aileron | S337 | 10 | 8 | 0.0107 (-) | 15.25 | PASS | 50.4 | 23.59 |
| flap | S274 | 10 | 8 | 0.0139 (+) | 11.77 | PASS | 41.9 | 28.88 |
| flap | S337 | 10 | 8 | 0.0209 (+) | 7.82 | PASS | 42.9 | 28.39 |
| elevator | both | 10 | 8 | 0.0352 (+) | 4.64 | PASS | 37.9 | 22.64 |
| rudder | both | 10 | 8 | 0.0192 (+) | 8.52 | PASS | 36.9 | 23.62 |
| aileron | S274 | 13 | 0 | 0.0241 (-) | 6.78 | PASS | 51.4 | 22.39 |
| aileron | S337 | 13 | 0 | 0.0180 (-) | 9.08 | PASS | 50.9 | 22.73 |
| flap | S274 | 13 | 0 | 0.0207 (+) | 7.89 | PASS | 41.4 | 28.41 |
| flap | S337 | 13 | 0 | 0.0312 (+) | 5.25 | PASS | 42.4 | 27.71 |
| elevator | both | 13 | 0 | 0.0513 (+) | 3.18 | PASS | 36.9 | 21.77 |
| rudder | both | 13 | 0 | 0.0280 (+) | 5.85 | PASS | 36.4 | 23.10 |
| aileron | S274 | 13 | 8 | 0.0237 (-) | 6.91 | PASS | 51.4 | 22.40 |
| aileron | S337 | 13 | 8 | 0.0177 (-) | 9.25 | PASS | 50.9 | 22.74 |
| flap | S274 | 13 | 8 | 0.0235 (+) | 6.97 | PASS | 42.9 | 28.21 |
| flap | S337 | 13 | 8 | 0.0353 (+) | 4.63 | PASS | 43.9 | 27.42 |
| elevator | both | 13 | 8 | 0.0595 (+) | 2.75 | FAIL | 39.9 | 21.27 |
| rudder | both | 13 | 8 | 0.0324 (+) | 5.04 | PASS | 37.9 | 22.80 |
| aileron | S274 | 16 | 0 | 0.0354 (-) | 4.62 | PASS | 52.4 | 21.27 |
| aileron | S337 | 16 | 0 | 0.0265 (-) | 6.18 | PASS | 51.4 | 21.74 |
| flap | S274 | 16 | 0 | 0.0314 (+) | 5.21 | PASS | 41.9 | 27.70 |
| flap | S337 | 16 | 0 | 0.0472 (+) | 3.46 | PASS | 42.9 | 26.71 |
| elevator | both | 16 | 0 | 0.0777 (+) | 2.10 | FAIL | 38.4 | 20.45 |
| rudder | both | 16 | 0 | 0.0423 (+) | 3.86 | PASS | 36.9 | 22.26 |
| aileron | S274 | 16 | 8 | 0.0347 (-) | 4.71 | PASS | 52.4 | 21.29 |
| aileron | S337 | 16 | 8 | 0.0260 (-) | 6.30 | PASS | 51.4 | 21.76 |
| flap | S274 | 16 | 8 | 0.0355 (+) | 4.60 | PASS | 43.9 | 27.40 |
| flap | S337 | 16 | 8 | 0.0535 (+) | 3.06 | PASS | 45.9 | 26.28 |
| elevator | both | 16 | 8 | 0.0902 (+) | 1.81 | FAIL | 42.9 | 19.73 |
| rudder | both | 16 | 8 | 0.0491 (+) | 3.33 | PASS | 39.4 | 21.84 |

Aileron torque-rod twist at full deflection (+25 deg channel command; 2 mm steel rod, G = 79 GPa, twisted from the horn at y = 0.01375 m to the aileron inboard end):

| split | twisted length [m] | rod stiffness [N.m/rad] | V [m/s] | alpha [deg] | horn-side channel angle [deg] | surface channel angle [deg] | angle lost to twist [deg] |
|---|---|---|---|---|---|---|---|
| S274 | 0.260 | 0.477 | 13 | 0 | 25.00 | 23.38 | 1.62 |
| S337 | 0.323 | 0.384 | 13 | 0 | 25.00 | 23.50 | 1.50 |
| S274 | 0.260 | 0.477 | 13 | 8 | 25.00 | 23.38 | 1.62 |
| S337 | 0.323 | 0.384 | 13 | 8 | 25.00 | 23.50 | 1.50 |
| S274 | 0.260 | 0.477 | 16 | 0 | 25.00 | 22.63 | 2.37 |
| S337 | 0.323 | 0.384 | 16 | 0 | 25.00 | 22.79 | 2.21 |
| S274 | 0.260 | 0.477 | 16 | 8 | 25.00 | 22.63 | 2.37 |
| S337 | 0.323 | 0.384 | 16 | 8 | 25.00 | 22.79 | 2.21 |

Alpha twists both rods the same way, so it cancels in (right - left)/2; the common-mode twist (mean of the two rods, from alpha and the asymmetric table) shifts both ailerons together: S274 13 m/s alpha 8: 0.17 deg, S337 13 m/s alpha 8: 0.15 deg, S274 16 m/s alpha 8: 0.24 deg, S337 16 m/s alpha 8: 0.23 deg (positive = both trailing edges up relative to the horns).

## 4 - servo current, four servos, simultaneous full steps (5 A BEC)

| split | V [m/s] | alpha [deg] | peak [A] | mean 0-0.5 s [A] | holding after [A] | result |
|---|---|---|---|---|---|---|
| S274 | 10 | 0 | 2.81 | 0.17 | 0.06 | PASS |
| S337 | 10 | 0 | 2.81 | 0.18 | 0.06 | PASS |
| S274 | 10 | 8 | 2.81 | 0.18 | 0.07 | PASS |
| S337 | 10 | 8 | 2.81 | 0.19 | 0.07 | PASS |
| S274 | 13 | 0 | 2.81 | 0.22 | 0.11 | PASS |
| S337 | 13 | 0 | 2.81 | 0.23 | 0.12 | PASS |
| S274 | 13 | 8 | 2.81 | 0.25 | 0.14 | PASS |
| S337 | 13 | 8 | 2.81 | 0.26 | 0.15 | PASS |
| S274 | 16 | 0 | 2.81 | 0.31 | 0.21 | PASS |
| S337 | 16 | 0 | 2.81 | 0.32 | 0.23 | PASS |
| S274 | 16 | 8 | 2.81 | 0.36 | 0.27 | PASS |
| S337 | 16 | 8 | 2.81 | 0.38 | 0.29 | PASS |

The peak is the instant all four servos start from rest at full duty in the same frame (4 x (0.7 A stall [ASSUMED] + 6 mA idle)); all servos share one frame phase [ASSUMED worst case]. Mean and holding current grow with the hinge load. Time series: `servo_current_full_steps_16ms_a8.csv`.

## Pipeline exports

- `servo_bode.csv` (freq_hz, mag_db, phase_deg): elevator, 13 m/s, alpha 0. Per case: `servo_bode_<channel>[_<split>]_<V>ms_a<alpha>deg.csv` (alpha added to the requested name; elevator and rudder have no split).
- `actuators_for_pipeline.json`: main `surfaces` = split S274 (as built), bw_hz at 13 m/s alpha 0, torque_sf_16 = 16 m/s worst alpha and direction; `surfaces_S337` = aileron and flap for S337. Ch values are magnitudes (model uses Ch_alpha = -0.45, Ch_delta = -0.90). small_signal_lag_s = 1/(2 pi f_-3dB) of the elevator at 13 m/s, alpha 0 = 0.01699 s.
- `propulsion_step.csv` (t_s, thrust_frac): stage-1 contra step 20% -> 80% throttle, SOC 100% (`outputs/s1_electrical/c_step_response_timeseries.csv`), t = 0 at the step (0.5 s), thrust normalized between 0.378 N (pre-step) and 5.230 N (final); 1001 rows; 63% at 0.056 s. Not rerun.

## Assumptions and model notes

- All values are tagged parameters in `dyad/snoopy_actuators.dyad`. Servo hardware: EMAX ES08MA II [DATASHEET]; stall current 0.7 A, deadband 0.2 deg (total width, +/-0.1 deg on the error), idle current 6 mA, output inertia 1.1e-4 kg.m2 (rotor ~2e-9 kg.m2 x gear ~230^2) [ASSUMED]. The current estimate is motor current linear in torque (0.2 A no-load to 0.7 A stall) times |duty| plus idle.
- Command path: 50 Hz zero-order hold + 5 ms latency [ASSUMED]. No sample-and-hold block exists in the installed libraries; the simplest equivalent is two continuous track-and-hold stages (0.2 ms windows, 0.02 ms tracking constant) inside SnoopyServo. Runs must step on the window edges (tstops) or use dtmax < 0.2 ms; `frame_tstops` in the script does this. Steps are placed mid-frame (mean delay 15 ms).
- Hinge moment H = q S c_f (Ch_alpha alpha + Ch_delta delta) with Ch_alpha = -0.45, Ch_delta = -0.90 /rad [DERIVED thin-airfoil flap theory, FLAG: not measured, no aerodynamic balance or gap effects]. Surface inertia m c^2/3 [ASSUMED uniform plate]. Linkage efficiency 0.85 applied as a load multiplier 1/eta in both directions [ASSUMED, conservative].
- Rigid linkages are small-angle (ratio = servo arm / horn radius); elevator and rudder servo arms 0.012 m [ASSUMED]. The aileron uses the CAD v6.6 servo -> surface table for both splits [ASSUMED hull linkage unchanged]; channel deflection (right - left)/2, command mapped through the inverse of that mean; the local ratio is a +/-0.5 deg finite difference on the table [ASSUMED numerics].
- Torque-rod twist: twisted length from the hull horn to the aileron inboard end, horn station y = 0.51975 - 0.506 = 0.01375 m [DERIVED: BOM rod 506 mm assumed to end at the aileron tip; replace with the CAD horn station if different]. Twist inside the aileron span (distributed hinge load) is not modelled. Rod-surface mode damping ratio 0.1 [ASSUMED]; the mode sits at ~50-60 Hz, above the 20 Hz Bode range.
- Flap Bode runs about 15 deg (mid-travel) [ASSUMED operating point]; flap full step 0 -> 30 deg only. Elevator: chord 0.0394 m [DERIVED 30% of S_t/b_t], span per half b_t/2 [DERIVED]. Rudder [CAD].
- The four servos are simulated together on a stiff 5 V supply (no BEC sag); the current check sums the four channels of the same split during simultaneous full steps.
- The critically-damped gain gives full drive only at ~12 deg of error, so the loop is soft against hinge load: the final errors and the 0.1 Hz gains below 0 dB are this droop. A measured small-step time or holding stiffness would pin down J_out and Kp; the inertia sensitivity table shows how much the bandwidth depends on it.

## Compile / convergence

- `dyad/snoopy_actuators.dyad` compiled without errors. Bench: 32 states (4 per servo, 4 per aileron pair for the rod-surface modes). Solver Rodas5P with tstops on all hold windows, abstol 1e-8, reltol 1e-6.
- All step, full-deflection and Bode runs returned Success.
