# Mass / CG / inertia after the joint + access + removable-gear rebuild (vs AEB-17 baseline)

NP = 0.856 MAC (implied by the baseline: SM +0.358 at CG 0.498 MAC). MAC-based CG; x from the nose.

| case | mass g (base -> new) | CG x mm | CG %MAC (base -> new) | static margin (base -> new) |
|---|---|---|---|---|
| core (gear OFF, flight) | 3176.5 -> 3242.5 (+66.0) | 836.3 -> 835.1 | 0.4979 -> 0.4943 | +0.358 -> +0.362 |
| crawl | 3207.0 -> 3273.0 (+66.0) | 841.7 -> 840.4 | 0.5143 -> 0.5104 | +0.342 -> +0.346 |
| walk | 3314.0 -> 3380.0 (+66.0) | 834.8 -> 833.7 | 0.4931 -> 0.4898 | +0.363 -> +0.366 |
| core + gear kit (new case) | - -> 3381.5 (+139.0 kit) | 841.7 | 0.5142 | +0.342 |
| walk + gear kit (new case) | - -> 3519.0 (+139.0 kit) | 840.0 | 0.5092 | +0.347 |

Iyy (walk, about the CG): 0.526 -> 0.541 kg m^2 (+0.015, +2.8 %); radius of gyration 0.398 -> 0.400 m.

## Where the +66 g comes from
* printed hull flange/boss/tongue/groove/dowel material (8 segments): +50 g (seg1 +2, seg2 +6, seg3 +9, seg4 +7, seg5 +7, seg6 +7, seg7 +7, seg8 +4)
* belly pans + nose mount/fork changes: ~+3 g;   plugs (7 hull sets + gear blanks): ~1.4 g
* hull-joint hardware now counted explicitly: 28 x M3x5.7 inserts (0.5 g) = 14.0 g, 28 x M3x10 SS screws (1.1 g) = 30.8 g  (net +14 g after removing the earlier lumped allowance)
* gear kit (excluded from flight tiers, own case) = 139 g: main yoke 62 g, nose mount 14 g, nose fork 7 g, 3 wheels 23 g, axle 3 g, 2 float skids 17 g. Its fasteners/pins/grub are not in this figure (a few g).

## Recommendations before release
1. No ballast and no battery move needed: the added mass is spread along the hull, CG moves 1.2 mm FORWARD and the static margin rises ~0.004. The existing battery slide range is untouched.
2. Gear ON moves the CG aft by ~0.02 MAC (0.494 -> 0.514, 6.5 mm) because the main yoke sits behind the CG. Static margin stays +0.34, still comfortable. Cancelling it would take a ~60 mm forward battery shift (369 g pack: 10 mm = 1.1 mm of CG), so don't - gear-on is a pavement-test configuration only; fly/float with the gear OFF (core case).
3. Weight: +66 g (+2.1 %) is acceptable but hull flanges are the cost.  Cheap cuts if wanted: (a) lightening windows in the flanges between screws (estimate, not modelled: -15 to -20 g), (b) flange 4.5 -> 3.5 mm only on seg5-seg8 where the loads are low (estimate: -8 g), (c) reduce hull boss cone height. Do NOT cut the J1 flange: nose is already marginal.
4. Print the hull in LW-PLA only after a first-pass fit test in normal PLA: tolerances (0.2 mm/side) were chosen for 0.4 mm hotend normal PLA; LW-PLA foams and swells slightly.
5. Joint 1 inserts sit ~0.4 mm closer to the nose skin than the other joints (nose taper): use a hot but slow heat-set, or glue the inserts with a drop of CA after pressing.
