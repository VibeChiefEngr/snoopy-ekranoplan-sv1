# hull_seg1 gcode check ver2 — 2026-12-04

New slice: Cura 5.13.0, `hull_seg1_rear_down.stl`, Ender-3 V3 SE.
Official checker (`--material hyper_pla --bed 220x220x250`): **PASS**, no findings.

## Verdict

**Go — this file is good to print.**

The two requested tweaks are in the file (brim, 220 °C). The J1 groove is an open channel. Insert pockets and dowel sockets stay open. No supports.

Correction to the v1 check: the groove was already open in the first slice. The earlier “solid flange” finding looked at the outer land (the wide skin ring). The groove sits just inboard of that land, as a 2.4 mm channel with its own walls, interrupted at the four insert bosses. v1 and ver2 have the same part toolpaths; only adhesion and temperature changed.

## What changed vs v1

| | v1 (first file) | ver2 (this file) |
|---|---|---|
| Official check | PASS | PASS |
| Quality changes | `speed_wall_0=80`, `speed_wall_x=150` | those two, plus `adhesion_type=brim`, `material_print_temperature=220` |
| Adhesion | Skirt, 3 lines, 10.4–11.3 mm from the part, also loops on layers 1–2 | **Brim**, layer 0 only, touches the outer wall (innermost line 0.40 mm from the wall centre), outer edge **8.1 mm** out (~20 lines at 0.4 mm). Cura still tags it `;TYPE:SKIRT`. |
| hotend temp | 215 °C all layers | **220 °C all layers** (not only the first). Bed still 60 °C. Fan ramp still 0/33/67/100 % on layers 0–3. |
| Time (Cura) | 7 h 11 m 50 s | **7 h 14 m 51 s** (+3 m 1 s) |
| Filament | 30.0312 m / 89.64 g | **30.2299 m / 90.24 g** (net 30.255 m). The extra is almost all brim (0.82 g vs 0.22 g of skirt). Wall/skin/fill mass is unchanged. |
| Part bbox | [47.057, 173.044] × [53.168, 166.828] × [0.2, 160] | identical |

Everything else is the same: Marlin flavor, 800 × 0.2 mm layers, top Z 160 mm, 3 walls × 0.4 mm, ~7 % infill, retraction 0.8 mm @ 40 mm/s, Z hop 0.2 mm, first-layer speed 30 mm/s, shutdown complete, no supports.

`material_print_temperature = 220` sets **Printing Temperature** for every layer. There is no separate `material_print_temperature_layer_0` override, so **Printing Temperature Initial Layer** is also 220. That is what we wanted for layer 0. Later layers are 5 °C hotter than the Hyper PLA starting point of 215; still inside 190–230. If you get stringing you can drop Printing Temperature to 215 next time and leave Initial Layer at 220.

## J1 groove — open, then roofed

The groove is in the mesh: the oriented STL has 548.4 mm² of downward faces at **z = 2.400 mm** (the groove floor), plus the 2756 mm² rear-face lands at z = 0.

In the toolpath it is a consistent **2.8 mm** gap (path centre to centre) between the inner lip walls and the outer land. With 0.4 mm lines, the clear opening is **2.4 mm**, matching the design width. It runs around the inner perimeter of the rear face and is interrupted at the four insert bosses.

- Layers 0–11 (Z = 0.2–2.4 mm): channel empty — no skin, fill, or supports inside it.
- Layer 12 (Z = 2.6 mm): skin covers the channel (the roof). That is the first layer above the 2.4 mm CAD floor.

## Inserts and dowels — still open

Same as v1. Four Ø4.0 insert pockets: wall clearance ~2.09–2.15 mm from centre through layer 31 (Z = 6.4 mm); skin floor starts at layer 32 (Z = 6.6 mm). Both dowel sockets stay open. No supports. J1 access ports are in hull_seg2 and do not appear.

## Preview images

All under `first_print/gcode_check/ver2/`:

- `preview_layer0_on_bed.png` — layer 0 on the 220×220 bed, 8 mm brim
- `preview_layer0_joints.png` — layer 0 close-up: brim touching the part, open groove inboard of the green land, open insert and dowel holes
- `preview_groove_closeup_L0.png` / `preview_groove_closeup_L5.png` — deck-side flange, open channel
- `preview_groove_open_then_roof.png` — layers 0, 11, and 12: channel open through Z=2.4 mm, roofed at Z=2.6 mm
- `preview_z6p4_insert_depth.png` — insert pockets still open at Z=6.4 mm
- `preview_mid_L220.png`, `preview_side_xz.png`, `preview_side_yz.png`
- `gcode_check_report.json` — official checker output

## Print notes

After the print, peel the brim before test-fitting J1. The first layer is 220 °C / 60 °C / 30 mm/s, which is what we wanted. Estimated 7 h 15 m and 90 g (about 30 m) of Hyper PLA.
