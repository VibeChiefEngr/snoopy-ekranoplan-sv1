# Large-signal banked pop-up retune (2026-12-07, 03:19–04:01 ET)

Plant: v6.7 S274 mass/CG, E1b 7.0 mm parallel-arm elevator, ES08MA II / Dyad-A2 servo (tau 19.3 ms, delay 15.3 ms, 269 deg/s, 0.115 deg deadband),
OpenFOAM tables + laterals of record, 25 ms height delay, 50 Hz Lua port (snoopy_popup.lua logic incl. the +/-20 deg/s q_cmd clamp and bank-by-height limiter).
Fast plant = `src/plant.py` (3-DoF longitudinal + prescribed coordinated bank, from x_overnight mc/popup_mc.py), made Lua-faithful (no target slew, inertial hdot)
and calibrated to SITL with an airspeed-estimate bias of -0.6 m/s (SITL leaves ACCEL at true 14.7 m/s when the estimate reads 13.7). With that bias the plant
reproduces the SITL tsc5 ranking: it7 survives, Dyad and Julia strike in the turn. Numbers are a relative ranking only.

Objective (`src/opt.py`): 45 deg banked pop-up (nominal + 8 dispersed seeds: mass, inertia, CG, CL, Cm_de, thrust, servo lag, height delay/bias, gust, 0–15 mm chop,
airspeed bias -0.6 +/- 0.3) and 3 hop-ups: min float gap >= 30 mm, no touch, no divergence; hold under gust + chop (sd, gap >= 25 mm, mean 85 +/- 8 mm);
undisturbed hold limit-cycle sd; 15 mm step overshoot (zeta); settle time. Sweep on the compute node: 560 log-uniform/it7-local + 8 x 56 refinement (about 10 min).

## Gains (SITL-test, not flight-cleared). Roll loop, K_PHI = 3, RLL/PTCH2SRV_TCONST = 0.4 unchanged from it7.
| param | it7 | A (carry) | B | C |
|---|---|---|---|---|
| SGT_K_TH | 3.0 | 4.869 | 5.063 | 5.041 |
| SGT_K_H | 1.5 | 2.095 | 1.251 | 2.034 |
| SGT_K_GAM | 4.0 | 1.655 | 1.088 | 1.124 |
| SGT_K_GAM_GE | 1.5 | 2.94 | 3.503 | 4.0 (bound) |
| SGT_I_GAM | 0.5 | 0.226 | 1.472 | 0.444 |
| SGT_SINK | 0.6 | 0.422 | 0.782 | 0.97 |
| SGT_K_V | 10 | 22.28 | 20.43 | 24.39 |
| SGT_I_V | 4 | 1.265 | 2.28 | 2.147 |
| PTCH_RATE_FF | 0.70 | 1.2 (bound) | 1.2 (bound) | 1.103 |
| PTCH_RATE_P | 0.20 | 0.508 | 0.6 (bound) | 0.554 |
| PTCH_RATE_I | 0.10 | 0.0281 | 0.0564 | 0.0347 |
| PTCH_RATE_D | 0.003 | 0.0008 | 0.0018 | 0.0038 |

## Fresh-seed plant MC (out/val_gains.json; 100 pop-up turns, 40 hop-ups, 30 gust+chop holds; seeds not used in the sweep)
| set | pop-up touch | median gap | hop touch | hold touch | hold sd |
|---|---|---|---|---|---|
| it7 | 42 % | 6 mm | 40 % | 37 % | 7.2 mm |
| A | 7 % | 51 mm | 10 % | 10 % | 7.3 mm |
| B | 9 % | 34 mm | 18 % | 10 % | 6.3 mm |
| C | 10 % | 41 mm | 15 % | 10 % | 5.9 mm |
| Dyad | 99 % | -13 mm | 100 % | 27 % | 7.5 mm |
| Julia | 100 % | -16 mm | 5 % | 17 % | 6.9 mm |

## ArduPlane SITL on the compute node (out/sitl_metrics.json; figures/sitl_popup_retune.png, figures/sitl_tsc5_popup_zoom.png)
| set | tsc1 hold 20–60 s | tsc5 peak | tsc5 min gap in turn | tsc5 re-entry gap (min h) | tsc5 hold after | tsc2 at 140 mm | touch / capsize |
|---|---|---|---|---|---|---|---|
| it7 | 80.0 +/- 7.4 mm | 987 mm | 93 mm | 30.0 mm (61 mm) | 105.6 +/- 16.1 | 139.6 +/- 4.7 | none |
| A | 84.2 +/- 4.6 | 1058 | 253 | 61.2 (90) | 96.0 +/- 4.0 | 143.1 +/- 5.5 | none |
| B | 84.8 +/- 2.4 | 998 | 126 | 50.9 (79) | 88.3 +/- 9.4 | 141.7 +/- 2.1 | none |
| C | 83.2 +/- 2.4 | 920 | 203 | 57.2 (86) | 92.9 +/- 4.7 | 141.5 +/- 4.2 | none |
All 12 runs completed, max bank 51–52 deg in tsc5, no aborts. (The ~30 mm overall min gap in every run is the rail-release transient at t ~ 0.)

## Findings
- The Lua clamps q_cmd to +/-20 deg/s but a coordinated 45 deg turn at ~14 m/s needs body q ~ 29.5 deg/s, so in TURN q_cmd sits on the clamp and the
  outcome is set by the rate loop: a large PTCH_RATE_I winds nose-down against the unreachable demand (Dyad I 1.6, Julia I 1.95 dive). All good sets have
  PTCH_RATE_I 0.03–0.06, high FF, lower out-of-GE K_GAM and higher K_TH. Moving q_ff outside the clamp in the plant (it7 gains) only cut pop-up touch 42 -> 35 %,
  and a sweep with that fix scored about the same as gains-only (102.6 vs 109), so no Lua change is proposed.
- Carry A as the pop-up set: double the it7 re-entry gap (61 vs 30 mm), 2.7x the in-turn gap, tighter hold (4.6 vs 7.4 mm), lowest MC touch rate. C is the
  hold-optimised alternative (2.4 mm sd, re-entry 57 mm) but sits on the K_GAM_GE box bound with SINK 0.97. B has the worst post-pop hold (9.4 mm).
- Caveats: plant is 3-DoF with prescribed bank; small-signal zeta from the 15 mm step is not resolvable in the plant (limit cycle ~6 mm), use SITL hold sd and the
  Dyad linear analysis for zeta; FF 1.2 / P 0.5 on the real servo needs a bench/tethered check before flight.
