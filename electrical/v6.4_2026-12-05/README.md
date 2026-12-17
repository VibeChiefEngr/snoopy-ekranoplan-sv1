# Project Snoopy v6.4 electrical system (2026-12-05)

1:40 all-printed RC A-90 Orlyonok. This pack covers the KiCad system schematic, the power tree, the CAD arrangement with the harness routed, and the electrical COTS table. Nothing has been ordered. Everything here was built on the box; the mini was not used.

## Architecture
- **Main bus: 3S LiPo.** The battery is a CNHL Black Ver.2.0 1300 mAh 130C (113 g). The bus runs at 11.1 V nominal and 12.6 V full, and sags to about 10.2-10.5 V at peak load late in a flight. It feeds the XT60 (a blind-mate in the tray cage), then the ARK 12S PAB. Everything downstream is wired to the PAB's OUT pads, so the INA238 measures it.
- **ARK 4IN1 ESC:** 50 A per channel. It runs DShot600 bidirectional on CH1-4:
  - M1 and M2: the bow EDFs, 18 AWG, with 3.5 mm bullets (the only bullets on the aircraft).
  - M3 and M4: the contra rotors, 2 x 3 x 20 AWG twisted triples, soldered and potted in the nacelle.
- **ARK FPV flight controller (ArduPilot Plane):** powered from VBAT through the ESC's 8-pin cable, which also carries the current sense, ESC telemetry and CH1-4. The servos are on CH5-8 (the PWM EXTRA connector, JST-SH). CH9 is spare.
- **Rails:**
  - 5.2 V PAB, 6 A: feeds the RunCam Thumb, plus a diode-OR backup for the RP1.
  - 5.0 V Pololu D24V50F5 servo BEC, 5 A: feeds the 4 x ES08MA II servos, with a 470 uF capacitor at the servo bay.
  - FC 5.0 V, 2 A, unfused: feeds the GPS, the RP1 and the 3.3 V LDO. About 0.65 A is used.
  - 3.3 V sensor rail: feeds the ToF, the AS5600 and the optional pitot.
- **Radio:** RadioMaster RP1 Ver.2 ELRS on the FC RC port (CRSF). ELRS MAVLink mode is optional.
- **I2C1, the GPS-port bus, at 100 kHz:**

  | Device | Address |
  |---|---|
  | IIS2MDC compass (in the GPS) | 0x1E |
  | INA238 (in the PAB) | 0x45 |
  | VL53L1X ToF | 0x29 |
  | AS5600 wand sensor (Lua driver) | 0x36 |
  | MS4525 pitot (DNP) | 0x28 |

  No addresses conflict. The bus is about 1.8 m in total, on twisted pairs.
- **Failsafe:** BATT_LOW_VOLT 10.65 V (3.55 V/cell, sag-compensated, 10 s), BATT_CRT_VOLT 10.2 V (3.40 V/cell), 400/200 mAh capacity triggers, arming at 11.7 V or above.

## Files
| What | Path |
|---|---|
| KiCad 9 project (hierarchical: top + 3 sheets) | `kicad/snoopy_electrical.kicad_pro`, `.kicad_sch`, `power.kicad_sch`, `fc_comms.kicad_sch`, `actuators.kicad_sch`, `snoopy.kicad_sym`, `sym-lib-table` |
| ERC report | `kicad/erc.rpt`: **0 errors, 0 warnings** (KiCad 9.0.2, all severities) |
| Schematic exports | `kicad_exports/snoopy_electrical_v6.4.pdf` (4 pages), `*.svg` (one per sheet), `sch_1_top.png` ... `sch_4_actuators.png` (250 dpi), netlist `.net`, KiCad BOM `.csv` |
| Power tree | `diagrams/power_tree_v6.4.png` / `.svg` / `.pdf` (also embedded on the KiCad top sheet) |
| CAD arrangement renders | `renders/elec_side.png`, `elec_top.png`, `elec_iso.png`, `elec_h2_bay.png` (H2 close-up), `elec_tail.png` (tail phase-lead run) |
| Electrical sub-assembly STEP | `cad/snoopy_electrical_v6.4.step` (156 MB, because the vendor ARK FPV STEP alone has 885 solids). It holds the electrical parts, 3 rough added parts and the harness as tubes. |
| Harness polylines + check | `src/harness_routes.py`, `cad/extra_parts.json` (route lengths, rough-part clearances), `cad/harness_check.csv` |
| COTS table | `cots/electrical_cots_v64.csv`, `cots/electrical_cots_v64.md`, `cots/totals.json` |
| Generators | `src/gen_kicad.py` then `src/export_kicad.sh`, `src/power_tree.py`, `src/cad_phase1.py` then `src/cad_phase2.py` then `src/render_elec.py`, `src/harness_check.py`, `src/make_cots.py` |
| Vendor doc snapshots | `refs/` (ARK FPV, PAB, 4IN1 ESC, SAM GPS hardware pages, fetched 2026-12-05) |

## Totals
- All electrical parts (battery, motors, servos, harness): **439.7 g, n/a**.
- Avionics, power electronics and sensors only: **50.8 g, n/a**.

Prices are the v6.3/v6.4 COTS-lock figures; I did not re-check them tonight. This pack adds about 1.7 g that is not in the v6.4 mass roll-up: the camera lead (0.6 g), the splice board and LDO (1.0 g) and D1 (0.1 g). The CG effect is negligible.

## What changed vs the v6.4 docs (checked against vendor docs tonight)
1. **The RunCam Thumb has no battery.** The RunCam manual gives 5 V at 280 mA, on a 1.25 mm 2-pin lead. Fix: a new lead, **C2** (26 AWG, 150 mm), from the PAB 5.2 V output, which has plenty of spare capacity.
2. **The INA238 address is 0x45** per the ARK PAB docs. `ardupilot_param_notes_v6.4.md` says 0x40; fix BATT_I2C_ADDR. The ARK FPV has no PAB power port, so the PAB's I2C lands on the GPS-port bus (I2C1) via the splice board. Set BATT_I2C_BUS to that bus's ArduPilot number from the ARK FPV hwdef. ARK's "1/2/3 = Power 1/2/3" rule does not apply on this board.
3. **Move P7 (the BEC feed) from the PAB IN pads to the OUT pads.** The INA238 only meters current flowing IN to OUT, so as wired in v6.4, servo current never appears in the mAh used.
4. **Don't tie the PAB 5.2 V output straight to the RP1.** The RP1 is also on the FC's 5 V rail, so that would put two regulators in parallel. Use a Schottky diode-OR (**D1**, proposed), or simply drop the B3 backup.
5. **The I2C sensors need 3.3 V, and no FC port provides it.** Fix: a small LDO (for example an AP2112K-3.3) on the splice board (**U7**, proposed). This is where the wire table's "3V3" in I1/I2 has to come from.
6. **Connector corrections:**
   - The ESC end of the FC cable is a **JST-SH 8-pin** (the FC end is JST-GH 8-pin; it's a vendor cable).
   - The PAB output is a **Molex CLIK-Mate 6-pin, 2.0 mm**, not JST-GH. Mating plug Molex 5024390600.
7. **The tail phase leads are too short in the wire table.** The routed P5/P6 path is **1073 mm**, against 1050 mm in the table. Cut them at **about 1.15 m**, which adds about 3.7 g for both triples.
8. **The routes cross walls in a few places** (harness check, single-sample crossings). Each needs a grommeted hole, at least 6 mm for the phase bundle:
   - the H5a/T0 fin root,
   - an internal fin rib at z about 172,
   - the pylon-to-nacelle joint,
   - the H3b/H4a joint at x about 686,
   - an H4a rib at (708, 15, 65),
   - the H3b wall at the port wing root (J2),
   - an outboard wing rib near the float.

   None of these holes are in the CAD yet.
9. **Endurance flag.** With the wire table's 25 A cruise current, 1300 mAh x 80 % lasts only **about 2.5 minutes** at full cruise power. Re-check this against the Dyad trim throttle (0.49-0.54) and the measured currents before committing to the pack.

## Open items / bench tests
- [ ] **BEC bench test:** the D24V50F5 at 10.2 V in, with all 4 servos stalled. Check that 5 V holds, and check the temperature in the closed bay.
- [ ] **PAB on 3S:** the spec is 4S-12S, with 10 V minimum at 6 A out. Measure the 5.2 V output at 10.0-10.5 V in, with the camera and RP1 load (about 0.4 A). Ramp the voltage down and find where it drops out.
- [ ] **Phase-lead desync test:** M3/M4 on 1.1 m 20 AWG leads. Do full-throttle step inputs on the ARK32 ESC with the 7x5 props, and log the bidirectional-DShot RPM and the ESC temperature. Go to 18 AWG if the 6.1 % drop at 11 A or the heating is a problem.
- [ ] **I2C at 1.8 m:** scope SCL/SDA at 100 kHz. Add 2.2 kOhm pull-ups at the splice only if the edges are slow. Bench-test the AS5600 Lua driver and the VL53L1X behind the PMMA window, including in sun.
- [ ] Weigh the battery (±5 g), the CR2805 (62.8 g assumed) and the EDF length (40 mm assumed). Measure the per-rotor current and the servo stall current (0.7 A assumed).
- [ ] Put the fin, pylon, bulkhead and wing-rib pass-throughs in the CAD, plus the conduit (PTFE sleeve) up the fin.
- [ ] Confirm the BEC stock (Pololu shows "Rationed"). The fallback is the D36V28F5.
- [ ] The transmitter model is still unknown. The RP1 needs an ELRS 2.4 GHz transmitter or module.
- [ ] Optional: the MS4525 pitot (U10, DNP) on the same I2C bus, with the nose path reserved.

## Assumptions
- The splice board, D1 and C1 positions are rough. C1 and U7 have at least 12 mm clearance and J2 has 2.4 mm, checked against all 95 parts.
- The harness routes are design intent: polylines through free space, checked by sampling every 4 mm against all part meshes.
- The ARK boards are the vendor STEPs. The BEC, the C1 capacitor, J2 and U7 are boxes or cylinders.
- Wire masses are copper-area estimates from the wire table.
