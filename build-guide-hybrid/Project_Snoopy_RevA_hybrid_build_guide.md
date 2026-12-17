# Project Snoopy, Rev A hybrid h3 (1:60, frozen baseline): beginner build guide

*h3 is the frozen Rev A design: 0.8 mm upper hull/fin/lid walls, EPP 20 g/L, 3S 1000 mAh quick-swap battery, no paint. The h2 and h1 guides are saved as `..._h2_archived.md` and `..._h1_archived.md`.*

This guide covers the foam wing, floats and tail, the carbon spar, the in-hull servo linkages and their seals, the film covering, joining everything to the printed hull, and the waterproofing checks. Units are metric, with US customary in brackets where it helps.

> **Safety first.** A hot wire runs at about 200–300 °C (390–570 °F). Hot EPP gives off fumes, so cut outdoors or under a fan blowing outside. Never leave the wire powered and unattended. Keep a fire extinguisher or a bucket of water nearby. **Never cut EPP, film or PVC with the laser.** The laser is only for the 3 mm plywood/MDF templates. Wear wavelength-rated laser glasses and vent the fumes outdoors.

**What you're building**

- The printed parts are the hull (M1–M5), the nose, the fin and nacelle, the sleds, the battery cradle and shoe, the hatch lids and cam latches, the wing stub (W0h) and two PETG root fittings.
- The EPP foam parts (30 g/L, 1.9 lb/ft³) are 2 wing panels with flaps and ailerons, 2 floats, 2 tailplanes, 2 elevators and a rudder. They're covered in laminating film.
- All 5 servos stay in printed structure:
    - 2 wing servos sit on a shelf high in the M3 hull.
    - The elevator and rudder servos sit in the printed fin.
    - The outlet servo sits in M1.
- There is no electronics in the foam.
- About 841 g (1.85 lb) ready to fly with no ballast and no paint (893 g with the walk/run kit).
- The battery has its own **tool-free hatch** and swaps in about 16 s (see section 10).

![hybrid](../cad/snoopy_1to60/renders/snoopy_1to60_revA_hybrid_h3_iso_assembly.png)

---

## 1. Buying list

Prices are rough USD ranges, **so check each price and link before buying**. Nothing has been ordered.

| # | Item | Qty | Notes |
| --- | --- | --- | --- |
| 1 | **EPP 20 g/L (1.3 lb/ft³) block or plank, ≥ 45 mm thick**, ~600 × 1000 mm (or a slice of 6 in / 150 mm ARPLANK) | 1 | JSP ARPRO / ARPLANK 1.3 pcf class, or a specialist RC 20 g/L block (Vortex-RC etc., verify stock). US hobby sheets (ReadyMadeRC STRIX) are often 30 g/L only — fallback, +13 g. Weigh the block. Wing panels: 228 × 195 × 27 mm each. Floats: 192 × 30 × 9 mm. Slice 5 mm elevators from the same plank. Check the density in the listing, because craft "EPP" is often EPE or EVA. Builders cite slope/combat-wing suppliers. |
| 2 | **EPP flat sheet 5 mm and 12–15 mm** | 1 each | 5 mm for the elevators and rudder. 12–15 mm for the tailplanes (11.6 mm thick at the root). |
| 3 | **Nichrome wire 0.4 mm (≈26 AWG), Ni80** | 5 m | About 8.7 Ω/m |
| 4 | **Bench power supply 0–30 V / 0–5 A with current limit** (if you don't have one) | 1 | Run the hot wire in constant-current mode |
| 5 | DIY hot-wire bow (see §3): 2 × 600 mm wood/aluminium arms, turnbuckle or spring, 2 brass bolts + ring terminals, silicone lead wire | 1 | Commercial bows are fine too. A Proxxon-style table cutter only does straight cuts. |
| 6 | **Carbon tube 6 mm OD / 4 mm ID**, 1 m | 1 | Wing spars, 2 × 194 mm |
| 7 | **Carbon tube 3 mm OD / 2 mm ID**, 1 m | 1 | Flap torque tubes, 2 × 108 mm |
| 8 | Carbon strip 1 × 3 mm, 1 m | 1 | Bottom spar caps |
| 9 | Carbon rod 3 mm (0.5 m) + 2 mm (0.5 m) | 1 each | Tail joiners, float pins |
| 10 | **Music wire 1.5 mm (0.059 in) and 1.2 mm (0.047 in)**, 1 m each | 1 each | Aileron torque rods, pushrods |
| 11 | **Brass tube 3.0 mm OD / 2.0 mm ID**, 300 mm | 1 | 4 stuffing tubes × 12 mm, plus root bushings |
| 12 | PTFE tube 2 mm OD / 1 mm ID, 0.5 m | 1 | Elevator and rudder guide tubes up the fin |
| 13 | Micro ball links (M1.6/M2) ×4, micro clevises ×4, micro control horns ×6 | — | Ball links at the bellcranks cut free play to about a third |
| 14 | **Waterproof marine grease** (lithium or silicone) | 1 | Stuffing tubes and bushings |
| 15 | **Thermal laminating film 3 mil** (bottom) **and 1.7 mil** (top), ~25–27 in wide, 3 ft each | 1 each | One vendor lists 3 mil at 15.6 g/ft on a 27 in roll (≈75 g/m²) |
| 16 | Covering iron + sock (heat gun optional) | 1 | Set 230–260 °F (110–125 °C) and start low |
| 17 | 3M Super 77 or 90 spray adhesive | 1 | A light mist under the film. Test on scrap first. |
| 18 | **UHU Por** (EPP contact glue) | 1 | Foam-to-foam and foam-to-PETG joints |
| 19 | **Foam-safe (odourless) CA + foam-safe kicker** | 1 | Pins, horns, quick tacks |
| 20 | 5-minute epoxy | 1 | Brass tubes, spar into the root fitting |
| 21 | **Hinge tape** (3M Blenderm or similar clear tape) | 1 | Flap, aileron, elevator and rudder hinges |
| 22 | 1 mm closed-cell foam tape, 6 mm wide | 1 | Hatch gaskets |
| 23 | 3 mm plywood or MDF sheets ≤ 380 × 380 mm | 2–3 | Laser templates (sheets S1 and S2) |
| 24 | **EMAX ES08MA II metal-gear servos** | 2 | Wing servos (aileron and flap) in the hull |
| 25 | **XT90 pair + 12 AWG silicone wire**; **3.5 mm gold bullets ×3 pairs**; **5 V 5 A UBEC** | — | The cheap electrical fixes. Check the ratings on the datasheet. |
| 26 | M2 nylon screws ×2, 1 g silica-gel sachets | — | Wing retainers; bilge insurance |
| 27 | **3S 1000 mAh LiPo, ~62 × 29 × 28 mm, ~100 g** (e.g. CNHL MiniStar 3S 1000 mAh 100C) | 3–5 | One flying, others charged. Weigh each pack. The shoe takes ±2 mm. One retailer listed 98 g, another 128.7 g shipping weight. Cut the stock plug and fit an XT90 plug. |
| 28 | **Amass XT90 pairs** (one plug per pack, one socket in the cradle) | 4–6 | 45 A continuous. Anti-spark XT90S is optional. Rated for about 100 matings. |
| 29 | Velcro straps 8 mm × 140 mm (2 per pack) | 6–10 | Hold the pack on the shoe |
| 30 | LiPo charger (balance), LiPo safe bag | 1 | 1C charge of a 1000 mAh pack takes about 50 min |

---

## 2. Laser-cut the templates (Creality Falcon, 3 mm ply/MDF)

The files are in `<repo>/laser_snoopy_hybrid/`:

- `..._S1_wing_hotwire_templates_spar_jig.svg/.dxf`:
    - wing ROOT (y 35, chord 186 mm) and TIP (y 262, chord 127 mm) templates
    - a SPAR STOP plate (y 200)
    - the spar-notch jig
    - a fit coupon
- `..._S2_tail_float_templates.svg/.dxf`:
    - tail ROOT (chord 116 mm) and TIP (chord 33 mm) templates
    - float SIDE and PLAN templates (cut 2 of each)
    - elevator and rudder knife templates
- Each sheet has a `_preview.png`.

**File conventions**

- 1 unit = 1 mm.
- **Red hairline = cut. Black fill = engrave** (labels, 10 % chord ticks, hinge line).
- DXF layers are CUT and ENGRAVE.

**Steps**

1. **Cut the fit coupon first.**
    - Check the 5.8–6.2 mm holes against your 6 mm carbon tube.
    - Measure your laser kerf.
    - If the kerf isn't 0.15 mm, regenerate: `python make_hotwire_templates.py --kerf <yours>`.
2. **Starting laser settings** (10 W diode, 3 mm ply; unverified, so test on scrap):
    - Cut: 100 % power, 150–250 mm/min, 2–3 passes, medium air.
    - Engrave: 20–30 %, 3000 mm/min.
3. **Melt allowance.** The airfoil edges are already offset outward by a 0.5 mm melt gap, because the wire melts a little foam on each side. After your first test cut (§3), measure the core:
    - If it comes out more than 0.3 mm thin, regenerate with `--melt 0.7`.
    - If it's fat, use `--melt 0.3`.
4. **Finish the templates.** Sand the template edges smooth; the wire rides on them. Rub on candle wax or graphite so the wire slides.

---

## 3. Hot-wire cutting EPP

![hot-wire](fig/g4_hotwire_setup.png)

### Build the bow and set the power

1. Stretch 0.4 mm nichrome about 500 mm between the two arms. Keep it taut with a spring or turnbuckle, because the wire gets longer when hot.
2. The wire is about 8.7 Ω/m × 0.5 m ≈ **4.3 Ω**. Set the supply to constant current:
    - **Start at 1.4 A (≈ 6 V, 9 W).**
    - EPP usually cuts at **1.5–2.0 A (6.5–8.7 V, 10–17 W)**.
    - EPP needs a hotter wire and a **slower** feed than white EPS.
3. **Test on scrap.**
    - The wire should glide through at **2–4 mm/s** with no drag lines and no stringy surface.
    - If the wire bows backward or leaves strings, add 0.1 A or slow down.
    - If the kerf gets wide and glossy, back off.

### Cut the wing cores (one panel at a time; the same templates serve both panels)

1. **Prepare the block.** Cut a block 235 × 200 × 30 mm and true one face flat. Clark Y has a flat bottom, so the bottom of the airfoil sits on the block bottom + 2 mm.
2. **Pin the templates.**
    - Pin the ROOT template on one end with two nails through its alignment holes.
    - Pin the TIP template on the other end, **61 mm further aft at the LE** (this sets the sweep; the offset is engraved on the template).
    - Keep both chord lines level.
    - For the opposite panel, flip both templates over.
3. **Cut.** This needs two people, one per wire end.
    - Start on the TE tabs.
    - Go over the top to the LE, then back under the bottom to the TE.
    - Call out the engraved 10 % ticks ("TE … 90 … 80 …") so the short tip end doesn't race ahead.
    - Keep it slow and steady, and never stop on the surface (stopping leaves a groove).
4. **Trim.** Trim the TE waste tab with a sharp knife.
5. **Make the control-surface cuts** later (§4.4), after the spar is in.

### Cut the tailplanes, floats and flat parts

- **Tailplanes.** Cut from the 12–15 mm sheet with the tail ROOT and TIP templates. The tip template sits **207 mm aft at the LE** because of the 45° sweep. The tip is only 3.3 mm thick, so go extra slow at the tip end. If the tip gets mangled, sand it from a flat sheet; that's a small deviation.
- **Floats.** Make two cuts:
  1. Side profile, with the SIDE templates on both side faces.
  2. Planform, with the PLAN templates on top and bottom.
  Then round the corners with 240-grit.
- **Elevators and rudder.** Knife-cut these from 5 mm EPP using the laser-cut planform templates. Bevel the trailing edges.

> EPP alternative: if you can't get a 30 mm block, laminate two 15 mm sheets with UHU Por before cutting.

---

## 4. Spar, torque rods and root fitting

![root joint](fig/g5_root_joint.png)

### 4.1 Spar tube

1. Leave the ROOT template pinned and fit the SPAR STOP template at y 200.
2. Sharpen the end of a 6 mm brass or carbon tube, or heat a 6 mm brass tube.
3. Twist it through the root template's Ø6.2 hole, aimed at the spar-stop hole, to bore the 28 %-chord spar hole to 165 mm depth (y 35→200).
4. Glue the **6/4 mm carbon tube (194 mm)** in with UHU Por (thin coat, let it tack, then insert). **27 mm sticks out of the root**; that part plugs into the stub sleeve.

### 4.2 Bottom spar cap

1. Lay the SPAR NOTCH JIG on the flat bottom with its root edge flush to the core root and the LE aligned.
2. Through its window, cut a 3.2 × 1.2 mm notch with a hot knife or two knife passes.
3. Glue in the 1 × 3 mm carbon strip, flush.

### 4.3 Torque-rod bore

1. Mark the **hinge line**. It's engraved on the templates at 88 % chord at the root and 82 % at the tip, and runs nearly parallel to the TE, 23 mm in.
2. Push a sharpened 3.2 mm brass tube along the hinge line at mid-thickness (3.7 mm up from the bottom) from the root to the tip. This channel carries the rods.

### 4.4 Cut the flaps and ailerons free

- **Flap:** y 75–145 mm.
- **Aileron:** y 145–262 mm.
- The strip from the root to y 75 stays fixed.
- Sand a 45° bevel on the surface leading edges so they can swing ±25°.

### 4.5 Rods

- **Flap:** glue a **3/2 mm carbon tube** inside the flap only (y 75–144). It runs free in the fixed root strip through to the root fitting.
- **Aileron:** a **1.5 mm music-wire rod** runs *inside* the flap tube, from the root fitting to the aileron. Glue it into the aileron only.
- **Root horns:** each rod gets a small horn at the root, pointing **forward** inside the horn notch (6 mm arm on the aileron, 5 mm on the flap). Grease the rods where they rotate.

### 4.6 Root fitting (PETG, print rib-down)

1. Slide it onto the spar stub so the Ø3.2 bushing bore lines up with the hinge-line rods. Pack the bushing with grease.
2. Glue the root rib to the foam root face with UHU Por, and glue the tower foot onto the top skin. Do this **after** filming the root area, or glue onto bare foam and film around it.
3. The tower is **free-flooding** (it holds no electronics). It contains the bellcrank and the vertical rod.

---

## 5. Servo linkages and sealing (the "hand-holding" section)

![top view](fig/g1_linkage_topview.png)

### Why it works this way

- Both wing servos hang upside-down from a shelf near the top of the M3 hull. There the servo bodies stay 31–37 mm (1.2–1.5 in) above the water, even with a flooded compartment or a 10° heel.
- Thin steel rods leave the hull sideways at 44 mm height, well above the waterline. They pass through **grease-packed brass tubes**, the same trick RC boats use for rudders.
- Outside, everything is wet on purpose: the root towers, bellcranks and torque rods don't mind water.
- Equal and opposite ailerons with **one** servo:
    - Hang **both** aileron rods on the **same** arm of the servo horn.
    - When the horn turns, the port rod is pushed outboard while the stbd rod is pulled inboard.
    - One aileron goes up and the other goes down.
- Flaps with one servo:
    - Use a **double** horn, with the port rod on the front arm and the stbd rod on the rear arm.
    - Both rods move outboard together, so both flaps go down together.

![section](../cad/snoopy_1to60/renders/snoopy_1to60_revA_hybrid_servo_bay_section.png)

### Steps

1. **Stuffing tubes.** Cut four 12 mm pieces of 3/2 mm brass tube.
    - Deburr inside.
    - Epoxy one into each Ø3.1 hole in the M3 side bosses (2 per side, at x 466 and 480 mm, z 44 mm).
    - Fill each with marine grease using a syringe.
    - Re-grease every ~5 sessions.
2. **Servos.** Centre both ES08MA II with the transmitter.
    - Fit the horns: the aileron servo gets a **single arm pointing forward** (6 mm hole); the flap servo gets a **double arm** (6 mm holes front and rear).
    - Hang each servo through its shelf cut-out, output shaft **down**, and screw it in with its M2 self-tappers.
3. **Bellcranks.** Each tower holds one 90°-class bellcrank per surface. The aileron bellcrank has **8 mm in / 4 mm out arms, skewed 25°**; that's the differential.
    - Pivot: a 1.5 mm pin through the tower walls.
    - Port and stbd bellcranks are **mirror images**: on each side, rod moving **outboard = aileron UP**.
    - The flap bellcrank is plain: 6/6 mm, 90°.

    ![differential](fig/g3_differential.png)
4. **Vertical rods (1.2 mm wire).** Run each from the bellcrank output arm down to the root horn. Fit a ball link at the bellcrank and a Z-bend at the horn.
5. **Lateral rods.**
    - Make a Z-bend at the bellcrank input (or fit a ball link).
    - Push the straight end through its stuffing tube into the hull, from outside.
    - Clip a clevis onto the servo horn **through the open H4 hatch**. This clevis is the **wing disconnect**: unclip it and the rod slides out with the wing.
6. **Throws (set on the bench with the transmitter).**
    - **Ailerons:** about +20° up / −12° down at ±30° servo.
    - **Flaps:** 0 / 15° (take-off) / 35° (landing) at 0 / 12 / 29° servo.
    - **Elevator:** ±15°.
    - **Rudder:** ±25°.
    - Use end-point adjustment, not big servo travel. Keep the flaps at ≤ 15° until the hull is on the step: water loads are the biggest load on the wing servos.
7. **Free-play check.** Wiggle each surface by hand.
    - The goal is less than ±1° at the aileron with ball links (pin joints alone give about ±2°).
    - If it's sloppy, replace the Z-bends at the bellcranks with ball links.
8. **Elevator and rudder.** Servos go in the fin pockets with the printed blisters over them.
    - The elevator rod runs up the fin in a PTFE guide tube (glue it in with CA every 30 mm) to the elevator horn on the T-tail.
    - Join the two elevators with a U-shaped 1.2 mm wire joiner at the stub so one horn drives both.
    - Rudder: a short rod. Pull-pull with 0.3 mm Kevlar line is an option if you prefer.
9. **Optional silicone boots.** For zero leakage, slip a silicone bellows over each exit spigot and zip-tie it to the rod.

![stuffing tube](fig/g2_stuffing_tube.png)

---

## 6. Film covering

![film](fig/g6_film_steps.png)

1. **Sand and clean.** Sand the foam lightly with 240-grit and vacuum the dust.
2. **Spray.** Mist 3M 77/90 from 40 cm (16 in). It should look like fine dust, not a wet coat. Wait until it's just tacky.
3. **Bottom (3 mil).** Iron from the middle outward, then wrap 10 mm (0.4 in) up around the LE.
4. **Top (1.7 mil).** Overlap the bottom film by 10 mm at the LE. The seam faces aft so the airflow can't lift it.
5. **Iron temperature.** 230–260 °F (110–125 °C). Too hot dents the EPP, so test on scrap first.
6. **Hinges.** The top film runs continuously over the hinge gap; that's the hinge. Add a Blenderm strip underneath, with the surface held fully deflected.
7. **Weigh.** Weigh each panel when it's done. Target ≈ 15.5 g foam + ≈ 4 g film per wing panel.

---

## 7. Join to the printed hull

1. Insert the wing panel's spar stub into the W0h sleeve and the PETG tongue into its socket. Fit the **M2 nylon screw** from below.
2. Through H4 (the servo hatch, behind the battery hatch), clip the two lateral-rod clevises onto the servo horns.
3. Glue each float onto its wing tip with UHU Por plus two Ø2 carbon pins. This joint is permanent.
4. Slide the tailplanes onto the Ø3 joiners in the printed stub and glue them.
5. **Battery.**
    - Snap the **cradle onto the M3 lower rails at detent #9** (its front edge at x = 350 mm). Do this once; it stays in the boat.
    - Do the first battery install with **section 10** (check polarity before anything is powered).
    - The CG should land at **412 mm from the bow tip (46 % MAC)**. Check it on two fingertips under the wing at that point.
    - Allowed range: 371–455 mm. Recommended: 405–421 mm. Do not add ballast: if the CG is off by more than 5 mm, check each pack's real weight first.

---

## 8. Waterproofing checks (do these before the first launch)

0. **No paint.** The printed hull is 1.0 mm LW-PLA, so seal only where it matters:
    - Spigot/collar joints between modules: a thin bead of silicone grease or marine grease on the mating faces.
    - The ledge under each hatch: 1 mm closed-cell tape.
    - Servo-rod stuffing tubes: epoxy plus grease (as in section 5).
    - Any weeping seam you find in the bathtub test: a thin coat of PU varnish or CA on that seam only, about 4 g in total. Skip the rest of the hull.
1. **Bench (dry).**
    - Every hatch gasket compresses all the way round (three hatches: H2, H3 battery, H4 servo); check with a paper strip, which should drag everywhere.
    - The battery hatch has no vent notches. The vent notches on H2 and H4 sit under drip baffles.
    - Grease is visible at both ends of every stuffing tube.
2. **Bathtub test (10 min, nothing powered).**
    - Float the model.
    - Splash the deck with a cup of water and rock it ±10°.
    - Open all three hatches and wipe inside with a dry tissue. **Any wet spot = find and fix it.** The usual suspects are the gasket corners and the stuffing tubes.
3. **Expected heights at rest.**
    - Wing servos ≈ 38 mm above the water.
    - Rod exits ≈ 35 mm.
    - Hatch seams ≈ 65 mm.
    - Deck ≈ 49 mm.
4. **After every session (bilge check).**
    - Open all three hatches.
    - Tip the model nose-down, then tail-down, over a towel.
    - Sponge out any water.
    - Leave the hatches open to dry.
    - Keep a 1 g silica-gel sachet in M3.
5. **Fly-by-wire wing plugs aren't used in this build.** Sealed in-wing servos with waterproof root connectors stay a possible walk-phase upgrade.

---



## 8a. Print settings (Ender 3 V3 SE, Cura 5.13 — verify on your spool)

The frozen h3 parts use two materials. Start from these profiles; check the first-layer and a 20 mm cube first.

**LW-PLA (hull modules M1–M5, W0h stub, T0 fin, all hatch lids)**

- 0.20 mm layer, 0.40–0.42 mm line width, **2 walls** (that is the 0.8 mm upper skin), 5 % gyroid or 0 % infill in open skins, 5 top/bottom on the lids.
- Outlet 240–250 °C, bed 55–60 °C, fan 0–20 %, flow often 60–70 % if the filament is foaming — **follow the spool card**.
- Speed 30–40 mm/s. Brim 5 mm.
- **Lids:** rotate X 180° so the outer skin sits on the bed and the ribs point up. No supports.
- Hull modules: print keel-down (as-modelled, min-Z on the bed). Supports only where the slicer flags a real overhang (joint spigots, some bosses).
- Pick the finished hull up at the joints, coamings or wing, not by pinching the 0.8 mm deck.

**PETG (BAT_shoe, BAT_cradle, cam bars and knobs, all other sleds, both root fittings / towers)**

- 0.20 mm layer, 0.42 mm line width, **3 walls**, 20 % gyroid, 5 top/bottom.
- Outlet 245 °C, bed 80 °C, fan 40 % after layer 3, 50 mm/s (outer wall 25 mm/s). **Verify** for your PETG.
- **Shoe:** plate on the bed; supports under the XT90 tongue; see `cad/snoopy_1to60/NEXT_STEPS.md` for the first-print settings, including the 0.3 mm detent nubs.
- **Root fittings:** print as-modelled with supports. Check the thin tower walls in the preview (you want at least 2 solid walls).

The first print and the first laser job are written up in `cad/snoopy_1to60/NEXT_STEPS.md`.


## 9. Key numbers

| | Value |
|---|---|
| All-up mass | ≈ 841 g crawl / 893 g with the walk/run kit |
| Wing loading | 99 g/dm² (32 oz/ft²); the 85–95 g/dm² target isn't met, see the README ledger |
| CG | 412 mm = 46 % MAC; allowed 371–455 mm |
| Static margin (out of ground effect) | 38 % MAC |
| Irodov height stability | stable |
| Stall in ground effect | 12.2 m/s (27.2 mph) |
| Cruise | 15.5 m/s (35 mph) |
| T/W | 1.09 full fans, 0.89 baseline |
| Endurance (cruise, 80 % usable) | ≈ 16 min on a 3S 1000 mAh pack; plan flights of about 10 min |
| Packs for a session | 3 for 30–40 min, 4–5 for 1 h or more |

Prices, ratings and all A-grade numbers need checking before you buy or build.

---

## 10. Battery quick-swap (do this between flights, powered off)

![swap](fig/g7_battery_swap.png)

![section](../cad/snoopy_1to60/renders/snoopy_1to60_revA_hybrid_h3_battery_swap_section.png)

**First install (once per boat).**

1. Print the cradle, shoe, 2 cam bars and 2 cam knobs in PETG (shoe: supports under the forward tongue).
2. Glue each cam bar to a knob shaft with one drop of CA, after pushing the shaft through the lid hole from above. The bar must sit under the lid, parallel to the knob's pointer ridge.
3. Push the XT90 **socket** into the cradle's floating cage (it should rattle about 1 mm). Run its 12 AWG leads forward to the PAB.
4. Solder an XT90 **plug** to the pack lead, and press it into the shoe's tongue pocket (CA on the plug flange).
5. **Check polarity with a multimeter on the socket before connecting anything.** Red must be + on both halves. Fit the pack to the shoe with 2 Velcro straps through the notches.
6. Check that the shoe presses down until its plate lies flat on the cradle plate. The plug then sits 9 mm inside the socket.

**Every swap (about 16 s, target under 30 s).**

1. Power off. Turn **both knobs a quarter turn** (pointer along the boat = unlocked).
2. Lift the lid straight up.
3. **Pinch the tab on the shoe and pull straight up.** It needs a firm pull of 34–64 N (3.5–6.5 kgf, XT90 datasheet class, verify). The shoe comes out with the pack and the plug. The socket stays in the cradle.
4. Drop in the charged shoe: the tongue with the plug goes **forward**, and the chamfered corner goes to the **rear right**. It only fits one way round.
5. **Press down on the tab until it clicks** (the plate sits flat on the cradle).
6. Put the lid on and turn both knobs a quarter turn back (pointer **across** the boat = locked).

**Rules.**

- Never swap with the model powered. Never plug in a pack that is warm, swollen or below 3.3 V per cell.
- Look at the contacts every session. Replace the XT90 pair after about 100 matings, or earlier if it plugs in loosely or feels warm after a flight.
- Why there are no magnets in the lid: the GPS compass would pick them up. The GPS sits under the separate servo hatch H4.
- Weigh each new pack and compare with 98 g. The pack sits almost exactly at the CG, so a heavier pack barely moves the CG; it just adds wing loading (10 g ≈ 1.2 g/dm²).
