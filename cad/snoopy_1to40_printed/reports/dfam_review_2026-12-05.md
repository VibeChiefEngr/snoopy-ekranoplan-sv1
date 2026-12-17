# Snoopy 1:40 semi-scale: manufacturability (DFAM) review, 2026-12-05

Reviewer: Grok Bot (executor). Scope: all 50 rows of the semi-scale print table (48 printed parts + 2 pin types) in their table print orientation, plus the new v3 files (H1a, H1b, H2, lid ver2) as reference only. **No geometry or `src/build40.py` was changed.** Printer: Ender 3 V3 SE (220x220x250, usable ~216 mm), 0.4 outlet, Cura 5.13; fit prints Hyper PLA 215 C, flight parts eSUN ePLA-LW (0.5 mm lines, foaming, retraction off).

## 1. Headline

- **17 Must-fix, 17 Should-fix, 13 OK, 3 superseded (H1 ver2, H2 ver2, lid v1), 4 v3 reference notes.**
- Mesh health is good: all 50 STLs are watertight, one solid body (plus sealed cavity shells, which are normal for hollow parts), and fit the bed. **The defects are in the design**, not in the export, in four classes: (1) wall pinches/breaches where a cavity or boss touches the skin (FRa float, H5, elevator E2, plus single-layer touches in H3/H1a/H1b), (2) closed flat roofs/plates that bridge over air (H4 servo hatch, H5 aft cap, fin lower/upper internal plates, rudder cap), (3) tall single-wall shells with tiny footprints (ailerons, flaps, elevators E2, rudder, float noses, wings) and (4) 0.5 mm walls that are 1 print line wide and 120-250 mm tall.
- **H5 can be fixed with no CAD:** stand it on its aft cap instead (open joint face up). Overhang 2152 -> 215 mm², ceiling 2102 -> 212 mm². Flaps CFL/CFR the same way: flip the print end (footprint 30 -> 223 mm², overhang 201 -> 50 mm²).
- **FRa (right float nose) is geometrically different from FLa** (mirror should be identical): its cavity drifts through the skin between z=89 and z=158. Cura would print an open or single-line wall there.
- **H2 v3 file looks truncated** (12.5 mm tall, 10.5 cm³; H2 ver2 was 216 mm / 83.8 cm³). Flagged for the other worker.
- Wall thickness: the owner's rule (>=1.2 Hyper, >=1.0 LW, nothing under 0.8) costs **+225 g to +315 g** on a 1369 g airplane; it still flies but gives back about 1.6-2.2 mph of the slow-flight benefit. See section 5 for options.

## 2. Method (so you can judge the numbers)

1. Each STL was rotated so the table `up` vector is +Z, centred, min Z = 0 (`tools_dfam/mesh_review.py`). H1/H2/lid use the files in `stl_print/` as-is.
2. Cross-sections every 1.0 mm in Z: closed outer loops (open path segments counted), body count, hole count, area; per-layer **unsupported area** = this layer minus the layer below grown by 1 mm (45 deg), reported as bridge events with short/long side; **islands** = pieces with no contact with the layer below.
3. Overhang from face normals: faces tilted more than 45 deg past vertical and not on the bed; 'flat ceilings' = within 10 deg of horizontal, facing down. Reported in mm² and as a heat-map.
4. Wall thickness two ways: ray-cast from 6000 surface points (median, 5th percentile, share <0.8/<1.0 mm) and loop-to-loop distance per layer (finds pinches and touches: distance <0.12 mm or crossing loops).
5. Bores: STEP cylinder faces via the fdm-dfam script (`dfam.py` face_props/overhangs): horizontal bores >=5 mm and socket diameters. Planar overhang counts from that script are in `out/_bores.json`.
6. Tall/skinny: footprint of the first layers, height divided by the short side of the footprint, centre of mass inside the base. Bed fit uses the existing `exports_semi_bedfit.csv` (diagonal packing).
7. Mass delta: thickening every local wall below the target up to the target (inward, outside shape fixed), area-weighted from the ray samples; LW-PLA 0.62 g/cm³. Accuracy about +/-20 %; re-measure after the CAD change.

Limits: sections at 1 mm can miss features thinner than 1 mm (flat-ceiling detection from face normals backs this up); knife-edge trailing edges (<0.4 mm) occur only at the wedge tips of the wings and tails (under 1 % of section area) and are intended; Cura will round them to ~0.4-0.5 mm. No real slicing was done (that waits for the slice-check tool on the Mac mini).

## 3. Ranked list

### 3a. MUST-FIX before printing that part

| # | Part(s) | Problem (plain words) | Where | Fix | Effort |
|---|---|---|---|---|---|
| M1 | FRa float nose | Mesh/geometry defect: the inside cavity drifts through the skin, wall thins from 0.8 mm at the bulkhead to 0.0 mm between z=89 and z=158 (33 layers cross). The left float (FLa) does not have it, so the mirror/boolean differs. Slicer will print an open or single-line wall. Also tall-skinny like FLa | print z=89..158, x~+22 mm, y~-3 mm (lower right corner of section) | Rebuild FRa as an exact mirror of FLa (or fix the cavity offset), re-run section check; then split like FLa | CAD 0.5-1 h |
| M2 | H5_aft_fin_socket | Closed aft cap: a full-width flat roof (2000 mm², 51x41 mm unsupported) at the TOP of the print; plus a wall pinch where the cavity touches the skin (0.0-0.1 mm) over z=104..145 near x=-59, y=13 and at z=227-228. Printing as-is bridges 50 mm in air | roof z=229 (print); pinch z=104-145, x=-59,y=13 | Flip it (stand on the aft cap, open joint face up): bed 2023 mm², overhang 215 mm² instead of 2152, ceiling 212 instead of 2102. Table change only. Fix the pinch by offsetting the cavity 0.3 mm. Split at x=1010 mm if kept tall | Table change 5 min + CAD 1 h |
| M3 | H4_wing_servo_bay | Servo-hatch opening has a flat ceiling 85x26 mm (174 mm² flat, 98 mm² bridge at z=180) - the same bug as H2; 4-11 open section segments at z=180-197 (coincident faces); 230 mm tall at 0.8-1.0 mm wall; 5.4 mm horizontal holes | print z=179..197, x -69..53 mm; assembly x 696-760 hatch | Give the hatch opening 45 deg pointed ends (reuse the H2 v3 chevron routine) or Cura tree support touching buildplate; fuse the open edges; split at x=805 mm | CAD 1.5 h; slicer verify 0.5 h |
| M4 | T0_fin_lower | Internal horizontal plate (135x19 mm) at z=14 prints over air (1922 mm² ceiling, 15 mm bridge, 89 bridge events); 0.5 mm skin 84 mm tall; wall under 0.4 mm over 69 of 84 layers | z=14 (x -105..30 print); ceiling inside the fin shell | Cut the plate into a 45 deg ridge (pointed arch) or replace by ribs; or move it to the part bottom so it is the first layers; skin 0.8-1.0 | CAD 2 h |
| M5 | T0_fin_upper | Floating plates: 420 mm² island that starts in mid-air at z=34 (x=23..32) and 342 mm² ceiling at z=60 (22x17 mm); 11 small islands at the top z=71 (12-16 mm²); skin 0.5 mm | z=34 and z=60 (print) | Chamfer the underside of both plates to 45 deg or tie them to a wall with 45 deg gussets; brim; skin 0.8-1.0 | CAD 2 h |
| M6 | E2L/E2R elevator outboard | 237 mm tall single 0.5 mm wall on 194 mm² footprint (7.6x45 mm); a rib/boss touches the skin (wall = 0.0 mm for 15 layers, same defect class as the H1 cracks) | print z=125..139 near x=-3,y=0.5; whole part for height | Split in 2 at y=255 mm (2 x ~118 mm); overlap the touching boss into the skin by 0.3 mm so it fuses; brim; wall 0.8-1.0 | CAD 1 h per part type; +1 job, 10 min hands-on |
| M7 | CR_rudder | Closing cap at the top bridges 56x11 mm (428 mm² flat ceiling); only 127 mm² on the bed for 140 mm height; raked hinge wall leans 52 deg (2400 mm² past 45 deg); 0.5 mm wall; inclined 3.3 mm hinge bore 99 mm long | top cap z~137 (x 43..107 mm print); bed footprint 7x33 mm | Split at z=67 (2 x ~70 mm); give the cap a 45 deg roof (pointed) or leave it open and close with a printed 1 mm lid; brim; ream 3.3 mm bore with a 3 mm drill after printing | CAD 1 h; +1 job, 10 min hands-on |
| M8 | CAL/CAR ailerons | 245 mm tall single 0.5 mm wall standing on a 133 mm² footprint (9x28 mm): will wobble and tip, tolerance stack-up shows as gaps; closing cap bridges 6x20 mm | whole part; top cap z=244 (print); station y=+/-395 mm for the split | Split in 2 at y=395 mm (2 x ~122 mm) with 3 keyed pins + rod as spine; 5-8 mm brim or mouse ears; wall 0.8-1.0 mm (see wall option C) | CAD 0.5 h per part type; +1 print job and ~10 min hands-on per aileron |
| M9 | CFL/CFR flaps | 124 mm tall single 0.5 mm wall on only 30 mm² footprint (7x12 mm) in the current orientation; 201 mm² of overhang | whole part; table orientation stands it on the small end | Flip it: print on the other end (footprint 223 mm², overhang 50 mm²: table up-vector sign change only, no CAD); add 5 mm brim; optional split at y=209 mm | Table change 5 min; split optional 0.5 h |
| M10 | FLa_float_nose | 208 mm tall on a 13.5x51 mm base (tall-skinny, 15:1 on the short side); 1.0 mm sealed shell OK; open path segment at layers z=0.1 and 2.1; closing cap bridges 25x5 mm | whole part; cap z~205; z=0.1/2.1 | Split nose half in 2 at x=-584 mm (2 x 104 mm) with 3 pins; brim 5 mm; check open segment in slicer preview | CAD 1 h; +1 job per float; 12 min hands-on each |
| M11 | W2L/W2R wing outboard | 248 mm tall (Z margin only 2 mm on a 250 mm bed - any Z hop or brim lift will crash); 0.5 mm skin; 4 islands 11-18 mm² start mid-air at z=247 (swept tip); 8.3 mm spar bore vertical | z=247 (print); whole part | Split at span y=405 mm (131+117 mm) on the spar line; wall 0.8-1.0; two 124 mm halves also give 126 mm Z margin | CAD 2 h per panel type; +1 job per panel; 15 min hands-on |
| M12 | W1L/W1R wing inboard | 226 mm tall thin shell (0.5 mm skin and ribs, 88 % of surface <1.0 mm), 290x39 mm airfoil base on the bed is fine (7400 mm² root cap); the open swept top end leaves free-standing 0.5 mm rib lines at the last 2 mm (islands); 8.3 mm spar bore vertical (OK); 3.4 mm horizontal hole | whole part; top z=224-226 | Split at span y=176 mm (126+100 mm) on the spar line with 3 pins; wall 0.8 (lean) or 1.0 (rule); brim not needed (root cap) | CAD 2 h per panel type; +1 job per panel; 15 min hands-on |

### 3b. SHOULD-FIX

| # | Part(s) | Problem | Where | Fix | Effort |
|---|---|---|---|---|---|
| S1 | H3_wing_stub_spar | 234 mm tall hull piece; wall 0.8-1.0 mm (17% of surface < 0.8); ledge ceilings 2-5 mm wide, 85-95 mm long at z=15, 87, 176, 195 (bridge ~5 mm, OK in PLA, marginal LW); 8.3 mm horizontal spar bore 99 mm long (crown prints over air, needs teardrop/diamond or support); 3 tiny 2.5 mm² islands at z=222-224; wall touch (0.0-0.1 mm) at z=7 and z=227 | ledges at x~39-40 mm (print), y +/-43 mm; islands at (-65,11) and (41,36) mm; spar bore along print Y | Split at x=573 mm (2 x 117 mm); wall 1.0 (LW) / 1.2 (Hyper); make the spar bore a diamond (45 deg top) or print it 7.8 mm and ream to 8.3; fuse the touching bosses | CAD 2 h; +1 job; 12 min hands-on |
| S2 | T1/T2/T3 tailplane panels L+R | 121 mm single 0.5 mm wall (88 % of the surface is under 1.0 mm); top end is open: 2-5 small islands (<=10 mm²) at z=119-120 where the swept tip cuts the ribs; LE leans 45 deg (limit) | z=119-120 | Wall 0.8 (Hyper fit prints: 1.2); brim; optional split at 60 mm | CAD 0.5 h per segment |
| S3 | E1L/E1R elevator inboard | 118 mm single 0.5 mm wall; top closure bridges 5.2x31 mm (LW-PLA limit ~5); 360 mm² footprint is OK | top cap z=117 | 5 mm brim; wall 0.8-1.0; 45 deg roof on the cap. Split not needed at 118 mm if wall >= 0.8 | CAD 0.5 h |
| S4 | T0b_stub_pylon | Known: needs tree support (4500 mm² past 45 deg, 3900 mm² flat ceilings at z=10-12); bores 4.3 mm x 23 mm horizontal; wall touch at z=9 | z=10-12 (print) | Accept tree support touching buildplate, or add 45 deg roofs under the stub-wing roots; brim | Cura-only, or CAD 2 h |
| S5 | T0c_nacelle | 188 mm tall tube on 38x41 mm base (4.6:1), 1.0 mm wall; a few wall touches; 7 mm horizontal hole | whole part | 5 mm brim; optional split at x=1066 mm (2 x ~94 mm); keep wall 1.0 | Cura-only; split 1 h |
| S6 | FLb/FRb float tails | 80 mm tall on 13.5x51 mm base (6:1) - OK with brim; cap bridges 43x4.4 mm (just inside LW limit) | cap z~77 | 5 mm brim; keep as is | none |
| S7 | LID_servo_hatch | Outer-down curved lid: 63x5 mm strips bridge in the first layers, 1050 mm² past 45 deg; 0.8 mm wall | z=1..4 | Cura: tree support touching buildplate (small) or print flat side down; wall 1.0 | CAD 0.5 h or Cura-only |
| S8 | PETG cam knobs 1-3 | Table says print on its side but the up-vector stands it 18 mm tall on a 30 mm² base (tip-over, weak layer lines on a shaft) | whole part | Lay the knob on its side (up = +/-Y), 100 % infill, brim off | Table change 5 min |
| S9 | All parts with pin sockets | Sockets are 3.2 / 4.2 mm for 3.0 / 4.0 mm D-pins (0.1 mm per side; wings 4.4, tails 4.3, so inconsistent). An FDM hole prints 0.1-0.2 mm small and the first layers flare (elephant foot) on the joint face that sits on the bed, so pins will not seat without reaming | every joint face (hull, wing root, tail root, fin, floats) | Standardise sockets to 3.4 / 4.4 mm for Hyper fit prints and 3.3 / 4.3 for LW-PLA, add a 0.3 mm 45 deg lead-in, Cura `Initial Layer Horizontal Expansion` -0.15 mm, print one 20 mm joint-ring coupon with 3 hole sizes first | CAD 1 h (parametric) + 1 h coupon |
| S10 | All tall single-wall parts | Cura adhesion | slender parts | Brim 5 mm (width 12 lines) on anything with height / short side > 5; none needed for wing root caps (7400 mm²) | Cura-only |

### 3c. OK (no action beyond normal settings)

PETG_battery_cradle_avionics_deck, PETG_battery_shoe, PETG_cam_bar_1, PETG_cam_bar_2, PETG_cam_bar_3, PETG_horn_aileron_L, PETG_horn_aileron_R, PETG_horn_flap_L, PETG_horn_flap_R, PETG_wing_key_L, PETG_wing_key_R, PIN_P3_D3x12, PIN_P4_D4x16.

The two pin types print flat on the D face, 100 % infill: 27 and 42 mm² contact, 2.5 / 3.5 mm tall, no issue.

### 3d. Superseded / reference (other worker is fixing and validating, not ranked)

- **H1_bow_edf_camera** [Superseded]: Replaced by v3 files today (H1a/H1b v3, H2 v3, lid ver2); reviewed as-is: cracks at channel kisses, open deck ~12 mm, 2612 mm² past 45 deg, 18 bridge events, wall 0.57 mm at 5th percentile. Suggested: n/a - being fixed by another worker.
- **H2_battery_avionics_bay** [Superseded]: Replaced by v3 files today (H1a/H1b v3, H2 v3, lid ver2); reviewed as-is: hatch ceiling 217 mm² flat at z=209, strips 71x2 mm at z=15, 3 islands (2.5 mm²), wall touch 0.13 mm at z=207. Suggested: n/a - being fixed by another worker.
- **LID_battery_hatch** [Superseded]: Replaced by v3 files today (H1a/H1b v3, H2 v3, lid ver2); reviewed as-is: curved lid prints over air: 7700 mm² of flat ceiling in 7 mm height. Suggested: n/a - being fixed by another worker.
- **H1a_v3 (reference, other worker)** [Note]: Cap bridges 18x15 mm at z=79 (210 mm² flat); wall touch 0.01 mm at z=6-7 near x=30,y=6; 5th percentile wall 0.82 mm; overhang 391 mm². Suggested: Chevron/45 deg roof on the cap; fuse the touching boss.
- **H1b_v3 (reference, other worker)** [Note]: Big roof 77x36 mm (223 mm² bridge, 400 mm² flat) at z=153; 6 open section segments at z=152 and wall 0.0 at z=153-154; wall touch at z=45 and z=97; 11 islands (9 mm² pairs at z=44 and z=86, x=-56..-63, y=+/-19); 3730 mm² past 45 deg; 32 mm EDF bores. Suggested: Give the roof a 45 deg profile or split above it; fuse the touches; check channel pairs.
- **H2_v3 (reference, other worker)** [Note]: File is only 12.5 mm tall and 10.5 cm³ (H2 ver2 was 216 mm, 83.8 cm³) with 0.6 mm² on the bed: looks like a partial export; flipped it would have 2134 mm² on the bed. Suggested: Re-export the full H2 v3 and re-check.
- **LID_battery_hatch_ver2 (reference, other worker)** [Note]: Outer-down curved lid still has 6700 mm² of flat ceilings and 9500 mm² past 45 deg in 7.5 mm height; first layers z=1-4 bridge 1500-2650 mm² areas (81-150 mm long, 51-65 mm short). Suggested: Print with tree support touching buildplate, or flatten the lid outer face, or print inner-face-down with a flat gasket land.

The worst classes found in the v3 files are the same as today's failures: a roof bridging 77x36 mm in H1b at z=153 with open section segments and a zero-thickness wall at z=152-154, and the lid still printing 1500-2650 mm² of its first layers over air.

## 4. Split plan (tall / thin shells)

Rule used: any shell wall under 1.0 mm taller than ~130 mm, or any part with height / short footprint side above 10, gets cut. The cut station is chosen near the middle at a place with no ceilings, bosses or wall touches (scored from the section data). Every cut gets 2 x 4 mm + 1 x 3 mm keyed pins and the same 2-line glue land as the hull joints. Print time stays about the same.

| Part(s) | Height now | Cut at (print z) | Station along the part's up axis | New piece heights | Added jobs | Added hands-on |
|---|---|---|---|---|---|---|
| CAL / CAR aileron | 245 mm | 121 mm | 395 mm | 121 + 124 mm | +2 | 10 min each |
| E2L / E2R elevator outboard | 237 mm | 118 mm | 255 mm | 118 + 119 mm | +2 | 10 min each |
| W1L / W1R wing inboard | 226 mm | 126 mm | 176 mm | 126 + 100 mm | +2 | 15 min each |
| W2L / W2R wing outboard | 248 mm | 131 mm | 405 mm | 131 + 117 mm | +2 | 15 min each |
| FLa / FRa float nose | 208 mm | 104 mm | -584 mm | 104 + 104 mm | +2 | 12 min each |
| CR rudder | 140 mm | 67 mm | 191 mm | 67 + 73 mm | +1 | 10 min |
| H3 wing stub spar | 234 mm | 117 mm | 573 mm | 117 + 117 mm | +1 | 12 min |
| H4 wing servo bay | 230 mm | 115 mm | 805 mm | 115 + 115 mm | +1 | 12 min |
| H5 aft fin socket (only if not flipped) | 230 mm | 90 mm | 1010 mm | 90 + 140 mm | +1 | 12 min |
| CFL / CFR flap (optional, after flipping) | 124 mm | 60 mm | y=209 mm | 60 + 64 | +1 each | 10 min |
| T0c nacelle (optional) | 188 mm | 91 mm | x=1066 mm | 91 + 97 | +1 | 12 min |

Only stations of the 120 mm tail panels, E1 elevators and the fin halves are not cut (they are already <= 121 mm).

**Totals:** 14 recommended extra cuts (+14 print jobs: 50 -> 64, H1 already split gives +1) and 3 optional ones. Extra glue-up about 2.5-3 h hands-on in total. About 3 g per joint including pins and glue, ~40 g for all 14 (already counted in the flight table below). CAD: one generic split helper (3 h) plus per-part verification (~0.5 h each). For wings and ailerons the carbon spar / steel hinge rod runs straight through the cut, which keeps them aligned.

**Tolerance stack-up (the owner's point).** Wall = whole number of print lines: LW-PLA 0.5 mm lines -> 1.0 or 1.5 mm; PLA 0.4 mm -> 0.8, 1.2, 1.6 mm. 0.5-0.7 mm walls are 1.25-1.75 lines, so Cura switches to variable width / gap fill and the wall comes out lumpy. Z-wobble and XY error of about +/-0.1 mm are 20 % of a 0.5 mm wall. Short pieces (<=130 mm) also keep layer-shift and z-wobble from accumulating, and each piece rests on a 3-line-thick flat joint face for gluing.

## 5. Wall-thickness proposal, mass delta and does it fly

Proposal: Hyper PLA fit prints **>=1.2 mm (3 x 0.4)**; LW-PLA flight parts **>=1.0 mm (2 x 0.5)**; nothing below 0.8 mm; single-wall control surfaces judged separately (below).

Today's design walls: wings, tail panels, fin, elevators 0.5 mm; hulls 0.8 (top) / 1.0 mm; floats 1.0 mm; nacelle 1.0 mm. Measured: 88-92 % of the wing and tail surface area is under 1.0 mm; hull parts 50-65 % under 1.0 mm.

**Control surfaces** (ailerons, flaps, elevators, rudder: 0.5 mm skin glued on a carbon/steel rod, 117-245 mm): keep single wall only if split to <=125 mm, brim, and wall raised to 0.8 (1.6 lines, acceptable on a rod-stiffened part). Going to 1.0 mm adds 38 g for all nine pieces. Alternative if they stay fragile: laser-cut 1.5 mm balsa/ply skins (the Falcon is available), not evaluated here.

| Scenario | + mass | AUW | Wing loading | Stall in ground effect | T/W | Takeoff | Endurance | Hump margin |
|---|---|---|---|---|---|---|---|---|
| S0 as designed | +0 g | 1369 g | 55.0 g/dm² | 9.0 m/s (20.1 mph) | 0.95 | 7.1 m | 20.7 min | 3.8 |
| A strict rule: all LW >=1.0, ctrl 0.5 (as-is) | +315 g | 1684 g | 67.6 g/dm² | 9.98 m/s (22.3 mph) | 0.77 | 12.6 m | 15.2 min | 3.09 |
| B hybrid: panels 0.8, hull/fin/floats/lids 1.0, ctrl 0.5 | +225 g | 1594 g | 64.0 g/dm² | 9.71 m/s (21.7 mph) | 0.82 | 10.8 m | 16.5 min | 3.26 |
| C lean: panels 0.8, rest 0.8, ctrl 0.5 | +192 g | 1561 g | 62.7 g/dm² | 9.61 m/s (21.5 mph) | 0.83 | 10.1 m | 17.0 min | 3.33 |
| D heavy: everything 1.0 incl. control | +352 g | 1721 g | 69.1 g/dm² | 10.09 m/s (22.6 mph) | 0.76 | 13.4 m | 14.7 min | 3.02 |

Basis: 1369 g, 24.90 dm², stall 9.00 m/s, T/W 0.95 (1300 g static thrust), takeoff 7.1 m, endurance 20.7 min, hump margin 3.8. Scaling: stall ~ sqrt(mass), T/W = 1300 g / AUW, endurance ~ mass^-1.5, hump margin ~ 1/mass, takeoff from constant average acceleration. Splits add ~40 g in every scenario except S0. First-order estimates only; the earlier hand model was already estimate-grade.

**Does it still fly?** Yes in every case, with less margin. Option A (strict rule) lands at 67.6 g/dm², essentially the earlier scale-wing 1:40 (66.6 g/dm², 22.1 mph stall), which the project had already judged flyable, but it undoes the stretch that lowered neighborhood speed (stall 20.1 -> 22.3 mph), takeoff grows from 7 to 12.6 m and the contra-only case (0.68 T/W at 1369 g) falls to roughly 0.55, so it is a no-go on a single motor. **Recommended: option B (hybrid)**: wing and tail panels at 0.8 mm, hull / fin / floats / nacelle / lids at 1.0 mm, control surfaces 0.5 -> 0.8 after splitting. +225 g (wings +135 g, rigid parts +49 g, joints +40 g), AUW ~1594 g, 64.0 g/dm², stall 21.7 mph, T/W 0.82. Recovery levers if you want more margin: remove the 14 g nose ballast (H1 gets heavier anyway), use the 3S1000 pack (-11 g), and thin out geodetic ribs once the skin is 0.8-1.0 mm (the skin is about 85 % of the wing mass: perimeter x height x thickness), each worth roughly 5-8 g per panel but not verified. CG will move: the extra mass is mostly wing (near the CG) and nose, so re-run the CG sheet before ordering filament.

Hyper PLA fit prints at 1.2 mm (solid PLA, 1.24 g/cm³), a few examples: H3 141 -> 175 g, H4 123 -> 154 g, H5 90 -> 116 g; H1/H2 numbers come from the other worker's v3.

## 6. Cura settings to apply today (no geometry change)

- Brim 5 mm on any part with height / short side > 5 (ailerons, flaps, elevators, rudder, floats, nacelle, FLb/FRb).
- Tree support, touching buildplate only, for the H4 hatch ceiling if you print the current file; T0b pylon (known).
- `Initial Layer Horizontal Expansion` -0.15 mm for parts that stand on joint faces with pin sockets.
- Hyper PLA fit prints: 3 wall lines (1.2 mm); LW-PLA: 2 wall lines at 0.5 mm line width, 'print thin walls' ON only for the control-surface skins.
- Z-hop only 0.2 mm; the 248 mm wings have 2 mm of Z margin on a 250 mm bed: do not print them uncut.

## 7. Files

- This report: `reports/dfam_review_2026-12-05.md`
- Summary table: `reports/dfam_review_2026-12-05_summary.csv` (54 rows, 50 parts + 4 v3 refs; geometry metrics, ratings, fix, effort, mass delta)
- Contact sheets (sections, overhang heat-map, area/min-wall curve): `reports/dfam_review/*.png` (one per flagged part; the mirrored R parts share the L sheet, except FRa which has its own because it differs)
- Scripts and raw per-part JSON: `tools_dfam/` (`mesh_review.py`, `walls.py`, `bores.py`, `mass_study.py`, `splits.py`, `contact.py`, `build_csv.py`, `out/`)
