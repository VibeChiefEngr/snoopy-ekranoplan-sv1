# Snoopy 1:40 v6.3 - COTS hardware lock (2026-12-05). NOTHING ORDERED.

Files (all under `cad/snoopy_1to40_printed/`): `reports/master_bom_v6_2026-12-05.csv`, `reports/wire_table_v6_2026-12-05.csv`, `reports/v6_mass_cg_lw_{7x5,6x4}_cots_2026-12-05.csv`,
`hardware_integration/renders_v6/*.png`, `hardware_integration/asm_v9_ark_{7x5,6x4}/`, scripts `hardware_integration/src/{wiring_v6,wiring_diagram_v6,bom_v6,mass_rollup_v6,render_cots_v6,export_cots_stl}.py`.

## 1. Mass / CG / ballast (7x5 baseline; `mass_rollup_v6.py hull=lw prop=7x5 cots=1`)
| | 7x5 | 6x4 fallback |
|---|---|---|
| AUW no ballast | 1658.8 g | 1653.2 g |
| CG no ballast | 644.7 mm = 51.0% MAC, y 0.0 | 643.7 mm = 50.6% |
| Nose lead for 44/45/46% MAC | 49.9 / 42.6 / 35.4 g | 46.7 / 39.4 / 32.2 g |
| AUW at 45% | 1701.4 g | 1692.6 g |
| Inertia at 45% (Ixx/Iyy/Izz/Ixz kg m2) | 0.0628 / 0.1817 / 0.2174 / 0.0284 | 0.0625 / 0.1797 / 0.2158 / 0.0279 |
Nose pod inner volume 9.5 cm3: 42.6 g fits (3.8 cm3 solid lead, ~6.3 cm3 as shot).
Change vs earlier baselines: wand-only run with the old SpeedyBee stack was 1666.2 g at 45%; the no-wand baseline was 1647.5 g at 45%. Net +54 g vs no-wand: wand group 14.2, ToF 1.4, itemised wiring 95.7 (replaces an 80 g placeholder), hinge pins +13, SS pushrod row same, ARK stack +~1, **16.0 g starboard-float trim ballast** (the port wand put the CG 5.1 mm to port; set `trim=0` to see that).
Group masses (g): printed hull 430, wing 324, tail 168, battery 132.5, propulsion 130, wiring 96, printed internal 73, linkage hw 56, servos 54, floats 44, avionics 44, structure hw 35, ballast 23 (+nose lead), fasteners 17, wand 14, camera 10, pins 7, ToF 1.4.
The baseline re-run numbers differ slightly from the earlier log (1613.8 -> 1614.3 g) because the base CSV was re-read.

## 2. Clash check (vendor-step-assembly, 94 parts, clearance 1.0 mm)
First pass (ARK stack at x 275, PAB beside the battery) had 3 clashes: battery vs PAB 1076 mm3, tray XT60 pocket vs ESC 267 mm3, shoe vs PAB 72 mm3. Fix: ESC/FC moved to x 267 (ESC 0.5 mm off the XT60 pocket at x 289.5), PAB moved ON TOP of the FC (4 mm gap, z 49.4-60.7, short 12 AWG leads, 157 mm from the GPS mag). Final: zero ARK clashes, min clearances ESC-tray 0.5, FC-battery 8.7, PAB-battery 8.3, GPS-shelf 0.3.
Remaining flagged overlaps are the bonded wand interfaces (rod into skid socket 16.4 mm3, AS5600 inside the potted pod 7.6 mm3, hub in cap 2.0 mm3): intended, not in `allow_link.txt` yet.
Not clash-checked as solids: the ARK items use exact bbox envelopes (vendor STEPs have 96-1593 solids); the real STEPs are in the render assembly `placements_v6_render.csv`.

## 3. Power architecture and flags
- Battery 3S1300 -> XT60 -> 12 AWG -> PAB pads -> 12 AWG -> ARK 4IN1 power pads. FC powered from VBAT through the ESC cable. PAB 5.2 V (22 AWG) feeds the servo bus and RP1.
- **PAB flag:** spec 4S-12S, 10 V minimum at 6 A out. A 3S pack sags to ~10-10.5 V late under 57 A peak: PAB can drop out and the servos brown out. Mitigations: cutoff 3.55 V/cell, short full-throttle bursts (1 minute at 44 C), optional separate 5 V BEC (not in baseline, no price checked).
- Peak battery current ~57 A (2 x 17.6 EDF + 2 x ~11 contra) = ~44 C on 1.3 Ah. ESC channels are 50 A so oversized but safe.
- Pick one battery monitor (PAB INA238 or ESC current sensor): not both in ArduPilot.
- PWM: DShot on CH1-4 (M1/M2 EDF, M3/M4 contra), servos on CH5-8, 1 spare of 9, no CAN node needed.
- I2C: one bus (FC GPS port I2C1, 3.3 V): SAM mag 0x1E, INA238 0x40, ToF 0x29, AS5600 0x36 (no address clashes). Total trunk ~2 m of 30 AWG: run at 100 kHz, twisted pairs, check pull-ups (Adafruit boards add 10 k each). AS5600 needs a Lua driver; verify the ARK FPV bus number.
- Compass: use the SAM GPS MINI mag; COMPASS_MOT current compensation; PAB/ESC wires away from the shelf.

## 4. Wiring (see `wire_table_v6_2026-12-05.csv` and `renders_v6/wiring_diagram_v6.png`)
No WAGO: soldered joints + heat-shrink, XT60, 3.5 mm bullets only at the EDFs, JST-GH/SH. Key rows (AWG, length, burst A, drop at burst):
- P1/P2 pack->PAB->ESC: 12 AWG x2, 45/50 mm, 57 A, 0.03 V (burst > 41 A chassis ampacity, fine for <=60 s on 0.05 m).
- P3/P4 ESC->EDF: 18 AWG x3, 160/165 mm, 17.6 A, 0.12 V.
- P5/P6 ESC->CR2805 rotors at the tail: 20 AWG x3, 1.05 m each, 11 A, 0.77 V (6% of the bus at burst, ~1-3 W at cruise). 39 g of wire along the hull and up the fin is the biggest harness item. Twist each 3-phase set, keep >=10 mm from I2C/PWM runs, bench-test for desync (long phase leads), 18 AWG would cut the drop 37% for +21 g.
- Servo power 22 AWG: B1 420 mm to the servo bus, B2 650 mm to rudder/elevator; signal 28 AWG twisted with GND (S2/S3/S4). Servo budget 4 x 0.7 A stall = 2.8 A is ASSUMED (the listing gives only 0.2 A at 60 deg).
- I2C trunk: I1 FC->ToF 450 mm, I2 ToF->wing-root JST-SH->AS5600 1000 mm, 30 AWG x4.
- Totals: 95.7 g incl. connectors 3.3 + 4.6, solder/shrink 3.2, glands/potting 4.0.
- Waterproofing marks: wing-root JST-SH sealed, wand pod epoxy-potted, ToF window silicone + conformal coat (wing-stub void is semi-dry), fin conduit PTFE sleeve + nacelle potting.

## 5. Control-surface hardware (no ball bearings)
- Hinges: printed knuckle hinges, stainless spring-wire pin 1.5-2 mm (stainless dowel where short) through printed holes with +0.15-0.20 mm clearance, DRY PTFE lube (no grease). Brass-tube sleeves only at the flap torque horn and the wand hub pivot. Where torque rods/carbon spines already act as the hinge (aileron torque rods, flap torque tubes, elevator spine) no extra pin. Allowance +13 g (ASSUMED, a hinge-line audit is still needed; worst case ~22 g if every hinge line gets its own pin).
- Linkages: rigid stainless spring-wire pushrods 1.0-1.2 mm with Z-bend at the servo and metal clevises or EZ-connectors at the horns; no fishing-line pull-pull (flutter, slop). Slop target <0.5 deg at the surface (check on the first prototype: servo spline + horn hole + clevis).
- Buckling (1.2 mm SS, E 193 GPa, pinned-pinned): Pcr 63 N at 55 mm, 19.4 N at 100 mm. ES08MA II stall 2.0 kg.cm at 6 V (1.6 at 4.8 V; ~1.7 at 5.2 V = ~17 N at a 10 mm horn): the 50-55 mm runs have >3.5 x margin; any run >=100 mm (not present in v6) needs a 1.5 mm rod or a guide tube.
- NOT modelled in CAD: hinge-pin holes and guide tubes (short runs need none). Flag for the next CAD rev.

## 6. Parts that are verified / assumed (details in the BOM)
Verified today: ARK x4 (price, mass, dims, vendor STEPs), EDF AEO 8000 Kv combo, Himax combo price, Pololu 3415 (n/a), EMAX ES08MA II specs (n/a-14.49; n/a scaleflying in stock), RP1 Ver.2 (2.2 g, n/a RadioMaster, n/a Amazon), CNHL battery listing.
ASSUMED / not verified: EDF length (40 mm), CR2805 assembly mass 62.8 g and 9-11 A/rotor, battery mass (model 125 g, 78x35x28 vs the current Ver.2.0 130C listing 113 g, 78x39x19 mm, n/a), RunCam Thumb (see below), AS5600 price (page read unreliable), all McMaster items (JS-gated: SS spring wire, dowels, clevises, PMMA), ToF chip offset on the board, ToF sunlight performance, wiring masses (estimates from copper area), pitot sensor.
**Camera:** the model uses the ORIGINAL RunCam Thumb (52x19x13, 9.8 g). The Thumb Pro / Pro W is 16 g, 54x25.5x21 mm, needs 5 V at up to 0.5 A (Pro W has no internal battery): it does NOT fit the v6 cradle and would add 6.2 g plus load on the PAB rail. Current prices seen: Pro W n/a sold out at RunCam, Thumb Pro n/a TBS, n/a cheapest in stock elsewhere. No VTX in the baseline (records to SD), so there is no live FPV link.
