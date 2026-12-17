import json
R=json.load(open('out/_summary_rows.json')); fl=json.load(open('out/_flight.json')); sp=json.load(open('out/_splits.json'))
ROOT="<repo>/cad/snoopy_1to40_printed"
def group(rt): return [r for r in R if r['rating']==rt]
def pair(rows):
    seen={}; 
    for r in rows:
        key=(r['problem'],r['fix'])
        seen.setdefault(key,[]).append(r['part'])
    return seen
L=[]
A=L.append
A("# Snoopy 1:40 semi-scale: manufacturability (DFAM) review, 2026-12-05\n")
A("Reviewer: Grok Bot (executor). Scope: all 50 rows of the semi-scale print table (48 printed parts + 2 pin types) in their table print orientation, plus the new v3 files (H1a, H1b, H2, lid ver2) as reference only. **No geometry or `src/build40.py` was changed.** Printer: Ender 3 V3 SE (220x220x250, usable ~216 mm), 0.4 outlet, Cura 5.13; fit prints Hyper PLA 215 C, flight parts eSUN ePLA-LW (0.5 mm lines, foaming, retraction off).\n")
A("## 1. Headline\n")
A("- **17 Must-fix, 17 Should-fix, 13 OK, 3 superseded (H1 ver2, H2 ver2, lid v1), 4 v3 reference notes.**")
A("- Mesh health is good: all 50 STLs are watertight, one solid body (plus sealed cavity shells, which are normal for hollow parts), and fit the bed. **The defects are in the design**, not in the export, in four classes: (1) wall pinches/breaches where a cavity or boss touches the skin (FRa float, H5, elevator E2, plus single-layer touches in H3/H1a/H1b), (2) closed flat roofs/plates that bridge over air (H4 servo hatch, H5 aft cap, fin lower/upper internal plates, rudder cap), (3) tall single-wall shells with tiny footprints (ailerons, flaps, elevators E2, rudder, float noses, wings) and (4) 0.5 mm walls that are 1 print line wide and 120-250 mm tall.")
A("- **H5 can be fixed with no CAD:** stand it on its aft cap instead (open joint face up). Overhang 2152 -> 215 mm², ceiling 2102 -> 212 mm². Flaps CFL/CFR the same way: flip the print end (footprint 30 -> 223 mm², overhang 201 -> 50 mm²).")
A("- **FRa (right float nose) is geometrically different from FLa** (mirror should be identical): its cavity drifts through the skin between z=89 and z=158. Cura would print an open or single-line wall there.")
A("- **H2 v3 file looks truncated** (12.5 mm tall, 10.5 cm³; H2 ver2 was 216 mm / 83.8 cm³). Flagged for the other worker.")
A("- Wall thickness: the owner's rule (>=1.2 Hyper, >=1.0 LW, nothing under 0.8) costs **+225 g to +315 g** on a 1369 g airplane; it still flies but gives back about 1.6-2.2 mph of the slow-flight benefit. See section 5 for options.\n")
A("## 2. Method (so you can judge the numbers)\n")
A("1. Each STL was rotated so the table `up` vector is +Z, centred, min Z = 0 (`tools_dfam/mesh_review.py`). H1/H2/lid use the files in `stl_print/` as-is.")
A("2. Cross-sections every 1.0 mm in Z: closed outer loops (open path segments counted), body count, hole count, area; per-layer **unsupported area** = this layer minus the layer below grown by 1 mm (45 deg), reported as bridge events with short/long side; **islands** = pieces with no contact with the layer below.")
A("3. Overhang from face normals: faces tilted more than 45 deg past vertical and not on the bed; 'flat ceilings' = within 10 deg of horizontal, facing down. Reported in mm² and as a heat-map.")
A("4. Wall thickness two ways: ray-cast from 6000 surface points (median, 5th percentile, share <0.8/<1.0 mm) and loop-to-loop distance per layer (finds pinches and touches: distance <0.12 mm or crossing loops).")
A("5. Bores: STEP cylinder faces via the fdm-dfam script (`dfam.py` face_props/overhangs): horizontal bores >=5 mm and socket diameters. Planar overhang counts from that script are in `out/_bores.json`.")
A("6. Tall/skinny: footprint of the first layers, height divided by the short side of the footprint, centre of mass inside the base. Bed fit uses the existing `exports_semi_bedfit.csv` (diagonal packing).")
A("7. Mass delta: thickening every local wall below the target up to the target (inward, outside shape fixed), area-weighted from the ray samples; LW-PLA 0.62 g/cm³. Accuracy about +/-20 %; re-measure after the CAD change.\n")
A("Limits: sections at 1 mm can miss features thinner than 1 mm (flat-ceiling detection from face normals backs this up); knife-edge trailing edges (<0.4 mm) occur only at the wedge tips of the wings and tails (under 1 % of section area) and are intended; Cura will round them to ~0.4-0.5 mm. No real slicing was done (that waits for the slice-check tool on the Mac mini).\n")
A("## 3. Ranked list\n")
A("### 3a. MUST-FIX before printing that part\n")
A("| # | Part(s) | Problem (plain words) | Where | Fix | Effort |\n|---|---|---|---|---|---|")
order=['FRa_float_nose','H5_aft_fin_socket','H4_wing_servo_bay','T0_fin_lower','T0_fin_upper','E2L_elevator_outboard','CR_rudder','CAL_aileron','CFL_flap','FLa_float_nose','W2L_wing_outboard','W1L_wing_inboard']
rows_by={r['part']:r for r in R}
names={'FRa_float_nose':'FRa float nose','E2L_elevator_outboard':'E2L/E2R elevator outboard','CAL_aileron':'CAL/CAR ailerons','CFL_flap':'CFL/CFR flaps','W2L_wing_outboard':'W2L/W2R wing outboard','W1L_wing_inboard':'W1L/W1R wing inboard'}
for i,n in enumerate(order,1):
    r=rows_by[n]
    A(f"| M{i} | {names.get(n,n)} | {r['problem']} | {r['location']} | {r['fix']} | {r['effort']} |")
A("\n### 3b. SHOULD-FIX\n")
A("| # | Part(s) | Problem | Where | Fix | Effort |\n|---|---|---|---|---|---|")
sorder=['H3_wing_stub_spar','T1L_tailplane_inboard','E1L_elevator_inboard','T0b_stub_pylon','T0c_nacelle','FLb_float_tail','LID_servo_hatch','PETG_cam_knob_1']
snames={'T1L_tailplane_inboard':'T1/T2/T3 tailplane panels L+R','E1L_elevator_inboard':'E1L/E1R elevator inboard','FLb_float_tail':'FLb/FRb float tails','PETG_cam_knob_1':'PETG cam knobs 1-3'}
for i,n in enumerate(sorder,1):
    r=rows_by[n]
    A(f"| S{i} | {snames.get(n,n)} | {r['problem']} | {r['location']} | {r['fix']} | {r['effort']} |")
A("| S9 | All parts with pin sockets | Sockets are 3.2 / 4.2 mm for 3.0 / 4.0 mm D-pins (0.1 mm per side; wings 4.4, tails 4.3, so inconsistent). An FDM hole prints 0.1-0.2 mm small and the first layers flare (elephant foot) on the joint face that sits on the bed, so pins will not seat without reaming | every joint face (hull, wing root, tail root, fin, floats) | Standardise sockets to 3.4 / 4.4 mm for Hyper fit prints and 3.3 / 4.3 for LW-PLA, add a 0.3 mm 45 deg lead-in, Cura `Initial Layer Horizontal Expansion` -0.15 mm, print one 20 mm joint-ring coupon with 3 hole sizes first | CAD 1 h (parametric) + 1 h coupon |")
A("| S10 | All tall single-wall parts | Cura adhesion | slender parts | Brim 5 mm (width 12 lines) on anything with height / short side > 5; none needed for wing root caps (7400 mm²) | Cura-only |")
A("\n### 3c. OK (no action beyond normal settings)\n")
ok=[r['part'] for r in group('OK')]
A(", ".join(ok)+".")
A("\nThe two pin types print flat on the D face, 100 % infill: 27 and 42 mm² contact, 2.5 / 3.5 mm tall, no issue.")
A("\n### 3d. Superseded / reference (other worker is fixing and validating, not ranked)\n")
for r in R:
    if r['rating'] in ('Superseded','Note'):
        A(f"- **{r['part']}** [{r['rating']}]: {r['problem']}. Suggested: {r['fix']}.")
A("\nThe worst classes found in the v3 files are the same as today's failures: a roof bridging 77x36 mm in H1b at z=153 with open section segments and a zero-thickness wall at z=152-154, and the lid still printing 1500-2650 mm² of its first layers over air.\n")
A("## 4. Split plan (tall / thin shells)\n")
A("Rule used: any shell wall under 1.0 mm taller than ~130 mm, or any part with height / short footprint side above 10, gets cut. The cut station is chosen near the middle at a place with no ceilings, bosses or wall touches (scored from the section data). Every cut gets 2 x 4 mm + 1 x 3 mm keyed pins and the same 2-line glue land as the hull joints. Print time stays about the same.\n")
A("| Part(s) | Height now | Cut at (print z) | Station along the part's up axis | New piece heights | Added jobs | Added hands-on |\n|---|---|---|---|---|---|---|")
plan=[('CAL / CAR aileron','CAL_aileron',2,'10 min each'),('E2L / E2R elevator outboard','E2L_elevator_outboard',2,'10 min each'),('W1L / W1R wing inboard','W1L_wing_inboard',2,'15 min each'),('W2L / W2R wing outboard','W2L_wing_outboard',2,'15 min each'),('FLa / FRa float nose','FLa_float_nose',2,'12 min each'),('CR rudder','CR_rudder',1,'10 min'),('H3 wing stub spar','H3_wing_stub_spar',1,'12 min'),('H4 wing servo bay','H4_wing_servo_bay',1,'12 min'),('H5 aft fin socket (only if not flipped)','H5_aft_fin_socket',1,'12 min')]
for lab,n,jobs,t in plan:
    s=sp[n]
    A(f"| {lab} | {s['height']:.0f} mm | {', '.join(f'{c:.0f}' for c in s['cuts_z'])} mm | {', '.join(f'{c:.0f}' for c in s['cut_station_along_up_mm'])} mm | {' + '.join(f'{h:.0f}' for h in s['seg_heights'])} mm | +{jobs} | {t} |")
A("| CFL / CFR flap (optional, after flipping) | 124 mm | 60 mm | y=209 mm | 60 + 64 | +1 each | 10 min |\n| T0c nacelle (optional) | 188 mm | 91 mm | x=1066 mm | 91 + 97 | +1 | 12 min |")
A("\nOnly stations of the 120 mm tail panels, E1 elevators and the fin halves are not cut (they are already <= 121 mm).")
A("\n**Totals:** 14 recommended extra cuts (+14 print jobs: 50 -> 64, H1 already split gives +1) and 3 optional ones. Extra glue-up about 2.5-3 h hands-on in total. About 3 g per joint including pins and glue, ~40 g for all 14 (already counted in the flight table below). CAD: one generic split helper (3 h) plus per-part verification (~0.5 h each). For wings and ailerons the carbon spar / steel hinge rod runs straight through the cut, which keeps them aligned.")
A("\n**Tolerance stack-up (the owner's point).** Wall = whole number of print lines: LW-PLA 0.5 mm lines -> 1.0 or 1.5 mm; PLA 0.4 mm -> 0.8, 1.2, 1.6 mm. 0.5-0.7 mm walls are 1.25-1.75 lines, so Cura switches to variable width / gap fill and the wall comes out lumpy. Z-wobble and XY error of about +/-0.1 mm are 20 % of a 0.5 mm wall. Short pieces (<=130 mm) also keep layer-shift and z-wobble from accumulating, and each piece rests on a 3-line-thick flat joint face for gluing.\n")
A("## 5. Wall-thickness proposal, mass delta and does it fly\n")
A("Proposal: Hyper PLA fit prints **>=1.2 mm (3 x 0.4)**; LW-PLA flight parts **>=1.0 mm (2 x 0.5)**; nothing below 0.8 mm; single-wall control surfaces judged separately (below).\n")
A("Today's design walls: wings, tail panels, fin, elevators 0.5 mm; hulls 0.8 (top) / 1.0 mm; floats 1.0 mm; nacelle 1.0 mm. Measured: 88-92 % of the wing and tail surface area is under 1.0 mm; hull parts 50-65 % under 1.0 mm.\n")
A("**Control surfaces** (ailerons, flaps, elevators, rudder: 0.5 mm skin glued on a carbon/steel rod, 117-245 mm): keep single wall only if split to <=125 mm, brim, and wall raised to 0.8 (1.6 lines, acceptable on a rod-stiffened part). Going to 1.0 mm adds 38 g for all nine pieces. Alternative if they stay fragile: laser-cut 1.5 mm balsa/ply skins (the Falcon is available), not evaluated here.\n")
A("| Scenario | + mass | AUW | Wing loading | Stall in ground effect | T/W | Takeoff | Endurance | Hump margin |\n|---|---|---|---|---|---|---|---|---|")
for s in fl:
    A(f"| {s['scenario']} | +{s['delta_g']} g | {s['AUW']} g | {s['WL']} g/dm² | {s['stall_ms']} m/s ({s['stall_mph']} mph) | {s['TW']} | {s['takeoff_m']} m | {s['endur']} min | {s['hump']} |")
A("\nBasis: 1369 g, 24.90 dm², stall 9.00 m/s, T/W 0.95 (1300 g static thrust), takeoff 7.1 m, endurance 20.7 min, hump margin 3.8. Scaling: stall ~ sqrt(mass), T/W = 1300 g / AUW, endurance ~ mass^-1.5, hump margin ~ 1/mass, takeoff from constant average acceleration. Splits add ~40 g in every scenario except S0. First-order estimates only; the earlier hand model was already estimate-grade.\n")
A("**Does it still fly?** Yes in every case, with less margin. Option A (strict rule) lands at 67.6 g/dm², essentially the earlier scale-wing 1:40 (66.6 g/dm², 22.1 mph stall), which the project had already judged flyable, but it undoes the stretch that lowered neighborhood speed (stall 20.1 -> 22.3 mph), takeoff grows from 7 to 12.6 m and the contra-only case (0.68 T/W at 1369 g) falls to roughly 0.55, so it is a no-go on a single motor. **Recommended: option B (hybrid)**: wing and tail panels at 0.8 mm, hull / fin / floats / nacelle / lids at 1.0 mm, control surfaces 0.5 -> 0.8 after splitting. +225 g (wings +135 g, rigid parts +49 g, joints +40 g), AUW ~1594 g, 64.0 g/dm², stall 21.7 mph, T/W 0.82. Recovery levers if you want more margin: remove the 14 g nose ballast (H1 gets heavier anyway), use the 3S1000 pack (-11 g), and thin out geodetic ribs once the skin is 0.8-1.0 mm (the skin is about 85 % of the wing mass: perimeter x height x thickness), each worth roughly 5-8 g per panel but not verified. CG will move: the extra mass is mostly wing (near the CG) and nose, so re-run the CG sheet before ordering filament.\n")
A("Hyper PLA fit prints at 1.2 mm (solid PLA, 1.24 g/cm³), a few examples: H3 141 -> 175 g, H4 123 -> 154 g, H5 90 -> 116 g; H1/H2 numbers come from the other worker's v3.\n")
A("## 6. Cura settings to apply today (no geometry change)\n")
A("- Brim 5 mm on any part with height / short side > 5 (ailerons, flaps, elevators, rudder, floats, nacelle, FLb/FRb).\n- Tree support, touching buildplate only, for the H4 hatch ceiling if you print the current file; T0b pylon (known).\n- `Initial Layer Horizontal Expansion` -0.15 mm for parts that stand on joint faces with pin sockets.\n- Hyper PLA fit prints: 3 wall lines (1.2 mm); LW-PLA: 2 wall lines at 0.5 mm line width, 'print thin walls' ON only for the control-surface skins.\n- Z-hop only 0.2 mm; the 248 mm wings have 2 mm of Z margin on a 250 mm bed: do not print them uncut.\n")
A("## 7. Files\n")
A("- This report: `reports/dfam_review_2026-12-05.md`\n- Summary table: `reports/dfam_review_2026-12-05_summary.csv` (54 rows, 50 parts + 4 v3 refs; geometry metrics, ratings, fix, effort, mass delta)\n- Contact sheets (sections, overhang heat-map, area/min-wall curve): `reports/dfam_review/*.png` (one per flagged part; the mirrored R parts share the L sheet, except FRa which has its own because it differs)\n- Scripts and raw per-part JSON: `tools_dfam/` (`mesh_review.py`, `walls.py`, `bores.py`, `mass_study.py`, `splits.py`, `contact.py`, `build_csv.py`, `out/`)\n")
open(ROOT+'/reports/dfam_review_2026-12-05.md','w').write("\n".join(L))
print(len(L))
