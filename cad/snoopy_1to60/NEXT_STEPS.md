# Project Snoopy Rev A (h3, frozen) — first print, first laser job, order list

Nothing in this file is an approval to buy. Prices and vendor stock are marked **verify**. Shop items (Mac mini, GPU rig) are listed only as a pointer so they can be merged into the cross-project to-do; they are not Snoopy-blocking.

Date: 2026-12-04 (America/New_York). Design: Rev A hybrid h3, 840.9 g crawl.

---

## A. Single best first print

**Part:** battery quick-swap **shoe**
**File:** `cad/snoopy_1to60/exports_hybrid_h3/stl/snoopy_1to60_revA_hybrid_h3_BAT_shoe.stl`
(also the matching STEP in `exports_hybrid_h3/step/`)

This is the smallest part that proves the approved swap: keyed drop-in, XT90 tongue, detent nubs, pinch tab. It unblocks a dry swap test as soon as you also print the cradle, two cams and the H3 lid (those can be the second plate).

**Printer:** Ender 3 V3 SE, 0.4 mm hotend, **Cura 5.13** (settings are a starting point — **verify** on a 20 mm calibration cube of the same spool).

| Setting | Value |
|---|---|
| Material | **PETG** (e.g. a dry spool you already trust) |
| Orientation | **Plate on the bed** (the large flat 90 × 36 mm face). The two 0.9 mm detent nubs stick ~0.3 mm below the plate: use Cura “Select face to lay flat” on the plate so the nubs flatten into the first layer, or add a 0.4 mm raft. |
| Layer height | 0.20 mm |
| Line width | 0.42 mm |
| Wall line count | 3 |
| Infill | 20 % gyroid |
| Top/bottom | 5 layers |
| Outlet / bed | 245 °C / 80 °C (**verify** for your PETG; 240–250 / 70–85 is the usual band) |
| Cooling | 40 % fan after layer 3 |
| Print speed | 50 mm/s; outer wall 25 mm/s |
| Retraction | Cura PETG default for the Ender 3 V3 SE (often ~0.8 mm at 35 mm/s — verify, PETG strings) |
| Supports | **On**, Normal, touching buildplate, 45°, support interface on. They must reach under the forward **XT90 tongue** (a 90° overhang) and any side lips. |
| Adhesion | 5 mm brim |
| Estimated mass | ≈ 8 g including brim and supports (the solid part is 7.4 g; **verify** in Cura’s preview) |
| Estimated time | ≈ 1 h 15 min (**verify** in Cura) |

After it prints: snip the supports, check the tongue is square, and dry-fit an XT90 plug in the tongue pocket. The next prints on the same settings are `BAT_cradle`, `BAT_cam_bar_*`, `BAT_cam_knob_*` (PETG), then `M3_H3_batt_hatch_lid` in **LW-PLA**, rotated **X = 180°** (outer skin on the bed, ribs up, no supports).

---

## B. First laser job (Creality Falcon, 3 mm ply or MDF)

**File (cut this sheet first):**
`laser_snoopy_hybrid/snoopy_1to60_revA_hybrid_S1_wing_hotwire_templates_spar_jig.svg`
(or the `.dxf` if you prefer). Preview: `..._S1_..._preview.png`.

S1 holds the wing **root** and **tip** hot-wire templates, the spar-stop plate, the spar-notch jig, and a **fit coupon**. Cut the coupon first, on a scrap of the same 3 mm ply, and measure the kerf before you commit the rest of the sheet.

**Starting cut settings for 3 mm birch ply / MDF on a Creality Falcon — all verify (do a 20 mm square first):**

| Setting | Starting point (verify) |
|---|---|
| Power | 100 % |
| Speed | 150–250 mm/min (start at 200 mm/min) |
| Passes | 2–3, with medium air assist |
| Focus | On the top surface; re-check after the first pass |
| Kerf assumption in the file | 0.15 mm. If your measured kerf is different, regenerate: `python laser_snoopy_hybrid/make_hotwire_templates.py --kerf <yours>` |
| Bed | Sheet ≤ 380 × 380 mm (Falcon 400 × 415 mm with margin) |

**Safety:** wavelength-rated glasses, vent outdoors. **Never cut EPP, film or PVC on the laser.** The laser is only for these plywood/MDF templates.

If the coupon hole is tight, increase kerf slightly and recut the coupon only. Then cut the rest of S1. S2 (tail and float templates) is the second laser job, same settings.

---

## C. Consolidated Rev A order list (do not buy yet)

Prices are rough USD, **verify** each one and the stock before anything is ordered. Group A is what you need to start the first print, the first laser job, and a battery-fit test. Group B is the rest of the crawl airframe. Group C is walk/run and can wait.

### Group A — needed for the first test (print, laser coupon, pack fit)

| Qty | Item | Vendor (verify) | Notes |
| --- | --- | --- | --- |
| 1 spool | PETG 1.75 mm, ~1 kg (if you don't already have a dry spool) | Amazon / MatterHackers / Polymaker | First print (shoe, cradle, cams) |
| 1 spool | LW-PLA 1.75 mm, foaming (ColorFabb LW-PLA or equivalent) | ColorFabb / printed solid suppliers | Hull, lids, fin. Flow often 60–70 % at 240–250 °C — **verify** the spool card |
| 2–3 | 3 mm birch plywood or MDF sheets, ≤ 380 × 380 mm | Hardware store / hobby shop | S1 and S2 laser templates |
| 3 | 3S 1000 mAh LiPo, ~62 × 29 × 28 mm, ~100 g, e.g. CNHL MiniStar 3S 1000 mAh 100C | ChinaHobbyLine / hobby shops | Weigh each pack. Listings disagree (98 g vs 128.7 g shipping). Shoe takes ±2 mm. Re-terminate with XT90 |
| 4–6 | Amass XT90 pairs (one plug per pack, one socket in the cradle) | Hobby shops / Amass sellers | 45 A continuous. XT90S anti-spark optional. ~100 mating cycles |
| 1 | LiPo balance charger + LiPo safe bag (if you don't have them) | Hobby shop | 1C charge of 1000 mAh ≈ 50 min |
| 6–10 | Velcro straps 8 mm × 140 mm (2 per pack) | Hobby shop / McMaster | Hold the pack on the shoe |

**Group A subtotal (if you already have PETG, a charger and a bag): about n/a–120. If you need filament + charger too: about n/a–230. Verify. Do not buy yet.**

### Group B — later, for the crawl airframe and first flights

| Qty | Item | Vendor (verify) | Notes |
| --- | --- | --- | --- |
| 1 | **EPP 20 g/L (1.3 pcf) block or plank**, ≥ 45 mm thick, ~600 × 1000 mm (or a 150 mm / 6 in ARPLANK slice) | JSP ARPRO / ARPLANK Direct (1.3 pcf planks); Vortex-RC 20 kg/m³ 1000×600 mm blocks (often out of stock). US hobby shops (ReadyMadeRC STRIX) are typically **30 g/L only** — fallback, +13 g | Weigh it. Slice 5 mm elevators/rudder from the same plank. If only 30 g/L is practical, say so |
| 5 m | Nichrome wire 0.4 mm (≈26 AWG), Ni80 | McMaster / Amazon | ~8.7 Ω/m |
| 1 | Bench PSU 0–30 V / 0–5 A with current limit (if you don't have one) | Amazon / electronics | Constant-current for the hot wire |
| 1 | DIY or commercial hot-wire bow | Hardware | See build guide §3 |
| 1 m | Carbon tube 6/4 mm | Rock West / hobby shop | 2 × 194 mm spars |
| 1 m | Carbon tube 3/2 mm | same | 2 × 108 mm flap torque tubes |
| 1 m | Carbon strip 1 × 3 mm | same | Bottom spar caps |
| 0.5 m + 0.5 m | Carbon rod 3 mm and 2 mm | same | Tail joiners, float pins |
| 1 m each | Music wire 1.5 mm and 1.2 mm | hobby shop | Aileron rods, pushrods |
| 300 mm | Brass tube 3.0/2.0 mm | McMaster / hobby | 4 stuffing tubes + bushings |
| 0.5 m | PTFE tube 2/1 mm | hobby | Fin guides |
| — | Micro ball links ×4, clevises ×4, horns ×6 | Du-Bro / hobby |  |
| 1 | Waterproof marine grease | hardware / marine |  |
| 1 each | Laminating film 3 mil (bottom) and 1.7 mil (top), ~27 in × 3 ft | hobby / office supply |  |
| 1 | Covering iron + sock | hobby | 230–260 °F starting point |
| 1 | 3M Super 77 or 90 | hardware | Test on scrap EPP |
| 1 | UHU Por | hobby | EPP joints |
| 1 | Foam-safe CA + kicker | hobby |  |
| 1 | 5-minute epoxy | hardware |  |
| 1 | Hinge tape (Blenderm-class) | hobby / pharmacy |  |
| 1 | 1 mm closed-cell foam tape, 6 mm wide | hardware | Hatch gaskets |
| 2 | EMAX ES08MA II metal-gear servos | EMAX / hobby | Wing (aileron + flap) |
| 3 | EMAX ES9051 (or the same 5 g class) | EMAX / hobby | Elevator, rudder, outlet (confirm you don't already have them) |
| 1 set | XT90 already in Group A; plus 12 AWG silicone, 3.5 mm gold bullets ×3 pairs, 5 V 5 A UBEC | hobby | Electrical fixes |
| — | M2 nylon screws ×2, M2 heat-set inserts and screws, 1 g silica-gel sachets | McMaster / hobby |  |
| 1 | XFly Galaxy X4 40 mm EDF (1413-5000Kv) | XFly / hobby | Bow fan |
| 1 | Himax CR2805-1430 contra + APC 6x4E/EP pair | Himax / APC | Tail. Mounting-hole pattern still a placeholder — drill to suit |
| 1 | ARK 4IN1 ESC + ARK FPV FC + ARK PAB + SAM GPS MINI + CANnode | ARK Electronics | Reserved M2/M4 layout already in the CAD |
| 1 | ELRS receiver RP1 + T-antenna + a handheld ELRS transmitter (if you don't have one) | RadioMaster / ELRS vendors | Manual override |
| 1 | RunCam Thumb Pro 4K (or Caddx Peanut class) | RunCam | SD recording (crawl) |

**Group B is the bulk of the build. Do not order it as one cart until Group A and the first print/laser coupon have been checked. Verify every price.**

### Group C — later (walk / run only)

| Qty | Item | Vendor | Notes |
| --- | --- | --- | --- |
| 1 | DJI O4 Air Unit Pro + antennas (or Walksnail) | DJI | Walk: digital FPV. Mass already in the run config |
| 1 | Meshtastic node (RAK19003 + RAK4631) + 915 MHz antenna | RAKwireless | Walk: mission commands |
| — | GPU-rig / Mac mini work | — | Not a Snoopy purchase. See the pointer below |

---

## Pointers for the cross-project to-do (not Snoopy-blocking)

These are already open on the shop side. They are here only so they can be merged; they are not required to start the shoe print or the S1 coupon.

- **Mac mini (32 GB):** sign in to Dyad Studio and add Light AI when you're ready (pending from earlier).
- **GPU rig:** still waiting on a header photo before that work can proceed.
- **Falcon laser:** first Snoopy job is section B above (kerf coupon, then S1).
- **Ordering parts:** section C; check with the owner before any purchase.

---

## Open physical checks (after the first print and first laser job)

1. Weigh each 3S 1000 pack and write the mass on the pack.
2. Dry-fit the shoe in the cradle, time a swap, and feel the XT90 insertion force (datasheet class 34–64 N — verify).
3. Splash-test the cam lid (bathtub, 10 min, tissue inside).
4. Press/drop a 0.8 mm LW-PLA lid or wall coupon before printing all five hull modules.
