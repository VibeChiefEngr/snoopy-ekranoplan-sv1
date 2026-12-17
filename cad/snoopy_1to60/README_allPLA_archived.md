# Project Snoopy — Rev A (1:60) CAD, mass/CG, stability, hydrostatics

Rev A = 1:60 (A-90 OML from Rev -, scaled ×0.5). Rev - (1:30) files are untouched; Rev - sources used are copies in `src/revdash_copy/` and `analysis/stability_1to60/data/`.

Run order: `src/build60.py` → `src/bedfit60.py` → `src/mass60.py` → `analysis/stability_1to60/src/stability60.py` → `analysis/hydrostatics_1to60/src/hydro60.py` → `src/render60.py` → `src/report60.py` (CadQuery venv `cad/venv`).

## 1. Headline numbers

| | CRAWL (built now, with ballast dummies) | RUN-heavy (all walk/run kit, no ballast) | CRAWL without ballast (reference) |
|---|---|---|---|
| Flying mass | 1029 g (36.3 oz) | 1029 g (36.3 oz) | 977 g (34.5 oz) |
| CG x from bow | 415.7 mm (48.3 % MAC) | 416.1 mm (48.6 % MAC) | 416.2 mm (48.6 % MAC) |
| CG height / lateral | z 66.5 / y -0.34 mm | z 66.8 / y -0.34 mm | z 66.5 / y -0.14 mm |
| Wing loading (S 8.46 dm²) | 122 g/dm² | 122 g/dm² | 115 g/dm² |
| Static margin, free air (VLM + hull) | 35.8 % MAC | 35.5 % MAC | 35.5 % MAC |
| CG ahead of centre of pitch X_θ in GE | 34.1 % MAC | 33.8 % MAC | 33.7 % MAC |
| In allowable CG band? | YES | YES | YES |

CRAWL and RUN-heavy weigh the same by construction and their CGs differ by 0.5 mm (0.3 % MAC). That gap exists because the two 5.8 GHz and the LoRa antenna dummies ride in the M4 cup rather than in the fin.

## 2. Target CG range (answer to "where must the CG be")

- **Allowable band:** 398.3–455.0 mm from the bow tip, i.e. 37.7 % MAC to 72.3 % MAC. MAC = 163.6 mm, MAC LE at x = 336.7 mm.
  - Forward limit: trim at 15.3 m/s needs no more than 50 % of the elevator throw (±15° surface, τ 0.5).
  - Aft limit: the most restrictive of (a) X_θ,min − 0.10 MAC in ground effect (h 6.5–49 mm), (b) the free-air neutral point − 0.10 MAC, and (c) elevator authority.
- **Recommended (design) window:** 405.5–421.1 mm (42.0 % MAC to 51.6 % MAC). That is the centre-of-height band X_h over the operating ride height (TE clearance 16–33 mm).
  - With the CG on X_h, a change in height produces lift with no pitching moment (Irodov/Staufenbiel). This minimises trim change in gusts and over waves.
- **Design CG:** 415.7 mm = 48.3 % MAC. This is inside both the window and the band.
- **Battery sled:** the 80 mm sled sits at its aft-most detent, **#4** (sled front x = 211.2 mm), with the pack against the sled's aft stop (pack centre x = 252.2 mm).
  - Each 5 mm detent moves the CG by 0.70 mm. Detents #1–#4 span only about 2 mm of CG, so this is fine trim, not the main CG setter.
  - An exact 0.50 MAC would need the pack centre at x = 272.4 mm. The sled would then end at x = 311.4 mm, past the M2 rail end (295.8 mm). The CAD CG therefore lands at 0.48–0.49 MAC. That is deliberate and fine: it sits on X_h.

## 3. Longitudinal static stability

**Source and corrections.**
- Aero data: the Rev - GE vortex-lattice sweep (wing + A-90 tail, with and without the floats as endplates; h = TE clearance/MAC 0.04–1.0, α 4° and 6°).
- The VLM is inviscid and non-dimensional, and the Rev A planform is the Rev - planform ×0.5, so the coefficients transfer directly.
- Added here: a hull destabilising shift of -3.2 % MAC (Perkins & Hage, K_f 0.0100), the Rev A mass, CG height, a thrust line 141 mm above the CG (nose-down), and CD0 0.050 at Re 1.7×10⁵.

| Quantity | Value |
|---|---|
| Tail volume V_H = S_t·l_t/(S·MAC) | **1.11** (S_t/S 0.40, l_t 456 mm, tail height 1.11 MAC). Conventional models use 0.35–0.6. The A-90's huge T-tail is what gives height stability. |
| Fin volume V_V | 0.098 |
| Free-air neutral point (VLM, floats as endplates / wing+tail) | 84.1 % MAC / 87.0 % MAC → x = 474 mm |
| Free-air NP, classical cross-check (DATCOM lift slopes, dε/dα 0.35, η 0.95, hull) | 77.6 % MAC: agrees with the VLM within 6 % MAC, on the conservative side |
| Static margin out of GE (design CG) | **35.8 % MAC** (classical 29.3 % MAC). Very stable: if it pops out of ground effect it will nose down, not pitch up. |
| Centre of pitch X_θ in GE, minimum over h 6.5–49 mm | 82.3 % MAC (x 471 mm) |
| Centre of height X_h at operating ride height | 42.0 % MAC to 51.6 % MAC (x 405–421 mm) |
| Irodov criterion X_θ − X_h > 0 (minimum over h, α, both configs) | **35.6 % MAC → height-stable** |
| Design CG relative to X_h, operating band | +6.2 / -3.3 % MAC (inside the band) |
| Trim at 15.3 m/s (34 mph), h 25 mm | CL 0.83, pitch θ 9.2°, elevator -4.1° (tail set −4°) |
| Trim at 17 m/s (38 mph), h 25 mm | CL 0.67, pitch θ 6.7°, elevator -0.8° (tail set −4°) |

Plot: `analysis/stability_1to60/plots/snoopy_1to60_revA_stability.png`. Full numbers: `analysis/stability_1to60/results/stability_revA.json`.

**Flags.**
- **No configuration is outside the CG band.** CRAWL, RUN-heavy, and CRAWL without ballast are all inside, and all sit on X_h.
- **Mass is up 25 % on the scale-study estimate** (1029 g vs 824 g). Printed 1.0 mm LW-PLA skins on a sealed wing and on the floats are heavier than the balsa wing assumed in the study.
  - Consequences, scaled from the study: stall about 14.1 m/s free air, 13.5 m/s in ground effect, and 12.2 m/s in ground effect with flaps.
  - T/W: about 0.96 at full throttle, 0.76 in the baseline mode (fans at 50 %), and 0.60 tail-only.
  - Cruise power rises roughly with mass^1.5, to about 46 W, which cuts endurance to about 18 min.
  - **Cruise at 16.5–17 m/s (37–38 mph), not 15.3.** At 15.3 m/s the trim pitch is about 9° in GE at CL 0.83, which is too close to the stall at Re 1.7×10⁵. At 17 m/s, θ is about 6.7° with the elevator near neutral.
  - If the mass needs to come down:
    1. 0.8 mm wing and float skins: about −25 g.
    2. Fly CRAWL without the ballast dummies: −52 g, and the CG moves only 0.5 mm.
    3. Hollow elevators: about −8 g.
    4. Print LW-PLA hotter (about 0.5 g/cm³): about −60 g.
  - With all four, the model is about 880 g.
- Elevator authority is ample: the design CG trims at −4° to −1° of surface across 15–17 m/s.

## 4. Mass / CG roll-up (CAD + hardware)

Printed parts use their CAD volumes: LW-PLA at 0.62 g/cm³, with joint, rail and boss features charged at solid PLA (1.24 g/cm³), and sleds in PETG (1.27 g/cm³). Hardware masses carry grades: V = vendor-verified, B = from an earlier verified table, A = estimate.

| Group | CRAWL g | RUN-heavy g |
|---|---|---|
| printed airframe | 441.2 | 441.2 |
| control surfaces | 27.9 | 27.9 |
| sleds (PETG) | 38.5 | 38.5 |
| finish | 23.7 | 23.7 |
| propulsion | 113.0 | 113.0 |
| power/avionics | 59.5 | 59.5 |
| battery | 143.5 | 143.5 |
| camera | 16.8 | 16.8 |
| servos | 32.2 | 32.2 |
| wiring | 54.7 | 54.7 |
| structure hw | 25.8 | 25.8 |
| ballast (crawl only) | 52.2 | 0.0 |
| walk/run hardware | 0.0 | 52.2 |
| **Total** | **1029.1** | **1029.1** |

Grade split (CRAWL): CAD 508 g, V 176 g, B 108 g, A (estimates) 237 g. Item-level tables are in `reports/snoopy_1to60_revA_mass_crawl.csv`, `_run.csv`, and `_crawl_bare.csv`.

**Walk/run provisions and their CRAWL ballast** (steel slugs, 7.85 g/cm³, in printed cups):

| Walk/run item | g | Bay | Ballast cup (CAD) |
|---|---|---|---|
| DJI O4 Air Unit Pro camera module (V: 32 g − 15.6 g) | 16.4 | cockpit shelf, M2 front | M2 shelf cup 20×14×6 mm |
| DJI O4 Air Unit Pro transmission module (V) | 15.6 | M3 upper sled, 33.5×33.5×13 mm bay | M3 sled cup 24×20×6 mm |
| O4 cables/mount (A) | 3.0 | M3 | M3 sled cup |
| 2× O4 antennas (V, 2.1 g each) | 4.2 | fin root fairing (RF-transparent LW-PLA) | M4 sled cup (CG error 0.2 mm) |
| Meshtastic RAK19003 + RAK4631 (A) | 9.0 | M4 aft sled, FC UART | M4 sled cup 22×18×6 mm |
| 915 MHz flexible PCB antenna (A) | 4.0 | fin leading edge | M4 sled cup (CG error 0.3 mm) |

RUN items (map replay, VR reconstruction, GPU-rig SITL) are software only and add no mass. CRAWL already carries GPS (ARK SAM GPS MINI under the M3 lid, sky view through LW-PLA), FC dataflash/SD logging, and the RunCam Thumb Pro (gyro log; the FC switches recording on and off for time sync).

## 5. Hydrostatics at rest (CRAWL = RUN-heavy mass)

Method: every sealed compartment of the CAD OML is sliced every 2 mm in x. The sections are unioned and clipped by the water plane, and heave, trim and heel are solved for equilibrium. Fresh water (A).

| Quantity | Value |
|---|---|
| Displacement | 1029 cm³; total sealed volume 4097 cm³ → **reserve buoyancy 298 %** |
| Waterline | 7.1 mm above the wing-bottom plane at x 0; trim 0.57° bow-up |
| Draft at the step keel / bow keel height | 23.6 mm / +21.5 mm |
| Wing immersion (bottom below the water) | LE 10.8 mm, TE 12.1 mm. The model rests on its wing like the full-size A-90, so the wing must be sealed (it is). |
| Freeboard: deck centreline (min) / hatch seams / EDF intakes / outlets | 50 / 62 / 52 / 37 mm |
| Float tops above water | 4.8 mm (floats roughly half immersed) |
| Tail prop tip clearance | 118 mm |
| **GM roll (transverse)** | **1204 mm**. The wing waterplane dominates. GZ peaks at 69 mm near 7.5° and stays positive to 30°+. |
| **GM pitch (longitudinal)** | **528 mm** |
| Heel, worst-case asymmetric load (68 g of kit 20 mm off-centre + 10 g water in one tip) / plus a 0.15 N beam gust | 0.18° / 0.26° |

**One compartment flooded (lost buoyancy):**

| Flooded | heave mm | trim ° | heel ° | deck freeboard mm | hatch seam mm | EDF intakes mm | stays afloat, hatches dry |
|---|---|---|---|---|---|---|---|
| M1 | 9.8 | 0.2 | 0.0 | 47 | 62 | 50 | yes |
| M2 | 13.1 | -0.2 | 0.0 | 44 | 62 | 47 | yes |
| M3 | 6.7 | 0.6 | 0.0 | 50 | 62 | 53 | yes |
| M4 | 0.4 | 1.6 | 0.0 | 56 | 60 | 58 | yes |
| M5 | 3.6 | 1.1 | 0.0 | 53 | 61 | 56 | yes |
| W0 | 10.6 | 0.5 | 0.0 | 46 | 60 | 49 | yes |
| W1 | 17.7 | 0.8 | -9.1 | 38 | 45 | 39 | yes |
| W2 | 18.0 | 0.8 | 9.8 | 38 | 44 | 39 | yes |
| F1 | 7.2 | 0.6 | -0.4 | 50 | 61 | 52 | yes |
| F2 | 7.2 | 0.6 | 0.5 | 50 | 61 | 52 | yes |

**Floats: no resize needed.** Roll GM is about 1.2 m, and the heel under the worst asymmetric load is under 0.3°. The A-90-scaled floats stay as drawn, with no deviation. Worst case is a flooded outer wing panel (W1/W2): about 9–10° heel, hatch seams still about 44 mm clear.

## 6. Modules (13) and printable parts

Every part is one valid solid and fits the Ender-3 V3 SE (220×220×250 mm). Dimensions are oriented-box sizes in mm.

| Part | Module | OBB L×W×H mm | Print orientation |
|---|---|---|---|
| W0_wing_centre_belly | W0 | 196 × 170 × 39 | flat, height 39 mm |
| W1_outer_wing_port | W1 | 189 × 152 × 25 | flat, height 25 mm |
| W1_flap | W1 | 70 × 23 × 7 | flat, height 7 mm |
| W1_aileron | W1 | 117 × 23 × 7 | flat, height 7 mm |
| W2_outer_wing_stbd | W2 | 189 × 152 × 25 | flat, height 25 mm |
| W2_flap | W2 | 70 × 23 × 7 | flat, height 7 mm |
| W2_aileron | W2 | 117 × 23 × 7 | flat, height 7 mm |
| F1_float_port | F1 | 192 × 30 × 9 | flat, height 9 mm |
| F2_float_stbd | F2 | 192 × 30 × 9 | flat, height 9 mm |
| T0_fin_nacelle_pylon | T0 | 261 × 149 × 31 | diagonal 40 deg, height 149 mm |
| T0_rudder | T0 | 198 × 28 × 9 | flat, height 9 mm |
| T1_tailplane_port_inboard | T1 | 182 × 57 × 12 | flat, height 12 mm |
| T1_tailplane_port_outboard | T1 | 163 × 37 × 8 | flat, height 7 mm |
| T1_elevator | T1 | 260 × 28 × 7 | diagonal 39 deg, height 7 mm |
| T2_tailplane_stbd_inboard | T2 | 182 × 57 × 12 | flat, height 12 mm |
| T2_tailplane_stbd_outboard | T2 | 163 × 37 × 8 | flat, height 7 mm |
| T2_elevator | T2 | 260 × 28 × 7 | diagonal 39 deg, height 7 mm |
| M1_outlet_port | M1 | 25 × 25 × 11 | flat, height 11 mm |
| M1_outlet_stbd | M1 | 25 × 25 × 11 | flat, height 11 mm |
| M1_hull_bow_edf_swingnose | M1 | 190 × 92 × 60 | flat, height 60 mm |
| M2_hatch_lid | hatch | 85 × 47 × 6 | flat, height 6 mm |
| M2_hull_fwd_battery_bay | M2 | 126 × 91 × 60 | flat, height 60 mm |
| M3_hatch_lid | hatch | 140 × 47 × 6 | flat, height 6 mm |
| M3_hull_centre_avionics_bay | M3 | 206 × 88 × 60 | flat, height 60 mm |
| M4_hull_aft_step | M4 | 100 × 93 × 60 | flat, height 60 mm |
| M5_hull_tailcone_fin_socket | M5 | 190 × 82 × 60 | flat, height 60 mm |
| SLED_battery_M2 | M2 | 80 × 57 × 13 | flat, height 13 mm |
| SLED_esc_fc_M3 | M3 | 80 × 57 × 13 | flat, height 13 mm |
| SLED_avionics_M3 | M3 | 88 × 57 × 13 | flat, height 13 mm |
| SLED_aft_M4 | M4 | 72 × 57 × 13 | flat, height 13 mm |

Modules: M1 bow/EDF, M2 battery bay, M3 avionics bay, M4 aft step, M5 tailcone/fin socket, W0 wing centre + belly, W1/W2 outer wings, F1/F2 floats, T0 fin + pylon + nacelle, T1/T2 tailplanes.
- Each tailplane half prints as two pieces glued on a 3 mm carbon joiner (bed limit).
- Hull joints: keyed spigot/collar with a top-centreline key, 2 alignment pegs, and 2 flush countersunk M2 screws into heat-set inserts per joint. Connector windows go in each front bulkhead.
- Dovetail rails at z 32 and 60 mm on both walls, with 0.5 mm detents every 5 mm.
- Hatches: M2 and M3, clear opening 44 mm wide (meets the 40 mm two-finger minimum), each lid held by 2× M2.

## 7. Deviations from the A-90 added in this step

| # | Deviation | Size | Why |
|---|---|---|---|
| D-NAC | Tail nacelle radius 13.75 → 15.5 mm (OD 31 mm) | +13 % dia, external | Houses the Himax CR2805 contra (28 mm can) |
| D-TP | Tailplane halves printed in two pieces (glued) | internal joint only | 309 mm half-span part exceeds the bed diagonal |
| D-BAL | Ballast cups on sleds + cockpit shelf | internal | CRAWL carries walk/run-equivalent mass at the same CG |
| (none) | Floats kept at A-90 scale | — | Roll GM is ample, so no resize |

## 8. Assumptions and open items

- (A) Water: fresh. Skins: 1.0 mm LW-PLA at 0.62 g/cm³. Feature material charged at solid PLA (conservative). Sealer/paint: 2.5 % of shell mass + 12 g.
- (A) Contra length (52 mm) and its firewall bolt pattern are not published, so the 4× M2.5 on 16 mm is a placeholder; drill to suit.
- (A) The CANnode, Meshtastic board, and ELRS receiver masses are estimates. The RunCam Thumb Pro mass (16 g) comes from a review, not the vendor.
- VLM limits: inviscid, wing + tail (+ float endplates) only. The hull is added by an empirical shift, and there is no viscous CLmax. Re 1.7×10⁵ will lower the lift slopes slightly; both centres move together, so the margins hold.
- Not yet done: fdm-dfam overhang analysis per part. Elevators print solid (about 7 g each) and can be hollowed.

## 9. Files

- STEP per part: `out/step/` (30). STL per part: `out/stl/`. Assembly: `out/snoopy_1to60_revA_assembly.step`. Re-imports as 30 valid solids; FreeCAD was not available on the box to open it.
- Renders: `renders/snoopy_1to60_revA_{iso_assembly,exploded_modules,side,top,waterline_side,waterline_front,hull_sections}.png`
- Reports: `reports/` (mass CSVs, mass_cg.json, bedfit.json, build.log). Stability: `analysis/stability_1to60/`. Hydrostatics: `analysis/hydrostatics_1to60/` (results/hydrostatics_revA.json, plots/…_GZ.png).

## 10. Electrical sizing (3S bus)

One-line diagram: `analysis/electrical_1to60/plots/snoopy_1to60_revA_one_line.png`. Data: `analysis/electrical_1to60/results/electrical_revA.json`.

| Mode | Tail A | Bow EDF A | Bus total A | W |
|---|---|---|---|---|
| takeoff, fan 50 % (baseline) | 12.2 | 9.8 | 23.5 | 252 |
| takeoff, fans full | 12.2 | 28.0 | 41.7 | 447 |
| takeoff, tail only | 12.2 | 0.0 | 13.7 | 147 |
| cruise 17 m/s (mass-scaled ^1.5) | 4.1 | 0.0 | 5.5 | 59 |

| Branch | I peak / baseline A | Wire | Drop | Connector (margin) | Part (margin) | Flag |
|---|---|---|---|---|---|---|
| battery -> PAB -> 4IN1 (main bus) | 41.7 / 23.5 | 14 AWG (2.08 mm²), 0.15 m | 0.10 V (1.0 %) | XT60 (Amass) 35 A (×0.84) | ARK PAB current sense (×1.44) | MARGINAL |
| 4IN1 ch1 -> bow EDF (3-phase) | 28.0 / 9.8 | 16 AWG (1.31 mm²), 0.26 m | 0.17 V (1.6 %) | MR30 (Amass) 20 A (×0.71) | ARK 4IN1 channel (50 A) (×1.79) | MARGINAL |
| 4IN1 ch2/ch3 -> contra motor (each, 3-phase) | 6.1 / 6.1 | 20 AWG (0.52 mm²), 0.42 m | 0.15 V (1.4 %) | MR30 (Amass) x2 20 A (×3.27) | ARK 4IN1 channel (50 A) (×8.18) | ok |
| UBEC 5 V -> 7 servos + camera | 3.1 / 1.5 | 22 AWG (0.33 mm²), 0.4 m | 0.13 V (1.2 %) | JST-GH / servo plug 6 A (×1.90) | Hobbywing 3 A UBEC (×0.95) | MARGINAL |
| FC 5 V rail -> GPS, RX, CAN | 0.4 / 0.3 | 22 AWG (0.33 mm²), 0.3 m | 0.01 V (0.1 %) | JST-GH 2 A (×5.00) | ARK FPV 5 V out (0.5 A) (×1.25) | ok |
| WALK: bus -> DJI O4 Air Unit Pro (direct 3S) | 1.2 / 0.8 | 22 AWG (0.33 mm²), 0.35 m | 0.04 V (0.4 %) | JST-GH 3-in-1 2 A (×1.67) | O4 input 7.4-26.4 V (V) (×2.50) | ok |
| WALK: 5 V -> Meshtastic RAK19003 | 0.1 / 0.1 | 22 AWG (0.33 mm²), 0.25 m | 0.00 V (0.0 %) | JST 2.54 header 1 A (×6.67) | UBEC spare (×6.67) | ok |

**Marginal items and fixes:**
- **XT60 at full fans** (41.7 A for about 1.3 s against a 35 A continuous rating): fine at the 23.5 A baseline. Either cap the fan at about 60 % in the transmitter or move to an XT90 (+8 g).
- **MR30 on the EDF at full** (28 A vs 20 A): use MR60 or 3.5 mm bullets on the EDF phases. 16 AWG phase leads (+3 g) are already assumed here.
- **3 A UBEC** (stall-jam of all 7 servos + camera is about 3.1 A): use a 5 A BEC (about 15 g), or accept it, since typical draw is about 1.5 A.

**Physical fit (between rail tips, 52.5 mm clear):**
- CNHL 3S 1500 (74x34x28.5): 9.2 mm per side, OK. XT60 lead exits fwd, 30 mm bend radius space ahead of sled at M1 joint
- ARK 4IN1 + ARK FPV stack (43x41x16): 5.8 mm per side, OK. under H3 hatch: cooling by notch vents in the hatch lid (to add) + 25 mm air above
- ARK PAB (est. 36x25x10): 13.8 mm per side, OK. 
- Hobbywing 3 A UBEC (est. 30x17x7): 17.8 mm per side, OK. 
- DJI O4 TX module (33.5x33.5x13) WALK: 9.5 mm per side, OK. reserved bay on M3 upper sled; heat: needs airflow (O4 throttles in still air) - vent the lid
- RAK19003+RAK4631 (35x30x9) WALK: 11.2 mm per side, OK. 
