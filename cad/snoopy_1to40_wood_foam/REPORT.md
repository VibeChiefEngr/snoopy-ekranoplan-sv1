# Snoopy 1:40 — wood/foam side study (config B) vs the all-printed v6

Date: 2026-12-05 (EST). Status: concept trade study. Nothing was ordered, and no v6 file was changed.
Page: https://cursor.com/canvas/store-0510c04c-d6ac-490f-9b63-056b221c41bc/705c77c1-f613-4f5f-961b-9935f6b2d240
The v6 inputs (`geom40.py`, `v6_mass_cg_lw_7x5_2026-12-05.csv`) were read only. Everything here is in this folder.

## Verdict
- **All wood/foam (B) gives a big weight saving but costs a lot more build effort.** AUW drops 1646 → 1158 g (−30 %, about 1260 g if built heavy). T/W goes 0.75 → 1.07, wing loading 66 → 46 g/dm², and stall in ground effect 9.9 → 8.3 m/s.
  - It costs about 3× the hands-on time (about 60 h vs 20 h) and 3–4× the material cost (about n/a–350 vs n/a–76).
  - The CG moves to 32 % MAC unless the battery moves about 300 mm aft, to over the wing. That means a new internal layout.
  - Pitch inertia roughly halves, so the dynamics change and need a full Dyad/Julia retune.
  - A planked Depron hull matches the curvy Orlyonok shape less well than the print does.
- **The sweet spot is C: keep the printed v6 hull and T-tail, and switch to a built-up balsa wing with XPS floats.**
  - AUW is 1438 g (−208 g, −13 %), T/W is 0.86, and wing loading is 58 g/dm².
  - The CG and nose ballast stay almost the same (28 g vs 33 g), and pitch inertia is unchanged (−2 %), so the Dyad pitch and takeoff model barely changes.
  - It removes the LW wing panels, which currently fail the slice check.
  - Cost is +16 h hands-on, −36 printer hours, and about +n/a–150.
- **D (C plus a wood tail) is not worth it on the printed hull.** The lighter tail pulls the CG to 37 % MAC, and fixing that takes about 49 g of tail lead. The net gain over C is only 42 g, for about 5 h more work.

## Headline numbers
| Config | AUW g | heavy build g | Ballast | T/W | Wing loading g/dm² | V stall GE m/s | Iyy / A | Ixx / A | Print h | Laser h | Hands-on h | Materials $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A v6 all-printed | 1646 | 1646 | 32.5 g nose | 0.75 | 66.1 | 9.86 | 1.00 | 1.00 | 101 | 0 | 20 | 60–76 |
| B wood/foam max | 1158 | 1260 | 0 (battery +300 mm aft) | 1.07 | 46.5 | 8.27 | 0.54 | 0.51 | 14 | 5.2 | 60 | 227–347 |
| **C printed hull + tail, wood wing, foam floats** | **1438** | 1476 | 27.7 g nose | **0.86** | 57.8 | 9.21 | 0.98 | 0.58 | 65 | 0.6 | 36 | 149–224 |
| D printed hull, wood wing + tail | 1396 | 1441 | 49 g tail lead (+25 mm battery) | 0.88 | 56.1 | 9.08 | 0.80 | 0.51 | 56 | 0.9 | 41 | 159–239 |

- The heavy build adds 25 % to every wood, foam and glass item.
- T/W uses 1234 g of thrust: the 7x5 contra throttle-capped plus the two EDFs, which is T/W 0.75 at 1.646 kg in the v6 report.
- V stall uses CLmax 1.09 in ground effect, taken from the v6 stall table.
- Print hours are 0.10 h/g LW-PLA and 0.05 h/g PETG.
- Laser hours are attended and use the skill's starting speeds.

## Mass by group (g)
| Group | A | B | C | D |
|---|---|---|---|---|
| hull | 430.1 | 267.9 | 430.1 | 430.1 |
| wing (incl. controls, root sockets) | 324.1 | 143.6 | 143.6 | 143.6 |
| tail + fin (incl. printed pylon/nacelle) | 167.8 | 84.5 | 167.8 | 104.7 |
| floats | 43.8 | 20.6 | 20.6 | 20.6 |
| ballast | 32.5 | 0 | 27.7 | 49.2 |
| hardware + internals (unchanged) | 647.8 | 641.1 | 647.8 | 647.9 |

## Config B design (what it looks like)
- **Hull**
  - 16 laser-cut 3 mm lite-ply formers, 65–75 mm apart. Six are heavy frames: the EDF-module bulkhead, two wing saddles, the step frame and two fin posts.
  - A 3 × 14 mm lite-ply keel in two scarfed pieces, and 4 × 4 mm balsa longerons.
  - The skin is 6 mm Depron planks, 0.325 m² of them, under 0.75 oz glass and finishing epoxy, with a second glass layer on the planing bottom ahead of the step. The tailcone is carved XPS.
- **Hull prints**
  - The H1a nose cap (already printed).
  - A printed EDF intake/channel and camera module replacing H1b, about 39 g LW.
  - Hatches and lids (v6), PETG servo mounts, and all the PETG internals (tray, shoe, GPS shelf, cam latches, horns).
- **Wing**
  - Same flat-bottom Clark Y 14 %, planform, zero incidence and hinge line.
  - 1.6 mm balsa ribs: 9 per side plus a 3 mm lite-ply root and a 1.5 mm ply tip. Rib thickness is scaled so the sheeted outside matches the v6 airfoil.
  - The 8/6 carbon tube passes through 8.3 mm rib holes at 28 % chord, out to y = 396 mm. Spruce caps and a web carry the spar outboard of that.
  - Flat 1.6 mm balsa bottom sheet with 0.75 oz glass, which keeps the bottom flat and waterproof. The bottom carries 67 % of the weight at rest.
  - 1.6 mm D-box to the spar, cap strips, Oralight film on top, and 3 mm tapered balsa flaps and ailerons.
  - Printed PETG root-rib sockets plug onto the v6 wing keys.
- **Tailplane**
  - Same NACA 0010 at −2.5°, 45° sweep, 0.7c hinge.
  - 1.6 mm balsa ribs on the v6 4/2 carbon spars (to y = 262 mm), a 3 mm root rib, and 2.4 mm tapered balsa elevators, all under film.
- **Fin**
  - Two 3 mm lite-ply posts tie into the hull fin frames, which carry the T-tail and contra loads.
  - Balsa ribs with 1.6 mm sheet on both sides and light glass, ply servo plates, and a 3 mm balsa rudder.
  - The stub pylon and CR2805 nacelle stay printed.
- **Floats:** hot-wire XPS cores under glass, with printed nose tips and a ply tip pad.

## Stability impact (quick model; needs a Dyad/Julia recheck)
- **Static margin and Irodov height stability**
  - Every config is trimmed to the same 45 % MAC CG, and the aero is unchanged, so the static margin and the height-stability criterion stay the same.
  - B and D only reach 45 % by moving the battery or adding tail lead. Without that, B sits at 31.7 % MAC and D at 37.0 %, which is far forward and would need a lot of up-elevator.
- **Inertia**
  - Inertia is calculated from point masses plus each panel's own inertia.
  - Iyy: A 0.174, B 0.094, C 0.170, D 0.139 kg·m².
  - Ixx: A 0.055, B 0.028, C 0.032, D 0.028 kg·m².
  - Short-period frequency at the same speed: B ×1.36, C ×1.01, D ×1.12.
  - Ixx falls 42–49 % with any wood wing, mostly because the floats and wing tips get lighter. Roll response gets quicker, so roll damping and the FC rate gains need checking.
- **Takeoff bow-down (contra thrust line)**
  - Pitch acceleration from the same contra thrust, which scales as arm/Iyy, relative to A: B ×1.82, C ×0.98, D ×1.23.
  - At the same T/W, meaning the throttle cut to match: B ×1.28, C ×0.86, D ×1.05.
  - So B makes the current bow-under problem worse unless the under-wing EDF blowing fixes it. C is neutral to slightly better, because the CG is 10 mm higher and the arm shorter.
- **Hydro:** displacement drops by the AUW change, so the wing bottom sits shallower and hump drag (roughly ∝ displacement) falls. That helps takeoff in every config.

## Build effort, cost and risk
| | A v6 printed | B wood/foam | C hybrid (recommended) | D |
|---|---|---|---|---|
| Waterproofing | Section seams and the porous LW skin need sealing; the wing bottom is printed | Seamless glassed hull, Depron water uptake < 1 vol %; a ding in the glassed balsa wing bottom soaks the wood | Printed hull seams as v6; glassed balsa wing bottom | as C |
| Repairability | Reprint the section overnight; LW-PLA cracks | CA/epoxy/tape repairs at the field | Hull reprint; wing field repairs | as C |
| Crash durability | LW-PLA 0.8 mm skins crack on hard water hits | Best: foam dents, the balsa D-box cracks locally | Wing better than v6; hull as v6 | as C |
| Iteration speed | Fastest: regenerate and reprint unattended | Slowest: every change is hand-built | Wing changes take 1 h of laser plus about 14 h build | as C |
| Scale-shape fidelity (curvy hull) | Best: exact loft | Faceted planks between 16 formers; needs filler and sanding; nose and channel stay printed | Hull exact; wing equal | as C |
| Printer vs laser time | 101 h print, 0 laser | 14 h print, 5.2 h laser (attended) | 65 h print, 0.6 h laser | 56 h print, 0.9 h laser |
| Open DfAM issues | Wing, tail, fin, pylon and nacelle fail slicing | Only nose, nacelle, pylon and small prints left | Tail, fin, pylon and nacelle still need the pass | Fin, pylon and nacelle |

## Files
- `src/geomb.py`: geometry helpers that read v6 `geom40` read-only.
- `src/cad_b.py`: CadQuery concept. It writes `cad_out/*.stl`, `cad_out/snoopy_1to40_woodfoam_configB_concept.step` and `cad_out/cad_volumes.json`.
- `src/mass_b.py`: parametric mass, CG, ballast and inertia model. It writes `reports/mass_cg_config{A,B,C,D}.csv`, `config_summary.csv` and `mass_summary.json`, which includes the material table and its sources.
- `src/tradeoff_b.py`: hours, cost and the heavy-build case. It writes `reports/config_comparison.csv`, `hours_cost_breakdown.csv`, `tradeoff.json` and `renders/mass_breakdown.png`.
- `src/ribs_table.py` writes the rib tables, which go through the `laser-rib-sheets` skill:
  - `laser/wing_sheets/` and `laser/tail_sheets/`: SVG and DXF, 1 unit = 1 mm, kerf 0.15, with preview PNGs.
  - `laser/coupons_1p6/`: kerf coupons.
  - `laser/clarky14_flat_v6.dat`.
- `src/formers_laser.py` writes `laser/formers_ply3/` (formers and keel, 600×400 sheet) and `reports/laser_time.json`.
- `src/render_b.py` writes `renders/configB_{iso_structure,top,side}.png`.
- Rerun everything with `./uvpy python src/<script>.py`, in this order: cad_b, mass_b, ribs_table, formers_laser, tradeoff_b, render_b.

## Material densities and prices used (approximate, verify before buying)
- **Wood**
  - Light balsa sheet: 0.112 g/cm³. Ribs and sticks: 0.144 g/cm³. Grades from Specialized Balsa: light 6–10, medium 10–14 lb/ft³.
  - Lite-ply: 0.45 g/cm³. Poplar laser ply 600×400×3 mm is about n/a (Kitronik).
  - Balsa 1/16 × 4 × 36 in: n/a–5.49 (Atlanta Hobby, National Balsa, ASP).
- **Foam**
  - Depron 6 mm: 198 g/m², 33 kg/m³ (R&G datasheet). n/a per 1 m² sheet, or n/a for 10 m² (RCLeo).
  - XPS: 0.028 g/cm³.
- **Glass and resin**
  - 0.75 oz glass at 25.4 g/m²: n/a per sq yd (Radical RC).
  - Wet-out and fill: 40 g/m² (assumed), so 65 g/m² per layer.
  - Z-Poxy finishing resin 12 oz: n/a–29.95 (Horizon, Amazon).
- **Film:** Oralight 36–43 g/m², about £23–25 per 2 m roll (J Perkins, Nexus).
- **Other:** 8/6 carbon tube n/a–24 per metre, but the hardware is unchanged. Glue allowance is 7 % of the wood mass.
- **Not counted:** a covering iron (n/a–40) and a hot-wire bow (n/a–40) if not owned.

## Caveats
- **Masses** are estimates from concept geometry and handbook densities. Real wood builds often come in heavier, which is why the heavy-build column exists.
  - The printed EDF/camera module (55 % of H1b) and the root sockets are guesses.
  - Hardware is taken unchanged from the v6 CSV, including the unconfirmed CR2805 (62.8 g) and EDF masses.
- **Structure:** no strength check has been run on the wood wing, the D-box or the fin posts. FEA on the fin and pylon load path, which carries the contra thrust, is still needed for B.
- **Concept CAD:** it has no D-box sheet solid, cap strips, lightening on the ply ribs, hatch frames or wiring paths.
- **Rib cutting:** ribs are cut full chord and trimmed behind the hinge-spar notch after gluing. Kerf 0.15 mm is a placeholder, so cut the 1.6 mm coupon first.
- **Dyad/Julia:** the inertia and mass changes, and in B and D the CG layout change, need a rerun of the 6-DOF and takeoff models before anything is built.
