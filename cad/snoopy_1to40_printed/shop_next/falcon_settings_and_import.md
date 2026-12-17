# Falcon 10 W — starting settings and import check

These are starting points from the laser-rib-sheets notes, **not verified on your machine**. Cut the coupons on this sheet first, with the same material, focus, speed, power and passes you will use for the cradles. Then cut the saddles and rails.

Sheet: `snoopy_1to40_falcon_test_and_hull_cradle.svg` (or `.dxf`), **300 × 200 mm**, **1 user unit = 1 mm**. Paths are nominal (no kerf compensation). Red hairline = cut. Black fill = engrave.

## Starting settings (Creality Falcon ~10 W, 450 nm)

| Material | Operation | Power | Speed | Air assist | Passes |
|---|---|---|---|---|---|
| 3 mm lite/birch/poplar ply (this sheet) | Cut | 100 % | 150–250 mm/min | medium | 2–3 |
| 3 mm ply | Engrave (labels) | 20–30 % | 3000 mm/min | low | 1 |
| 2.4 mm (3/32 in) balsa | Cut | 100 % | 450–600 mm/min | low | 1 |
| 1.6 mm (1/16 in) balsa | Cut | 100 % | 900–1200 mm/min | low | 1 |
| 2.4 mm balsa | Engrave | 20–30 % | 3000 mm/min | low | 1 |

- Focus on the **top surface**; re-focus when you change thickness.
- Speeds are in **mm/min** (150 mm/min = 2.5 mm/s). Check the unit in the app.
- Prefer more passes over a much slower single pass if the ply chars.
- If it is not through at 100 %: slow down or add a pass. If the kerf is wide and burnt: faster, more air, or two quicker passes.

## Import at 1:1 (Creality Print / LightBurn / LaserGRBL)

1. Import the SVG (or the DXF). Units = mm, **import scale = 100 %**. Do not "fit to page."
2. Measure a known feature on the canvas: the **20.00 mm squares** must read 20.00 mm (not 20.4 or 25.4). If they don't, the app assumed inches or the wrong DPI — re-import with mm / 96 DPI rather than scaling by hand.
3. Layers by colour: **red → Line/Cut**, **black → Fill/Engrave**. Engrave first, cut last. Inner cuts (notches, comb, grid squares) before outer outlines if the app allows it.
4. Leave the app's own kerf/offset **off** (this sheet is uncompensated so you can measure kerf).
5. Origin at the front-left, frame the job on the stock, then run. Never leave a running laser unattended. Air assist on, exhaust on, OD-rated glasses, extinguisher in reach. Do not cut PVC/vinyl.

## Reading the coupons

- **20 mm squares:** kerf = 20.00 − measured side (average 2–3 places, both squares).
- **Ladder** (10 slices of 2.00 mm in a 20 mm block): stack all 10 on edge; kerf = (20 − stack width) / 10.
- **Comb 2.8–3.4 mm:** the tightest notch that takes 3 mm ply with finger pressure. Physical notch = engraved label − kerf. Use that width if you later re-cut the rails with compensation.
- **Power/speed grid:** the mildest (lowest power / highest speed) square that falls free with a clean edge is your starting cut. Then 2–3 passes at that speed is safer on ply than one very slow pass.

Typical diode kerf is 0.10–0.25 mm. The rail notches are drawn **3.20 mm**. After a 0.15 mm kerf they finish at about 3.05 mm, a light fit on 3 mm ply. If your comb disagrees, cut the rails after you know the notch, or ease the notches with a file.

## Assembly jig

Three saddles drop onto two identical rails:

- **H1 x225** and **H2 x255** sit 30 mm apart, 15 mm each side of the H1/H2 glue joint (x = 240), clear of the pin bosses.
- **H2 x441** is 216 mm from the first saddle, 15 mm forward of the H2/H3 joint (x = 456).

Set the rails on a flat board, drop the saddles into the notches, then rest H1 and H2 in the cradles to glue the joint straight. The open top is at z = 58 mm, on the vertical sides, so the hull drops in over the V-bottom.

