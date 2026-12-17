# Snoopy flap/aileron split: decision report (ver2, geometry-derived VLM + servo in the loop)
Date 2026-12-06 · Project Snoopy v6.6 (1:40 A-90, AUW 1.7758 kg, wing-bottom 85 mm, cruise ~13 m/s) · **CAD unchanged. Nothing sent or posted. Original `snoopy_physics.py` untouched.**
Supersedes the first strip-theory figure (`figures/flap_aileron_split_study_v1_SUPERSEDED.png`). Tags: **[CAD]** measured in CAD · **[DATASHEET]** ES08MA II · **[OF]** OpenFOAM tables · **[DER]** derived here · **[LOG]** SITL log · **[ASSUMED]** engineering guess.

## 0. Answer first
* **Recommended: S337**: flap y 148.5→337 mm (188.5 mm/side, 71.5 cm²), aileron 337→519.75 mm (182.8 mm/side, 69.4 cm²). Same two servos, same linkage, no mixing, no new parts. Aileron:flap span = 0.97 (today 1.96).
* **Runner-up: full-span flaperon** (+1 servo, so one per side, plus mixing). Best roll and best flap, but needs the extra servo for torque (flap SF 2.1 with one shared servo), and the aileron loses ~47 % authority while the flap is down (Cl_δa 0.245 → 0.129 with 30° flap + 12.5° aileron, effectiveness roll-off 1−0.5δ/45° [ASSUMED]).
* **Rejected: airliner-style 25 %/33 % aileron-to-flap splits (A25, A33).** They lose 66–75 % of roll power, cannot reach 20° bank at 270 mm with a 4.5° demand, and do not fit a 737-like role because Snoopy has no spoilers, its flaps are a take-off-only device, and its roll arm is tiny at 85 mm (the GE roll spring fights every degree of bank).
* **Honest caveats (read these before cutting anything):**
  1. The feasible boundary window is **only 25 mm wide (328–353 mm)** at nominal, and **S337 leaves it under a 2 m/s gust, Cl_da ×0.7, or a "no spring credit" hold** (§5). The split is a *requirements-fit*, not a robust optimum. The decisive unknown is the real aileron Cl_da (VLM sits 25–60 % below 2-D/strip methods, §3). Resolve it with the cheap test in §8 **before** cutting the wing.
  2. The **Julia take-off shows the split barely matters for take-off time/distance** (flap 15°: t_lift 2.80 → 2.73 s, 15.4 → 14.7 m, for every split from S274 to flaperon; 30° gives no extra time because of drag). The flap's real gain is **lower V_lift/stall speed at 30°** (9.77 → 9.24 m/s analytic for S337, −5.4 %). If landing speed is not a priority, S274 (as built) is a legitimate "do nothing" option.
  3. **Elevator servo fails the torque gate** (SF 2.9 at 13 m/s, 1.9 at 16 m/s, 4.8 V stall, thin-airfoil Ch; 3.6 at 16 m/s with Dyad's Ch −0.55). Independent of the split. Fixes in §6.
  4. **Cn_β ≈ 0** (−0.007, range −0.05…+0.03) vs the old sim's +0.124. Weathercock stability is basically absent; spiral/Dutch-roll results are fragile. Needs an OpenFOAM β = ±5° run (heavy, minis busy).

## 1. Requirement → derivation → decision
| # | Requirement | Derivation (all at V = 10–13 m/s, 85 mm unless stated) | S337 result | Pass |
|---|---|---|---|---|
| R1 | 45° pop-up bank needs ≤50 % of ±25° aileron at 13 m/s [ASSUMED 50 %] | inverse dynamics on the logged roll-in (`tsc5_pop45`) replays 0.29–2.4° RMS (old model) → VLM Cl_da, Cl_p, GE spring | 8.8° = 35 % | ✔ |
| R2 | 1 m/s one-wing gust at 10 m/s: hold ≤3° bank with ≤50 % travel [ASSUMED] | gust Cl −0.0276 per m/s · spring −0.10/rad · Cl_da 0.134 (VLM×0.8, GE h/c .35) | 45 % (S274 33 %) | ✔ (thin) |
| R3 | 20° bank in ≲1 s for a 4.5° demand, 13 m/s, 270 mm, servo in loop | single-DOF roll + ES08MA II + linkage table + hinge load | 0.87 s (S274 0.65 s) | ✔ |
| R-F | flap lift 30°, free air ≥ 0.164 (V_lift ≥5 % lower) [ASSUMED] | VLM CL_df × η(30°) = 1−0.5·30/45 | 0.172 (GE85 0.219) | ✔ (S310 0.148 ✗) |
| R-T | torque SF ≥ 3, ES08MA II 4.8 V stall 1.6 kgf·cm | H = q·S_f·c_f·(Ch_α·α + Ch_δ·δ), thin-airfoil Ch (conservative) | aileron 9.6@13 / 6.4@16, flap 4.1@13 (retracted >13 m/s) | ✔ |
| R-G | float gap ≥ 30 mm (1° bank overshoot = 534·sin 1° = **9.3 mm**) | closed-loop ArduPlane-style roll loop, old vs new | overshoot ≤ 1.0° → ≤ 9 mm | ✔ |

**Decision logic (delete-the-part test).** Could the flap be deleted? Take-off time/distance gain from flaps is ≤0.07 s / 0.7 m (Julia), so the flap does not earn its place on thrust-limited take-off; it earns it only through V_lift/stall margin (−5 %). Could the flaperon (delete a surface) be used? Yes and it dominates on authority, but costs a servo + mixing + ~47 % aileron loss when flapped, and its flap servo needs one per side. Nothing in the requirements forces more than a boundary shift, so the **simplest design that meets all requirements is S337 with today's two servos**. Boundary moves 63 mm outboard; flap area ×1.5, aileron area ×0.74.

**Sensitivity-robust pick** (`outputs/robustness_pick.csv`, 17 cases = baseline + each [ASSUMED] varied one at a time; counts cases that pass R2 *and* R-F): S274 0/17 (fails R-F always), S310 2, **S337 10**, S370 5, S400 2, **FLAPERON 12**. S337 is the best of the as-built-servo options; the flaperon is slightly more robust but costs hardware.

## 2. Old model vs geometry-derived model (what changes in the sim)
`outputs/old_vs_new_derivatives.md/.csv` (h/c 0.35, S274 split, Cn_da = Etkin). Largest changes:
| derivative | old | new | new/old | note |
|---|---|---|---|---|
| Cn_β | +0.124 | −0.007 | sign flip | VLM + Munk hull + fin; range −0.05…+0.03 over K_hull 0.5–1.5 |
| CY_β | −0.61 | −0.27 | 0.44 | |
| Cn_r | −0.12 | −0.059 | 0.49 | |
| Cn_p | −0.03 | −0.119 | 4.0 | |
| Cl_dr | +0.004 | −0.021 | sign flip | fin above CG |
| CL_δe / Cm_δe | 0.62 / −1.76 | 0.77 / −2.21 | 1.24 / 1.26 | |
| Cl_δa (S274) | 0.20 | 0.181 | 0.90 | and DA_MAX 20 → 25°, so authority per unit command ×1.13 (S337: ×0.84) |
| Cn_δa | −0.012 | −0.020 | 1.65 | Etkin; raw VLM +0.006 lacks profile drag, kept as `--cn-da vlm` |
| roll spring @85 mm | −0.108 | −0.100 | 0.93 | VLM image method, banked water plane |
| actuator | 40 ms lag | ES08MA II rate/torque/ZOH 50 Hz/5 ms/deadband + aileron lookup | | step t63 64 ms (old 40); lag at 1/2/5 Hz: 19/37/78° (old 14/26/51°) |
Flaps were not modelled in the old sim; now CL_δf/Cm_δf/CD_δf per split. (The parent's "no servo dynamics" was slightly off: the old sim had the 40 ms lag, no rate/torque/latency/deadband.)

## 3. Validation against independent sources (% differences)
`outputs/validation_vs_independent.json`, `validation_modes.json`, `validation_cnb_sweep.json`.
| Quantity | Mine (VLM, η = 1 where noted) | Independent source | Diff |
|---|---|---|---|
| CLα, wing alone | 3.806 | AeroSandbox VLM 3.847 | −1.1 % |
| Cl_p, wing alone | −0.356 | ASB VLM −0.370 | +3.6 % |
| Cn_p, wing alone | −0.0329 | ASB VLM −0.0337 | +2.1 % |
| Cl_β, wing alone | −0.0114 | ASB VLM −0.0117 | +1.9 % |
| Cm_q, wing alone | −0.242 | ASB VLM −0.258 | +6.2 % |
| CLα whole aircraft, free / h/c 0.5 / 0.3 / 0.2 | 4.89 / 5.95 / 6.62 / 7.28 | **OpenFOAM** 4.57 / 5.39 / 5.64 / 6.90 | +6.9 / +10.4 / +17.3 / +5.5 % |
| Cmα whole aircraft, same cases | −1.95 / −2.48 / −2.62 / −2.72 | OpenFOAM −1.74 / −2.31 / −2.61 / −2.69 | +12.0 / +7.4 / +0.6 / +1.3 % |
| **Cl_δa, S274, free, η = 1** | 0.207 | 2-D strip 0.522 | **−60 %** |
| Cl_δa, same | 0.207 | ASB AeroBuildup 0.462 | **−55 %** |
| CL_δf, S274 flap, η = 1 | 0.485 | 2-D strip 0.762 / ASB AeroBuildup 0.650 | −36 % / −25 % |
Reading: **stability/rate derivatives agree with independent VLM within ±1–6 % and with OpenFOAM within 0.6–17 %** (VLM over-predicts CLα in GE by up to 17 %, which is why the OF CL/Cm/CD tables stay in the model and VLM supplies only increments, scaled by K_CAL 0.91). **Control derivatives are the weak point**: the lattice (3-D tip loss, inviscid) is 25–60 % below 2-D-based methods; the model uses VLM × ETA_D 0.8 (Cl_da 0.181 at 85 mm) and the true value is probably between (0.18 and ~0.42). The pop-up replay at 5.8° aileron reproduces the logged 56.6 dps peak, but that is consistency (the old Cl_da was calibrated to the same log), not independent proof. Linear modes (old → new): short period ωn 10.8 → 11.0 rad/s, ζ 0.56 → 0.58 (≈ unchanged, Cm_q within 12 %); Dutch roll ωn 6.5 → 5.7, ζ 0.56 → 0.56; the spiral/roll pair becomes a slow oscillation (0.97 ± 0.60 i) because Cn_β ≈ 0, and goes unstable (+1.39) at Cn_β −0.05.
**Trim at 85 mm (validation):** α 2.99°, elevator 3.86° (old model 4.86°), static margin 45 %.

## 4. Servo model in the loop (ES08MA II, `src/servo_model.py`, `outputs/servo_response.csv`, figure `servo_response_commanded_vs_actual.png`)
Model: 0.12 s/60° at 4.8 V, 0.10 s/60° at 6.0 V, interpolated at 5.0 V → 514 °/s no-load [DATASHEET]; stall 1.6–2.0 kgf·cm [DATASHEET]; deadband 0.2° [ASSUMED]; 50 Hz ZOH + 5 ms [ASSUMED]; P loop 25 1/s [ASSUMED]; linear torque-speed droop; aileron servo→surface lookup table [CAD, Dyad prompt A line 22]; flap 1:1 [CAD]; elevator/rudder arms 12/13 mm [ASSUMED/CAD]; areas/chords/hinge lines [CAD] (aileron 2×0.246 m, flap 2×0.12525 m, c 0.03795 m, elevator 0.3 × 0.09846 m², rudder 0.3 × 0.03230 m²).
* Step: t63 64 ms, t90 118 ms; peak rate 49/124/371 dps for 2/5/15° steps (set by the P loop, rate = 25 1/s × error; the 514 dps no-load cap is not reached).
* Frequency: amplitude/lag at 1 Hz 0.95/19°, 2 Hz 0.88/37°, 5 Hz 0.60/78° (old 40 ms lag: 0.97/14°, 0.89/26°, 0.63/51°). The added lag is 5–27° across 1–5 Hz: matters for inner loops above ~2 Hz, not for 0.4 Hz bank loops.
* **Achievable deflection/rate (thin-airfoil Ch, 4.8 V):** 13 m/s and 16 m/s: all channels reach full commanded throw, none stalls (`pipeline_addons` gate, S274 and S337). Rate margin vs a 60 dps demand [ASSUMED]: ≥3.7×.
* **Torque SF (4.8 V stall, thin-airfoil Ch; the 5 V value is ~+4 %):**
| channel | 13 m/s | 16 m/s | with Dyad Ch −0.2/−0.55 (16 m/s) |
|---|---|---|---|
| aileron S274 / S337 | 7.2 / 9.6 | 4.7 / 6.4 | 7.8 |
| flap, ONE servo for both sides, 30°: S274 / S337 / flaperon | 6.2 / 4.1 / 2.1 | 4.1 / 2.7 / 1.4 | 6.9 (S274) |
| elevator | **2.9** | **1.9** | 3.6 |
| rudder | 5.3 | 3.5 | 6.6 |
Flaps deploy only for take-off/landing; the flap SF at 16 m/s is moot if they are retracted above 13 m/s [ASSUMED]. S337's flap SF 4.1 holds up to ~15 m/s (SF ∝ 1/V²).

## 5. Split table (VLM × 0.8 + servo in loop; `outputs/split_rebased.csv`, `splits_servo_loop.csv`, `airliner_splits.csv`)
| split | ail / flap mm per side | Cl_δa GE85 | R2 travel (1 m/s, V10) | R1 pop-up peak (V13) | t20, 4.5° @270 mm | ΔCL30 free / GE85 | V_lift analytic 30° | ail SF16 / flap SF13 |
|---|---|---|---|---|---|---|---|---|
| S274 (as built) | 246 / 125 | 0.181 | 33 % | 6.5° | 0.65 s | 0.116 / 0.150 | 9.40 | 4.7 / 6.2 |
| S310 | 210 / 162 | 0.155 | 39 % | 7.6° | 0.75 s | 0.148 / 0.191 | 9.31 | 5.5 / 4.8 |
| **S337** | 183 / 189 | 0.134 | **45 %** | 8.8° | **0.87 s** | **0.172 / 0.219** | **9.24** | 6.4 / 4.1 |
| S370 | 150 / 222 | 0.107 | 56 % ✗ | 11.0° | 1.14 s | 0.201 / 0.254 | 9.16 | 7.8 / 3.5 |
| S400 | 120 / 252 | 0.082 | 73 % ✗ | 14.3° | 2.05 s | 0.225 / 0.283 | 9.10 | 9.7 / 3.1 |
| FLAPERON | 371 / 371 | 0.245 (0.129 with 30° flap) | 25 % (47 % flapped) | 4.8° | 0.52 s | 0.286 / 0.345 | 8.94 | 3.1 / 2.1 (4.2 with 1 servo/side) |
| A33 (aileron = 33 % of flap) | 93 / 278 | 0.061 | 100 % ✗ | ≈19° (78 %) ✗ | ≥3.5 s (never reaches 20° with the 270 mm spring) | 0.246 / 0.307 | 9.04 | 12.5 / 2.8 ✗ |
| A25 | 74 / 297 | 0.046 | 132 % ✗ | ≈26° (103 %) ✗ | never | 0.260 / 0.322 | 9.01 | 15.6 / 2.6 ✗ |
Airliner note: a 737 gets roll from outboard aileron at a large arm (~0.9 semi-span) plus spoilers; Snoopy has no spoilers. Here A33/A25 lose 66–75 % of the roll power and the 85 mm GE spring (−0.10/rad) swallows the rest. The strip-theory ranking matches the VLM; strip numbers are 1.4–1.9× larger (A33 0.108 vs 0.061 at GE85), so the airliner splits would only be borderline if the strip were right, and they still fail R2/R1 at VLM values. (The A33/A25 flap SF here, one servo for both sides, is 2.8/2.6; the earlier airliner script quoted 3.5/3.3 with a different load assumption.)
Sensitivity of the window (`outputs/sensitivity_rank.csv`, `figures/split_decision_ver2.png` panel 6).

## 6. Turn scenarios, old vs new (`outputs/turn_replay_old_vs_new*.csv`, `closed_loop_bank_old_vs_new.csv`; **SITL not re-flown**)
* *Replay check:* logged flight-controller command replayed through the OLD plant reproduces the logged bank to 0.02–0.29° RMS (lazy, 5°, 10°, 20°) and 2.4° (pop-up). So the replay machinery is sound.
* *Open-loop, same command through the NEW plant:* meaningful only for the short scenarios. With the S337 plant: lazy 2.6° → 2.4° bank (peak rate 4.5 vs 4.9 dps), 5° → 5.1° (8.8 vs 10.0 dps), 10° + rudder → 9.5° (16.8 vs 20.8 dps), i.e. bank-rate onset 12–20 % slower and bank within ±0.4° (≈ ±4 mm of float gap). With the S274 geometry plant the same command gives 5–25 % *more* bank (lazy 3.2°, 5° → 6.4°). 20° and 45° holds diverge open-loop (the new roll spring is weaker above 270 mm: 0.006 vs 0.009 Cl at 20°), so those two scenarios *need the SITL re-fly* or a closed-loop model.
* *Closed-loop (ArduPlane-style roll loop, FF 0.20/P 0.08/I 0.08, TC 0.4 s, 40 ms AP latency [ASSUMED], 60 dps rate cap):* peak bank rate old → new (S274): 3.7 → 4.2, 7.8 → 9.5, 16.1 → 19.6, 34.6 → 42.4, 50.8 → 59.1 dps; overshoot ≤ 1.0° in all five (**≤ 9 mm float gap**); peak command unchanged (4–28 %). The servo lag does not hurt the 0.4 Hz bank loop. **Material changes to expect in the SITL re-fly:** (a) roll-rate onset ±15–25 % depending on split (S337: authority per unit command ×0.84 vs old), so *retune RLL_RATE_FF/P/I by ×1.19 for S337 (0.24/0.095/0.095), ×0.89 for S274 as built* [DER]; (b) neutral-ish bank hold at ≥270 mm (loop must provide the stiffness); (c) the lazy 2.6° case sits at 29.5 mm gap already, so any extra bank is a gate fail: re-fly with `--legacy` first to confirm 0.0 diff, then geometry model.
* Float-gap margin: 1° of bank = 9.3 mm; the rule gap ≥ 30 mm leaves the 5°/10°/20° cases (52–61 mm logged) ≥ 20 mm of headroom = 2° of overshoot; lazy and cruise hold have none.

## 7. Number register (source) and remaining [ASSUMED] items ranked by sensitivity
**Measured/CAD [CAD]:** wing b 1.0395 m, S 0.24896 m², c_root 0.29, c_tip 0.189, MAC 0.24305; flap/aileron chord 37.95 mm, flap y 148.5→273.75 (today), aileron 273.75→519.75; tail S 0.09846 m² (elev 30 %), fin S 0.03230 m² (rudder 30 %); X_WLE 456 mm, CG 630.1 mm; floats y ±534 mm, bottom 21.75 mm below the wing; aileron lookup table; linkage ratios; AUW 1.7758 kg; Ixx 0.0633, Iyy 0.1842, Izz 0.2199.
**Datasheet [DATASHEET]:** ES08MA II 0.12 s/60° @4.8 V, 0.10 @6.0 V, stall 1.6–2.0 kgf·cm.
**OpenFOAM [OF]:** CL/Cm/CD vs α at h/c 0.2/0.3/0.5/free (CLα, Cmα used for scaling; K_CAL 0.91).
**Logged [LOG]:** five scenario logs `tsc1…tsc5` (bank, rates, surface positions, gaps).
**Derived [DER]:** all VLM derivatives (`geom_derivs.json`), Cl_δa per split, CL_δf, hinge Ch (thin airfoil), servo SF, R1/R2 travel, V_lift (CLmax 1.2 + 0.8 ΔCL → analytic; Julia EDF-assist for time/distance).
**Remaining [ASSUMED], ranked by effect on the feasible window (max edge shift in mm; `sensitivity_rank.csv`):**
| rank | assumption | base | tested | window edge shift | S337 survives? |
|---|---|---|---|---|---|
| 1 | gust level in R2 | 1 m/s | 0.5 / 2.0 | 47 / **79** | yes / **no** |
| 2 | control-derivative factor ETA_D (VLM→real) | 0.8 | ×0.7 / ×1.3 / ×1.8 | **68** / 34 / 47 | **no** / yes / yes |
| 3 | flap-lift requirement (V_lift gain) | 0.164 (−5 %) | 0.12 / 0.20 | 50 / 41 | yes / **no** |
| 4 | bank held in R2 (spring credit) | 3° | 0° | 48 | **no** |
| 5 | flap CL_δf (VLM vs strip) | VLM | ×0.8 / ×1.2 | 47 / 31 | **no** / yes |
| 6 | travel limit | 50 % | 40 / 60 % | 38 / 25 | **no** / yes |
| 7 | speed at R2 | 10 m/s | 13 | 26 | yes |
| 8 | flap deflection used | 30° | 25° | 20 | **no** |
| 9 | roll spring (GE) | VLM | ±30 % | 14 / 14 | yes |
| 10 | not in the table: servo P gain/deadband/latency (≤1° effect on R3), Munk hull K (Cn_β), KFIN, CLmax 1.2, ylev 0.22 b in the nonlinear spring | | | small for the split decision | |
The single most valuable number to measure is **ETA_D / the real Cl_δa** (ranks 1, 2, 3 all hinge on it).

## 8. Cheapest tests and decision rule
* **T1 (15 min, bench):** ES08MA II step 0 → 20° at 5.0 V, no-load and with a spring load; scope the 60° time. Accept ±20 % of 0.117 s/60° and deadband ≤ 0.5°.
* **T2 (zero cost):** after the SITL re-fly of the 5 turns with `snoopy_physics_geom.py`, compare bank-rate onset/overshoot to §6.
* **T3 (decides the split, one first hop / tow):** roll-step ±5° aileron at ~13 m/s, 85–100 mm, IMU roll rate; steady rate p_ss gives Cl_δa = p_ss·|Cl_p|·b/(2V)/δ. **Rule (R2: need Cl_δa(split) ≥ 0.121 at GE85):** measured S274 ≥ 0.163 → S337; 0.141–0.163 → S310 (loses R-F only); < 0.141 → keep S274. [DER]
* **T4 (heavy, later):** OpenFOAM β = ±5° (settles Cn_β) and an aileron-down case (settles ETA_D).
* **CAD change (recommendation only, not done):** move the flap/aileron boundary from 273.75 to 337 mm; flap-aileron gap rib at 337. Note the flap would cross the wing joint W1/W2 at 273.75 mm: put the joint inside the flap or re-split the torque tube. Re-weigh: span-scaled masses aileron 8.9 → 6.6 g, flap 5.9 → 8.9 g (net ≈ 0) [ASSUMED]. Re-run the pipeline (CAD change → rerun CI).
* A-90 precedent: the original has flaperons at the tips with flaps over the rest; consistent with a *large* flap and a *small outboard* roll surface, at full-scale roll arm and with speed 30× higher (so not a sizing proof).

## 9. Files
* Model: `model_geom/snoopy_physics_geom.py` (+ `.patch`, `data/`, `servo_model.py`, `servo_consts.json`, `run_scenarios_geom.sh`). Flags: `--split S274|S310|S337|S370|S400|FLAPERON --flap-deg --da-max 25 --legacy --cn-da etkin|vlm|legacy --servo model|lag --ch thin|dyad`. `--legacy` verified 0.0 diff vs the original. The servo block in the main loop is only compiled and unit-checked (not run against SITL).
* Pipeline add-on (no existing pipeline file edited): `pipeline_addons/servo_gate.py` + `servo_gates.json` + `dodo_snippet.py` (+ `servo_model.py`, `servo_consts.json`). Run: `SNOOPY_WORK=/tmp/x python3 servo_gate.py`; `SERVO_GATE_YB_MM=337` for the what-if. Currently fails `servo_sf_13`/`servo_sf_16` on the elevator (SF 2.9/1.9).
* Figures: `figures/split_decision_ver2.png`, `servo_response_commanded_vs_actual.png`, `turn_replay_old_vs_new{,_S337}.png`, `closed_loop_bank_old_vs_new.png`.
* Tables: `outputs/*.csv|json|md` (split_rebased, splits_servo_loop, airliner_splits, sensitivity_rank, robustness_pick, old_vs_new_derivatives, turn_replay_old_vs_new*, closed_loop_bank_old_vs_new, validation_*).
* Dyad v6.2 delta: `dyad_prompt_v6p2_delta.txt` (also `<repo>/analysis/dyad_prompt_v6p2_delta_2026-12-06.txt`).
