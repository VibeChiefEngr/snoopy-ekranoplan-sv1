# Project Snoopy: Orlyonok A-90 scale study

*(Project Snoopy = the Orlyonok A-90 RC ekranoplan; the nose looks like Snoopy.)*
Question: what is the smallest scale, ideally under 1 m long, that is still buildable, maintainable, and able to fly and take off from water with COTS hardware?

**Answer: 1:60** (968 mm / 38.1 in long, 525 mm / 20.7 in span, about 820 g / 1.8 lb). **Runner-up: 1:55** (1056 mm / 41.6 in, about 940 g). Hand-in-hull access ends at about 1:47. Below that, **the slide-in rail sleds are what make the small scales maintainable**. Hardware comes out on its sled, so no hand has to go inside the hull. With sleds, the practical floor is about **1:64–1:67**: two-finger hatch, ARK 4IN1 on a sled, and the 40 mm EDF pair in the scale bow all run out around there. 1:60 keeps about 8 mm of margin on each, and it is the largest round scale under 1 m.

Units: SI first, US customary in parentheses where it helps. Tags: **(V)** = verified listing or datasheet (2026-12-04), **(B)** = carried over from the 1:30 work, **(A)** = assumption or estimate. Every flight, water, and mass number below is an **estimate** from scaled 1:30 models. Nothing has been flight-tested.

## How to run
```
cd analysis/scale-study && ./run_all.sh        # ~3 min
```
- `src/catalog.py`: A-90 data, 1:30 baseline, COTS catalog (links, prices, specs, tags).
- `src/physics.py`: APC PER3 prop tables, Kv/R/I0 motor, contra momentum model, EDF, aero, hump, hydrostatics.
- `src/study.py`: geometry, modules, rails, mass build-up, fit checks, takeoff modes, optimizer → `results/scale_sweep.csv`, `mass_buildup.csv`, `access_rails.csv`, `modules.csv`, `results.txt`.
- `src/options.py`: tail options (contra / single / twin side-by-side) and bus 2S/3S/4S/6S → `results/tail_options.csv`, `bus_trade_1to60.csv`.
- `src/plots.py` → `plots/1..6_*.png`. `src/make_pdf.py` → `Project_Snoopy_scale_study.pdf`.
- `src/hull_hydro_prep.py`: one-off hydrostatic and width tables from the rev2 1:30 STLs → `data/`.

**Validation, Python port vs the 1:30 Julia study:**

| Quantity | Python port | Julia study |
|---|---|---|
| Mass | 3330 g | 3380 g |
| Stall, free / GE / flaps | 12.3 / 11.7 / 10.6 m/s | 12.3 / 11.8 / 10.7 m/s |
| Cruise drag | 2.32 N at 14.9 m/s | 2.35 N at 15 m/s |
| Tail static thrust | 19.3 N | 19.3 N |
| EDF pair static thrust | 16.5 N | 16.6 N |
| Tail-only hump excess | 11.7 N | 12.1 N |
| Endurance (3300 pack) | 23 min | 26 min |

## 1. Real A-90 and scale geometry
The real A-90 (sources are in `catalog.py`): **58.1 m long, 31.5 m span, 16.3 m high, 304 m² wing** (en-wiki and the traced Kaboldy 3-view; ru-wiki lists 600 m², which conflicts), MTOW 140 t, cruise 360 km/h. It flies at 0.5–5 m in ground effect and takes off in **waves to 1.5–2 m**. The true-scale prop is 5.61 m (187 mm at 1:30). Wing AR is 3.25 with 15° of LE sweep.

| Scale | Length mm (in) | Span mm (in) | Wing area dm² | MAC mm | Height mm |
|---|---|---|---|---|---|
| 1:30 | 1937 (76.2) | 1050 (41.3) | 33.8 | 327 | 543 |
| 1:40 | 1453 (57.2) | 788 (31.0) | 19.0 | 245 | 408 |
| 1:48 | 1210 (47.6) | 656 (25.8) | 13.2 | 204 | 340 |
| 1:50 | 1162 (45.7) | 630 (24.8) | 12.2 | 196 | 326 |
| 1:55 | 1056 (41.6) | 573 (22.5) | 10.1 | 178 | 296 |
| **1:60** | **968 (38.1)** | **525 (20.7)** | **8.46** | **164** | **272** |
| 1:72 | 807 (31.8) | 438 (17.2) | 5.9 | 136 | 226 |

The sweep also covers 1:36, 1:45 and 1:64.

## 2. Results, top 3 candidates
These use the best COTS set per scale. The optimizer minimizes mass + 2 g/A of baseline peak current − 6 g per minute of endurance. Hard constraints: static T/W ≥ 0.7, hump margin ≥ 2 (baseline mode), ≥ 1.1 tail-only, cruise thrust margin ≥ 2, endurance ≥ 12 min, peak ≤ 80 % of pack C, peak ≤ 60 A at 1:45 and smaller, servo torque ≥ 3× hinge moment.

| | 1:50 | **1:55 (runner-up)** | **1:60 (recommended)** | 1:30 (reference) |
|---|---|---|---|---|
| Length / span mm | 1162 / 630 | 1056 / 573 | **968 / 525** | 1937 / 1050 |
| Flying mass g (lb) | 1035 (2.28) | 938 (2.07) | **824 (1.82)** | 3330 (7.34) |
| Wing loading g/dm² (oz/ft²) | 85 (27.8) | 93 (30.5) | **97 (31.9)** | 98 |
| Stall, free / GE / GE+flap m/s | 11.7 / 11.2 / 10.1 | 12.3 / 11.7 / 10.6 | **12.6 / 12.0 / 10.9** | 12.3 / 11.7 / 10.6 |
| Cruise m/s (mph) / Re | 14.2 (32) / 186k | 14.9 (33) / 177k | **15.3 (34) / 167k** | 14.9 / 324k |
| Static T/W: full / baseline / tail-only | 0.95 / 0.75 / 0.60 | 1.05 / 0.83 / 0.66 | **1.20 / 0.95 / 0.75** | 1.10 / 0.81 / 0.59 |
| Hump margin: baseline / tail-only | 3.6× / 2.8× | 4.0× / 3.2× | **4.5× / 3.6×** | 3.9× / 2.9× |
| Endurance, cruise (80 % pack) | 34 min (3S 2200) | 35 min (3S 2200) | **24 min (3S 1500)** | 23 min (4S 3300) |
| Takeoff, baseline: time / run | 2.1 s / 12 m | 1.9 s / 12 m | **1.7 s / 11 m** | 1.9 s / 11 m |
| **Peak / avg takeoff current, baseline** | 22.6 / 22.5 A (243 W) | 22.7 / 22.6 A | **22.7 / 22.6 A (244 W)** | 65 / 64 A (932 W) |
| Tail-only: peak A / time | 12.6 A / 2.8 s | 12.6 A / 2.6 s | **12.7 A / 2.2 s** | 39 A / 2.8 s |
| Full throttle: peak A / time | 41 A / 1.6 s | 41 A / 1.5 s | **41 A (440 W) / 1.3 s** | 113 A (1622 W) / 1.4 s |
| Cruise current / power | 3.0 A / 34 W | 3.0 A / 34 W | **2.9 A / 33 W** | 6.9 A / 103 W |
| Mass vs Froude-scale mass | 0.95 | 1.14 | **1.30** | 0.66 |
| GE height (0.15 MAC) / scaled 1.5–2 m wave | 29 / 30–40 mm | 27 / 27–36 mm | **25 / 25–33 mm** | 49 / 50–67 mm |
| Waterline above wing bottom / reserve buoyancy | 8.0 mm / 4.7× | 8.9 mm / 3.9× | **9.4 mm / 3.4×** | 8.9 mm / 6.8× |

**Key physics finding.** Wing loading does not climb much as the scale shrinks. The 1:30 skin was already at the 1.0–1.2 mm printable minimum, so structure mass scales with **area**, just like lift. Lift and structure both scale with area, so stall stays around 12 m/s at every scale, and **Reynolds number stays above 130k (stall) at 1:60**. It would only fall below about 80k at around 1:100 (est.). The limits that actually decide the scale are **access, the hardware envelope, and waves**, not aerodynamics.

## 3. Power and current (t321u)
**Baseline mode.** The tail runs at full and the 2 bow EDFs run at **50 % thrust as EDF-assist blowers**, with the outlets 30° down. EDF thrust is proportional to rpm², and power to rpm³, so 50 % thrust takes about 35 % of the power (A). EDF-assist lift is *not* credited, which makes these runs conservative.
- **At 1:60, the baseline peak is 22.7 A at 3S** (244 W): 12.7 A tail, about 10 A EDFs, plus avionics. That is far below the 60 A target.
- Full throttle is 41 A. Tail-only is 12.7 A and still has a **3.6× hump margin**. The tail alone has 3.6 N of excess thrust at the hump, against 1.6 N of hump drag.
- At 1:30 the same throttle curve cuts the peak from **113 A to 65 A**. Takeoff goes from 1.4 to 1.9 s. Tail-only at 1:30 is 39 A and 2.8 s.

**Bus choice at 1:60** (same power; `bus_trade_1to60.csv`). Connector and gauge choices are rules of thumb (A).

| Bus | Loaded V | Takeoff A, baseline / full | Cruise A | Hardware reality |
|---|---|---|---|---|
| 2S | 7.2 | 34 / 62 | 4.4 | 30 mm 2S fans exist (QX QF1611-14000Kv). The CR2805 on 2S needs 8–9 in props (2.4× scale). Not chosen. |
| **3S** | **10.7** | **23 / 41** | **2.9** | **Pick.** The CR2805 combo, AEO 30 mm, XFly 40 mm and CNHL 3S packs are all 3S. XT60 on the pack, MR30/XT30 at module joints, 16–18 AWG. |
| 4S | 14.3 | 17 / 31 | 2.2 | The CR2805 is 2–3S only, so this needs a different tail motor. 4S packs are 35–37 mm thick, which is tight on the 50 mm sled. |
| 6S | 21.5 | 11 / 21 | 1.5 | No 30–40 mm EDF or 28-size contra in the catalog is rated 6S. The packs don't fit the sled. Not practical below about 1:40. |

## 4. Tail options (t322u): contra vs single vs twin side-by-side
These are at 3S. The motors are Himax HC2805-1430 (V): Kv 1430, 0.245 Ω, 11 A for 15 s, 27 g. The common comparison thrust is 0.35 W (est.). Full table: `results/tail_options.csv`.

| 1:60 | Mass g | Static N / A / W | A at equal 2.8 N | Cruise A | Prop vs scale | Notes |
|---|---|---|---|---|---|---|
| **Contra CR2805 + 6x4E/EP (pick)** | 73 | 6.1 / 12.2 / 131 | 4.3 | 2.64 | 1.63× | A-90 layout on the fin-top nacelle. Rear prop is 78 mm ahead of the stab LE. |
| Contra CR2805 + 7x5E/EP (Himax combo) | 77 | 9.2 / 21.7 / 233 | 3.9 | 2.71 | 1.90× | More thrust. Bigger visual deviation. |
| Single HC2805 + 7x5E | 41 | 5.3 / 10.9 / 117 | 4.3 | **2.10** | 1.90× | Lightest and lowest cruise current. Has torque roll. Minor fidelity loss. |
| Twin HC2805 + 6x4E, side by side | 80 | 6.8 / 11.9 / 128 | **3.6 (−16 %)** | 2.59 | 1.63× ×2 | Hubs at ±92 mm on stab-LE pods. Tips 8 mm from the fin; outer tip at 168 mm vs the 219 mm stab half-span. |
| Twin HC2805 + 7x5E | 84 | 10.6 / 21.8 / 234 | 3.3 | 2.67 | 1.90× ×2 | Hubs at ±105 mm. |

Twin side-by-side, verdict:
- **For:**
  - Twice the disc area gives about 16 % less current at equal *static* thrust, as momentum theory predicts.
  - Differential thrust gives ±314 N·mm of yaw even at zero speed, which is useful for water taxiing.
- **Against:**
  - Cruise current is essentially the same, because cruise is drag-limited and disc loading is already low.
  - It adds 7 g.
  - With one motor out, the yaw moment is 314 N·mm, against a maximum rudder moment of 125 N·mm at liftoff (12 m/s). The rudder can only hold it above about 19 m/s, so the FC must **auto-cut the good motor** below that.
  - It is a **major visible deviation**: the A-90 has one contra unit on the fin.
- **Recommendation:** keep the contra for fidelity, and use the EDF throttle curve to lower current. If lowest current or mass matters more than likeness, the single 7x5E is the better trade than the twin. Twin stays an option and is listed in the deviation table.

**Rejected: compressed-air (Air Hogs / PET-bottle, hand-pump) bow thrusters.**
- One-shot, short burst. They can't sustain the 2–3 s EDF-assist run and can't do landing EDF-assist.
- The pressure vessel and valve mass outweigh the 30 mm EDFs.
- **Never pressurize printed parts.** Layer lines fail without warning.
- The 50 %-throttle EDFs already give EDF-assist at about 10 A.

## 5. Mass build-up (g), 1:60 vs 1:30
Full table: `results/mass_buildup.csv`.

| Item | 1:30 | 1:60 | Scaling assumption |
|---|---|---|---|
| Printed hull + hatches | 764 | 159 | area × wall; wall stays at 1.0 mm min (1.2 at 1:30) |
| Outlets / bulkheads | 91 | 19 | sealed tubs replaced by rails + sleds |
| Rails | 56 | 9 | 4 dovetail stringers, 3.0 × 2.5 mm min, PETG |
| Sleds | 30 | 7 | 3 skeletal sleds |
| Floats + wand | 95 | 20 | |
| Tail nacelle | 99 | 21 | |
| Balsa wing + film | 351 | 61 | ribs at 1/16 in min stock |
| Tail / fin | 105 | 17 | |
| Linkages | 95 | 24 | |
| Fasteners / inserts / seals | 168 | 50 | M3 → M2 |
| Wiring | 281 | 80 | calibrated to the 1:30 harness ×1.83 (A) |
| Avionics | 141.5 | 57 | ARK FPV + ARK 4IN1 + PAB + SAM GPS mini + RP1 + BEC |
| Servos | 241 | 32 | 7 × ES9051 |
| EDFs | 150 | 52 | |
| Tail motor + props | 188 | 73 | contra est. |
| Battery | 369 | 144 | 3S 1500 |
| Pi 5 perception tier | 106.5 | — | dropped; doesn't fit |
| **Total** | **3330** | **824** | |

## 6. Access, modules and rails (t318u)

| Scale | Hull beam | Sled width | Deck hatch | Bay height | Hand in hull (≥ 60 mm) | 2-finger (≥ 40 mm) | ARK 4IN1 on sled | Hull joints |
|---|---|---|---|---|---|---|---|---|
| 1:30 | 119 | 107 | 95 | 100 | yes | yes | yes | internal flanges |
| 1:48 | 74 | 66 | 59.5 | 62.5 | no (just) | yes | yes | radial M2 from outside |
| 1:55 | 65 | 56 | 52 | 55 | no | yes | yes | radial M2 |
| **1:60** | **59.5** | **50.7** | **47.6** | **50** | **no, sleds instead** | **yes (+8 mm)** | **yes (+9 mm)** | **radial M2** |
| 1:64 | 56 | 47 | 44.6 | 47 | no | marginal | yes (+5) | radial M2 |
| 1:72 | 50 | 41 | 39.6 | 42 | no | **no** | **no** | radial M2 |

All dimensions are in mm. Reference human factors (A): one finger is about 20 mm, a two-finger pinch on an XT60 about 40 mm, a hand entry 60–80 mm, and a 1.5 mm hex driver needs a straight line of about 100 mm. The owner's photo of the printed 1:30 nose with his hand shows the hand-entry case: at 1:60 every dimension of that part is half, so the 50 mm fan rings become about finger-width.

**Rails / stringers.**
- Dovetail rails are printed into the side walls at **2 waterlines** (25 % and 70 % of the 50 mm bay height: z ≈ 12 and 35 mm above the box floor) on **both buttlines** (pitch about 55 mm).
- They are 3.0 × 2.5 mm at 1:60 and 6 × 4 mm at 1:30. They run through M2–M4 and double as longitudinal stringers for the 1.0 mm skin.
- **Sled envelopes at 1:60:** a lower sled of **50 × 32 × 100 mm** (3S 1500, 74 × 34 × 28.5 mm, plus XT60), and an upper shelf of **50 × 15 × 190 mm** (ARK FPV 36.5 × 36, ARK 4IN1 43 × 41 × 7.6, RP1, GPS mini).
- Snap-latch detents every 5 mm let you trim CG by sliding the sled. Each sled locks with one M2 screw.

**Modules at 1:60:** 13 chunks, and **every one prints in one piece** on the Ender-3 V3 SE (220 × 220 × 250 mm). The 1:30 needs 37 printed STLs.

| Module | Size L × W × H mm | Content |
|---|---|---|
| M1 swing nose + bow EDFs | 190 × 95 × 96 | Real A-90 nose hinges right with cockpit and start engines, so this is scale-faithful. 2 × EDF, outlet servo. |
| M2 forward hull | 110 × 60 × 96 | battery sled |
| M3 center hull + wing saddle | 200 × 60 × 96 | FC/ESC shelf, wing bolts |
| M4 aft hull + step | 175 × 60 × 96 | |
| M5 tail cone + fin socket | 92 × 60 × 96 | tail servo sled |
| W0 wing center | 150 × 196 × 28 | flap servos |
| W1/W2 outer panels | 188 × 176 × 25 | aileron servos, float hard-points |
| F1/F2 floats | 193 × 15 × 31 | |
| T0 fin + nacelle + contra | 160 × 123 × 128 | |
| T1/T2 stab halves | 219 × 121 × 13 | |

**Joints.**
- Each joint uses a keyed spigot, 2 pegs, and 2–4 **radial M2 screws into heat-set inserts from the underside**. The hand can't reach internal flanges below about 1:47.
- **Wiring mates at each module bulkhead:** MR30 for motor phases, XT60/XT30 for power, JST-GH for servos and CAN.
- Servo swap: wing servos sit behind bottom hatches (4 × M1.6). Tail servos ride a sled in M5, reachable once T0 is unplugged.

Diagram: `plots/6_modules_rails_1to60.png`. Full per-scale tables: `results/modules.csv` and `results/access_rails.csv`.

## 7. Water: hydrostatics and waves
- The hull alone below the wing (z < 0) displaces only 0.49 L at 1:30, and 0.06 L at 1:60.
- At every scale the **model floats with the flat wing bottom about 8–10 mm under water**, like the real craft resting on its wing and floats.
- **The wing must therefore be sealed**, and the floats provide roll stability.
- Reserve buoyancy is 3.4× at 1:60 if the hull and wing are sealed.
- 1:60 is 30 % heavier than Froude scale (632 g), so it sits a bit deeper than the real A-90 and has to fly about 19 % faster than Froude-scaled cruise.
- **GM in roll and pitch is not computed here.** That is the promised CAD hydrostatics check, and it should be redone at 1:60 before freezing the float size.
- **Waves:** design GE height is 0.15 MAC, which is **25 mm (1 in) at 1:60** and 49 mm at 1:30. The real 1.5–2 m limit scales to 25–33 mm.
- **1:60 is a calm-water model**: ripples under about 20–25 mm, mornings or sheltered ponds (A). Chop from a 10 kt (5 m/s) breeze will defeat it, and 1:55 only adds about 3 mm.

## 8. Deviations from the A-90 (internal changes preferred)

| # | Item | A-90 | Model (1:60) | Size of change | Reason | Internal / external |
|---|---|---|---|---|---|---|
| 1 | Wing section | thick ekranoplan section (exact profile not sourced) | Clark Y 14 % flat-bottom (from 1:30) | profile only | GE lift at low Re, flat-board build | External (inherited) |
| 2 | Tail prop diameter | 5.61 m → 94 mm | 152 mm (6x4E) contra | **1.63×** (7x5E would be 1.90×) | smallest COTS contra (Himax CR2805) | External |
| 3 | Tail prop type | NK-12MK turboprop, 4+4-blade contra | 2 × 2-blade APC contra | blade count | COTS | External |
| 4 | Bow engines | 2 × NK-8-4K, top intakes, swivelling side outlets | 2 × 30 mm EDF (OD 32 mm) inside the bow, flush top scoops, simplified outlets | EDF pair 70 mm wide inside a 95 mm scale bow | COTS, EDF-assist | Mostly internal |
| 5 | Deck hatches | — | 47.6 mm clear (80 % of beam) | wider panel lines | 2-finger access | External, minor |
| 6 | Module joints | production breaks (unsourced) | 4 hull joints + flush radial M2 heads underside | visible seams, 4 mm heads | production-line build | External, minor |
| 7 | Rails / sleds | — | 4 dovetail stringers + 3 sleds | none outside | access | **Internal** |
| 8 | Servos | — | 7 (elevator halves joined, outlets on 1 servo) | none outside | fewer parts | **Internal** |
| 9 | Tailplane dihedral | per 3-view | 0° (inherited) | small | build simplicity | External |
| 10 | Hull section | complex steps and skis | chined V approximation (inherited) | moderate | printability | External |
| 11 | Wand, wheels | not present | height wand (+ optional wheels) | small | autonomy / land test | External, removable |
| 12 | Mass / speed | 140 t, 100 m/s | 824 g (+30 % vs Froude) / 15.3 m/s (+19 %) | dynamic, not geometric | COTS hardware does not scale | — |
| 13 | Floats | scale | scale for now | **TBD by the GM check**; may need more volume | roll stability at rest | External, if needed |
| 14 | (option) twin tail motors | one contra on the fin | 2 props on stab-LE pods | **major** | lower static current, diff-thrust yaw | External; not recommended |
| 15 | Wing ribs / skin | — | 1/16 in balsa ribs, 1.0 mm printed skin (= 60 mm full size) | thicker than scale | handling minimums | Internal |

## 9. Recommended hardware (1:60)
**No purchases made.** Prices are as listed on 2026-12-04, not quotes.

| Part | Pick | Link |
| --- | --- | --- |
| Tail | Himax CR2805-1430 contra combo (ships with APC 7x5E/EP for 3S; run 6x4E/EP for scale and lower current, and monitor temps) | https://himaxmotors.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo |
| Bow EDFs ×2 | AEO RC Power-X 30 mm 11-blade 8000Kv, 197 g / 15.2 A @ 11.1 V, 25.8 g | https://www.turbines-rc.com/en/edf-combos-configurator/3551-edf-shrouded-fan-aeo-rc-power-x-30mm-11-blades-2s-motor-8000kv-ccw.html |
| Alt. EDFs ×2 | XFly Galaxy X4 40 mm 5000Kv, 360 g @ 12.5 V, 40 g, OD 43; fits the 1:60 bow, tight (est. 92 of 95 mm); more EDF-assist flow, more current | https://www.rc-castle.com/index.php?product_id=10363&route=product%2Fproduct |
| Battery | CNHL Black 3S 1500 100C, 74 × 34 × 28.5 mm, 143.5 g | https://www.chinahobbyline.com.au/cnhl-black-series-1500mah-11-1v-3s-100c-lipo-battery.html |
| Light / short-flight pack | CNHL MiniStar 3S 850 70C, 62 × 30 × 25, 86 g (≈15 min) | https://pyrodrone.com/products/cnhl-ministar-850mah-11-1v-3s-70c-lipo-battery |
| Servos ×7 | EMAX ES9051 4.1 g, 0.8 kg·cm (≥ 5× est. hinge moment). Not waterproof: conformal coat plus boots. | https://shop.emax-usa.com/products/emx-sv-0272-es9051 |
| FC / ESC | **ARK FPV + ARK 4IN1 carried over from 1:30**. 41 mm-wide ESC on a 50.7 mm sled. | (1:30 order list) |
| RX / radio | RadioMaster RP1 Ver.2 + Pocket, carried over | (1:30 order list) |

## 10. What carries over from the 1:30 work
- **Carries over:**
  - ARK FPV / ARK 4IN1 / PAB / GPS, the RP1 RX and the Pocket radio.
  - The whole parametric CAD pipeline: re-run params with scale 60.
  - Non-dimensional GE-VLM results (same h/MAC).
  - The Julia/MTK and Dyad powertrain models (parameters only).
  - Laser rib workflow, LW-PLA print settings, insert tooling (add M2 inserts) and seal approach.
- **Doesn't carry over:** CR2816 contra, XFly 50 mm EDFs, Savox/KST servos, 4S 3300 pack, Pi 5 tier, Holybro UBEC, SiK radio.
- **The printed 1:30 nose (hull_seg1)** can't be used at 1:60. It is not wasted:
  1. It is the first piece of a later **1:30 "big" version**. The 1:30 design is still valid, and with the PAR50 throttle curve its peak drops from 113 A to 65 A.
  2. It is a ready **bench article for XFly 50 EDF-assist/thrust and insert/flange process tests**.
  3. It is a display and likeness reference.

## 11. Risks
1. **Waves.** At 1:60 the GE height is only 25 mm, so it is calm-water only.
2. **Hydrostatics.** The wing sits about 9 mm under water at rest, so it must be sealed. GM is not yet checked, and the floats may need to grow.
3. **Mass.** Wiring (80 g) and fasteners (50 g) are calibrated estimates. A standard-PLA print instead of LW-PLA roughly doubles the printed mass to about +200 g, which still flies (the T/W margin is large).
4. **Contra mass / props.** The 73–77 g CR2805 contra assembly mass is estimated, and 6x4E is not a Himax-designated prop for this motor (monitor current and temperature).
5. **Non-waterproof micro servos** at this size.
6. **Small hatch** (47.6 mm). Two fingers fit, a hand does not. The design depends on the sleds and bulkhead connectors.
7. **Models.** Hump 0.2 W, CLmax and the Re corrections, EDF part-throttle (thrust^1.5 power) and the 30° outlet split are all assumptions. EDF-assist lift is not credited.
8. **Jeep cargo length** (~1.95 m seats folded) is inferred, not published. It doesn't matter for 1:60–1:55: the fuselage fits behind the rear seats with the outer wings off. Tape-measure to confirm.
