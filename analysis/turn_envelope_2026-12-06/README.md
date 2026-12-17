# Snoopy v6.6: height and turn envelope (2026-12-06)

Script: `src/envelope.py` (numpy/matplotlib, ~3 s on the box at nice 19). Data: `data/summary.json`, `data/turn_table.csv`, `data/seagull45.csv`. Figures: `figures/fig1_height_envelope.png`, `fig2_bank_vs_height_radius.png`, `fig3_seagull_sim.png`.

## Inputs
- **Geometry (v6.6 CAD, wing unchanged since v6.4):** span 1.040 m, S 0.249 m², MAC 243 mm, AR 4.34, flat wing (no dihedral). The tip floats are bottom 21.75 mm below the wing flat bottom, outer edge 0.534 m from the centreline, aft end 138 mm behind the CG. The CG is 80.5 mm above the wing bottom.
- **Mass:** 1.776 kg with 7x5 props, CG at 45% MAC.
- **Aero:** 3D OpenFOAM RANS (all components, 9 cases). CL_alpha free 4.57/rad. Drag polar fits: free CD = 0.050 + 0.0666 CL²; h/c 0.3 CD = 0.046 + 0.032 CL². Lift gain is 1.40/1.30/1.20 at h/c 0.2/0.3/0.5. **[ASSUMED]** above h/c 0.5 the gain decays to ~1.10 at 1c, 1.03 at 2c and 1.0 by ~8c (hyperbolic fit to the RANS points, then faded). Separation drag creep is added above CL_free 0.65.
- **CLmax:** **[ASSUMED]** 1.2 free air, flaps up (Dyad v5), with 1.0 as a low-Re sensitivity case. Free-air stall is 9.8 m/s (10.7 m/s at CLmax 1.0). In ground effect at h/c 0.3 it is 8.6 m/s.
- **Thrust:** Julia takeoff tables. The 6x4 contra table is scaled x1.23 for the 7x5. EDFs are separate.
- **Cruise:** 12 m/s at h/c 0.3 (73 mm wing-bottom height).
- **Clearance rule:** 30 mm margin for chop plus height-hold error on a pond, plus a 4° nose-up allowance at the float aft end. Roll is taken about the CG.

## Height
| item | value |
|---|---|
| GE band, most of the benefit | h/c < 0.5 → **wing bottom < 120 mm** (lift x1.2–1.4, L/D 11–13 at 12 m/s vs 8.4 in free air); h/c ≥ 1 (≥ 0.25 m) is within ~10% of free air; essentially gone by 0.5 m |
| level flight at 12 m/s | GE h/c 0.3: CL 0.79, α 3.9°, drag 1.45 N; free air: α 6.2°, drag 2.09 N (+44%) |
| climb out of GE, full throttle | **3.4 m/s best (contra only, at ~13 m/s)**, 4.4 m/s with EDFs; climb angle at 12 m/s ≈ 16°; Vmax > 22 m/s |
| practical ceiling | Not power-limited; the limits are VLOS and regs. **US FAA recreational ≤ 400 ft AGL (122 m)**, VLOS, TRUST. The design flies GE at 49–122 mm (wand + ToF), pops up to ≤ 1 m for turns (ToF valid to ~1 m), and goes higher only on baro, where GE does nothing for it. |
| pitch when leaving GE | Static margin is huge: 0.38 free air, 0.46 in GE (NP 83–91% MAC vs CG 45%). At fixed α, climbing out gives ΔCm ≈ +0.07 nose-up while lift drops ~25%. Holding attitude takes ~2.4° of down elevator, and getting the lift back takes α +2.3°. At the same CL (speed held) the trim change is only ~0.2°. Elevator per g ≈ 7° at 14 m/s (Cm_δe ≈ −1.76/rad **[ASSUMED τ 0.5]**). The FC must actively command pitch/elevator for the pop-up, because the model "wants" to settle back to GE height. Also, height stability (Irodov margin) fades to ~0 by h/c 1, so above ~0.25 m it is an ordinary, very nose-heavy airplane. |

## Turns (90° / 180°)
| turn | bank | wing height needed | V (m/s) | n | R (m) | 180° width 2R (m) | t90 / t180 (s) | α-margin |
|---|---|---|---|---|---|---|---|---|
| GE flat, h/c 0.3 (73 mm), 30 mm margin | 1.2° | 73 mm | 12 | 1.00 | **~680** | 1360 | 89 / 178 | – |
| GE flat, h/c 0.3, float just touching | 4.5° | 73 mm | 12 | 1.00 | 187 | 374 | 25 / 49 | – |
| GE flat, h/c 0.5 (122 mm), 30 mm margin | 6.5° | 122 mm | 12 | 1.01 | **128** | 256 | 17 / 34 | – |
| GE rudder skid, β 5–8° (crude) | 0° | 73 mm | 12 | 1 | 140–220 | 270–440 | 18–29 / 36–57 | – |
| pop-up | 15° | 0.20 m | 14 | 1.04 | 75 | 149 | 8.4 / 16.7 | 0.50 |
| pop-up | 30° | 0.31 m | 14 | 1.15 | **35** | 69 | 3.9 / 7.8 | 0.56 |
| pop-up | 45° | 0.41 m | 14 | 1.41 | **20** | 40 | 2.2 / 4.5 | 0.69 (0.82 at CLmax 1.0) |
| pop-up | 60° | 0.47 m | 16.6 | 2.00 | **16** | 32 | 1.5 / 3.1 | 0.69 (needs ≥16.6 m/s; at 14 m/s it is 0.97 → near stall) |

Heights are the geometric minimum with a 30 mm margin; the recommendations below add margin for height loss. The energy to climb to 0.4–0.5 m is only 6–7 J (vs 128 J of kinetic energy at 12 m/s). Thrust needed in a 45° turn at 14 m/s is 2.8 N vs 6.3 N available (contra only).

**Seagull sim** (3-DOF point mass, coordinated, calm air, roll rate 90°/s, bank clamped by the clearance rule, full throttle up to 14 m/s in the pop-up):
| bank | peak h | 180° lateral offset | from pull-up to back at 73 mm | peak n | worst α-margin | min float clearance |
|---|---|---|---|---|---|---|
| 30° | 0.55 m | 72 m | 11.7 s | 1.15 | 0.59 | 40 mm |
| **45°** | **0.80 m** | **43 m** | **8.6 s** | 1.41 | 0.65 | 40 mm |
| 60° | 0.83 m | 35 m | 7.4 s | 1.90 | 0.85 (marginal) | 30 mm |

**Recommendation:** use 45° pop-up turns. Climb to ~0.8 m (h/c ≈ 3.3, still within ToF range), turn at 14 m/s, and expect a ~45 m wide 180° and ~9 s back to cruise height. A 30° turn is gentler and needs a ~75 m wide pond. Avoid 60° unless the speed is ≥ 16.5 m/s. In ground effect, the honest answer is that flat turns are 130–700 m radius (or ~150–200 m skidding on rudder), so treat GE legs as straight lines.

## Flight-controller notes
- **Bank-vs-height rule** (v6.6 geometry, roll about CG): float clearance = h + 0.0805 − 0.534 sin φ − 0.102 cos φ − 0.0096 (pitch). So φ_max(h) solves clearance = 0.030 m. Points: 1° at 73 mm, 6.5° at 122 mm, 15° at 0.20 m, 30° at 0.31 m, 45° at 0.41 m, 60° at 0.47 m. Closed form: **φ_max = asin((h + 0.041)/0.544) − 10.8°** (h in m; 0 if negative).
- **ArduPilot Plane:** there is no native height-dependent bank limit. Options:
  - a Lua script at 20–50 Hz reads the fused height (`rangefinder:distance_orient(25)`, which is `distance_cm_orient` on older firmware, corrected by cos φ·cos θ and the sensor offsets; the wand is custom, so feed it to the script and not only to the EKF). It then writes `ROLL_LIMIT_DEG` (`LIM_ROLL_CD` before 4.5) with `param:set` (not save) and/or clamps the roll target in a scripted mode;
  - `LEVEL_ROLL_LIMIT` (default 5°) already limits bank during takeoff and flare;
  - `PTCH_LIM_MAX_DEG`/`PTCH_LIM_MIN_DEG` and `TECS_*` handle the pop-up climb and glide-in; `RNGFND_LANDING=1` lets the landing flare use the rangefinder;
  - `KFF_RDDRMIX` and the yaw damper (`YAW2SRV_DAMP`) keep the turn coordinated.
  - The pop-up itself fits best as a Lua "seagull" sequence: full throttle → climb to 0.8 m → bank to the allowed φ → turn → roll out at the target heading → height-hold descent to 73 mm.
- **Sensors:** the wand is primary below ~0.17 m. The ToF is primary for 0.17–1 m, so keep pop-ups ≤ ~0.9 m and the turn stays on ToF. Baro is only a sanity check above 1 m. A banked ToF reads slant range, so the script must compute the **lower-tip** height, not the centreline height. The wand sits on the port float, so a port-down bank drives it toward the water first: lift the wand or ignore it once h > 0.17 m.

## Caveats
Point-mass model (no pitch/roll dynamics, no wind or gusts, no sideslip). The GE decay above h/c 0.5 and CLmax are assumed. Skid-turn side force uses a hand estimate of CY_β (fin + hull side + float end-plates, 0.15 m²/rad). Speed dips to ~11.6 m/s at pull-up (≈1.19x free-air stall at CLmax 1.2), so accelerate before pulling up. With CLmax 1.0, keep ≥ 13 m/s for 45°.
