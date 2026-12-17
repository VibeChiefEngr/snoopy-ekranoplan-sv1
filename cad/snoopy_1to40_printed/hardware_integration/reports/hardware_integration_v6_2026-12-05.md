# AEB-40 step 3: v6 hardware integration report (2026-12-05)

## Result
- **Clash check:** 0 clashes with 7x5E props (baseline) and with 6x4E (fallback), at 1.0 mm clearance. The servo sweep at ±30° also has 0 clashes. Every pair under 0.3 mm is an intended contact:
  - servo tabs on their webs and pockets
  - shoe↔tray and battery↔shoe
  - T0b↔T0c pins, T0c↔CR2805 flange, and the shim washers
  - fairings on the fin skin (glued)
  - tray↔H1b/H2 at 0.19 mm, which is the glued insert relief
  - pod↔H1a at 0.248 mm (glued)
  - cradle↔H1b at 0.293 mm
- **Assembly files:** `asm_v6_final/` (7x5) and `asm_v6_final_6x4/` (6x4). Each has assembled.step, exploded.step and clash_report.csv.
- **Mass and CG** (LW-PLA hull basis; `reports/v6_mass_cg_lw_{7x5,6x4}_2026-12-05.csv`):

| Prop set | AUW, no ballast | CG | Ballast at x 61.3 for 44 / 45 / 46% MAC | AUW at 45% |
|---|---|---|---|---|
| 7x5 | 1613.8 g | 641.6 mm (49.7% MAC) | 39.7 / 32.6 / 25.6 g | 1646.4 g, CG 630.1 mm |
| 6x4 | 1608.0 g | 640.5 mm (49.3% MAC) | 36.5 / 29.4 / 22.5 g | 1637.4 g |

  - The pod holds about 35 g of lead, enough for 45% but not for 44%.
  - If the contra assembly weighs 73 g instead of 62.8 g, 45% needs 38.8 g, which is more than the pod holds.
  - A Hyper PLA hull build would weigh 2043.9 g with the CG at 44.1% and need no ballast.
- **Inertia at 45%:** Ixx 0.064, Iyy 0.171, Izz 0.207, Ixz 0.027 kg·m² (with self-inertia). CG z is 83 mm.
- The assembler's own mass (1851.6 g) uses PLA default densities. Ignore it; the roll-up above is the number to use.

## Slice verdicts (the compute node, CuraEngine)

| Part | Verdict | Time (h) | Mass (g) | Preset |
|---|---|---|---|---|
| H1b_edf_camera | WARN | 7.27 | 126.8 | hyper_pla_fit |
| H2_battery_avionics_bay | WARN | 8.25 | 115.5 | hyper_pla_fit |
| H3a_wing_stub | WARN | 7.25 | 111.1 | hyper_pla_fit |
| H3b_wing_stub | WARN | 6.97 | 105.0 | hyper_pla_fit |
| H4a_servo_bay | WARN (bridge 11.7 mm) | 7.43 | 102.0 | hyper_pla_fit |
| H4b_aft | WARN | 4.13 | 80.1 | hyper_pla_fit |
| H5a_fin_socket | WARN | 5.31 | 94.8 | hyper_pla_fit |
| LID_battery_hatch | PASS | 0.97 | 17.1 | hyper_pla_fit |
| LID_servo_hatch | WARN (bridge 16.6 mm) | 0.28 | 3.9 | hyper_pla_fit |
| PETG_tray_xt60 | WARN | 2.40 | 26.3 | user_cura_match (20% infill) |
| PETG_battery_shoe | PASS | 1.30 | 14.3 | user_cura_match |
| PETG_camera_cradle_thumb | WARN | 0.51 | 5.4 | user_cura_match |
| PETG_gps_shelf | PASS | 0.42 | 4.8 | user_cura_match |
| PETG_horn_flap_L / R | PASS / PASS | 0.12 each | 0.7 each | user_cura_match |
| BALLAST_POD nose / cap | WARN / PASS | 0.52 / 0.15 | 5.5 / 1.4 | user_cura_match |
| TAILKIT shim washer | PASS | 0.02 | 0.1 | user_cura_match |
| FAIRING rudder / elevator (print top-down) | PASS / PASS | 0.26 / 0.28 | 0.9 / 0.9 | lwpla_flight |
| T0_fin_lower / upper | FAIL | 2.14 / 2.49 | 7.3 / 8.5 | lwpla_flight |
| T0b_stub_pylon (tree support) | FAIL | 1.60 | 6.4 | lwpla_flight |
| T0c_nacelle_cr2805 (tree support) | FAIL | 3.44 | 10.8 | lwpla_flight |
| T1/T2/T3 tailplane L/R | FAIL | 2.1–2.7 each | 3–8 each | lwpla_flight |
| W1 / W2 wing L/R | FAIL | 6.08 / 4.82 each | 31.5 / 21.3 each | lwpla_flight |

**Ready-to-print totals:**
- Hull and lids: 47.9 h, 756 g of Hyper PLA. These are fit prints with 0% infill shells.
- PETG inserts: 5.6 h, 59 g.
- Fairings: 0.5 h.

**Notes on the presets and parts**
- There is no PETG preset. The PETG parts were sliced with a 20% infill PLA profile. With the `hyper_pla_fit` preset (0% infill), the solid 2 mm tray and GPS plates showed false "bridges".
- **The LW fin, tail, stub, nacelle and wing panels FAIL.** The failures are OPEN_SHELL from the thin skins, plus internal rib and spar bridges, mid-air islands and tip risk. They are the same before and after my v6 edits, so they come from the older build40/regen geometry. That geometry had never been slice-checked.
  - My own changes to these parts are clean: the 45° V block and gabled pocket, and the fairings, which now print top-down and PASS.
  - These parts need a separate wing and tail DfAM pass: skins at 2 or more perimeters, ribs at 45°, the W1 bridge at z 182, and the tall W2/T2/T3 parts, which need a brim or a different split.
  - They are in `stl_NOT_PRINT_READY/` and must not be printed yet.
- The fins are 240 mm long, so they were rotated 45° in plane to fit the 220 mm bed (175 mm footprint).

## Print order (fit prints first, no hardware needed)
1. H2 + PETG tray + shoe + LID_battery: battery bay fit.
2. H1b + camera cradle + ballast pod (the pod glues into the H1a v4 you already printed).
3. H3a, H3b, H4a + flap horns + LID_servo: servo bay. Insert the servos case-first: aileron aft, flap fwd.
4. H4b, H5a. (H5b v4 is still valid.)
5. The tail and wing panels wait for the DfAM pass.

## Flags and open questions
- **Camera.** "RunCam Thumb 2 class ~10 g" does not exist as one camera. The original Thumb is 52×19×13 mm and 9.8 g; the Thumb 2 is 55×26×27.5 mm and 27 g. I designed the cradle for the Thumb, so the Thumb 2 will not fit.
- **7x5E current.** An isolated-prop estimate puts each rotor at about 10.5 A on the 10.7 V bus and about 13 A on a full pack, against the Himax limit of 11 A for 15 s. That likely needs a throttle cap of roughly 85–90%. Even capped, T/W is about 0.75 at 1.65 kg, which passes the 0.70 rule; the 6x4 gives 0.58–0.65. Dyad prompt A checks this.
- **Unconfirmed specs:**
  - EDF Kv (8000 or 10600) and fan length. The H1b channel fits the 30 mm unit as modelled; a longer motor would need the 0.4 mm lip clearance rechecked.
  - CR2805 mass (62.8 g used vs 73 g), which affects ballast and pod capacity.
  - Battery mass (125 g class).
  - FC and ESC models.
- **Over-150 mm splits:** H1b is 172 mm (joint moved to 252 to kill the 38 mm hotend bridge) and H2 is 204 mm. Both print fine on the bed.
- **Wing skin** is 0.8 mm, below the 1.0 mm LW rule. This was your decision and is flagged.
- **Flap torque horn** is now 5 mm thick, so cut the brass sleeve 5 mm longer inboard.
- **Tray** weighs about 30 g.
- **Pod capacity:** see the mass section above.
