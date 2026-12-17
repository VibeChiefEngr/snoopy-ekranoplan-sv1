# Project Snoopy — Rev A **hybrid h3 (FROZEN BASELINE)** (1:60)

h3 is the frozen Rev A design: h2 (3S 1000 quick-swap battery, no paint, tool-free battery hatch) plus 0.8 mm upper hull / fin / lid walls and 20 g/L EPP foam. The keel and bottom below z = 40 mm, the joints, rails and bosses stay 1.0 mm / solid. Hatch coamings keep an 8 mm band of 1.0 mm wall, and the lids have underside ribs. h2 and earlier are untouched (`exports_hybrid_h2/`, `exports_hybrid/`, `exports_allPLA/`). Rev - (1:30) is untouched. CAD: `src/build60h3.py` → `exports_hybrid_h3/`. Release archive: `releases/revA/`.

![iso](renders/snoopy_1to60_revA_hybrid_h3_iso_assembly.png)
![section](renders/snoopy_1to60_revA_hybrid_h3_battery_swap_section.png)

## h3.1 Headline numbers (frozen vs h2)

| | **h3 crawl (BASELINE)** | h3 run (walk/run kit) | h2 crawl |
|---|---|---|---|
| all-up mass | **840.9 g** (29.7 oz) | 893.1 g | 861.5 g |
| wing loading (S = 8.46 dm²) | **99.4 g/dm²** | 105.5 g/dm² | 101.8 g/dm² |
| CG (no ballast) | **412.2 mm = 46.2 % MAC** (recommended 405–421 mm: **inside**) | 414.0 mm = 47.3 % MAC | 413.8 mm |
| static margin free air (VLM / classical) | **37.9 % / 31.4 %** MAC | | 36.9 % / 30.5 % |
| Irodov (CG ahead of X_θ min in GE) | margin 36.2 % MAC, SSM ok = True → **stable** | | 35.2 % |
| stall: free / GE / flaps 35° | 12.7 / **12.2** (27.2 mph) / 11.0 m/s | 12.5 m/s GE | 12.9 / 12.3 / 11.2 |
| cruise (same CL) | 15.5 m/s, 34 W | 15.9 m/s | 15.6 m/s |
| T/W static: full / fan 50 % / tail only | **1.09 / 0.89 / 0.72** | 1.02 / 0.84 / 0.68 | 1.06 / 0.87 / 0.70 |
| endurance, cruise, 80 % usable | **15.8 min** on 3S 1000 | 14.4 min | 15.3 min |
| GM_T / GM_L at rest | 1732 / 563 mm | | 1662 / 555 mm |
| reserve buoyancy | 386 % | | 375 % |

Mass drop vs h2 is 20.6 g; vs the first hybrid (h1, 905 g) is 63.8 g. The 85–95 g/dm² (720–800 g) target is **still not met** (+41 g over the top of the band). Further printed cuts were reviewed and rejected (foamed-filament joints, bulkhead holes, ply bulkheads, LW-PLA sleds, 20 % joint trim) because they hurt durability or flood isolation. Performance is scaled from the scale-study row (grade A); the outer mould line is unchanged.

## h3.2 What was applied

- **Upper hull walls 1.0 → 0.8 mm above z = 40 mm.** Keel and bottom below z = 40 stay 1.0 mm. Joints, collars, spigots, rails, bosses and stuffing-tube roots stay solid. An 8 mm **1.0 mm coaming band** is kept around every hatch, plus short handling bands at the M3 pickup points.
- **Fin fairing 0.8 mm.** Tongue, servo-pocket walls, pylon and nacelle kept at 1.0 mm / solid.
- **Hatch lids 0.8 mm** with 1.2 × 1.6 mm underside ribs and cam pads. Print **outer skin on the bed** (Cura rotate X 180°): zero overhangs.
- **EPP 20 g/L**, not 30 g/L. Product class: **JSP ARPRO / ARPLANK 1.3 pcf (20 g/L)**. Sold in the US as industrial planks (e.g. ARPLANK Direct, typically 150 mm / 6 in thick, which you hot-wire or slice). Specialist RC vendors (e.g. Vortex-RC) list 20 kg/m³ blocks 1000 × 600 mm in 45 mm and 100 mm (often out of stock — verify). ReadyMadeRC STRIX sheets are 1.9 lb/ft³ (~30 g/L) only. 5 mm 20 g/L sheet is uncommon: slice the elevators and rudder from the same plank. 20 g/L is softer than 30 g/L (about 65 % of the 10 % compressive strength per the ARPLANK datasheet, verify); the carbon spar and laminating film carry the wing. Weigh the block (target 20 g/L ±2). If you can only get 30 g/L, add ~13 g back and say so.

## h3.3 Durability of the 0.8 mm walls

0.8 mm is two 0.4 mm LW-PLA perimeters — the minimum honest wall on a 0.4 mm hotend. The hull is not a uniform eggshell: the wet bottom, every module joint, the rails and the hatch coamings stay 1.0 mm or thicker. Pick the model up at the joints, the coamings or the wing, not by pinching mid-deck. Print a lid first and press on the middle: it should not oil-can badly (the ribs are there for that). A drop test of a scrap 0.8 mm coupon is still recommended before you print all five hull modules.

## h3.4 Grams per item (h3 vs h2; negative = saved)

Crawl: h1 904.7 g → h2 861.5 g → **h3 840.9 g**.

| id | item | grams | status | basis |
|---|---|---|---|---|
| H3-A1 | hull walls 1.0 -> 0.8 mm above z 40 (1.0 mm keel, joints, rails, bosses, 8 mm hatch coamings) | **-4.2** | APPLIED | hull printed mass 216.6 g -> 212.4 g |
| H3-A2 | fin fairing walls 1.0 -> 0.8 mm (tongue, servo pockets, pylon, nacelle kept) | **-2.0** | APPLIED | fin 38.9 g -> 36.9 g |
| H3-A3 | hatch lids 1.0 -> 0.8 mm + underside ribs and cam pads | **-1.1** | APPLIED | lids 6.7 g -> 5.6 g (ribs add a little back) |
| H3-A4 | EPP 30 g/L -> 20 g/L (JSP ARPRO / ARPLANK 1.3 pcf class; same outer volume) | **-13.4** | APPLIED | foam 40.2 g -> 26.8 g; film unchanged at 17.1 g |
| H3-A5 | other printed-part residual (W0h, features, rounding) | **+0.0** | APPLIED | roll-up residual |
| ref-h2 | h2 already applied (smaller pack, no paint, shorter lead, minus swap hardware) | **-43.2** | ALREADY IN H2 | h1 904.7 g -> h2 861.5 g |

Not applied (unchanged decision): foamed-filament joints, bulkhead cut-outs, ply bulkheads, LW-PLA sleds, 20 % joint-feature trim, backup-cell hot swap.

## h3.5 FDM / bed-fit

All 23 printed parts are single valid solids and fit the Ender 3 V3 SE (220 × 220 × 250 mm). See `reports/snoopy_1to60_revA_hybrid_h3_dfam.json` and `..._bedfit.json`.

- **Battery shoe:** print the plate on the bed. Two 0.9 mm detent nubs stick ~0.3 mm below the plate — place the plate on the bed in the slicer (the nubs flatten into the first layer) or use a 0.4 mm raft. Enable supports under the XT90 tongue. No CAD change.
- **Root fittings / towers:** print as-modelled in PETG with supports (6 small overhangs, one <5 mm bore: no teardrop). Check the thin tower walls in the slicer.
- **Lids:** rotate X 180° so the outer skin is on the bed and the ribs point up: **0 overhangs**, no supports.

## h3.6 Open physical checks (do these before first flight)

- Weigh each 3S 1000 pack (listings disagree: 98 g vs 128.7 g shipping).
- Time a battery swap on the printed shoe/cradle/lid; target under 30 s. Measure the XT90 insertion force.
- Splash-test the cam lid (bathtub, 10 min, tissue inside).
- Drop/press test a 0.8 mm lid or wall coupon.
- Measure the Falcon kerf in 3 mm ply before cutting the real S1 templates.

Nothing has been bought. Shop items (Mac mini / GPU rig) are listed only as a pointer in `NEXT_STEPS.md` for the parent to merge.

## h3.7 Files

- CAD / STLs: `exports_hybrid_h3/`
- Mass, bed-fit, lightening, dfam: `reports/snoopy_1to60_revA_hybrid_h3_*`
- Stability / hydro / electrical: `analysis/*/results/*_h3.json`
- Build guide (updated): `../../build-guide-hybrid/Project_Snoopy_RevA_hybrid_build_guide.md` and `.pdf`
- Next actions (first print, first laser job, order list): `NEXT_STEPS.md`
- Frozen archive: `../../releases/revA/`

---

# ARCHIVED VARIANT: Rev A hybrid **h2** (1.0 mm walls, EPP 30 g/L)


h2 = the hybrid below (now called h1, kept intact in `exports_hybrid/` and `README_hybrid_h1_archived.md`) with: a smaller 3S 1000 mAh pack on a **tool-free quick-swap battery hatch**, **no paint**, and a printed-part lightening review. CAD: `src/build60h2.py` -> `exports_hybrid_h2/`. Rev - (1:30) files are untouched.

![swap](renders/snoopy_1to60_revA_hybrid_h2_battery_swap_open.png)
![section](renders/snoopy_1to60_revA_hybrid_h2_battery_swap_section.png)

## h2.1 Headline numbers (h2 vs h1)

| | h2 crawl | h2 run (walk/run kit) | h1 crawl |
|---|---|---|---|
| all-up mass | **861.5 g** (30.4 oz) | 913.7 g | 904.7 g |
| wing loading (S = 8.46 dm²) | **101.8 g/dm²** | 108.0 g/dm² | 106.9 g/dm² |
| CG (no ballast) | **413.8 mm = 47.1 % MAC** (cradle detent #9; recommended band 405–421 mm: **inside**) | 415.4 mm = 48.1 % MAC | 413.4 mm |
| static margin free air (VLM / classical) | 36.9 % / 30.5 % MAC | | 37.2 % / 30.7 % |
| Irodov (CG ahead of X_θ min in GE) | margin 35.2 % MAC, SSM ok = True -> **stable** | | 35.5 % |
| stall: free / GE / flaps 35° | 12.9 / **12.3** (27.5 mph) / 11.2 m/s | 13.3 / 12.7 / 11.5 | 13.2 / 12.6 / 11.4 |
| cruise (same CL) | 15.6 m/s, 35 W | 16.1 m/s | 16.0 m/s |
| T/W static: full / fan 50 % / tail only | **1.06 / 0.87 / 0.70** | 1.00 / 0.82 / 0.66 | 1.09 / 0.86 / 0.69 |
| endurance, cruise, 80 % usable | **15.3 min** on 3S 1000 | 14.0 min | 21.3 min on 3S 1500 |
| GM_T / GM_L at rest | 1662 / 555 mm | | 1542 / 546 mm |
| reserve buoyancy | 375 % | | 352 % |

Notes: the mass drop is 43.2 g (4.8 %); the 85–95 g/dm² (720–800 g) target is **still not met** (+61 g over the top of the band). T/W falls less than the mass because a 3S 1000 pack sags more (IR 30 vs 20 mΩ assumed, grade A; thrust ~ V², factors base 0.958 / full 0.924 / tail 0.977). Endurance falls from 21 to 15 min because capacity fell by 1/3 and mass only by 5 %: that is the price of the smaller pack. Performance numbers are scaled from the scale-study row (grade A); the outer mould line is unchanged so the aero and stability method carry over.

## h2.2 Pack, connector and margins (all vendor figures: **verify**)

| | |
|---|---|
| pack | CNHL MiniStar 3S 1000 mAh 100C (listing: 28 × 29 × 62 mm ±1–5 mm, **98 g ±5 g**; one retailer lists 128.7 g shipping weight, so weigh the real pack). Out of stock at one listing; any 62 × 29 × 28 class 3S 1000 works, the shoe takes ±2 mm. |
| baseline takeoff (fan 50 %) | **23.5 A = 23.5 C**: margin 4.3× on the listed 100 C, **1.7×** on a pessimistic real 40 C; sag 0.70 V |
| full-fan takeoff | **41.6 A = 41.6 C for ~1.3 s**: margin 2.4× on 100 C, 4.8× on the 200 C burst, **0.96× on a pessimistic 40 C (marginal, but only ~1.3 s)**; sag 1.25 V |
| connector | **Amass XT90 (blind-mate, vertical)**: 45 A continuous (10 AWG, ΔT < 85 °C) / 90 A short-term, 0.30 mΩ per pair. Margin **1.92×** at baseline, **1.08×** at full fan (1.3 s burst; 90 A short-term rating gives 2.2×). XT60 (35 A) would be 0.84× at full fan: rejected. |
| insertion / extraction | **34–64 N (3.5–6.5 kgf)** per the Amass XT90E datasheet class (verify for plain XT90); rated ~100 mating cycles: replace the pair every ~100 swaps, so check the contacts each session. The pull is firm; you hook a pinch tab with two fingers. |
| fall-back | if the pull is too stiff, use an XT60 (lower force, 35 A: only OK with the takeoff fans at ≤ 50 %) (the pack and shoe geometry stay the same, only the plug/socket pair changes). Not applied. |
| spark | the XT90S anti-spark version avoids arcing on the ESC caps; pair choice is yours (+1 g, verify). |

## h2.3 Quick-swap battery system (what is modelled)

- **Separate battery hatch H3** x 344–452 mm, clear opening **43.6 × 102 mm**. The servo/electronics hatch is now **H4** x 456–489 mm with a 4 mm bridge rib between them; opening H3 never exposes the servos, the GPS (moved under the H4 lid) or the ESC/FC.
- **Lid latch: two printed quarter-turn cams, no screws, no tools.** A knob on the lid carries a 46 mm cam bar that turns under the 2 mm ledge (pointer across the boat = locked, along the boat = unlocked and the bar clears the opening). 1 mm closed-cell gasket tape on the ledge. Knobs stand 4.6 mm above the deck (visible deviation D-HY9).
- **Why not magnets (the first idea):** a 6 × 2 mm N52 disc leaves about 57 µT at 60 mm and 12 µT at 100 mm, which is comparable to Earth's field (~50 µT). Several of them in the lid would corrupt the compass in the SAM GPS and cannot be calibrated away reliably as the lid is opened and closed. Cams add 4 g and no magnetic risk. (If you still want magnets: 4 × 6 × 2 mm, keep the GPS at least 150 mm away and recalibrate with the lid closed.)
- **CRADLE (fixed)**: PETG, 17.5 g, rides the M3 lower rails at detent #9 (x0 = 350.2 mm). It carries the **floating XT90 socket cage** (1.0 mm of float all round, so the plug self-aligns), front and rear guide walls with lead-in funnels, a keyed rear corner and two detent dimples. The cage floor is 1.3 mm above the wing-stub top.
- **SHOE (drop-in)**: PETG, 7.4 g, carries the pack (two Velcro straps through notch pairs), the **XT90 plug on a forward tongue**, two bail posts and a **pinch tab**. The plug is lowered 9 mm into the socket and **seats exactly when the shoe plate lands on the cradle plate (hard stop)**. Two small bumps click into the cradle dimples as a positive detent (~ a few N, grade A) on top of the XT90 friction. Print with supports under the tongue; PETG.
- **Keyed**: the shoe's rear-right corner is chamfered and the cradle has a key block there, so it only goes in one way; the plug is polarised by the XT90 housing.
- **Access**: the shoe (36 mm) passes the 43.6 mm opening with 3.8 mm per side, and the pinch tab is above the pack (clear air fore/aft). You do not get fingers around the pack: you pinch the tab. Interference audit on the CAD (assembled): shoe/cradle, shoe/lid, plug/socket, pack/shoe, cams/lid/shoe, shoe/hull, cage/wing stub: **all 0 mm³** (the cradle's rail nubs overlap the hull rail detents by 7.6 mm³ by design).
- **Swap time (grade A, to be timed by you)**: knobs 2 s, lid off 2 s, pinch-and-pull 3 s, fresh shoe in 3 s, press-click 2 s, lid on 2 s, knobs 2 s = **about 16 s**; target < 30 s on land.
- **Splash**: the lid gasket plus the drip baffle is the same method as H2/H4; the battery hatch has **no vent notches** (the H4 lid vents the bay).
- **Pack count**: planned flight ≈ 10 min (about 2/3 of the 15 min cruise endurance, leaving takeoff, turns and a landing reserve). A 1C charge of a 1000 mAh pack takes ~50 min. So: **3 packs for a 30–40 min session** (one charging), **4–5 packs for a 1 h+ day** or a charger that does two packs at once. Check each pack's voltage, not the clock.
- One README line only about hot-swap: a true hot swap (backup cell + diode ORing so the bus never drops) was **dropped** because the swap is made powered off between flights.

## h2.4 Mass ledger: grams per item (negative = saved)

Crawl mass h1 904.7 g -> h2 **861.5 g** (-43.2 g net). **Printing is already near its floor**: the hull wall is 1.0 mm LW-PLA (two 0.4 mm lines), and 129 g of solid PLA sits in joints/collars/rails/bosses. Honest answer to "can we cut printed weight?": a few grams at no risk, ~15 g at some risk, and ~25 g only with a CAD rework of the joints. The applied savings are the pack, the paint and the shorter lead, not the printing.

| id | item | grams | status | basis |
|---|---|---|---|---|
| A1 | 3S 1500 mAh (143.5 g) -> 3S 1000 mAh (98 g listing) | **-45.5** | APPLIED | vendor listing weights; weigh the real pack |
| A2 | no paint: sealer/paint 2.5 % of printed mass + 8 g sealant -> 4 g joint/ledge/servo-exit sealant | **-11.7** | APPLIED | 15.7 g -> 4.0 g |
| A3 | battery lead 0.20 m + XT90 pair (12 g) -> 0.14 m socket lead + XT90 pair (8 g) | **-6.8** | APPLIED | 24.8 g -> 18.0 g (connector at the fwd end of the cradle, closer to the PAB) |
| A4 | quick-swap carrier: old rail sled (PETG) -> fixed cradle + drop-in shoe + straps | **+17.0** | APPLIED (cost) | 8.9 g -> cradle+shoe 24.9 g + straps 1.0 g |
| A5 | two lids (battery H3 + servo H4, 2 cams) instead of one long H3 lid | **+2.4** | APPLIED (cost) | lid 4.8 g -> lids 4.2 g + cams 3.0 g |
| A6 | extra gasket length (3rd hatch) | **+0.5** | APPLIED (cost) | tape |
| A7 | hull/hatch geometry changes (split hatch H3|H4, bridge rib, no M2 pad change, cradle keys) | **+0.8** | APPLIED (cost) | residual of the CAD roll-up difference |
| O1 | hull walls 1.0 -> 0.8 mm above z = 40 mm (keel/bottom and joints stay 1.0) | **-14.8** | OPTION (best candidate) | upper bound (area includes some internal feature faces): 598 cm2 skin x 0.2 mm x 0.62 g/cm3; 0.8 mm = 2 x 0.4 mm lines (print test needed; slam/splash dents) |
| O2 | fin fairing walls 1.0 -> 0.8 mm | **-5.1** | OPTION | 410 cm2 |
| O3 | hatch lids 1.0 -> 0.8 mm | **-1.3** | OPTION | lids 6.7 g; thinner lids flex under the gasket/cam load |
| O4 | ESC/PAB/aft sleds PETG -> LW-PLA (rails creep/crack; not the battery cradle) | **-12.4** | OPTION (not recommended) | 24.3 g of PETG sleds |
| O5 | hull features (collars, spigots, rails, bosses, channels) printed at foamed density instead of solid PLA | **-62.6** | OPTION (not recommended) | 100.9 cm3 of features; weakens every joint, dovetail and M2 insert boss |
| O5b | trim 20 % of the solid-PLA joint features (shorter spigots, pocketed rail roots, thinner collars) - CAD rework + joint tests | **-25.0** | OPTION | about 20 % of the feature mass; needs a redesign pass, not a print setting |
| O6 | lightening cut-outs in the 4 module bulkheads (55 % open) | **-6.1** | OPTION (not recommended) | bulkhead area 180 cm2 x 1.0 mm = 11.1 g; opening them joins the compartments (flooding/splash isolation, hull stiffness at the joints) |
| O7 | 1.5 mm laser-ply bulkheads (replacing the printed 1.0 mm bulkheads) | **+5.0** | OPTION (adds mass) | ply 0.6 g/cm3 x 1.5 mm vs LW-PLA 0.62 g/cm3 x 1.0 mm; stiffer, but heavier; needs the cut-outs below to break even |
| O8 | 1.5 mm ply bulkheads + 55 % cut-outs + 0.8 mm shell above z 40 | **-18.7** | OPTION (not recommended) | combined; ply with 55 % cut-outs, thinner shell |
| O9 | EPP 30 g/L -> 20 g/L for the wing/float/tail surfaces (not a print item) | **-13.4** | OPTION | 40 g of EPP now; 20 g/L is softer (dents, flutter risk on thin tail) |
| O10 | true hot-swap backup cell | **+0.0** | DROPPED | owner swaps powered-off between flights; one README line only |

Reading the table:
- **Applied now: A1–A3 save -64.0 g; A4–A7 (quick-swap hardware) cost back +20.8 g.**
- **Best next step: O1 (0.8 mm upper walls, ≈ 10–15 g, print a test coupon and a slam-drop test first), then O5b (rework joint features).** Not applied: needs a print test and a regenerated hull.
- **Do not**: LW-PLA at the joints (O5), bulkhead holes (O6; breaks compartment isolation, the flooding survival in H4 relies on it), PETG→LW sleds on the rails (O4; creep).
- **1.5 mm laser-ply bulkheads (O7)**: ply 0.60 g/cm³ × 1.5 mm is **heavier** than 1.0 mm LW-PLA (+5.0 g). They only help if you also cut windows (O8, -18.7 g with the thinner shell), which gives up compartment isolation. Plywood (and the laser) stay useful for foam templates, not for this hull.
- **O9 (EPP 20 g/L)** is the only large non-printed saving left (-13.4 g); softer foam, test the tail first.

## h2.5 What was verified / not

- CAD: 55 parts valid single solids; 23 printed parts fit the bed (`reports/snoopy_1to60_revA_hybrid_h2_bedfit.json`); mass, stability, hydrostatics (all six compartment-flooded cases survive), electrical rerun; `lighten60h2.py` ledger (`reports/..._h2_lightening.{csv,json}`).
- Not done: a physical swap-force/ time test, the real pack weight, XT90 insertion force of the pair you buy, a splash test of the cam lid, FreeCAD/fdm-dfam checks of the shoe tongue overhang. **Nothing was bought.**
- Deviations (new): D-HY9 two cam knobs 4.6 mm above the deck and a second small hatch seam (H3/H4); everything else is internal.

---

# ARCHIVED VARIANT: Rev A hybrid **h1** (3S 1500, painted, one long H3 hatch)


Rev A hybrid is the current 1:60 configuration. The Rev A all-PLA result is kept unchanged further down as an **archived variant** (its CAD outputs are copied to `exports_allPLA/`; the original `out/` folder is untouched but `out/` folders can be lost when the box is rebuilt). Rev - (1:30) files are frozen and were not touched. Grades: **V** vendor/verified, **B** earlier table, **A** estimate, **CAD** from geometry. Prices and links in the build guide are marked *verify*.

![hybrid](renders/snoopy_1to60_revA_hybrid_iso_assembly.png)

## H1. Headline numbers (hybrid vs all-PLA)

| | Rev A hybrid CRAWL | Rev A hybrid RUN (walk/run kit fitted) | Rev A all-PLA (archived) |
|---|---|---|---|
| all-up mass | **905 g** (31.9 oz) | 957 g | 1029 g (incl. 52 g ballast) |
| wing loading (S = 8.46 dm²) | **107 g/dm²** (35 oz/ft²) | 113 g/dm² | 122 g/dm² |
| target 85–95 g/dm² (720–800 g) | **not met: +105 g over the top of the band** (see H3 for the savings menu) | | |
| CG | **413.4 mm = 46.9 % MAC** (battery at M3 detent #14) | 415.0 mm = 47.9 % MAC | 415.7 mm = 48.3 % MAC |
| allowed CG band | 381–455 mm (27–72 % MAC) | 389–455 mm | 398–455 mm |
| recommended CG (on X_h, Irodov) | 405–421 mm (42–52 % MAC): **inside** | inside | inside |
| static margin out of GE (VLM / classical) | 37.2 % / 30.7 % MAC | 36.2 % / 29.8 % | 35.8 % / 29.3 % |
| Irodov in GE: X_θ min / CG→X_θ margin / SSM min | 0.823 MAC / 35.5 % / 0.356 → **stable** | 34.5 % | same aero |
| trim at 15.3 / 17 m/s | θ 7.6°, elevator -2.3° / θ 5.7°, elevator 0.2° | θ 8.2° / 6.1° | 9.2° / 6.7° |
| stall: free air / in GE / flaps 35° | 13.2 / 12.6 / 11.4 m/s (28 mph in GE) | 13.6 / 13.0 / 11.8 m/s | |
| recommended cruise (same CL as the study) | **16.0 m/s (36 mph)**, ~38 W | 16.5 m/s | 15.3–17 m/s |
| static T/W: full / fan 50 % / tail only | 1.09 / 0.86 / 0.69 | 1.03 / 0.82 / 0.65 | 0.96 / 0.76 / 0.60 |
| endurance (3S 1500, cruise) | **~21 min** | ~20 min | ~18 min |
| servos | **5**: 2× ES08MA II (hull, wing) + 3× ES9051 (fin ×2, outlet) | | 7× ES9051 (4 in the wing) |

Performance is scaled from the 1:60 scale-study row (Vs ∝ m^0.5, P ∝ m^1.5, same pack and propulsion; grade A). The aero outer mould line is unchanged, so the Rev - VLM data and the stability method carry over exactly; only mass and CG changed.

## H2. What changed (build split)

| Part | Rev A all-PLA | Rev A hybrid |
|---|---|---|
| hull M1–M5, nose, rails, sleds, hatches | LW-PLA / PETG | same (1.0 mm solid hull bottom kept); M3 gets an upper servo shelf, H3 lengthened to 330–488 mm, both lids get 3 vent notches + drip baffle + 1 mm closed-cell gasket |
| wing centre | W0 printed out to y ±75 | **W0h** printed stub to y ±33 (inside the hull footprint + 3 mm fillet), Ø6 spar sleeves, tongue sockets |
| outer wing, flaps, ailerons | printed shells, 4 servos inside | **EPP 30 g/L hot-wire cores**, laminating film, carbon spar; control surfaces cut from the core; no electronics in the foam |
| wing root | lap tab + screw | **PETG root fitting** (2 mm lightened rib + tongue + linkage tower), 1 M2 nylon screw; wing still detaches |
| floats | printed shells | **solid EPP**, glued + 2 × Ø2 carbon pins to the tip |
| tailplane / elevators / rudder | printed (tailplane split in 2 for the bed) | **EPP** one-piece tailplane halves on Ø3 joiner; elevators/rudder 5 mm EPP sheet; fin stays printed |
| ballast | 52 g crawl dummies | **none**; walk/run pockets kept on the M4 sled (O4 TX + Meshtastic) and the M2 camera shelf |
| battery / ESC layout | battery M2, ESC/FC M3 | **battery on the M3 lower rails** (CG), **ESC/FC + PAB + BEC in M2** (short EDF leads, H2 vents) |
| electrical fixes | XT60, MR30 on EDF, 3 A UBEC | **XT90 + 12 AWG**, **3.5 mm bullets** on the EDF, **5 V 5 A UBEC**, vented lids |

EPP density 30 g/L (typical aeromodelling grades are ~20 and ~30 g/L, i.e. 1.3 / 1.9 lb/ft³; V: vendor listings). Film: 3 mil PET laminating film on the bottom (~75 g/m², from 15.6 g/ft on a 27 in roll, V) and 1.7 mil on top (~42 g/m², A); total film 27 dm² → 17.1 g incl. 8 % overlap.

## H3. Mass / CG (no ballast)

| group | hybrid crawl [g] | hybrid run [g] | all-PLA crawl [g] |
|---|---|---|---|
| printed airframe | 306.9 | 306.9 | 441.2 |
| battery | 143.5 | 143.5 | 143.5 |
| propulsion | 113.0 | 113.0 | 113.0 |
| wiring | 65.8 | 65.8 | 54.7 |
| power/avionics | 63.5 | 63.5 | 59.5 |
| walk/run hardware | 0.0 | 52.2 | 0.0 |
| EPP foam surfaces | 40.2 | 40.2 |  |
| servos | 39.6 | 39.6 | 32.2 |
| sleds (PETG) | 33.1 | 33.1 | 38.5 |
| finish | 25.7 | 25.7 | 23.7 |
| structure hw | 20.4 | 20.4 | 25.8 |
| linkage hw | 19.0 | 19.0 |  |
| covering film | 17.1 | 17.1 |  |
| camera | 16.8 | 16.8 | 16.8 |
| **total** | **904.7** | **956.9** | **1029.1** |

CSV: `reports/snoopy_1to60_revA_hybrid_mass_crawl.csv`, `..._run.csv`. Grade split (crawl): CAD 380 g, A 244 g, B 123 g, V 157 g.

Battery: 80 mm sled on the M3 lower rails, aft-most detent #14 (sled 375.2–455.2 mm, kept clear of the servo/rod zone aft of 456 mm); the ideal pack centre for 48 % MAC would be 428 mm, so the CG sits 1.8 mm ahead of that, still inside the X_h band. Each detent moves the CG 0.79 mm.

**Getting toward 720–800 g (savings menu, not applied; numbers A):** 3S 1000 mAh pack (~100 g; the pack sits at the CG so the CG barely moves) −40 g and endurance ~15 min; EPP 20 g/L instead of 30 −13 g (softer); 1.7 mil film both sides −5 g; skip the shell paint −8 g; lighter sleds/fin re-print −10 g. All together ≈ 835 g (≈ 99 g/dm²). Reaching 800 g or less would need lighter propulsion (one contra motor) or thinner printed walls; neither is recommended for a "somewhat durable" water model.

## H4. Hydrostatics at rest (hybrid, foam is solid buoyancy)

Sealed + foam volume 4090 cm³ → reserve buoyancy **352 %** (all-PLA 298 %). Floating at 905 g: heave 8.4 mm, trim 0.17° bow up, wing bottom 9.9 mm under water, step draft 20.9 mm, deck freeboard 48.4 mm, hatch seams 64 mm, EDF intakes 51 mm. **GM_T 1542 mm, GM_L 546 mm.** Asymmetric-load heel 0.16° (+wind 0.23°).

One-compartment flooding (EPP cannot flood; cases are M1–M5 and the W0h stub):

| flooded | trim [deg] | min deck [mm] | min hatch seam [mm] | EDF intakes [mm] | wing servos above water [mm] | rod exits above water [mm] | survives |
|---|---|---|---|---|---|---|---|
| M1 | -0.26 | 45 | 63 | 48 | 34 | 34 | yes |
| M2 | -0.63 | 42 | 62 | 45 | 35 | 35 | yes |
| M3 | 0.22 | 49 | 64 | 51 | 34 | 34 | yes |
| M4 | 1.21 | 55 | 62 | 57 | 32 | 32 | yes |
| M5 | 0.39 | 50 | 64 | 53 | 34 | 34 | yes |
| W0h | 0.14 | 48 | 64 | 51 | 34 | 34 | yes |

**Servo / seal heights above the water (splash-proof dry bay check):**

| condition | wing servos (lowest body corner) | servo horn / rods inside | rod exits (stuffing tubes, z 44) | fin servos | outlet servo | battery top |
|---|---|---|---|---|---|---|
| at rest | 37 mm | 34 mm | 34 mm | 73 mm | 49 mm | 54 mm |
| 10° heel (forced) | 31 mm | 28 mm | 25 mm | 66 mm | 47 mm | 48 mm |
| worst flooded (M2, lowest hatch) | 37 mm | 35 mm | 35 mm | 75 mm | 45 mm | 53 mm |
| worst flooded + 10° heel | 31 mm | 28 mm | 25 mm | 68 mm | 42 mm | 46 mm |

Lowest servo height over all single-compartment floods: 32 mm (M4 flooded). A 10° heel needs ~81 mm × weight of heeling moment, far beyond the asymmetric-load case, so it is a conservative splash check. Every hull penetration (4 stuffing tubes at z 44 mm, the vent notches under the lid baffles) sits ≥ 25 mm above the water in all cases; there are **no hull penetrations below the waterline**.

![waterline](renders/snoopy_1to60_revA_hybrid_waterline_side.png)

## H5. In-hull servo linkages

![section](renders/snoopy_1to60_revA_hybrid_servo_bay_section.png)

Chain per wing side: hull servo horn → 1.2 mm steel lateral rod through a grease-packed 3/2 mm brass stuffing tube (hull side, z 44 mm) → 90° bellcrank in the PETG root tower → vertical rod → torque-rod horn inside the wing root → **flap: 3/2 mm carbon tube on the hinge line; aileron: 1.5 mm steel rod running inside the flap tube** (coaxial). The tower and wing root are wet (free-flooding); only the servo bay is dry. One aileron servo drives both ailerons equal-and-opposite (both rods on one horn arm); one flap servo drives both flaps together (rods on opposite arms).

| surface | servo | ratio (surface°/servo°) | full throw | torque needed air / in water [kg·cm] | servo rated | margin air / water | free play ± (pin joints / with ball links) |
|---|---|---|---|---|---|---|---|
| aileron (×2) | ES08MA II | 0.50 | 20° (40° servo) | 0.07 / 0.23 | 1.6 | ×24 / ×7.1 | 2.2° / 0.8° |
| flap (×2) | ES08MA II | 1.20 | 35° (29° servo) | 0.12 / 0.53 | 1.6 | ×13 / ×3.0 | 3.5° / 1.5° |
| elevator (×2) | ES9051 | 0.75 | 15° (20° servo) | 0.08 / 0.03 | 0.8 | ×10 / ×30.8 | 1.5° / 0.9° |
| rudder (×1) | ES9051 | 0.75 | 25° (33° servo) | 0.09 / 0.01 | 0.8 | ×9 / ×61.5 | 1.5° / 0.9° |

Friction (A): 0.3 N per grease-packed seal, 1.5 mN·m per root bushing, μ 0.2; water case = surface still in the water at 2.5 m/s during the run, which sets the wing-servo size (ES08MA II metal gear, 1.6 kg·cm). Aileron rod wind-up at full air load 0.8°. Rods: Euler buckling ≥ 126 N vs < 2 N loads.

**Differential:** 25° skewed bellcrank (8 mm in / 4 mm out) + 15° offset torque-rod horn → **+20° up / −12° down (1.66:1)** at ±30° servo. Mirror-image bellcranks on the two sides (rod outboard = aileron up = long stroke). Set 0 % electronic differential; trim end points on the transmitter. Free play: use micro ball links at both bellcrank arms (brings the aileron to about ±0.8°).

![linkage](../../analysis/linkage_1to60/plots/snoopy_1to60_revA_hybrid_linkage.png)

**Waterproofing concept (splash-proof, not submarine):** servos hang from an upper shelf in M3 (bodies ≥ 31 mm above the water in every case above); rods exit above the static waterline through grease-packed stuffing tubes (silicone boots are a drop-in alternative); lids gasketed with 1 mm closed-cell tape, vent notches only under drip baffles at the lid high point; no hull penetrations below the waterline. **Bilge check after every session:** open both hatches, tip the model nose-down then tail-down over a towel, sponge out, and leave the hatches open to dry; a 1 g silica-gel sachet in M3 is cheap insurance. **Fly-by-wire wing plugs are not used in crawl.** Option for walk: sealed servo-in-wing with IP67 micro connectors at the root (e.g. potted JST-GH or 3-pin waterproof pigtails) if the linkages prove too sloppy.

## H6. Electrical (hybrid)

![one-line](../../analysis/electrical_1to60/plots/snoopy_1to60_revA_hybrid_one_line.png)

| branch | peak A | wire | connector (margin) | part (margin) | flag |
|---|---|---|---|---|---|
| battery (M3) -> PAB -> 4IN1 (M2) main bus | 41.6 | 12 AWG, 0.2 m (0.8 % drop) | XT90 (Amass) (×1.08) | ARK PAB current sense (×1.44) | ok |
| 4IN1 ch1 (M2) -> bow EDF (3-phase) | 28.0 | 16 AWG, 0.15 m (0.9 % drop) | 3.5 mm gold bullets x3 (×1.79) | ARK 4IN1 channel (50 A) (×1.79) | ok |
| 4IN1 ch2/ch3 -> contra motor (each, 3-phase) | 6.1 | 20 AWG, 0.52 m (1.7 % drop) | MR30 (Amass) x2 (×3.27) | ARK 4IN1 channel (50 A) (×8.18) | ok |
| UBEC 5 V -> 5 servos + camera | 3.2 | 20 AWG, 0.4 m (0.8 % drop) | JST-GH / servo plug (×1.85) | 5 V 5 A UBEC (×1.54) | ok |
| FC 5 V rail -> GPS, RX, CAN | 0.4 | 22 AWG, 0.3 m (0.1 % drop) | JST-GH (×5.00) | ARK FPV 5 V out (0.5 A) (×1.25) | ok |
| WALK: bus -> DJI O4 Air Unit Pro (direct 3S) | 1.2 | 22 AWG, 0.35 m (0.4 % drop) | JST-GH 3-in-1 (×1.67) | O4 input 7.4-26.4 V (V) (×2.50) | ok |
| WALK: 5 V -> Meshtastic RAK19003 | 0.1 | 22 AWG, 0.25 m (0.0 % drop) | JST 2.54 header (×6.67) | UBEC spare (×6.67) | ok |

All four open items from the all-PLA pass are closed: XT90 main lead (12 AWG), 3.5 mm bullets on the EDF (ESC now 0.15 m from the fan), 5 V 5 A UBEC (all 5 servos stalled + camera ≈ 3.3 A), vent notches + drip baffles on both lids. Ratings for XT90 / bullets / UBEC are class values: verify on the datasheet of the exact part bought.

## H7. Parts, files, bed fit

| part | kind | material | size (OBB) [mm] | fits Ender-3 V3 SE |
|---|---|---|---|---|
| T0_fin_nacelle_pylon | printed | LW-PLA | 261 x 149 x 32 | diagonal 40 deg, height 149 mm |
| W0h_wing_stub_belly | printed | LW-PLA | 197 x 66 x 39 | flat, height 36 mm |
| W1_foam_wing_port | foam | EPP30 | 228 x 165 x 27 | hot-wire / bought |
| W1_foam_flap_port | foam | EPP30 | 70 x 23 x 7 | hot-wire / bought |
| W1_foam_aileron_port | foam | EPP30 | 116 x 24 x 7 | hot-wire / bought |
| W1_ref_spar_tube_6x4_port | ref | CFRP | 195 x 44 x 9 | hot-wire / bought |
| W1_ref_flap_torque_tube_3x2_port | ref | CFRP | 108 x 4 x 3 | hot-wire / bought |
| W1_ref_aileron_torque_rod_1p5_port | ref | steel | 226 x 3 x 2 | hot-wire / bought |
| W1_RF_root_fitting_tower_port | printed | PETG | 186 x 50 x 21 | flat, height 20 mm |
| W1_ref_pushrod_466_port | ref | steel | 35 x 1 x 1 | hot-wire / bought |
| W1_ref_vrod_466_port | ref | steel | 38 x 1 x 1 | hot-wire / bought |
| W1_ref_pushrod_480_port | ref | steel | 35 x 1 x 1 | hot-wire / bought |
| W1_ref_vrod_480_port | ref | steel | 38 x 1 x 1 | hot-wire / bought |
| W2_foam_wing_stbd | foam | EPP30 | 228 x 165 x 27 | hot-wire / bought |
| W2_foam_flap_stbd | foam | EPP30 | 70 x 23 x 7 | hot-wire / bought |
| W2_foam_aileron_stbd | foam | EPP30 | 116 x 24 x 7 | hot-wire / bought |
| W2_ref_spar_tube_6x4_stbd | ref | CFRP | 195 x 44 x 9 | hot-wire / bought |
| W2_ref_flap_torque_tube_3x2_stbd | ref | CFRP | 108 x 4 x 3 | hot-wire / bought |
| W2_ref_aileron_torque_rod_1p5_stbd | ref | steel | 226 x 3 x 2 | hot-wire / bought |
| W2_RF_root_fitting_tower_stbd | printed | PETG | 186 x 50 x 21 | flat, height 20 mm |
| W2_ref_pushrod_466_stbd | ref | steel | 35 x 1 x 1 | hot-wire / bought |
| W2_ref_vrod_466_stbd | ref | steel | 38 x 1 x 1 | hot-wire / bought |
| W2_ref_pushrod_480_stbd | ref | steel | 35 x 1 x 1 | hot-wire / bought |
| W2_ref_vrod_480_stbd | ref | steel | 38 x 1 x 1 | hot-wire / bought |
| F1_foam_float_port | foam | EPP30 | 193 x 32 x 10 | hot-wire / bought |
| F2_foam_float_stbd | foam | EPP30 | 193 x 32 x 10 | hot-wire / bought |
| T0_foam_rudder | foam | EPP30 | 174 x 98 x 10 | hot-wire / bought |
| T1_foam_tailplane_port | foam | EPP30 | 230 x 208 x 26 | hot-wire / bought |
| T1_foam_elevator_port | foam | EPP30 | 206 x 158 x 19 | hot-wire / bought |
| T1_ref_joiner_3mm_port | ref | CFRP | 69 x 3 x 3 | hot-wire / bought |
| T2_foam_tailplane_stbd | foam | EPP30 | 230 x 208 x 26 | hot-wire / bought |
| T2_foam_elevator_stbd | foam | EPP30 | 206 x 158 x 19 | hot-wire / bought |
| T2_ref_joiner_3mm_stbd | ref | CFRP | 69 x 3 x 3 | hot-wire / bought |
| M1_outlet_port | printed | LW-PLA | 27 x 25 x 23 | flat, height 11 mm |
| M1_outlet_stbd | printed | LW-PLA | 27 x 25 x 23 | flat, height 11 mm |
| M1_hull_bow_edf_swingnose | printed | LW-PLA | 191 x 93 x 61 | flat, height 60 mm |
| M2_hatch_lid | printed | LW-PLA | 85 x 48 x 8 | flat, height 6 mm |
| M2_hull_fwd_esc_power_bay | printed | LW-PLA | 125 x 94 x 60 | flat, height 60 mm |
| M3_hatch_lid | printed | LW-PLA | 158 x 47 x 6 | flat, height 6 mm |
| M3_hull_centre_battery_servo_bay | printed | LW-PLA | 207 x 88 x 60 | flat, height 60 mm |
| M4_hull_aft_step | printed | LW-PLA | 100 x 93 x 60 | flat, height 60 mm |
| M5_hull_tailcone_fin_socket | printed | LW-PLA | 191 x 84 x 61 | flat, height 60 mm |
| SLED_esc_fc_M2 | sled | PETG | 60 x 57 x 13 | flat, height 13 mm |
| SLED_pab_bec_M2 | sled | PETG | 57 x 36 x 13 | flat, height 13 mm |
| SLED_battery_M3 | sled | PETG | 80 x 57 x 13 | flat, height 13 mm |
| SLED_aft_M4 | sled | PETG | 72 x 57 x 13 | flat, height 13 mm |

All printed parts: one valid solid each and fit the bed (`reports/snoopy_1to60_revA_hybrid_bedfit.json`). Foam bodies are reference STEP/STL (for checking cores and the templates), not prints.

- CAD: `src/build60h.py` (reuses `build60.py`), outputs `exports_hybrid/step`, `exports_hybrid/stl`, `exports_hybrid/manifest.json`, `exports_hybrid/snoopy_1to60_revA_hybrid_assembly.step`, `exports_hybrid/hybrid_params.json`
- mass: `src/mass60h.py` → `reports/snoopy_1to60_revA_hybrid_mass_*.csv/json`; bed fit `src/bedfit60h.py`; renders `src/render60h.py` → `renders/snoopy_1to60_revA_hybrid_*.png`
- stability `analysis/stability_1to60/src/stability60h.py`; hydrostatics `analysis/hydrostatics_1to60/src/hydro60h.py`; linkages `analysis/linkage_1to60/src/linkage60.py`; electrical `analysis/electrical_1to60/src/elec60h.py`
- laser hot-wire templates + spar jig: `<repo>/laser_snoopy_hybrid/` (SVG/DXF/PNG)
- beginner build guide: `<repo>/build-guide-hybrid/Project_Snoopy_RevA_hybrid_build_guide.md` + `.pdf`

## H8. Deviations from the A-90 (hybrid, cumulative)

- D-HY1 Wing, floats, tailplane, elevators and rudder are film-covered EPP (same outer mould line; slightly textured surface, softer edges).
- D-HY2 Two external PETG root linkage towers (≈ 12 × 34 × 48 mm each) on the wing top at the trailing-edge root. Not on the A-90; the most visible change.
- D-HY3 Visible spanwise seam at y ±33 mm (printed stub / foam panel joint).
- D-HY4 Flaps/ailerons on hinge-line torque rods with film/tape hinges (A-90 internal mechanisms differ; not visible).
- D-HY5 Floats glued on (not detachable).
- D-HY6 Elevators/rudder are flat 5 mm EPP with bevelled edges, not true NACA sections.
- D-HY7 Hatch H3 lengthened to 330–488 mm; vent notches on both lids (small, on the top).
- D-HY8 Internal layout swap: battery in M3, ESC/FC/PAB/BEC in M2 (not visible).
- D-TP (tailplane split for the bed) is **retired**: the foam tailplane is one piece per side. D-NAC (nacelle radius) and the other all-PLA deviations still apply.

## H9. Assumptions and open items (hybrid)

- EPP at 30 g/L; weigh your sheet: ±5 g/L changes the foam mass by ±7 g.
- Film masses: 3 mil from a vendor figure (V); 1.7 mil scaled (A).
- Hinge-moment coefficients, seal friction and joint clearances are estimates (A); bench-measure servo current at full throw after assembly (< 0.4 A each expected).
- The water-load case (surfaces in the water at 2.5 m/s) is an estimate; keep flaps at ≤ 15° until the hull is on the step.
- ES08MA II torque/backlash from catalog/estimate; verify. The 5 A UBEC mass (15 g) is a class value.
- Not run: FreeCAD / cadquery-part-to-print / fdm-dfam checks on the new printed parts (root fittings print flat, rib down, PETG; towers are thin walled - check them in the slicer).
- Performance is scaled from the scale-study row; no new aero/propulsion run was needed because the outer mould line is unchanged.

---

# ARCHIVED VARIANT: Rev A all-PLA (1:60)

Unchanged text of the all-PLA pass, kept for reference. Its CAD outputs are copied to `exports_allPLA/` (the `out/` paths below still exist but can be lost when the box is rebuilt).

## [all-PLA] Project Snoopy — Rev A (1:60) CAD, mass/CG, stability, hydrostatics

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
