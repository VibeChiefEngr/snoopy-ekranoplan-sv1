# Project Snoopy (Orlyonok A-90 RC ekranoplan): revision log

| Rev | Date | Scale | Summary | Where |
|---|---|---|---|---|
| **-** | 2026-12-04 (frozen) | 1:30, 1937 mm (76.3 in) long | Original design: 4S bus, Himax CR2816-1100 contra tail + 2x XFly 50 mm EDFs, ARK FPV + ARK 4IN1, CAD rev2 (37 printed parts), propulsion sizing study, GA drawing, laser test cuts, first print (nose hull_seg1, printed 2026-12-04). | Frozen archive: `releases/rev-dash/orlyonok_1to30_rev-dash_2026-12-04.tar.gz` (SHA256 in `SHA256SUMS`). Working files remain in `cad/` (cad_out_rev2, drawings, laser, first_print) and `analysis/propulsion-sizing/`. |
| **A** | 2026-12-04 (in work) | 1:60, 968 mm (38.1 in) long, 525 mm (20.7 in) span | Scale-down approved by the owner: 3S bus, Himax CR2805-1430 contra tail (APC 6x4E), 2x bow EDFs (AEO 30 mm, XFly 40 mm alt) at ~50% for takeoff, ARK FPV + ARK 4IN1, 13 bolt-together modules sized for the Ender 3 V3 SE, dovetail rail stringers with slide-in sleds. Compressed-air thrusters and twin side-by-side tail rejected. | `analysis/scale-study/`, `cad/snoopy_1to60/`, `analysis/hydrostatics_1to60/` |

Notes:
- Rev "-" is the initial release per drawing convention; letters follow (A, B, ...). The internal "rev2" CAD folder name belongs to Rev -.
- Rev - is frozen: change it only by starting a new revision.
- The printed 1:30 nose is a Rev - part (bench piece for 50 mm EDF and insert-joint tests, or a future 1:30 big version).

## Rev A — 2026-12-04 (CAD + mass/CG + stability + hydrostatics)
- New parametric CadQuery build `cad/snoopy_1to60/src/build60.py` (13 modules, 30 printable parts, all single valid solids, all fit 220×220×250).
- Mass/CG roll-up from CAD (`src/mass60.py`), CRAWL vs RUN-heavy with ballast cups; longitudinal stability (`analysis/stability_1to60`); hydrostatics (`analysis/hydrostatics_1to60`).
- Deviations added: D-NAC (nacelle OD 31 mm), D-TP (tailplane halves printed in two pieces), D-BAL (ballast cups). Floats unchanged.
- Rev - files not modified (sources copied to `src/revdash_copy/`, `analysis/stability_1to60/data/`).

## Rev A hybrid (1:60) - 2026-12-04
- Printed hull/nose/rails/sleds/nacelle/hatches/fin + EPP 30 g/L flying surfaces (wing, flaps/ailerons, floats, tailplanes, elevators, rudder), laminating film, carbon spars.
- All 5 servos in printed structure: 2 x ES08MA II on an upper M3 shelf drive both ailerons (equal/opposite, one horn arm) and both flaps (double horn)
  through grease-packed stuffing tubes (z 44 mm), PETG root towers with bellcranks (25 deg skew -> ~1.66:1 differential) and hinge-line torque rods.
- Battery moved to the M3 lower rails, ESC/FC + PAB + 5 A UBEC to M2; XT90/12 AWG main lead; 3.5 mm bullets on the EDF; vented, gasketed lids; H3 330-488 mm. No ballast.
- 905 g crawl (957 g run), CG 413 mm = 46.9 % MAC, SM 37 %, Irodov stable, ~21 min. Target 720-800 g not met (see README H3).
- All-PLA outputs archived to cad/snoopy_1to60/exports_allPLA (out/ untouched); README keeps the all-PLA text as an archived variant.

## Rev A hybrid h2 (1:60) - 2026-12-04 (lightening + quick-swap battery)
- Derived from Rev A hybrid h1 (h1 kept intact: `cad/snoopy_1to60/exports_hybrid/`, `README_hybrid_h1_archived.md`, `build-guide-hybrid/..._h1_archived.md`). Rev - untouched.
- Battery: CNHL MiniStar 3S 1000 mAh (98 g listing, verify) replaces the 3S 1500 (143.5 g). Fixed cradle on the M3 lower rails (detent #9) + drop-in shoe + floating Amass XT90 socket cage (blind-mate, vertical, 45 A cont / 90 A short vs 23.5 A baseline / 41.6 A full-fan), keyed corner, detent bumps.
- Hatches: new separate tool-free battery hatch H3 (344-452 mm, 43.6 x 102 mm opening, 2 quarter-turn cams, no screws, no magnets: compass risk) and servo/electronics hatch H4 (456-489 mm). GPS moved under H4.
- No paint: 4 g of local sealant instead of 15.8 g. Printed-part lightening reviewed: ledger in `cad/snoopy_1to60/reports/snoopy_1to60_revA_hybrid_h2_lightening.csv` (applied: pack, paint, lead; options: 0.8 mm upper walls, joint-feature trim, EPP 20 g/L; not recommended: bulkhead holes, LW joints, ply bulkheads).
- Result: 861.5 g crawl (913.7 g run), 102 g/dm2, CG 413.8 mm = 47.1 % MAC (no ballast), SM 36.9 %, Irodov stable, stall in GE 12.3 m/s, T/W 1.06 / 0.87, ~15 min cruise endurance on 3S 1000 (was 21 min on 3S 1500). Target 720-800 g still not met.
- Deviation added: D-HY9 two cam knobs 4.6 mm above the deck, second small hatch seam. Hot swap with a backup cell dropped (swap is powered off).
- New scripts: build60h2, mass60h2, bedfit60h2, render60h2, lighten60h2, report60h2, stability60h2, hydro60h2, elec60h2, build-guide-hybrid/make_figs_h2.py. Nothing purchased.

## Rev A hybrid h3 — FROZEN BASELINE (1:60) - 2026-12-04
- The owner approved the remaining lightening (t341u): 0.8 mm upper hull / fin / lid walls and EPP 20 g/L, with the keel, joints, rails and bosses kept solid. h2 and earlier are untouched.
- 1.0 mm hatch-coaming bands (8 mm) and underside lid ribs added for handling and cam-load stiffness. Lids print outer-skin down (X 180°).
- Foam: JSP ARPRO / ARPLANK 1.3 pcf (20 g/L) class; industrial planks or specialist RC 20 g/L blocks (verify stock). US hobby 30 g/L sheets remain a fallback (+13 g).
- Result: **840.9 g crawl / 893.1 g run**, 99.4 g/dm², CG 412.2 mm = 46.2 % MAC (no ballast, inside 405–421), SM 37.9 % / 31.4 %, Irodov stable, stall in GE 12.2 m/s, T/W 1.09 / 0.89, ~15.8 min cruise on 3S 1000. Target 720–800 g still not met (+41 g).
- Bed-fit: 23 printed parts, all single valid solids, all fit 220×220×250. fdm-dfam: shoe needs supports under the tongue and plate-on-bed (0.3 mm detent nubs); towers as-modelled with supports; lids X-180, zero overhangs. No CAD geometry change from dfam.
- Frozen as the Rev A baseline. Archive: `releases/revA/` with SHA256SUMS. Open physical checks: weigh packs, splash-test the cam lid, time a swap, coupon drop test, measure laser kerf. Nothing purchased.


## 2026-12-16 - pitot/airspeed-loss safe return

- Enabled the pitot/airspeed-loss safe return for SV1: on a latched pitot loss the estimator holds the last good airspeed and blends it into the GPS-minus-wind synthetic airspeed over 2.5 s, the director settles, turns home, flies back at 13 m/s and cuts power 57 m from the launch point for the standard flare.
- Config: regression/config/control_tuned.toml [modular_V1] PL_* and [sensors_V1] pitot_hold_s / pitot_lost_debounce_s / baro_aid; SNP_PLEN = 1 in the generated SV1 param file.
- Regression 129 PASS / 17 INFO (T9 12/12 PASS: engage 0.30 s, min float gap 63.3 mm, min speed 1.23 x stall, rest 1.40 m from launch). Lua SIL 30/30 PASS.
