# hull_seg1 (nose) gcode check — 2026-12-04

File: Cura 5.13.0 for Creality Ender-3 V3 SE, mesh `hull_seg1_rear_down.stl`.
Official checker (`gcode_check.py --material hyper_pla --bed 220x220x250`): **PASS**, no findings.
This note adds identity, joint-cavity, and adhesion checks that the official script does not cover.

## Verdict

**Go with tweaks — re-slice before a joint test-fit.**

Temps, bounds, retraction, shutdown, and orientation are fine. Do not use this file if you want the J1 tongue-and-groove to seat: the 2.4 mm perimeter groove does not appear as an open channel in the toolpath (the rear-face flange is solid skin, then infill). Confirm in Cura’s layer preview at Z = 0.2–2.0 mm; if you also see a solid flange, change the settings below and re-slice. A brim is also recommended for this 160 mm, 7 h print.

## Identity — yes, this is the nose, rear groove face down

| | Expected (oriented STL) | This gcode |
|---|---|---|
| Mesh name | hull_seg1 rear face down | `;MESH:hull_seg1_rear_down.stl` |
| Height | 160.0 mm | top Z = 160.0 mm (800 × 0.2) |
| Footprint | 126.56 × 114.1 mm | extrusion paths 125.99 × 113.66 mm (inset by ~½ line width) |
| Filament | solid estimate 31.54 m / 94.06 g | Cura 30.0312 m; net 30.056 m = **89.64 g** at 1.24 g/cm³ |

The ~4.4 g difference vs the solid-mass estimate is expected (7 % infill in the thick flange, not a 100 % solid).

## Key numbers (from the file, not estimates)

- **Slicer / machine:** Cura_SteamEngine 5.13.0, flavor **Marlin**, `Creality Ender-3 V3 SE`
- **Profile:** `Creality Ender-3 V3 SE w Creality PLA`. The only quality_changes in the gcode are `speed_wall_0 = 80` and `speed_wall_x = 150`.
- **Time:** Cura **7 h 11 m 50 s** (25910 s)
- **Layer height:** 0.2 mm (initial layer also 0.2 mm); first print layer at Z=0.2 (the official checker’s 0.28 mm is the start-gcode purge line)
- **Temps:** outlet **215 °C** on layer 0 and every later layer; bed **60 °C**. Start gcode waits (`M190` / `M109`). End gcode turns outlet, bed, fan, and X/Y/E motors off.
- **Fan:** 0 % / 33 % / 67 % / 100 % on layers 0 / 1 / 2 / 3 (`M106 S85`, `S170`, `S255`), then 100 %
- **Retraction:** 0.8 mm @ 40 mm/s (9062 retracts); **Z hop** 0.2 mm
- **Speeds (measured):** first layer **30 mm/s**; outer wall median **80 mm/s** (max 142); inner wall distance-weighted median **133 mm/s** (most 120–180, a small amount up to **248 mm/s**); skin **90 mm/s**; infill **180 mm/s**; travel max **250 mm/s**
- **Walls / line width:** ~**3 walls** × **0.4 mm** (mid-body); tip tapers to 2 outer walls
- **Infill:** lines at **6.0 mm** spacing, 0.4 mm wide ≈ **7 %**; only 50 layers have fill (1.58 g). 4 solid bottom layers + 4 solid top layers (0.8 mm)
- **Bed fit:** part+skirt [35.80, 184.25] × [41.97, 178.03] mm on a 220×220 bed (margins ~36 mm X, 42 mm Y); Z 160 of 250. Purge is at X=10.1, Y=20–200.

## Joint features

Generate Support is off (no `TYPE:SUPPORT`). J1 Ø9 access ports are in hull_seg2, not in this nose.

- **Four Ø4.0 insert pockets:** open from layer 0 through **Z=6.4 mm**; a skin floor starts at layer 32 (**Z=6.6 mm**). Matches the 6.4 mm design depth. No supports inside.
- **Two dowel sockets:** the deck-centre socket and the off-centre socket stay open in the toolpath; no supports inside.
- **2.4 mm perimeter groove (the issue):** in layers 0–10 the rear-face flange is a solid skin/infill ring. There is no open ~2.4 mm channel. The CAD rear-face render shows a recessed groove interrupted around the screw bosses. If Cura’s preview matches this, the seg2 tongue will not seat.

## What to change in Cura 5.13 (then re-slice)

1. **Groove (needed for the joint):** turn **Fill Gaps Between Walls** off. Also check **Filter Out Tiny Gaps** / small-feature filtering and **Slicing Tolerance** so a 2.4 mm notch is not closed. In the new preview, layers at Z=0.2–2.0 mm should show an open ring in the flange, interrupted at the insert bosses, and a roof only from about Z=2.4 mm.
2. **Build Plate Adhesion Type:** currently **Skirt** (3 lines on layer 0 at **10.4–11.3 mm** from the outer wall, plus a single loop on layers 1–2 at the same standoff). That does not touch the part. Change to **Brim**, **Brim Width** 8–10 mm. Contact area is decent, but this is a 160 mm, 7 h 12 min print.
3. Optional for Hyper PLA bed stick: set **Printing Temperature Initial Layer** to **220 °C** (now 215, same as **Printing Temperature**). Bed **60 °C** is already right. 215/60 is inside the Hyper PLA window; 220 on layer 0 is just extra insurance with a brim.

Leave retraction 0.8 mm @ 40 mm/s, Z hop 0.2 mm, first-layer speed 30 mm/s, and the 0/33/67/100 % fan ramp — those already match the Hyper PLA starting settings for a direct-drive Ender-3 V3 SE.

## Preview images

All under `first_print/gcode_check/`:

- `preview_layer0_on_bed.png` — layer 0 on the 220×220 bed, skirt vs part
- `preview_layer0_joints_clean.png` — layer 0 flange, insert and dowel openings
- `preview_z1p2_mid_groove.png` — layer 5 (Z=1.2 mm): flange already filled, holes still open
- `preview_z2p4_groove_roof_clean.png` — layer 11 (Z=2.4 mm)
- `preview_z6p4_insert_depth_clean.png` — layer 31 (Z=6.4 mm), last open layer of the insert pockets
- `preview_mid_L220.png` — mid-body, 3-wall shell
- `preview_near_tip.png` — layer 750 (Z=150 mm), 2 walls, no supports
- `preview_side_xz.png`, `preview_side_yz.png` — 160 mm tall profile, rear face on the bed
- `gcode_check_report.json` — official checker output
- `analysis.json` — measured type/speed/adhesion stats
