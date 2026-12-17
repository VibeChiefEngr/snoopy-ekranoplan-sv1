# Project Snoopy 1:40 printed — v6.6 changelog (2026-12-06)

Base: v6.5. Load factor K_mass 1.066 (AUW ~1.75–1.78 kg). Allowables: LW-PLA 12 MPa in-plane / 5 MPa across layers; Hyper PLA 45 / 25 MPa.
Realistic-load SF = design SF / realistic factor (W1L 0.146, H3a 0.287).

## Structure
- **Spar.** The single bent 8/6 x 792 mm tube is replaced by two straight 8/6 carbon tubes (375 mm each, |y| 21 → 388 mm tip), each with a 6/4 x 132 mm bonded root sleeve.
  - They are joined by **PRINT_spar_joiner_12deg_v66**: a printed 12° V joiner, a 13 x 20 mm full-length box beam with 8.2 mm bores from |y| 21 to 46.5 mm.
  - It must be printed in **Hyper PLA (or PETG-CF), 100 % infill**: 21.7 cm³, 26.9 g. In LW-PLA its SF is only 0.58.
  - Float-strike load (12.96 N·m at the centreline): joiner FEA **SF 2.19** (Hyper PLA; peak at the hub bottom). Tube hand calc: **SF 2.47** at the root, **2.23** at the sleeve end.
- **H3a spar box.** The old curved-spar tunnel (r 5.6, |y| < 47) is removed. A joiner pocket (+0.25 mm) is cut, plus 8.3 mm bores along each wing axis over |y| 38–56. Volume 94.7 → 89.3 cm³.
  - H3a slam: realistic **SF 2.74** (v6.5: 2.91).
- **W1L/W1R inner wings** (LW-PLA stays the print material):
  - spar-bore boss r 7.5 over |y| 150–290;
  - 1.5 mm collar around the wing-key pocket;
  - key-root cell fill (x 625–672, |y| 49.6–82), with a 4 mm I2 channel on the left wing;
  - 2.0 / 1.8 mm bottom-skin doublers (x 690–765, |y| 110–185; x 700–765, |y| 240–272);
  - a rib plus gussets at the flap-cove notch end (x ~719, |y| 145–160).
  - Volume 139.9 → 160.8 cm³ (L, holes in) and 161.1 cm³ (R): **+13.0 / +13.2 g each**.
  - Water slam, 2.8 mm mesh: p99.9 von Mises 43.9 → 38.3 MPa; realistic **SF 1.87 → 2.14**.
  - What drove the hot spots: the load reacts at the key pocket and spar bore, and the flap-cove notch end is a sharp notch. Variants B1/B2 (skin doublers only) and C1/C2 (notch gussets) stayed at 1.79–1.83. C3 (key-root block + bigger boss) passed.
  - Material note: Hyper PLA is optional. A Hyper PLA W1 would reach realistic SF ~8, but at roughly +100 g per wing, so it isn't recommended.

## Electrical fold-in (from electrical/v6.4_2026-12-05 + bspice_2026-12-06)
- **Wire pass-through holes**, sized for a grommet / PTFE sleeve, 20 AWG compatible:
  - H5a: 2 x 6 mm (P5P6, S3S4B2 fin root).
  - T0_fin_lower: 2 x 6 mm in the root plate; 5 + 4 mm in the z~172 rib.
  - T0b: 6 mm pylon base; 5 mm pylon top at (1068, -2, 291).
  - T0c: 5.5 mm nacelle floor, coaxial with the T0b top hole.
  - H3b: 6 mm H3b/H4a bulkhead; 3.5 + 3 x 2.6 mm (I2 ToF lead).
  - H4a: 6 mm bulkhead; 2 x 3.2 mm servo-bay rib (S2).
  - W2L: 9 holes, 4 / 2.6 mm (I2).
  - W1L: 5 x 2.6 mm (I2) + 4 mm key-block channel.
  - Holes the clear-spot search could not place were cut at the route crossing itself (holes_forced_report.json). Every hole removes material.
- **C3 330 µF low-ESR cap**: a 10 x 10 x 13 mm keep-out at the ESC battery pads, (238, 22, 44), 5.75 mm clear of the FC. Fix it with foam tape.
- **D1 Schottky**: a 6 x 4 x 3 mm keep-out at (312, 14, 70), 24 mm clear.
- **Servo runs B1/B2 go to 20 AWG.** Mass is scaled x0.518 / x0.326 length factors (per the bspice servo-rail sag fix).
- **Camera 5 V lead C2** (0.6 g), **U7 3.3 V regulator** (1.0 g) and grommets (0.8 g) are added to the BOM. C2 and B1 cross no printed walls.
- **Tail motor leads P5/P6** are cut at 1.15 m (x1.095 mass).
- **H1b nose blisters are unchanged.**

## Mass / CG (LW-PLA hull, COTS lock, nose lead at x 61.3)
| prop | no ballast v6.5 → v6.6 | CG no ballast | lead for 45 % MAC | AUW at 45 % |
|---|---|---|---|---|
| 7x5 | 1671.0 → **1733.7 g** (+62.7) | 51.7 → 50.7 % MAC (x 643.9) | 47.7 → **42.1 g** | 1718.7 → **1775.8 g** (+57.1) |
| 6x4 | 1665.3 → **1728.0 g** (+62.7) | → 50.3 % MAC (x 642.9) | 44.5 → **38.9 g** | 1709.8 → **1766.9 g** (+57.1) |

Mass deltas by group (7x5, no ballast; sum +62.7 g):
- printed wing +26.1 g (W1 pair)
- structure hardware +26.6 g (joiner 26.9, 2 tubes 25.6, 2 sleeves 6.4, epoxy 2.0, minus the old tube 26.9 and sleeve 7.4)
- wiring +10.2 g (1.15 m tail leads, 20 AWG servo runs, C2)
- avionics +5.1 g (U7, D1, C3, grommets)
- printed hull −5.3 g (H3a −3.3 g, holes)
- tail −0.3 g

## Checks
- **Clash, 7x5:** 0 CLASH / 56 TIGHT (v6.5: 0 / 50). The new TIGHT pairs are the intended fits: tubes in the W1/W2/H3a bores at 0.145–0.15 mm radial, and joiner-to-H3a pocket contact.
- **Clash, 6x4:** 0 CLASH / 56 TIGHT, the same pairs. 0 boolean errors for either prop.
- **Print STLs:** all 11 changed parts are watertight, with STL volume within 1 % of the BRep, in `stl_print/`.
  - T0b is now fixed (OCC 0.005 mm mesh + hole fill; 26.22 vs 26.15 cm³).
  - Parts with sealed internal cells export as nested shells with inward normals, which is valid for slicers.
- Nothing was sliced or printed.
