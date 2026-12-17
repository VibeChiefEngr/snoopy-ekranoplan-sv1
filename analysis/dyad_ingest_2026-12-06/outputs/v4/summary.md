# SnoopyLongitudinal v4 - summary

Model: `dyad/snoopy.dyad` (SnoopyLongitudinal v4, SnoopyLongitudinalHW, takeoff wrappers). Script: `scripts/snoopy_v4_studies.jl`. h = wing flat-bottom plane height at the CG station; hc_w = wing-AC height / MAC. Results with hc_w < 0.17 are outside the K_ge fit range and flagged.

## D - hydrostatics check (rest, zero thrust)

| case | wing immersed [mm] | keel [mm] | floats [mm] | trim [deg] | share hull / floats / wing | waterplane [m2] | heave [N/m] | pitch [N.m/rad] |
|---|---|---|---|---|---|---|---|---|
| CAD check values (1.534 kg) | 6.3 | 22.4 | 28.1 | 0.18 | 22% / 12% / 67% | 0.212 | 2075 | 16.6 |
| v3 case (1.534 kg, CG 47.6%) | 6.5 | 22.4 | 28.4 | 0.76 | 21% / 12% / 68% | 0.210 | 2055 | 14.2 |
| hardware (1.634 kg, CG 45%) | 6.8 | 22.8 | 28.8 | 0.39 | 20% / 11% / 68% | 0.211 | 2069 | 14.5 |

## E1 - eigen check (trim at each point, hull off)

| case | V [m/s] | h [m] | hc_w | x_h [%MAC] (ext) | x_NP [%MAC] (ext) | Irodov [MAC] (ext) | max Re(λ) [1/s] (ext) | height mode λ, wn [rad/s], ζ | range |
|---|---|---|---|---|---|---|---|---|---|
| v3 case (1.534 kg, CG 47.6%) | 10 | 0.050 | 0.209 | 46 (45) | 72 (74) | 0.26 (0.29) | -0.149 (-0.04) | -0.1489-4.911i, 4.91, 0.03 | ok |
| v3 case (1.534 kg, CG 47.6%) | 10 | 0.073 | 0.308 | 49 (49) | 75 (76) | 0.26 (0.27) | -0.116 (-0.11) | -0.1163-4.139i, 4.14, 0.03 | ok |
| v3 case (1.534 kg, CG 47.6%) | 10 | 0.120 | 0.506 | 56 (60) | 77 (78) | 0.21 (0.18) | -0.095 (-0.13) | -0.09523-2.924i, 2.93, 0.03 | ok |
| v3 case (1.534 kg, CG 47.6%) | 12 | 0.050 | 0.199 | 47 | 74 | 0.26 | -0.035 | -0.03519-5.155i, 5.16, 0.01 | ok |
| v3 case (1.534 kg, CG 47.6%) | 12 | 0.073 | 0.296 | 50 | 76 | 0.26 | -0.053 | -0.05292-4.308i, 4.31, 0.01 | ok |
| v3 case (1.534 kg, CG 47.6%) | 12 | 0.120 | 0.493 | 57 | 79 | 0.22 | -0.081 | -0.08081-2.989i, 2.99, 0.03 | ok |
| hardware, SOC 100%, contra only | 10 | 0.050 | 0.211 | 46 (45) | 72 (74) | 0.26 (0.29) | -0.204 (-0.04) | -0.2035-4.798i, 4.80, 0.04 | ok |
| hardware, SOC 100%, contra only | 10 | 0.073 | 0.309 | 49 (49) | 74 (76) | 0.26 (0.27) | -0.152 (-0.11) | -0.1523-4.046i, 4.05, 0.04 | ok |
| hardware, SOC 100%, contra only | 10 | 0.120 | 0.508 | 56 (60) | 77 (78) | 0.21 (0.18) | -0.104 (-0.13) | -0.1039-2.848i, 2.85, 0.04 | ok |
| hardware, SOC 100%, contra only | 12 | 0.050 | 0.201 | 47 | 73 | 0.26 | -0.082 | -0.08243-5.038i, 5.04, 0.02 | ok |
| hardware, SOC 100%, contra only | 12 | 0.073 | 0.298 | 50 | 76 | 0.26 | -0.084 | -0.08411-4.21i, 4.21, 0.02 | ok |
| hardware, SOC 100%, contra only | 12 | 0.120 | 0.495 | 57 | 79 | 0.22 | -0.089 | -0.08947-2.909i, 2.91, 0.03 | ok |
| hardware, SOC 30%, contra only | 10 | 0.050 | 0.211 | 46 (45) | 72 (74) | 0.26 (0.29) | -0.204 (-0.04) | -0.2037-4.798i, 4.80, 0.04 | ok |
| hardware, SOC 30%, contra only | 10 | 0.073 | 0.309 | 49 (49) | 74 (76) | 0.26 (0.27) | -0.153 (-0.11) | -0.1525-4.045i, 4.05, 0.04 | ok |
| hardware, SOC 30%, contra only | 10 | 0.120 | 0.508 | 56 (60) | 77 (78) | 0.21 (0.18) | -0.104 (-0.13) | -0.1041-2.848i, 2.85, 0.04 | ok |
| hardware, SOC 30%, contra only | 12 | 0.050 | 0.201 | 47 | 73 | 0.26 | -0.083 | -0.08261-5.038i, 5.04, 0.02 | ok |
| hardware, SOC 30%, contra only | 12 | 0.073 | 0.298 | 50 | 76 | 0.26 | -0.084 | -0.08426-4.21i, 4.21, 0.02 | ok |
| hardware, SOC 30%, contra only | 12 | 0.120 | 0.495 | 57 | 79 | 0.22 | -0.090 | -0.08957-2.908i, 2.91, 0.03 | ok |

## E2 - CG x h/c sweep (v3 case, 10 m/s)

- 272 points (CG 40-55% MAC, h/c 0.20-1.00); trims converged: 272. Irodov margin 0.01 to 0.26 MAC (positive at 272 points); x_h 46-78% MAC; x_NP 72-79% MAC; max Re(λ) -0.284 to 0.050 1/s (positive at 52 points; height-pitch mode unstable at 7, phugoid (speed-height) mode unstable at 45). Points outside the model range (hc_w < 0.17): 0.
- Unstable height-pitch mode (h participation >= u participation): CG 54-55% MAC, h/c 0.20-0.35, max Re(λ) up to 0.039 1/s, Irodov margin 0.25-0.26 MAC. A positive Irodov margin is not sufficient here: the static criterion holds but the mode damping goes negative as the pitch static margin shrinks at aft CG.
- Unstable phugoid (u participation > h participation): CG 40-55% MAC, h/c 0.85-1.00, max Re(λ) up to 0.050 1/s, Irodov margin 0.01-0.08 MAC. At these heights dL/dh has faded (small Irodov margin) and the speed-height coupling is no longer damped.
- Files: `E2_sweep.csv`, `E2_irodov_grid.csv`, contours `E2_*.png`.

## Case 3 - level flight, 10 s at h = 0.05 m, 10 m/s, controls fixed at trim

Rows 'from trim' start exactly at the trim state; rows 'trim + 5 mm' start 5 mm above the trim height (same attitude and speed) to excite the height mode. Decay rate = ln(max |Δh| in 8-10 s / max |Δh| in 0-2 s) / 8 s, to compare with Re(λ) of the height mode in E1.

| case | trim θ [deg] | δe [deg] | throttle | max |Δh| [mm] | max |Δθ| [deg] | max |ΔV| [m/s] | Δh at 10 s [mm] | decay rate [1/s] | min hc_w | min hull clearance [mm] | retcode |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3 case, from trim | 0.88 | 2.96 | 0.598 | 0.00 | 0.000 | 0.000 | -0.00 | - | 0.209 | 27.0 | Success |
| v3 case, trim + 5 mm | 0.88 | 2.96 | 0.598 | 5.00 | 0.123 | 0.007 | 0.50 | -0.192 | 0.196 | 23.9 | Success |
| hardware, SOC 100%, contra only, from trim | 1.54 | 6.43 | 0.489 | 0.00 | 0.000 | 0.000 | -0.00 | - | 0.211 | 26.1 | Success |
| hardware, SOC 100%, contra only, trim + 5 mm | 1.54 | 6.43 | 0.489 | 5.00 | 0.121 | 0.007 | -0.21 | -0.257 | 0.198 | 23.2 | Success |
| hardware, SOC 30%, contra only, from trim | 1.54 | 6.43 | 0.540 | 0.00 | 0.000 | 0.000 | 0.00 | - | 0.211 | 26.1 | Success |
| hardware, SOC 30%, contra only, trim + 5 mm | 1.54 | 6.43 | 0.540 | 5.00 | 0.121 | 0.007 | -0.21 | -0.257 | 0.198 | 23.2 | Success |

## E4 - takeoff from rest at full throttle

Each run starts from the zero-thrust hydrostatic float (as specified) with full throttle stepped on at t = 0. Liftoff = total water load zero for >= 0.2 s. Hump = peak of hull + aero drag before liftoff. Margin = thrust / total drag at the hump. Shares = wing patch vs hull + floats fraction of the water load. Nose-in = bow below -15 deg while in the water: outside the hydrostatic-fit validity, so no hump/liftoff values are reported for that run.

| case | nose-in at t [s] (V [m/s]) | hump V [m/s] | hump drag [N] | thrust [N] | T/D | wing / hull+floats at rest | at hump | liftoff t [s] | distance [m] | V_LO [m/s] | max h_w [m] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v3 case, RD_hump 0.18, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.21 (1.55) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| v3 case, RD_hump 0.18, variant A: z_T = 0, spec gate | no | 4.38 | 4.24 | 9.88 | 2.33 | 68% / 32% | 66% / 34% | no liftoff in 6.0 s | - | - | -0.006 |
| v3 case, RD_hump 0.18, variant B: z_T = 0, wing aero always on | no | 3.89 | 3.75 | 10.16 | 2.71 | 68% / 32% | 65% / 35% | 2.23 | 12.5 | 10.24 | 14.482 |
| v3 case, RD_hump 0.30, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.21 (1.50) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| v3 case, RD_hump 0.30, variant A: z_T = 0, spec gate | no | 4.29 | 6.12 | 9.93 | 1.62 | 68% / 32% | 65% / 35% | no liftoff in 6.0 s | - | - | -0.006 |
| v3 case, RD_hump 0.30, variant B: z_T = 0, wing aero always on | no | 3.78 | 5.39 | 10.22 | 1.90 | 68% / 32% | 64% / 36% | 2.54 | 13.9 | 10.26 | 12.971 |
| hardware, SOC 100%, RD_hump 0.18, all motors, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.23 (1.49) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 100%, RD_hump 0.18, all motors, variant A: z_T = 0, spec gate | no | 4.38 | 4.56 | 10.54 | 2.31 | 68% / 32% | 67% / 33% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 100%, RD_hump 0.18, all motors, variant B: z_T = 0, wing aero always on | no | 3.92 | 4.05 | 10.65 | 2.63 | 68% / 32% | 66% / 34% | 2.06 | 10.6 | 9.99 | 19.678 |
| hardware, SOC 100%, RD_hump 0.18, contra only, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.35 (1.46) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 100%, RD_hump 0.18, contra only, variant A: z_T = 0, spec gate | no | 4.38 | 4.55 | 6.96 | 1.53 | 68% / 32% | 67% / 33% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 100%, RD_hump 0.18, contra only, variant B: z_T = 0, wing aero always on | no | 3.97 | 4.03 | 7.02 | 1.74 | 68% / 32% | 66% / 34% | 3.67 | 18.0 | 9.58 | 7.068 |
| hardware, SOC 100%, RD_hump 0.30, all motors, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.23 (1.44) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 100%, RD_hump 0.30, all motors, variant A: z_T = 0, spec gate | no | 4.27 | 6.59 | 10.56 | 1.60 | 68% / 32% | 66% / 34% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 100%, RD_hump 0.30, all motors, variant B: z_T = 0, wing aero always on | no | 3.95 | 5.85 | 10.64 | 1.82 | 68% / 32% | 65% / 35% | 2.38 | 11.9 | 9.98 | 18.789 |
| hardware, SOC 100%, RD_hump 0.30, contra only, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.35 (1.40) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 100%, RD_hump 0.30, contra only, variant A: z_T = 0, spec gate | no | 4.23 | 6.54 | 6.98 | 1.07 | 68% / 32% | 66% / 34% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 100%, RD_hump 0.30, contra only, variant B: z_T = 0, wing aero always on | no | 3.96 | 5.85 | 7.02 | 1.20 | 68% / 32% | 65% / 35% | 5.64 | 26.3 | 9.59 | 0.224 |
| hardware, SOC 30%, RD_hump 0.18, all motors, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.26 (1.44) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 30%, RD_hump 0.18, all motors, variant A: z_T = 0, spec gate | no | 4.37 | 4.57 | 8.85 | 1.94 | 68% / 32% | 67% / 33% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 30%, RD_hump 0.18, all motors, variant B: z_T = 0, wing aero always on | no | 4.04 | 4.03 | 8.92 | 2.22 | 68% / 32% | 66% / 34% | 2.58 | 13.1 | 9.79 | 14.383 |
| hardware, SOC 30%, RD_hump 0.18, contra only, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | no | 4.36 | 4.75 | 5.78 | 1.22 | 68% / 32% | 54% / 46% | no liftoff in 6.0 s | - | - | -0.003 |
| hardware, SOC 30%, RD_hump 0.18, contra only, variant A: z_T = 0, spec gate | no | 4.36 | 4.54 | 5.78 | 1.27 | 68% / 32% | 67% / 33% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 30%, RD_hump 0.18, contra only, variant B: z_T = 0, wing aero always on | no | 3.99 | 4.03 | 5.84 | 1.45 | 68% / 32% | 66% / 34% | 5.16 | 24.9 | 9.42 | 0.758 |
| hardware, SOC 30%, RD_hump 0.30, all motors, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | 0.26 (1.39) | NaN | NaN | NaN | NaN | 68% / 32% | - | - | - | - | - |
| hardware, SOC 30%, RD_hump 0.30, all motors, variant A: z_T = 0, spec gate | no | 4.26 | 6.55 | 8.87 | 1.35 | 68% / 32% | 66% / 34% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 30%, RD_hump 0.30, all motors, variant B: z_T = 0, wing aero always on | no | 3.95 | 5.90 | 8.94 | 1.51 | 68% / 32% | 65% / 35% | 3.18 | 15.6 | 9.80 | 12.096 |
| hardware, SOC 30%, RD_hump 0.30, contra only, spec (z_T 0.224 m, wing aero above h_w 0.02 m) | no | 3.07 | 5.91 | 5.96 | 1.01 | 68% / 32% | 47% / 53% | no liftoff in 6.0 s | - | - | -0.002 |
| hardware, SOC 30%, RD_hump 0.30, contra only, variant A: z_T = 0, spec gate | no | 3.29 | 5.92 | 5.93 | 1.00 | 68% / 32% | 66% / 34% | no liftoff in 6.0 s | - | - | -0.006 |
| hardware, SOC 30%, RD_hump 0.30, contra only, variant B: z_T = 0, wing aero always on | no | 3.67 | 5.79 | 5.88 | 1.02 | 68% / 32% | 65% / 35% | no liftoff in 6.0 s | - | - | -0.006 |

Static float attitude with thrust on at V = 0 (`E4_static_attitude_vs_throttle.csv`, `E4_static_attitude_vs_throttle.png`): heave and pitch equilibrium solved by Newton continuation in throttle steps of 0.01 from the zero-thrust float (hardware from throttle 0.25, the first table point). Inside the hull fit = forward keel point <= 35 mm deep.

| case | largest throttle inside hull fit | thrust [N] | thrust moment [N.m] | θ [deg] | forward keel [mm] | full throttle (1.0) |
|---|---|---|---|---|---|---|
| v3 case | 0.70 | 6.04 | -1.35 | -4.1 | 34.8 | no equilibrium |
| hardware, SOC 100%, all motors | 0.64 | 5.51 | -1.23 | -4.0 | 34.9 | θ -20.4 deg, keel 58.7 mm (outside hull fit) |
| hardware, SOC 100%, contra only | 0.82 | 5.49 | -1.23 | -4.0 | 34.9 | θ -7.1 deg, keel 40.9 mm (outside hull fit) |
| hardware, SOC 30%, all motors | 0.72 | 5.44 | -1.22 | -4.0 | 34.8 | θ -13.9 deg, keel 50.7 mm (outside hull fit) |
| hardware, SOC 30%, contra only | 0.91 | 5.45 | -1.22 | -4.0 | 34.8 | θ -4.6 deg, keel 36.6 mm (outside hull fit) |

## E5 - height-mode terms (v3 case, 10 m/s)

The nominal point (CG 47.6%, h = 0.05 m) is stable; the table is also given at the most unstable height-pitch point of the E2 sweep (CG 55%, h/c 0.20). 'share of root' is the first-order eigenvalue sensitivity of each term (the shares do not sum exactly to Re(λ)); 'without term' removes that term's dL/dh, dD/dh and dM/dh together.

| point | term | dCL/d(h/c) | dCm/d(h/c) | share of root [1/s] | max Re(λ) without term [1/s] | Irodov without term [MAC] |
|---|---|---|---|---|---|---|
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | wing_lift_GE | -1.236 | -0.291 | 0.481 | 3.224 | -2.72 |
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | wing_ac_shift | 0.000 | 0.036 | -0.124 | -0.026 | 0.29 |
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | wing_drag_GE | 0.000 | -0.004 | 0.025 | -0.174 | 0.26 |
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | tail_downwash_ground | -0.125 | 0.328 | -1.184 | 0.911 | 0.54 |
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | tail_downwash_wing_lift | 0.033 | -0.088 | 0.317 | -0.464 | 0.20 |
| v3 case, CG 47.6%, h = 0.05 m, 10 m/s | TOTAL | -1.327 | -0.019 | -0.484 | -0.149 | 0.26 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | wing_lift_GE | -1.234 | -0.379 | 0.709 | 3.336 | -2.71 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | wing_ac_shift | 0.000 | 0.035 | -0.144 | 0.179 | 0.29 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | wing_drag_GE | 0.000 | -0.004 | 0.026 | 0.013 | 0.26 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | tail_downwash_ground | -0.123 | 0.312 | -1.353 | 1.153 | 0.53 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | tail_downwash_wing_lift | 0.032 | -0.082 | 0.356 | -0.334 | 0.20 |
| v3 case, CG 55%, h/c 0.20, 10 m/s | TOTAL | -1.325 | -0.119 | -0.406 | 0.039 | 0.26 |

## F - hardware case (1.634 kg, CG 45% MAC, i_t = -2.5 deg, Iyy = 0.162 kg.m2, stage-1 thrust tables)

Trim at 10 m/s, h = 0.05 m:

| SOC | motors | throttle | thrust [N] | θ [deg] | δe [deg] |
|---|---|---|---|---|---|
| 100% | contra only | 0.489 | 1.120 | 1.54 | 6.43 |
| 100% | all motors | 0.378 | 1.120 | 1.54 | 6.43 |
| 30% | contra only | 0.540 | 1.120 | 1.54 | 6.43 |
| 30% | all motors | 0.424 | 1.120 | 1.54 | 6.43 |

Hump thrust margin T/D (target >= 1.5 all motors, >= 1.1 contra only). Most spec runs nose in before the hump, so the margins come from variant A (z_T = 0, spec gate: wing load stays on the water, the conservative resistance case) and variant B (z_T = 0, wing aero on); the spec T/D is given where the spec run reaches the hump:

| SOC | RD_hump | motors | spec run | T/D spec | T/D variant A | result A | T/D variant B | result B |
|---|---|---|---|---|---|---|---|---|
| 100% | 0.18 | all motors | nose-in at 0.23 s | - | 2.31 | PASS | 2.63 | PASS |
| 100% | 0.18 | contra only | nose-in at 0.35 s | - | 1.53 | PASS | 1.74 | PASS |
| 100% | 0.30 | all motors | nose-in at 0.23 s | - | 1.60 | PASS | 1.82 | PASS |
| 100% | 0.30 | contra only | nose-in at 0.35 s | - | 1.07 | FAIL | 1.20 | PASS |
| 30% | 0.18 | all motors | nose-in at 0.26 s | - | 1.94 | PASS | 2.22 | PASS |
| 30% | 0.18 | contra only | no nose-in | 1.22 PASS | 1.27 | PASS | 1.45 | PASS |
| 30% | 0.30 | all motors | nose-in at 0.26 s | - | 1.35 | FAIL | 1.51 | PASS |
| 30% | 0.30 | contra only | no nose-in | 1.01 FAIL | 1.00 | FAIL | 1.02 | FAIL |

## Notes, flags and assumptions added in v4

- Start-afloat procedure: a static float with full thrust already on has no equilibrium inside the hull-fit range (v3 case: thrust moment z_T*T = 2.76 N.m vs ~14 N.m/rad hydrostatic pitch stiffness; see the static attitude table), so every takeoff starts from the zero-thrust float (the specified h = -0.0063 m, theta = 0.003 rad state) with full throttle stepped on at t = 0 [ASSUMED pilot input].
- Variant B runs are open loop at full throttle with fixed elevator: after liftoff the craft climbs out of ground effect (h_w up to ~20 m in 6 s, far outside the K_ge fit). Only the liftoff numbers are used from those runs.
- E2 classification: an unstable mode is called height-pitch when its h participation is >= its u participation, otherwise phugoid (speed-height).
- With the specified gate (no wing aero below h_w = 0.02 m) nothing in the model can raise the wing out of the water (support is hydrostatic only: no planing lift, no power-augmented ram), so no gated run lifts off even when the nose-in is removed; the always-on variant shows where liftoff would occur. A forebody planing-lift or EDF-assist model is needed for a gated takeoff.
- Wing aero gate is applied to wing lift, wing drag and the wing Cm0 moment (smoothstep over 2 mm above 0.02 m [ASSUMED numerics]); the tailplane, 0.27 m above the wing plane, stays active. Downwash uses the gated wing CL.
- Wing patch volume branches as given: at d_w = 0.002 m the linear branch gives 3.079e-4 m3 and the quadratic branch 3.12e-4 m3 (a 1.3% step, 0.02 N per point); kept as given.
- Hydrostatic pitch stiffness 14.2 N.m/rad vs 16.6 CAD: the patch points carry their buoyancy at the patch bottom (0.09-0.11 m below the CG) rather than at the true centre of buoyancy, which adds a destabilizing ~mg*z term (~1.4 N.m/rad). Rest trim 0.76 deg vs 0.18 deg follows from the given patch centres all lying ahead of the CG (load-weighted 12.6 mm forward).
- CLa_t: the request quotes the old value as 4.65 /rad; the v3 model actually used 4.30 /rad (finite-wing formula with the CAD AR_t = 5.70). v4 uses 3.77 /rad as specified.
- Patch stations are stored relative to the CG at which they were measured (47.6% MAC, x_cg_patch_ref) and shift with the actual CG; for the hardware case (CG 45% MAC, 6.3 mm forward of the reference) each patch centre lies 6.3 mm less far ahead of the CG, x_rel = x_ref + (x_cg - 0.476)*c [DERIVED]. CG height 0.087 m kept for the hardware case [ASSUMED].
- Hardware thrust: T(V, throttle) = contra table + n_edf_on x one-EDF table (stage-1 SOC 100% / 30%). The one-unit tables were generated with one unit on the bus, so all-motors thrust is slightly optimistic (no shared bus sag); all thrust acts on the single thrust line z_T = 0.224 m [ASSUMED, EDF positions not given]; tables are extrapolated linearly below throttle 0.25 and above 16 m/s (takeoff runs on the water reach ~20 m/s in variant A).
- Iyy for the hardware case set through ky_frac = 0.251896 so that m*(ky*L)^2 = 0.162 kg.m2 [DERIVED].
- The v3-case Dyad defaults (theta0, delta_e, throttle) were re-trimmed for v4 at 10 m/s, h = 0.05 m. `scripts/snoopy_studies.jl` (v3) refers to v3 parameters and is superseded by `scripts/snoopy_v4_studies.jl`.
