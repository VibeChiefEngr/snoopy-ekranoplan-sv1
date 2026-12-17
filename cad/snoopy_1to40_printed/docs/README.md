# Snoopy (A-90) 1:40 all-printed LW-PLA, semi-scale wing (rev semi-1)

Status: CAD complete and checked; estimates only (no slicing, no VLM). Real CuraEngine slicing waits for the Mac mini (via VPN).
1:60 trees and the frozen h3 release (releases/revA) are untouched.

## Folders
- CAD: `exports_semi/step`, `exports_semi/stl`, `exports_semi/manifest.json`, `exports_semi/params.json`. That is 48 printed parts plus 2 pin types (P3 Ø3×12 ×19, P4 Ø4×16 ×21, PETG D-pins). All parts are valid single solids.
- Scale-wing reference build: `exports/` (old hatch layout; use it as a mass and speed reference only).
- Bed fit: `reports/exports_semi_bedfit.csv` (0 fails; Ender 3 V3 SE, 216×216 usable, Z 250).
- Mass/CG: `reports/snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv` (also 3S1000 and hyper080 versions).
- Performance grid: `reports/snoopy_1to40_semi_printed_perf.json`. Stability: `reports/snoopy_1to40_printed_semi_stability.json`.
- Print table and summary: `reports/snoopy_1to40_printed_semi_parts_print_table.csv`, `..._print_summary.json`.
- Renders: `renders/snoopy_1to40_printed_semi_{iso_assembly,exploded,top,print_plates}.png`.
- Source: `src/geom40.py` (SNOOPY_WING=semi|scale), `build40.py`, `bedfit40.py`, `mass40.py`, `stability40.py`, `report40.py`, `render40.py`.

## What changed vs the scale-wing 1:40
| | scale wing | semi-scale (this build) |
|---|---|---|
| Span | 787 mm | 1040 mm (×1.32) |
| Root/tip chord | 293/190 | 290/189 (about the same) |
| Wing area | 19.04 dm² | 24.90 dm² (+30.8%) |
| Aspect ratio | 3.26 | 4.34 |
| MAC | 245.4 | 243.0 (LE 520.7) |
| Tailplane span / area / V_H | 657 / 7.6 dm² / 1.11 (cr 181) | 749 / 9.85 dm² / 1.13 |
| Fin | V_V 0.098 | unchanged, V_V 0.055 (typical range 0.03–0.05) |
| AUW (7x5E, ρ 0.62) | 1268 g (3S1000, 39 g ballast) | 1369 g (3S1300, 14 g ballast) |
| Wing loading | 66.6 g/dm² | 55.0 g/dm² |
| Stall in ground effect | 9.86 m/s (22.1 mph) | 9.00 m/s (20.1 mph) |
| Printed parts / print hours | 46 / ~73 h | 48 / ~82 h |

Span vs chord: the extra area went into span. Adding chord pushes the swept trailing edge back, and the inboard panel then no longer fits the bed. Sweep, Clark Y 14%, and the wing LE station are unchanged; taper is 0.65.

Layout fixes in this revision:
- The battery/avionics hatch moved to H2 (x 258–440) and the camera to H1, so the CG lands in band.
- The servo hatch sits wholly in H4 (x 696–760) with its own quarter-turn cam.
- The fin is split into lower and upper halves to fit the bed.
- Floats are split into nose and tail halves, giving 2 sealed compartments each.
- The tailplane is 3 segments per side. Elevators E1 and E2 run on a 2 mm carbon spine.

## Performance (CR2805 contra + 7x5E, ρ 0.62 LW-PLA)
| | 3S1300 (pick) | 3S1000 | Creality 0.80, 3S1300 |
|---|---|---|---|
| AUW | 1369 g | 1358 g | 1615 g |
| Wing loading | 55.0 g/dm² | 54.5 | 64.9 |
| Nose ballast | 14 g | 23 g | 45 g |
| Stall in ground effect | 9.00 m/s / 20.1 mph | 8.96 / 20.0 | 9.74 / 21.8 |
| Flapped stall (landing) | 8.16 m/s / 18.3 mph | ~8.1 / 18.2 | 8.83 / 19.8 |
| Free-air stall | 9.42 m/s / 21.1 mph | ~9.4 / 21.0 | ~10.2 / 22.8 |
| Liftoff | 8.97 m/s / 20.1 mph | | |
| Cruise | 11.4 m/s / 25.6 mph model (1.27 Vs); flyable 10.3 m/s / 23 mph at 1.15 Vs in ground effect | | |
| T/W (both EDFs + contra / contra only) | 0.95 / 0.68 | | 0.80 |
| Hump margin (all / contra only) | 3.8 / 3.2 | | |
| Endurance (80% of pack, cruise) | 20.7 min | 16.1 min | 17.3 min |
| Takeoff | 1.55 s, 7.1 m, peak 32 A | | |

- The flapped landing at about 8.2 m/s is just above the 7.5–8 target. To reach 7.5, about 15% more area (or about 7% less mass) would be needed, which breaks the bed fit.
- The cruise target of "low 20s mph" is met only by flying slow (about 23 mph at 1.15 Vs); the model's nominal cruise is 25.6 mph.
- A 10-minute flight is comfortable on either pack. The 3S1300 turns 9 g of dead ballast into capacity, but its mass (118 g) is an estimate; weigh it.
- The 6x4E prop gives T/W 0.72, which is marginal; use the 7x5E (Himax's default combo prop).
- Other numbers: Re ~185k; L/D in ground effect ~12; cruise power ~33 W; draft ~21 mm; reserve buoyancy ~8×.

## Stability (hand estimate; Helmbold lift slope, downwash 0.40 free air / 0.25 in ground effect)
- Neutral point: 77.6% MAC in free air, 90.7% in ground effect (scale wing: 84.3 / 99.1).
- CG band: 42–52% of the new MAC = x 622.8–647.1 mm from the bow. Aim for 46% (x 634.7), which gives a static margin of 0.32 MAC.
  - The model balances at 50% (x 642) with the battery centre at x 358.
- Rudder/fin: V_V 0.055 is kept, above the usual 0.03–0.05.
- Float/tip clearance: at wing-bottom heights of 0.15 / 0.30 / 0.50 MAC, a float touches at 1.6° / 5.6° / 10.7° of bank (scale wing: 2.2 / 7.4 / 14.1). Make flat or shallow turns in ground effect, and climb before banking.
- Aileron servo: one hull servo drives both ailerons through 2 mm steel rods. The safety factor is ~1.7 with an ES08MAII (target 3).
  - Use a ≥3 kg·cm metal-gear micro of the same size for both hull servos, e.g. a 17 g 3.5 kg·cm class; check the frame size.
  - The estimate is conservative (it assumes 1.4× cruise speed).

## Print settings
- **Ender 3 V3 SE:** hotend max 260 °C (Creality spec). Stay ≤250 °C for long prints because of the PTFE-lined path.
- **eSUN ePLA-LW:** 245 °C with flow ~52% gives ~0.62 g/cm³ (eSUN table: 240 °C/55% → 0.66; 250/50% → 0.60; 260/45% → 0.54).
  - Retraction off, 40–80 mm/s, 0.5 mm line width on a 0.4 outlet, 0.2–0.25 mm layers, fan low.
  - Print a 20 mm calibration cube and weigh it first.
- **Creality Hyper Lightweight PLA (0.8 g/cm³, 230–270 °C):** works, but the model is ~250 g heavier and runs 64.9 g/dm² with 45 g of ballast. eSUN is preferred.
  - Regular Hyper PLA at 215 °C is fine for the PETG-substitute small parts only if PETG isn't on hand; PETG is preferred for pins.
- **Orientation:** wing and tail panels print root-down, the hull upright, and floats on their bulkheads (see the print_plates render).
  - Walls: one 0.5 mm skin, with 2-line walls (1.0 mm) at joints, bosses, lugs and hinge walls.

## Manufacturability fixes applied
- Hanging pin bosses get a 1 mm web with a 45° underside. Sideways bosses are teardrops with 45° gussets.
- Off-centre fin bug fixed; fin split for the bed.
- Floats split and the tip float top raised, so the tip airfoil stays inside the float.
- The flap-tube PETG sleeve (0.3 mm wall) is replaced by a brass 5/4.1 sleeve and a grub-screw horn.
- The servo lid no longer straddles a joint.
- Every segment has an open top end (no trapped supports) and teardrop holes.

## Bed fit
All 50 jobs pass (216 mm usable, 250 Z). The tightest are W2 at 248 mm tall (2 mm margin) and W1 near 216.

## Fasteners and glue
- **Fasteners:**
  - 2 M3 nylon wing screws + 2 heat-set inserts
  - 2 M3 grub screws (flap horn)
  - 4 M2.5 motor screws
  - servo screws
  - 3 printed quarter-turn cams (battery ×2, servo ×1)
- **Glue (CA or epoxy) only at:**
  - hull segment joints (on pins)
  - fin halves and fin into H5
  - float halves and floats onto tips
  - stub/pylon
  - PETG wing keys
- The wings stay removable (spar + pins + 2 screws).

## Risks and open items
- The root flap bushing sits near the static waterline (z≈6 vs WL≈6.6). Seal it with grease.
- Contra motor bolt pattern not yet checked against the Himax drawing.
- 3S1300 mass is estimated.
- The h3 tail-joiner flaw (exits the swept LE) is a 1:60 issue, noted only.
- No VLM or slicing yet. Print hours come from volume and flow (±25%).

## 1:45?
Not needed. The 1:40 semi meets stall ≤9 m/s and ~55 g/dm² with margin on bed fit and T/W. Going to 1:45 would cut wing loading only ~5% after fixed parts.
