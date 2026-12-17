# CAD progress (Orlyonok 1:30 take-apart airframe)
- 07:45 started. venv at cad/venv (system-site, cadquery 2.8, shapely, ezdxf, trimesh, cairosvg).
- Decisions: airfoil = Clark Y re-based flat bottom, thickness-scaled 11.7% -> 14%. Ribs inset 1/16" (sheeting/cap strips/TE sheets).
- Parallel electrical task picked: 2x XFly Galaxy 50 mm EDF (bow), 2216 + APC 9x6E tail motor, CNHL 4S 3300 (369 g), ARK FPV FC (30.5 mm pattern). Defaults here follow that.
- 08:05 P1 DONE: laser/test/T1..T4 (.svg+.dxf), renders/laser_test_preview.png. Verified: SVG W/H in mm, 10 mm engraved square renders 10.0x10.0 mm at 20 px/mm. Root rib cut length 365 mm -> 1-piece version (T4) is 374 mm wide (over 300 limit, flagged) + 2-piece dovetail version (T3) on a 101.6x300 strip.
- next: P2 rib schedule (center section C0-C3, outer panel W1-W9 split at 75% hinge for flap/aileron, tailplane H*, fin V*), nested sheets.
- 08:20 ribsets.py done: laser/ribsets/ 12 nested sheets (8x 3/32 balsa 4x16in, 2x 1/16 balsa, 2x 3mm ply 400x300) + rib_table.csv. Greedy nest ~0.4-0.77 hull util (4in strips hold one ~50 mm rib row).
- next: airframe.py (CadQuery): built-up wing/tail solids, hull 9 segments w/ flanges+inserts+keys, belly pans, hatches, EDF nacelles, pod, floats; STEP/STL; manifest -> render.py + mass.py
- 08:50 fixed boolean failures (flange ring coincident with lofted inner wall -> ring now overlaps half the wall). full run restarted.
- 09:00 STEP size fix (circles exact, simplify 0.03, write_pcurves=False). rerun.
- 09:20 floats rebuilt (spline sections -> watertight), fit300 rib variant (C-ribs dovetail-split) + wide400 one-piece variant. run_all.sh started (full rebuild).
- 09:35 ALL_DONE: verify_report all STEP re-import OK (165-solid assembly, 19 MB), all printed STLs watertight + fit Ender-3 V3, SVG/DXF dims OK. Mass all-up ~2616 g (airframe 1429 + elec 1187) vs 3000. README written.
- 2026-12-03 rev 2: src/rev2/ (params2, airframe2, ribsets2, fix_stl2, mass2, render2, likeness, section_bay, verify2). Fixed hull_seg1 invalid (intake channel swept loft self-intersected: bend radius < section size -> flush shallow scoop). Likeness pass 2: fin top/tailplane 319 -> 362 mm. Pylon -> LW-PLA, ESC plate 2 mm. All 64 parts valid, 37 printed watertight + fit bed. Mass core 3288 g, CG ~0.59 MAC (rerun twin). Hardware BOM: bom/hardware_bom_rev2.csv.
- 2026-12-03 10:40 REV 2.1 (LiPo bag swap + CG fix): battery tub (bay_batt/lid_batt) REMOVED; new printed batt_cradle + cots_lipo_bag at BATT x=520 (seg3, forward of the wing), hatch1 moved to seg3 (x 465-594). Tailplane built at -4 deg incidence (params2.TAIL_INC_DEG). Outer silhouette unchanged except hatch1 deck seam and 4 deg tailplane tilt: likeness overlay re-rendered (renders/rev2_likeness_3view.png). New: src/rev2/inertia2.py, section_batt.py, run_rev21.sh (full rebuild, ~4 min). Backup of rev 2.0 outputs in cad/rev2_v0_backup/. Core mass 3161 g (was 3288), CG 843.6 mm = 0.520 MAC (was 0.59). No ballast. BOM: hw34-hw39 added (bag 4895T2, sealer 2054T31, shrink, strap, foam, XT60), glands 5->4, vents 2->1.

## 2026-12-03 build plan (t217u)
- build-plan/: build_plan.md, build_plan.pdf (8 pp), order_list.csv (4 phases: n/a / n/a / n/a / n/a = n/a cumulative; SEEN vs EST flagged). Generators: orderdata.py -> mk_csv.py -> mk_md.py -> mk_pdf.py. Nothing purchased.
- 2026-12-03 17:34:02 [t227u hw task] started vendor STEP / hardware assembly task. Work in cad/src/rev2hw/, outputs cad/vendor_step/

- 2026-12-03 evening (t222u): order_by_store.csv / .pdf / _paste.txt — same prices, grouped by store for carts. Totals unchanged (n/a). Nothing purchased.
- 17:43:05 vendor STEP downloaded to vendor_step/raw (Savox SV/SW, KST X10, ARK FPV/PAB/ESC/CANnode/SAM GPS MINI, Holybro UBEC, Amphenol vent, Adafruit AS5600, RPi5, RPi Cam3, OAK-D Lite). McMaster page = JS SPA, no static STEP link; fasteners will be modeled. venv repaired after bd_warehouse install broke OCP pin (reinstalled cadquery-ocp 7.9.3.1.1; added manifold3d).
- 18:29:59 [hw task, resumed] 2nd rebuild chain: fixes = stbd gland x (849/950), gear-yoke insert relief, XT60 stub, spinner notches, UBEC z levels, bow cam search widened, cradle z_floor 12 + 27x2.6 strap notches, parts.csv servo rows, README sec 4/6/12

- 2026-12-03 19:26:52  [t227u hw task, finished] purchased-hardware layer on the rev 2.1 assembly. 14 vendor STEP part types placed (Savox SV/SW, KST X10, ARK FPV/PAB/ESC/CANnode/GPS, Holybro UBEC, Amphenol vent, Adafruit AS5600, Pi 5, Pi Cam 3, OAK-D Lite enclosure); 29 envelope types (McMaster STEP not downloadable). Structure rebuilt with fit fixes (lid relief 6.1 mm, wand pod, gear track 61 mm, pitot hole, cradle z_floor=12 + 27x2.6 strap notches, yoke counterbores, nose fork). Outputs: cad_out_rev2/orlyonok_rev2_1_assembly_hw.step + _exploded.step (old orlyonok_rev2_assembly.step kept), vendor_step/vendor_parts.csv, hw_clash_report.json/.md, mass_estimate_hw.md, inertia_hw.json, renders/rev21_hw_{assembled,bay,tail}.png. Core 3177 g, CG 836.3 mm = 0.498 MAC, SM +0.358 vs NP 0.855 MAC, Iyy 0.526 kg m2. Only residual clash: 0.56 mm3 strap graze on hull skin. README §§4,6,12 and twin-julia/data/parts.csv servo mix updated (4x SV-1250MGP, 4x SW-0250MGP, 1x KST X10). Did not touch pid 593731 or build-plan files. Hull-joint screws not placed: joint_polys() returns 0 holes.

## 2026-12-03 hull joints rev 2.2 (AEB-17 follow-up)
- Joints fixed (4 screws + 2 dowels + tongue/groove, 7/7); J1 reversed + inset 5.2; access ports/plugs; removable gear; mass rerun -> cad_out_rev2/mass_delta_joints_gear.md
- Backups: cad_out_rev2/step_pre_joint_bak, step_jointv1_bak, baseline_aeb17; src/rev2/*.bak_*; joint_hw.json.bak_j1
- Deliverables in cad/first_print/ (zips, renders, JOINT_ACCESS_TABLE.md)
