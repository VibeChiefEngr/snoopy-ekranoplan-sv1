# Orlyonok 1:30 (A-90) rev 2.1 - manufacturing plan

*Prepared 2026-12-03 (America/New_York) for the owner. Nothing has been bought. Prices marked EST are my estimates with no listing seen; prices marked SEEN come from a listing recorded in `cad/bom/hardware_bom_rev2.csv`, `twin-julia/data/parts.csv`, or looked up while writing this plan, and none was re-checked at checkout. McMaster-Carr, Home Depot and DigiKey block automated page checks, so their part numbers come from catalog search results and are not live-verified.*

**Design basis (rev 2.1):** core mass 3161 g, CG 843.6 mm from the bow = 0.520 MAC (236 mm aft of the wing-root leading edge at x = 608 mm; MAC 327.2 mm), allowable CG 801-921 mm (0.39-0.76 MAC), no ballast needed, twin endurance 25.8 min on 3300 mAh. Crawl tier 3192 g, walk 3299 g. Two things in `cad/README.md` section 6 and 4 are stale and are superseded here: the battery is in the seg-3 cradle under hatch 1 in a sealed bag (not in a seg-5 bay), and the CG is 0.52 MAC (not 0.45); the hull has 8 segments (not 9) and one sealed electronics tub.

## 0. Money and phases at a glance

Each phase is funded from fidget-toy shop income and unlocks the next; stop at any gate that fails. Items he likely owns are listed in the tables but left out of the totals: Ender-3 V3, Falcon laser, PETG/PLA filament stock, calipers and hand tools. A LiPo charger is flagged *ask* and is also left out of the totals (about n/a if you have none).

| Phase | What it buys | Phase total | Cumulative | Of which SEEN / EST |
|---|---|---|---|---|
| 0 | Laser and print tests (tuning, no risk) | **n/a** | n/a | n/a / n/a |
| 1 | Airframe structure: wood, carbon, filament, hardware, sealing | **n/a** | n/a | n/a / n/a |
| 2 | Crawl-tier propulsion, power, avionics (2A wheel runs n/a; 2B pond runs n/a) | **n/a** | n/a | n/a / n/a |
| 3 | Walk and run sensors and cameras (walk n/a; run n/a) | **n/a** | n/a | n/a / n/a |

**First five purchases (all Phase 0, n/a total):**

1. PolyLite LW-PLA 1 kg spool #1, n/a (Polymaker shop). It was SOLD OUT when checked on 2026-12-03, so look at stock first; it is the long-lead item and everything else in Phase 0 can start without it.
2. M3 brass heat-set inserts, 100 pack, McMaster 94180A331, n/a.
3. M3 heat-set install tip, McMaster 92160A315, about n/a EST (skip if he owns a tip).
4. Two test sheets of 4 in x 36 in balsa, 1/16 in and 3/32 in, about n/a EST (hobby shop; reason in the table).
5. McMaster 9679K12 O-ring cord (n/a), McMaster 91292A112 M3x8 screws (n/a) and Home Depot silicone grease (n/a): about n/a EST.

## 1. Materials

### 1.1 Printed parts (grams from `cad_out_rev2/mass_estimate.json`)

| Material | Flight parts | Notes |
|---|---|---|
| LW-PLA (foamed, 0.62 g/cm3) | 802 g | Hull 8 segments 622 g, floats 84 g, hatches, belly pans, fillets and pylon 97 g. Buy 2 kg of spool (about 1.1-1.3 kg consumed with supports, purge, one or two failed parts). |
| PETG | 300 g | Electronics tub + lid 132 g, tail nacelle 87 g, EDF bulkhead 20 g, outlets 25 g, cradle 22 g, glazing, wand parts. One 1 kg spool. |
| PETG, removable gear kit | 100 g printed (+ 26 g COTS wheels and axle = 126 g kit) | Pavement test kit only; fly without it on water. |
| PLA | 0 g | Not needed. Hull in PLA would be about 1.7 kg. |
| TPU | 0 g | None in this design. |

### 1.2 Wood (rev 2 rib sets: `cad/laser/ribsets_rev2/`, `sheets.json`, `rib_table.csv`)

| Item | Sheets/length | Where used |
|---|---|---|
| Balsa 3/32 in (2.4 mm), cut into 300 x 101.6 mm strips | 11 strips = **4 sheets** of 4 in x 36 in (3 strips each) | 44 ribs on 11 laser sheets; all rib sets |
| Balsa 1/16 in (1.6 mm) | 2 strips for 38 ribs on 2 laser sheets; **6 sheets** total stock | 1/16 in ribs plus D-box, TE and shear-web sheeting |
| Lite ply 3 mm | **2** sheets 300 x 300 | 14 ply ribs (C3, W1 root ribs, tip ribs) on 2 laser sheets |
| Balsa 1/8 in x 4 in x 36 in | 1 | spare/sheeting |
| Balsa 3/8 x 1 in LE stock | 2 x 36 in | leading edges |
| Balsa 3/8 in square | 1 x 36 in | trailing edge/fin |
| Spruce or basswood 1/4 in square | 3 x 36 in | spar caps |
| Spruce or basswood 1/8 in square | 2 x 36 in | rear spar, caps |
| Basswood 1/8 x 3/8 in | 2 x 36 in | spar/cap strips |

Wood masses with 10 % glue: wing center 127.7 g, each outer panel 95.9 g, tailplane 49.5 g, fin 37.4 g.

### 1.3 Carbon, film, adhesives, hardware

- **Carbon:** tube 10 x 8 mm x 1 m (wing sleeves), tube 8 x 6 mm x 1 m (joiner), rod 4 mm x 0.5 m (panel pins), rod 5 mm x 0.25 m (dowels), rod 1/8 in x 24 in (wand). McMaster/Grainger sell only inch tube, hence the metric Rock West set (reason in the order table).
- **Covering:** Oralight/Oracover 2 m roll, 45 g/m2 (wing 31 g, tail 12 g, fin 5 g; 1.09 m2 wetted).
- **Glue/sealing:** Titebond II (ribs), thin/medium CA + accelerator (hinges, tack), 30 min epoxy (carbon, ply), marine epoxy (fins, bosses, bag-neck seal), silicone grease (O-ring, glands), liquid electrical tape (servo leads, pitot barb), potting epoxy (wand sensor), conformal coat (flap servos, CANnode).
- **Hardware:** 71 M3 heat-set inserts and 75 M3 stainless screws (mass model), 17 M3x8 on the tub lid, 430 mm of 2 mm Buna-N O-ring cord, 4 PG9 and 3 PG7 glands, 1 M12 vent, nylon M3 bolts for the wing/fin/floats, T-nuts and blind nuts, 8 magnets 6x3 mm, about 30 CA hinges, 1 wand spring pair, 2 diametric magnets.
- **Servos (CAD plan, supersedes parts.csv):** 4 Savox SV-1250MGP (2 elevators, 2 flaps, with boots + conformal coat), 4 Savox SW-0250MGP waterproof (2 ailerons, 2 outlets), 1 KST X10 (rudder). `parts.csv` still lists 2 SV-1250MGP + 7 X10; it is stale.

## 2. Order list by phase

Sourcing: McMaster-Carr, DigiKey, Grainger and Home Depot first. A hobby/RC vendor appears only where the item is RC-specific, with the reason on its row. The full table with URLs is `order_list.csv` (same lines, same numbering). The running total counts only rows in the total (not the *likely owned* rows). Within each phase the rows run cheapest first.

### Phase 0: tests (n/a)
| # | Item | Qty | Vendor | Part no. | Unit | Ext | Running | Link | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.01 | O-ring cord, Buna-N 70A, 2 mm, 3 ft length | 1 ea | McMaster-Carr | 9679K12 | n/a | n/a | n/a | [link](https://www.mcmaster.com/9679K12/) | n/a seen earlier; bay lid seal fit test + the real 430 mm seal (3 ft = 914 mm is enough for 2 tries) |
| 0.02 | Silicone O-ring grease 0.5 oz | 1 ea | Home Depot | Danco 88693 (verify) | n/a | n/a | n/a | [link](https://www.homedepot.com/s/silicone%20faucet%20grease) |  |
| 0.03 | Balsa 1/16 in x 4 in x 36 in (laser test T1, wing rib tests) | 1 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a | [link](https://www.balsausa.com/) | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest). Falcon T1 comb 1.40-1.80 mm; counts toward the Phase 1 stock list (1 of 6) |
| 0.04 | Balsa 3/32 in x 4 in x 36 in (laser tests T2-T4) | 1 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a | [link](https://www.balsausa.com/) | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest). T2 comb, T3 root rib 2-piece, T4 root rib 1-piece (3 strips of 300 mm per sheet); counts as 1 of 4 sheets of the Phase 1 stock list |
| 0.05 | Socket head screw 18-8 SS, M3 x 8 mm (pk of 100) | 1 pk | McMaster-Carr | 91292A112 | n/a | n/a | n/a | [link](https://www.mcmaster.com/91292A112/) | Lid screws and test coupon pull tests |
| 0.06 | Soldering install tip for M3 heat-set inserts | 1 ea | McMaster-Carr | 92160A315 | n/a | n/a | n/a | [link](https://www.mcmaster.com/92160A315/) | Any 60 W iron with an M3 insert tip works; skip if you already own one |
| 0.07 | Heat-set insert M3 x 0.5, brass, tapered (pk of 100) | 1 pk | McMaster-Carr | 94180A331 | n/a | n/a | n/a | [link](https://www.mcmaster.com/94180A331/) | Price from MRO Supply listing (McMaster blocks bots). 71 needed, 100 pack covers it plus misses |
| 0.08 | PolyLite LW-PLA 1 kg spool #1 (print tuning + hull_seg1) | 1 spool | Polymaker shop | PolyLite LW-PLA | n/a | n/a | n/a | [link](https://shop.polymaker.com/products/polylite-lw-pla) | RC/hobby-specific: foaming filament has no McMaster/HD equivalent. Needed to hit the 0.62 g/cm3 mass model. Listed n/a but SOLD OUT when checked 2026-12-03: check stock or use ColorFabb LW-PLA / eSUN ePLA-LW as a substitute (re-tune density) |

### Phase 1: airframe structure (n/a)
| # | Item | Qty | Vendor | Part no. | Unit | Ext | Running | Link | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.01 | Balsa 3/8 in sq x 36 in | 1 ea | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a |  | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest) |
| 1.02 | Breathable ePTFE vent M12x1.5 IP68 | 1 ea | DigiKey | VENT-PS1NBK-N8001 (Amphenol LTW) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=VENT-PS1NBK-N8001) | DigiKey highlight table, 17,642 in stock |
| 1.03 | Spruce or basswood 1/8 in sq x 36 in | 2 ea | Home Depot (Midwest hobby wood) else hobby shop |  | n/a | n/a | n/a | [link](https://www.homedepot.com/s/basswood%20strip) | Availability at HD not verified |
| 1.04 | Locknut for PG7/PG9 (Lapp SKINTOP GMP-GL) | 7 ea | DigiKey | (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=SKINTOP%20GMP-GL) | Inside tub wall |
| 1.05 | Basswood 1/8 x 3/8 x 36 in | 2 ea | Home Depot (Midwest hobby wood) else hobby shop |  | n/a | n/a | n/a | [link](https://www.homedepot.com/s/basswood%20strip) | Availability at HD not verified |
| 1.06 | Music wire 1/8 in x 36 in (main gear axle) | 1 ea | Home Depot | K&S 1/8 in music wire | n/a | n/a | n/a | [link](https://www.homedepot.com/s/k%26s%20music%20wire) | McMaster alt: 1/8 in drill rod. CAD axle is 3 mm -> bore for 1/8 in |
| 1.07 | Rigid PVC tube 1/2 in OD x 3/8 in ID, 1 ft (fin wiring conduit) | 1 ft | McMaster-Carr | (rigid PVC tubing table) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/pvc-tubing/) | CAD wants 12x10 mm; HD clear vinyl tube alt |
| 1.08 | Aliphatic wood glue (Titebond II) 8 oz | 1 ea | Home Depot | Titebond II | n/a | n/a | n/a | [link](https://www.homedepot.com/s/titebond%20ii) | Rib/spar assembly (ribs are wood) |
| 1.09 | T-pins / straight pins, 100 | 1 pk | Home Depot / Walmart / hobby |  | n/a | n/a | n/a |  |  |
| 1.10 | Cable gland PG7 nylon IP68, Lapp SKINTOP S1107 | 3 ea | DigiKey | 2181-S1107-ND | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/detail/lapp/S1107/11200248) | In stock per DigiKey page found via search; unit price not captured |
| 1.11 | Torsion spring, music wire, 90 deg, ~6 mm OD (light) | 2 ea | McMaster-Carr | (9271K series - choose) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/torsion-springs/) | Wand down-bias 10-20 gf at the tip |
| 1.12 | Dowel pin 3 mm SS x 16 mm | 4 ea | McMaster-Carr | (91585A series - verify) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/dowel-pins/) | Wand hub axle, nose fork pivot |
| 1.13 | Hook-and-loop strap 1 in x 12 in | 1 ea | McMaster-Carr | (hook-and-loop straps table) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/hook-and-loop-straps/) | Pack hold-down |
| 1.14 | Adhesive-lined 3:1 heat-shrink 19 mm x 150 mm | 1 ea | DigiKey | HST-A-191-BK-4-SR31 (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=HST-A-191-BK-4-SR31) | Lead exit sleeve through the bag neck |
| 1.15 | CA hinges ~30 | 1 pk | Du-Bro / Great Planes CA hinges |  | n/a | n/a | n/a | [link](https://www.dubro.com/) | RC/hobby-specific: no McMaster/HD equivalent. Flaps, elevators, ailerons, rudder |
| 1.16 | Wheel collars 1/8 in | 4 ea | Du-Bro | 138 | n/a | n/a | n/a | [link](https://www.dubro.com/) | RC/hobby-specific: McMaster/HD collars are steel and heavier |
| 1.17 | Closed-cell foam tape 1/8 in | 1 ea | Home Depot | Frost King / 3M weatherstrip foam | n/a | n/a | n/a | [link](https://www.homedepot.com/s/closed%20cell%20foam%20tape) | Pad between bag and cradle |
| 1.18 | Balsa 1/8 in x 4 in x 36 in | 1 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a | [link](https://www.balsausa.com/) | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest). Spare/sheeting |
| 1.19 | Multi-hole seal inserts for PG9 (2/3/6 holes) | 3 ea | DigiKey | (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=SKINTOP%20sealing%20insert) | Battery pigtail, EDF phases, ESC leads |
| 1.20 | Neodymium disc magnets 6 x 3 mm (pk) | 1 pk | Home Depot | Master Magnetics neodymium discs | n/a | n/a | n/a | [link](https://www.homedepot.com/s/neodymium%20magnet%20disc) | Wand fold-back detent, hatch tethers (8 needed) |
| 1.21 | Liquid electrical tape | 1 ea | Home Depot | Gardner Bender LTB-400 | n/a | n/a | n/a | [link](https://www.homedepot.com/s/liquid%20electrical%20tape) |  |
| 1.22 | Cable gland PG9 nylon IP68, Lapp SKINTOP S1109 | 4 ea | DigiKey | 2181-S1109-ND (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=Lapp%20S1109) | PN by series; PG7 sibling confirmed |
| 1.23 | Sandpaper 220/320 grit assortment + sanding block | 1 set | Home Depot |  | n/a | n/a | n/a | [link](https://www.homedepot.com/s/sandpaper) |  |
| 1.24 | Spruce or basswood 1/4 in sq x 36 in | 3 ea | Home Depot (Midwest hobby wood) else hobby shop |  | n/a | n/a | n/a | [link](https://www.homedepot.com/s/basswood%20strip) | Spars; availability at HD not verified |
| 1.25 | Carbon fiber rod 1/8 in x 24 in (wand rod) | 1 ea | McMaster-Carr | (1/8 in row of 2153T table - verify) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/carbon-fiber-rod-stock/) | 3/32 in x 24 in = 2153T14 confirmed; pick the 1/8 in row |
| 1.26 | Socket head screw 18-8 SS, M3 x 12 mm (pk of 100) | 1 pk | McMaster-Carr | 91292A114 (confirm 12 mm) | n/a | n/a | n/a | [link](https://www.mcmaster.com/91292A114/) | Hull segment joints, gear yoke, nacelle firewall. README rev 1 says M3x10 for joints: check the printed insert depth and use whichever length leaves 2 threads of margin |
| 1.27 | M3 T-nuts and blind (rivet) nuts, assorted | 1 set | McMaster-Carr | (T-nuts / blind nuts - choose M3) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/blind-nuts/) | Wing and fin bolt anchors. Not in hardware_bom_rev2.csv |
| 1.28 | 30-min epoxy (carbon-to-ply, joiner sockets) | 1 ea | Home Depot | Loctite / Gorilla 2-part epoxy | n/a | n/a | n/a | [link](https://www.homedepot.com/s/epoxy) |  |
| 1.29 | Foam insulation board 2x4 ft x 1/2 in (pin building board) | 1 ea | Home Depot |  | n/a | n/a | n/a | [link](https://www.homedepot.com/s/foam%20board) | Cover with wax paper |
| 1.30 | Balsa 3/8 in x 1 in x 36 in leading-edge stock | 2 ea | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a |  | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest) |
| 1.31 | Marine epoxy, 2-part (structural bond) | 1 ea | Home Depot | J-B Weld MarineWeld 8272 | n/a | n/a | n/a | [link](https://www.homedepot.com/s/jb%20weld%20marineweld) | Fins/bosses to hull, intake channels |
| 1.32 | Du-Bro 1.5 in treaded lite wheels (pair) | 1 pk | Du-Bro | 150TL | n/a | n/a | n/a | [link](https://www.dubro.com/) | RC/hobby-specific: same reason as hw23. Nose wheel |
| 1.33 | Nylon M3 bolts assortment (M3x25 x4, M3x60 x2, M3x10 x4, M3x16 x4) | 1 set | McMaster-Carr | (nylon M3 screws - choose lengths) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/nylon-screws/) | Wing/tail/fin sacrificial bolts. Not in hardware_bom_rev2.csv: added here from README section 5 |
| 1.34 | PE heat-seal bags 6x8 in (pk 50) - sealed LiPo bag | 1 pk | McMaster-Carr | 4895T2 | n/a | n/a | n/a | [link](https://www.mcmaster.com/4895T2/) | PN and size confirmed; price not captured. Replaces the battery tub (rev 2.1) |
| 1.35 | Carbon fiber rod 5/32 in and 3/16 in x 24 in (panel pins 4 mm / dowel 5 mm) | 1 set | McMaster-Carr | (2153T series - verify) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/carbon-fiber-rod-stock/) | Inch sizes: ream bores to suit. Metric 4 mm/5 mm rod from Rock West is the CAD-exact fallback |
| 1.36 | CA glue thin + medium + accelerator set | 1 set | Home Depot | Loctite/Gorilla CA (or hobby Zap-A-Gap) | n/a | n/a | n/a | [link](https://www.homedepot.com/s/super%20glue) | Hinges, ply/balsa tacking. Hobby CA (Zap/Pacer) is nicer but not required |
| 1.37 | Lite ply 3 mm (1/8 in) 12 x 12 in | 2 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a |  | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest); lite poplar/birch ply is ~half the weight of Home Depot sheathing ply. Ply ribs sheets 1-2 (300x300) |
| 1.38 | Du-Bro 2 in treaded lite wheels (pair) | 1 pk | Du-Bro via HobbyTown | 200TL | n/a | n/a | n/a | [link](https://www.hobbytown.com/dubro-2-treaded-lite-wheels-2-dub200tl/p29284) | RC/hobby-specific: McMaster/HD wheels and casters are 3-5x heavier. Main gear |
| 1.39 | UHMW tape 0.010 in adhesive back | 1 roll | McMaster-Carr | (76445A series - verify) | n/a | n/a | n/a | [link](https://www.mcmaster.com/products/uhmw-tape/) | Wand skid and float skids |
| 1.40 | Balsa 3/32 in x 4 in x 36 in (remaining sheets of 4 total) | 3 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a | [link](https://www.balsausa.com/) | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest). 11 rib strips of 300 mm need 4 sheets (3 strips/sheet) - 1 bought in Phase 0 |
| 1.41 | PETG 1 kg spool (tubs, nacelle, gear kit: 300 g + 126 g) *(likely owned, not in total)* | 1 spool | (likely in stock at home) |  | n/a | n/a | - |  | Excluded from totals: the owner likely owns PETG stock |
| 1.42 | Covering film 2 m roll (Oralight / Oracover) | 1 roll | Hobby shop (Oracover/Oralight) |  | n/a | n/a | n/a |  | RC/hobby-specific: no McMaster/HD equivalent; ~1.09 m2 wetted, 2 m roll covers with waste. Film 45 g/m2 (wing 31, tail 12, fin 5 g) |
| 1.43 | Balsa 1/16 in x 4 in x 36 in (remaining sheets of 6 total) | 5 sheet | Hobby shop / Balsa USA / Sig-Midwest (4 in wide sheet) |  | n/a | n/a | n/a | [link](https://www.balsausa.com/) | HD/McMaster do not stock 4 in x 36 in balsa and 3 mm lite ply in the needed sizes (Home Depot hobby balsa is 3 in wide, so the 101.6 mm rib strips would not nest). 2 strips for 1/16 ribs + sheeting; 1 bought in Phase 0 |
| 1.44 | PolyLite LW-PLA 1 kg spool #2 | 1 spool | Polymaker shop | PolyLite LW-PLA | n/a | n/a | n/a | [link](https://shop.polymaker.com/products/polylite-lw-pla) | RC/hobby-specific: foaming filament. ~802 g of flight parts + supports/purge/failures needs ~1.1-1.3 kg; sold out when checked, see Phase 0 |
| 1.45 | Carbon tube 10x8 mm (1 m) + 8x6 mm joiner (1 m), metric | 1 set | Rock West Composites | (10x8 x1000, 8x6 x1000 - verify) | n/a | n/a | n/a | [link](https://www.rockwestcomposites.com/) | RC/hobby-specific: McMaster/Grainger list only inch tubes (5/16, 3/8 in); using them changes the CAD bores. Wing joiner + sleeve |
| 1.46 | Hand impulse heat sealer 8 in, 120 V | 1 ea | McMaster-Carr | 2054T31 | n/a | n/a | n/a | [link](https://www.mcmaster.com/2054T31/) | Spec confirmed; price not captured. Any 8 in impulse sealer works |
| 1.47 | Digital calipers, hobby knife, soldering iron, covering iron, sanding tools *(likely owned, not in total)* | 1 lot | (likely owned) |  | n/a | n/a | - |  | Excluded from totals. Covering iron only if missing (n/a) |

### Phase 2: crawl-tier propulsion, power and avionics (n/a)
2A is the minimum for the first wheel runs; 2B adds what pond runs need. The 2A rows come first.

| # | Item | Qty | Vendor | Part no. | Unit | Ext | Running | Link | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2.01 2A | XT60 connector pair + 12 AWG silicone pigtail (cradle-zone connector) | 1 set | DigiKey | Amass XT60 (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=XT60) |  |
| 2.02 2A | Thermal pad 0.5-1 mm ~3 W/mK | 1 ea | DigiKey | (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=thermal%20pad%201mm) | ESC to plate to tub wall |
| 2.03 2A | APC 8x6E + 8x6EP propellers (2 pairs) | 4 ea | APC Propellers | 8x6E / 8x6EP | n/a | n/a | n/a | [link](https://www.apcprop.com/product/8x6e/) | RC/hobby-specific: APC props. Spares included |
| 2.04 2A | Aluminium sheet 0.063 in, small piece (ESC heat-sink plate) | 1 ea | Home Depot | Everbilt aluminum sheet | n/a | n/a | n/a | [link](https://www.homedepot.com/s/aluminum%20sheet%200.063) | McMaster alt: 6061 sheet 0.08 in |
| 2.05 2A | RadioMaster RP1 Ver.2 ExpressLRS 2.4 GHz receiver | 1 ea | RadioMaster | RP1 Ver.2 | n/a | n/a | n/a | [link](https://radiomasterrc.com/products/rp1-expresslrs-2-4ghz-nano-receiver) | RC/hobby-specific |
| 2.06 2A | CNHL 3300 mAh 4S 40C LiPo, XT60 | 1 ea | CNHL (ChinaHobbyLine) | CNHL 3300 4S 40C | n/a | n/a | n/a | [link](https://chinahobbyline.com/products/cnhl-3300mah-14-8v-4s-40c-lipo-battery-with-xt60-plug) | RC/hobby-specific: LiPo; you will want a second pack for pond days |
| 2.07 2A | Servo hardware: control horns, 1/16 in music-wire pushrods, clevises, 4 servo extensions | 1 kit | Du-Bro / Hobby shop |  | n/a | n/a | n/a | [link](https://www.dubro.com/) | RC/hobby-specific: linkage hardware. ~70 g of hardware in the mass model; not itemised in hardware_bom_rev2.csv |
| 2.08 2A | Wiring: 16 AWG EDF leads, 3-phase runs 1.2 m, silicone wire, connectors | 1 lot | DigiKey / hobby wire |  | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=16%20AWG%20silicone%20wire) | parts.csv estimate; XT60 is RC-specific so hobby ok |
| 2.09 2A | Holybro UBEC 12A (servo supply, 7.2 V) | 1 ea | Holybro | UBEC 12A | n/a | n/a | n/a | [link](https://holybro.com/products/ubec-12a) | RC/hobby-specific: no catalog equivalent |
| 2.10 2A | KST X10 Mini V8.0 HV servo (rudder) | 1 ea | KST Servos | X10 Mini V8 | n/a | n/a | n/a | [link](https://kstservos.com/products/x10-mini-digital-metal-gear-glider-7-5kg-torque-servo-motor) | RC/hobby-specific: servo |
| 2.11 2A | LiPo charger / balance charger (if not already owned) *(ask: maybe owned, not in total)* | 1 ea | (ASK: likely owned) |  | n/a | n/a | - |  | Excluded from totals; budget n/a if you have none |
| 2.12 2A | RadioMaster Pocket ELRS 2.4 GHz TX (ground) | 1 ea | RadioMaster | Pocket M2 | n/a | n/a | n/a | [link](https://radiomasterrc.com/products/pocket-radio-controller-m2) | RC/hobby-specific. Counted in the total. Skip it if the owner already owns an ELRS or EdgeTX radio (not checked) |
| 2.13 2A | ARK 12S PAB power module | 1 ea | ARK Electronics | ARK 12S PAB | n/a | n/a | n/a | [link](https://arkelectron.com/product/ark-12s-pab-power-module/) | RC/hobby-specific: ArduPilot/DroneCAN avionics |
| 2.14 2A | ARK CANnode (DroneCAN -> 8 PWM, in the tail) | 1 ea | ARK Electronics | ARK CANnode | n/a | n/a | n/a | [link](https://arkelectron.com/product/ark-cannode/) | RC/hobby-specific |
| 2.15 2A | Himax CR2816-1100 coaxial contra-rotating motor + prop combo | 1 ea | Himax Motors | CR2816-1100 | n/a | n/a | n/a | [link](https://himaxmotors.com/products/himax-cr28161100-contra-rotating-motor-and-propeller-comb) | RC/hobby-specific. Contra motor for the tail propulsor |
| 2.16 2A | Savox SW-0250MGP waterproof servo (ailerons x2, outlets x2) | 4 ea | hobby1.com / Vortex / HobbyTown | SW-0250MGP | n/a | n/a | n/a | [link](https://www.hobby1.com/) | RC/hobby-specific: waterproof servo. n/a (Active Power Sports) to n/a seen; n/a used here |
| 2.17 2A | ARK FPV flight controller (ArduPilot, STM32H743) | 1 ea | ARK Electronics | ARK FPV FC | n/a | n/a | n/a | [link](https://arkelectron.com/product/ark-fpv-flight-controller/) | RC/hobby-specific |
| 2.18 2A | ARK 4IN1 ESC (bidirectional DShot) | 1 ea | ARK Electronics | ARK 4IN1 ESC | n/a | n/a | n/a | [link](https://arkelectron.com/product/ark-4in1-esc/) | RC/hobby-specific |
| 2.19 2A | Savox SV-1250MGP HV digital servo (elevators x2, flaps x2; flaps get boots + conformal coat) | 4 ea | Chief RC / Savox | SV-1250MGP | n/a | n/a | n/a | [link](https://www.chiefrc.com/products/sv-1250mgp-plus-high-voltage-micro-digital-servo) | RC/hobby-specific: servo. CAD servo plan (rev 2): 4x SV-1250MGP. parts.csv lists 2 + 7 KST; this line supersedes it |
| 2.20 2B | Diametric neodymium magnet 6 x 2.5 mm (wand hub, 2) | 2 ea | K&J Magnetics | D42DIA (verify size) | n/a | n/a | n/a | [link](https://www.kjmagnetics.com/proddetail.asp?prod=D42DIA) | RC/hobby-specific-like: must be DIAmetrically magnetised; McMaster discs are axial |
| 2.21 2B | AS5600 magnetic angle sensor breakout (wand) | 1 ea | DigiKey | Adafruit 6357 (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=Adafruit%206357) |  |
| 2.22 2B | JST-GH 4-pin housing + leads | 1 set | DigiKey | GHR-04V-S + ASGHGH28K305 (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=GHR-04V-S) |  |
| 2.23 2B | Epoxy potting compound (clear) for the wand sensor | 1 ea | DigiKey | MG Chemicals 832C (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=MG%20Chemicals%20832C) |  |
| 2.24 2B | Silicone conformal coating (flap servos, CANnode) | 1 ea | DigiKey | MG Chemicals 422C (verify) | n/a | n/a | n/a | [link](https://www.digikey.com/en/products/result?keywords=MG%20Chemicals%20422C) |  |
| 2.25 2B | Matek ASPD-4525 digital airspeed sensor + pitot | 1 ea | Matek via RCFPVDrone | ASPD-4525 | n/a | n/a | n/a | [link](https://rcfpvdrone.com/products/mateksys-aspd-4525-digital-airspeed-sensor) | RC/hobby-specific |
| 2.26 2B | Holybro SiK telemetry radio V3 915 MHz | 1 ea | Holybro | SiK V3 | n/a | n/a | n/a | [link](https://holybro.com/products/sik-telemetry-radio-v3) | RC/hobby-specific |
| 2.27 2B | ARK SAM GPS MINI (u-blox M10 + mag) | 1 ea | ARK Electronics | ARK SAM GPS MINI | n/a | n/a | n/a | [link](https://arkelectron.com/product/ark-sam-gps-mini/) | RC/hobby-specific |
| 2.28 2B | XFly Galaxy 50 mm EDF + 4600KV outrunner (bow lift fans) | 2 ea | XFly Model | Galaxy X5 50 mm | n/a | n/a | n/a | [link](https://www.xfly-model.eu/en/xfly-galaxy/2967-edf-shrouded-fan-xfly-galaxy-x5-xfly-model-50m) | RC/hobby-specific: EDF. Needed for pond (EDF-assist) runs, not for wheel runs; price/what is included per parts.csv, re-check |
| 2.29 2B | MaxBotix MB7040 I2CXL-MaxSonar-WR (height safety) | 1 ea | MaxBotix | MB7040 | n/a | n/a | n/a | [link](https://maxbotix.com/products/mb7040) | RC/hobby-specific |
| 2.30 2B | RunCam Thumb 2 4K action camera (tail) | 1 ea | RunCam | Thumb 2 | n/a | n/a | n/a | [link](https://runcam.com/products/runcam-thumb-2) | RC/hobby-specific |

### Phase 3: walk and run tiers (n/a)
| # | Item | Qty | Vendor | Part no. | Unit | Ext | Running | Link | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.01 3-run | Holybro DroneCAN airspeed sensor (DLVR) | 1 ea | Holybro | DLVR | n/a | n/a | n/a | [link](https://holybro.com/products/high-precision-dronecan-airspeed-sensor-dlvr) | RC/hobby-specific |
| 3.02 3-run | DJI O4 Air Unit Lite (live FPV) | 1 ea | DJI | O4 Air Unit Lite | n/a | n/a | n/a | [link](https://store.dji.com/product/dji-o4-air-unit) | RC/hobby-specific. Needs DJI goggles/controller to view: not in this list (ASK) |
| 3.03 3-run | Luxonis OAK-D Lite stereo camera | 1 ea | Luxonis | OAK-D Lite | n/a | n/a | n/a | [link](https://checkout.luxonis.com/products/oak-d-lite-1) | RC/hobby-specific |
| 3.04 3-walk | Raspberry Pi Camera Module 3 | 1 ea | Raspberry Pi | Camera Module 3 | n/a | n/a | n/a | [link](https://www.raspberrypi.com/products/camera-module-3/) |  |
| 3.05 3-walk | Camera/Pi cabling, 5 V rail wiring, 2 microSD, mounts, Pi 5 PSU/cooler | 1 lot | DigiKey / Home Depot |  | n/a | n/a | n/a |  | parts.csv had n/a; +n/a for PSU/cooler |
| 3.06 3-walk | Raspberry Pi 5 4GB | 1 ea | Raspberry Pi (approved reseller) | Pi 5 4GB | n/a | n/a | n/a | [link](https://www.raspberrypi.com/products/raspberry-pi-5/) |  |
| 3.07 3-walk | RunCam Thumb 2 4K action camera (bow) | 1 ea | RunCam | Thumb 2 | n/a | n/a | n/a | [link](https://runcam.com/products/runcam-thumb-2) | RC/hobby-specific |

## 3. Manufacturing

### 3.1 Print queue (Ender-3 V3, 220 x 220 x 250 mm bed)
Hours are my estimate: model volume x fill factor / 13.6 cm3 per h (LW-PLA at about 45 mm/s) or 15 cm3 per h (PETG), +25 % for travel and layer changes. Treat it as +/-30 %. Flight parts total about **119 h LW-PLA + 20 h PETG**, plus **7 h** for the gear kit. That is about 5-6 days of printing; run the long hull segments overnight. All 37 printed STLs are watertight and inside the bed (checked in `verify_rev2.json`); the tightest are `tail_nacelle` (245 mm tall) and `hull_seg2` (225 mm).

**LW-PLA calibration (do this on `hull_seg1`, the smallest segment, in Phase 0):** start from the README settings (about 235-245 C, flow 50-60 %, bed 55 C, fan 0-20 %, short retraction) or the Polymaker datasheet; adjust until two lines measure the 1.2 mm wall and the part weighs 44.6 g +/-10 % (40-49 g). Gate: if it is over 49 g, raise the temperature a little; if the wall is soft or under 1.1 mm, lower it.

**Flight parts**

| STL (`cad_out_rev2/stl/`) | Material | Mass g | Bbox mm | Orientation | Slicer settings | Est. h |
|---|---|---|---|---|---|---|
| outlet_L.stl | PETG | 12.4 | 61x61x64 | Flange down. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.8 |
| outlet_R.stl | PETG | 12.4 | 61x61x64 | Flange down. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.8 |
| edf_bulkhead.stl | PETG | 20.1 | 3x116x148 | Flat, face down. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 1.3 |
| glazing_L.stl | PETG | 3.3 | 168x37x60 | Flat on its back. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.2 |
| glazing_R.stl | PETG | 3.3 | 168x37x60 | Flat on its back. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.2 |
| bay_elec.stl | PETG | 90.9 | 160x112x64 | Open side up. Must be watertight. | PETG 0.2 mm layers, 4+ perimeters, 100 % infill and top/bottom, outer wall 30 mm/s | 6.0 |
| lid_elec.stl | PETG | 40.7 | 160x91x6 | Flat, groove side up. | PETG 0.2 mm layers, 4+ perimeters, 100 % infill and top/bottom, outer wall 30 mm/s | 2.7 |
| batt_cradle.stl | PETG | 22.1 | 156x116x65 | Floor down. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 1.5 |
| float_L_front.stl | LW-PLA | 19.3 | 196x21x64 | Standing on end (or on the diagonal). | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.9 |
| float_L_rear.stl | LW-PLA | 22.6 | 195x20x63 | Standing on end (or on the diagonal). | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 3.4 |
| float_R_front.stl | LW-PLA | 19.3 | 196x21x64 | Standing on end. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.9 |
| float_R_rear.stl | LW-PLA | 22.6 | 195x20x63 | Standing on end. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 3.4 |
| wand_pod.stl | PETG | 5.9 | 29x24x29 | Flat. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.4 |
| wand_hub.stl | PETG | 1.9 | 28x7x17 | Flat. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.1 |
| wand_skid.stl | PETG | 0.5 | 29x13x6 | Flat. | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 0.0 |
| hull_seg1.stl | LW-PLA | 44.6 | 161x115x127 | Upright on rear screw flange, nose up. Tree supports only under the EDF pads. | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 6.6 |
| hull_seg2.stl | LW-PLA | 113.6 | 225x192x183 | Upright on rear screw flange (225 mm tall: needs 230+ mm Z). | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 16.8 |
| hull_seg3.stl | LW-PLA | 96.5 | 224x121x187 | Upright on rear flange (224 mm tall). | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 14.3 |
| hull_seg4.stl | LW-PLA | 65.0 | 218x121x183 | Upright on rear flange (218 mm tall). | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 9.6 |
| hull_seg5.stl | LW-PLA | 59.7 | 189x119x164 | Upright on rear flange. | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 8.8 |
| hull_seg6.stl | LW-PLA | 78.8 | 162x119x186 | Upright on rear flange. | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 11.7 |
| hull_seg7.stl | LW-PLA | 97.3 | 195x119x167 | Upright on rear flange (fin socket end). | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 14.4 |
| hull_seg8.stl | LW-PLA | 65.8 | 189x104x150 | Upright on rear flange (fin socket end). | 0.4 outlet, 0.25 mm layers, 2-3 lines to make the 1.2 mm wall, 0 % infill, seam on top, flow tuned on seg 1 | 9.8 |
| belly_pan1.stl | LW-PLA | 11.5 | 214x65x24 | Open side up. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 1.7 |
| belly_pan2.stl | LW-PLA | 12.3 | 186x64x22 | Open side up. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 1.8 |
| hatch1.stl | LW-PLA | 17.5 | 170x120x31 | Open side up (magnet pockets up). | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.6 |
| hatch2.stl | LW-PLA | 16.4 | 165x115x24 | Open side up. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.4 |
| fillet_L.stl | LW-PLA | 13.5 | 192x76x53 | Largest flat face down; supports only where >55 deg. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.0 |
| fillet_R.stl | LW-PLA | 13.5 | 192x76x53 | Same as fillet_L. | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 2.0 |
| nacelle_pylon.stl | LW-PLA | 11.9 | 190x32x44 | Standing on end, 45 % effective fill (thin). | 0.4 outlet, 0.25 mm layers, 2-3 lines, 0-10 % infill (parts are thin shells), flow as hull | 1.8 |
| tail_nacelle.stl | PETG | 86.8 | 245x55x55 | Standing on end (245 mm of 250 mm Z - tight). | PETG 0.2 mm, 3-4 perimeters, 100 % infill (small) or 40 % gyroid | 5.7 |

**Gear kit (pavement test only, removable)**

| STL (`cad_out_rev2/stl/`) | Material | Mass g | Bbox mm | Orientation | Slicer settings | Est. h |
|---|---|---|---|---|---|---|
| gear_main_yoke.stl | PETG | 63.2 | 50x96x43 | Flat face down. | PETG 0.2 mm, 4 perimeters, 50-70 % gyroid | 4.1 |
| gear_nose_mount.stl | PETG | 13.7 | 43x28x33 | Flat face down. | PETG 0.2 mm, 4 perimeters, 50-70 % gyroid | 0.9 |
| gear_nose_fork.stl | PETG | 6.2 | 24x22x78 | Standing on end. | PETG 0.2 mm, 4 perimeters, 50-70 % gyroid | 0.4 |
| gear_float_skid_L.stl | PETG | 8.6 | 40x12x20 | Flat. | PETG 0.2 mm, 4 perimeters, 50-70 % gyroid | 0.6 |
| gear_float_skid_R.stl | PETG | 8.6 | 40x12x20 | Flat. | PETG 0.2 mm, 4 perimeters, 50-70 % gyroid | 0.6 |

**Heat-set inserts:** 71 M3 inserts across the hull flanges, hatches, bosses and gear. Set them at about 200 C in LW-PLA (it softens fast) and press them in straight with the tip, to depth, on a flat table. Do the hull inserts after printing all segments. Check the CAD hole depth against the insert length of the 94180A331 pack before the first install (README rev 1 called for 4 mm short inserts; the McMaster pack is 3.8 mm installed). Pull-test two scrap inserts in Phase 0.

**After printing:** weigh each part and compare to the table; seal LW-PLA hull seams with thin finishing epoxy or spray for water runs (LW-PLA is slightly porous).

### 3.2 Laser queue (Falcon, files in `cad/laser/ribsets_rev2/`)
Layers: CUT = red #FF0000 hairline; ENGRAVE = black fill; run Fill before Line in LightBurn. Tune kerf with the Phase 0 combs first (T1, T2, T3/T4 in `cad/laser/test/`). Which Falcon model he owns is unknown, so the table below gives the README starting points by power class (all untested, tune with T1/T2):

| Material | 10 W | 20 W | 40 W |
|---|---|---|---|
| 1/16 in balsa | 80-100 %, 700-900 mm/min | 60-70 %, 1500-1800 | 35-50 %, 2500-3000 |
| 3/32 in balsa | 100 %, 450-600 | 80-100 %, 1000-1200 | 55-70 %, 1800-2200 |
| 3 mm ply | 100 %, 250-300, 1-2 passes | 100 %, 500-550 | 100 %, 800-850 |
| Engrave | 20-30 %, 3000 | 12-20 %, 6000 | 8-12 %, 6000 |

| Sheet | Material | Parts on sheet | CUT length mm | Est. min 10 W | Est. min 20 W | Util. |
|---|---|---|---|---|---|---|
| balsa2p4_sheet01 | 3/32 in balsa | W2-Fx2, W1-Ax2, W2-Ax2, W3-Ax2, W4-A | 2836 | 7 | 3 | 0.74 |
| balsa2p4_sheet02 | 3/32 in balsa | W3-Fx2, W4-Ax3, W5-Ax2, W6-Ax2, W7-Ax2 | 2880 | 7 | 3 | 0.7 |
| balsa2p4_sheet03 | 3/32 in balsa | W4-Fx2, W8-Ax2, W9-Ax2 | 2440 | 6 | 3 | 0.61 |
| balsa2p4_sheet04 | 3/32 in balsa | C0-a, W5-F | 1993 | 5 | 2 | 0.56 |
| balsa2p4_sheet05 | 3/32 in balsa | C1-a, W5-F | 1967 | 5 | 2 | 0.54 |
| balsa2p4_sheet06 | 3/32 in balsa | C1-a, W6-F | 1850 | 5 | 2 | 0.52 |
| balsa2p4_sheet07 | 3/32 in balsa | C2-ax2 | 1551 | 4 | 2 | 0.51 |
| balsa2p4_sheet08 | 3/32 in balsa | W6-F, W7-F | 1896 | 5 | 2 | 0.47 |
| balsa2p4_sheet09 | 3/32 in balsa | W7-F, W8-F | 1789 | 4 | 2 | 0.43 |
| balsa2p4_sheet10 | 3/32 in balsa | W8-F, C0-b, C1-b | 2290 | 6 | 3 | 0.56 |
| balsa2p4_sheet11 | 3/32 in balsa | C1-b, C2-bx2 | 1977 | 5 | 2 | 0.49 |
| ply3_sheet01 | 3 mm ply | W1-Fx2, TRAY, C3-ax2, FIN4-F, W9-F, C3-b, SRV0, SRV1, SRV2, SRV3, WBP0, WBP1, WBP2 | 7919 | 69 | 18 | 0.73 |
| ply3_sheet02 | 3 mm ply | W9-F, C3-b, FIN0-F, H0x2, H1-Fx2, WBP3 | 4785 | 42 | 11 | 0.31 |
| balsa1p6_sheet01 | 1/16 in balsa | FIN3-F, FIN2-F, FIN1-F, H3-F, H4-F, FIN4-A, H5-F, FIN3-A, H6-Fx2, H2-Ax2, H8-F, H5-Ax2, H6-A, H7-Ax2, H8-Ax2 | 4533 | 7 | 3 | 0.74 |
| balsa1p6_sheet02 | 1/16 in balsa | H2-Fx2, H3-F, H4-F, H5-F, FIN2-A, FIN1-A, FIN0-A, H1-Ax2, H7-Fx2, H3-Ax2, H8-F, H4-Ax2, H6-A | 3124 | 5 | 2 | 0.43 |

Estimated cutting time for all 15 sheets is about 1.0 h at 20 W settings or 3.0 h at 10 W, from DXF path length with 20 % overhead (my estimate). Cut order: T1-T4 first, then ply sheets (they set the jig), then 3/32 balsa sheets 1-3 (root ribs, wing center), then the rest, then 1/16 sheets. Stand the strips on a sacrificial board, mask the top face, and do a short air-assist burn on the first sheet to confirm no flashing.

## 4. Assembly sequence

Do these in order. Every step ends with something to check before moving on.

1. **Kerf and tolerances (laser comb tests).** Cut T1 and T2, measure the kerf (gap/11 from the ladder; square-cut kerf = (hole - piece)/2) and set the LightBurn offset. Cut T3 (or T4) and dry-fit spar caps and a 10 mm tube.
2. **Rib sheets.** Cut all sheets, sand tabs flush, glue the split C-rib dovetails flat on wax paper.
3. **Wing center section.** Pin bottom caps and rear spar on the board; stand C0-C3 square (C3 is ply); thread and glue the 10 x 8 sleeves through the elliptical holes; add top caps, 1/16 shear webs, LE stock, D-box and TE sheeting; glue the WBP/ply plates between C1 and C2; drill the rear bolt holes at 80 % chord (y = +/-48) and glue a 6 mm spacer tube in each; glue the two 5 mm front dowels.
4. **Outer panels.** Build each panel on the board; with the joiner inserted and the panel bolted to the finished center, glue the panel sleeve and W1 ply root rib using wax or cling film in the joint so the joint stays true. Fit the anti-rotation pin and T-nuts.
5. **Tail and fin.** Separate flaps and ailerons by cutting through the sheeting at the hinge line, add the false spar and surface LE. Build the tailplane (H0-H6) and the fin (V0-V4) the same way, with elevator and rudder split at 70 %. **Build the tailplane at -4 degrees incidence (LE down) about the root quarter chord** (rev 2.1). Route the 12 x 10 mm PVC conduit up the fin for the six tail-motor wires and the tail servo leads.
6. **Hull segments.** Weigh and inspect each printed segment, then install inserts. Dry-assemble segments 1-8 with the alignment pegs and the M3 flange screws (README: M3x10 joints; the BOM lists M3x12; pick the length that leaves two threads of margin). Do not glue permanently until the CG and fit checks pass; tape joints for water runs.
7. **Sealed electronics tub (`bay_elec`).** Print in PETG with 4+ perimeters, 100 % infill. Check the 1.5 mm deep by 2.7 mm wide groove with calipers, lay the 2 mm Buna-N cord (430 mm, 25 % squeeze), grease it lightly, fit the lid with 17 M3x8 screws at 28 mm pitch or less. Install the 4 PG9 and 3 PG7 glands with locknuts and the multi-hole inserts, the M12 vent, and the pitot barb. Run the leak test in section 5 before putting any electronics inside.
8. **Battery bag and cradle (rev 2.1).** Bag the 4S 3300 mAh pack in a PE bag on the impulse sealer (double seam, double bag); seal the lead exit through the adhesive-lined 3:1 shrink sleeve plus marine epoxy; test the bag by submerging it with a paper towel (empty bag) before the pack goes in. Glue the printed `batt_cradle` (floor + two window ribs, 4 strap notches) into hull seg 3 at x = 520 mm with marine epoxy, pad it with 1/8 in foam tape, and fit the XT60 pair so the pack can come out under hatch 1. Charge the bagged pack outside the hull at 1C or less.
9. **ESC and avionics plate.** Mount the 4-in-1 ESC on the aluminium plate with the thermal pad against the tub wall, FC and PAB on standoffs, and CANnode in the tail nacelle. Pot the AS5600 board in the wand pod with the 832C epoxy.
10. **Servos.** Install the ailerons and outlets (SW-0250MGP waterproof) in their wing and outlet pockets; elevators and rudder above the spray line; flaps with boots, conformal coat and liquid tape on the lead joints. Fit horns and pushrods, set horn height so each throw is available (section 5).
11. **Wing to hull.** Slide the center section up into the saddle, front dowels first. Fit the belly pans and the two rear M3 x 60 nylon bolts and the two front M3 x 12 screws into the blind nuts. Bolt on the panels and floats. Bolt the fin into its socket (pins plus two M3), then the tailplane and pod on top. Fit the tail nacelle, contra motor and APC props.
12. **Wand (port float rear).** Fit hub on a 3 mm pin with the diametric magnet, 190 mm 1/8 in carbon rod, spring bias, UHMW-taped skid and the two 6x3 mm magnets for the fold-back detent. Wire to the FC (I2C or analog).
13. **Wheels (pavement kit).** Bolt the main yoke and nose mount/fork to the hull, fit the 1/8 in music-wire axle with collars and 2 in main wheels, 1.5 in nose wheel, and UHMW skids on the floats. Attitude must be 5.5 degrees nose-up with 50 mm TE clearance. Take the wand off for pavement runs.
14. **Covering.** Sand, cover wing, tail and fin with film (45 g/m2), cut the bolt-access windows, hinge all surfaces with CA hinges, glue and sand a thin finishing coat on any hull seams for water use.
15. **Wiring and bench test.** Wire the battery, PAB, ESC, 12 A UBEC (7.2 V), servos, receiver, CANnode, tail motor and EDFs (props off). Check motor directions (the two contra rotors spin opposite), servo directions, failsafe and arming, then continue to the gates.

## 5. Fit checks and gates

A gate is a hard stop: do not do the next thing until it passes.

| Gate | Test | Pass criterion | If it fails |
|---|---|---|---|
| G0 laser kerf | Cut T1, T2; fit 1/16 and 3/32 combs, tip rib and root rib (T3/T4) | Tab slides with light finger pressure and no gap; kerf and offset recorded | Change offset or speed/power and re-cut T1/T2 |
| G0 print | Print `hull_seg1` in LW-PLA; weigh and measure wall | 40-49 g; wall 1.2 mm +/-0.1 | Adjust temperature/flow and reprint |
| G0 insert | Press two inserts into scrap; pull test | Seated flush, resists a firm pull by hand | Lower iron temperature or change hole size in CAD |
| G1 notch/joiner fit | Dry-fit ribs on spars, 10x8 sleeve through the rib holes, joiner into the sleeves, panel on the center section | Ribs seat square (check with a square); joiner slides in with finger pressure and no rock | Sand notches, shim or re-cut |
| G2 leak test | Tub (lid on, empty, vent capped) dunked 100 mm for 10 min **and/or** hand-pump through a gland to about 3 kPa (0.5 psi) and hold 5 min; separately, submerge the empty sealed bag for 10 min | No water, no dye or wet tissue inside; pressure holds within 10 %; bag dry | Re-seat the cord (25 % squeeze), re-grease, retighten screws in a star pattern, re-seal the bag neck |
| G3 dry weight | Weigh the finished aircraft with battery in each tier | Core 3161 g, crawl 3192 g, walk 3299 g, +/-5 % (stop for review above +5 %) | Find the heavy item before going on |
| G4 CG | Support the aircraft at two points on the hull, read two scales: x_cg = (Wa xa + Wb xb)/(Wa + Wb); or balance on two supports at the same station | **Target 843.6 mm from the bow = 236 mm aft of the root LE = 0.520 MAC, tolerance +/-5 mm.** Absolute limits 801-921 mm (0.39-0.76 MAC); do not fly outside them. | Slide the pack in the cradle (about 1.2 mm CG per 10 mm of travel) or add ballast: 10 g in the nose (about x = 120) moves the CG forward 2.3 mm; 10 g at the tail (about x = 1700) moves it aft 2.7 mm |
| G5 control throws | Measure at the surface, with the model neutral and the servos centred | Elevator 20 deg each way, rudder 25 deg, flap 30 deg down, aileron 20 deg, outlets 0-40 deg; elevator trim near -0.5 deg with the -4 deg tail; no binding at full travel | Move horn holes, adjust endpoints, reduce travel to the measured mechanical limit |
| G6 wand | Fix the aircraft level, move the wand to known heights, log the sensor | About 0.3 deg per mm of height; monotonic; 0 at the skid on the ground; returns freely after the detent kicks out | Replace magnet or sensor, re-pot, adjust spring bias (10-20 gf) |
| G7 power and thrust | Props on, restrained, static run at low throttle, then full for 3 s | Current within the ESC and 4S rating (the twin predicts takeoff T/W 1.15 and a 112 A peak, so use a throttle cap on the first runs and log current); no hot spot on the ESC plate; rotors counter-rotate; compare measured static thrust with the twin and flag anything more than 20 % low | Lower the throttle cap and find the heat source |
| G8 wheel runs before water | Rolling push test, then a taxi run to about 60 % throttle on an empty smooth lot or closed runway with a spotter and kill switch, wand removed | Tracks straight, no float strike, 50 mm TE clearance held, failsafe tested with props off beforehand | Re-balance the CG, shorten the first taxi to a hop of 100 mm and repeat |
| G9 first water | Pond run only after G2 re-test, G8 passed, the wand removed again if choppy, and the battery bagged and strapped | Tail motor first at low throttle, then EDFs; abort on any leak | Dry out, find the leak, repeat G2 |

## 6. Files and references

- `order_list.csv` - every line with vendor, part number, URL, quantity, unit/extended price, price status, running total, hobby-fallback reason. Updated if prices change.
- Sources: `cad/cad_out_rev2/manifest.json`, `mass_estimate.json`, `cad/laser/ribsets_rev2/`, `cad/bom/hardware_bom_rev2.csv`, `twin-julia/data/parts.csv`, `cad/README.md` sections 1, 4-6, 10, 11.
- Not verified: part numbers marked *verify* in the order table, every price marked EST, the Polymaker LW-PLA stock, whether HD carries the spruce/basswood strips, and which Falcon model and radio the owner owns.

## 7. Order by store (cart lists)

The same 92 lines, grouped by store so one cart can be built per store per phase, are in `order_by_store.csv` and the printable checklist `order_by_store.pdf` (checkbox column, phase subtotals, McMaster and DigiKey paste-ready `part#    qty` blocks in `order_by_store_paste.txt`). Prices were not changed. No Grainger or Amazon lines are in this plan. One line has no single vendor (Pi cabling kit, Phase 3 walk, n/a EST): buy the pieces at DigiKey and/or Home Depot.

## Store totals

| Store | Lines (in totals / all) | Phase split (in totals) | Store total |
|---|---|---|---|
| McMaster-Carr | 16 / 16 | 0 n/a, 1 n/a | n/a |
| DigiKey | 13 / 13 | 1 n/a, 2A n/a, 2B n/a | n/a |
| Home Depot | 16 / 16 | 0 n/a, 1 n/a, 2A n/a | n/a |
| Hobby shop — wood & covering (Balsa USA / Sig-Midwest / Oracover) | 9 / 9 | 0 n/a, 1 n/a | n/a |
| Du-Bro / HobbyTown | 5 / 5 | 1 n/a, 2A n/a | n/a |
| Rock West Composites | 1 / 1 | 1 n/a | n/a |
| Polymaker | 2 / 2 | 0 n/a, 1 n/a | n/a |
| ARK Electronics | 5 / 5 | 2A n/a, 2B n/a | n/a |
| Holybro | 3 / 3 | 2A n/a, 2B n/a, 3-run n/a | n/a |
| RadioMaster | 2 / 2 | 2A n/a | n/a |
| Chief RC (Savox) | 1 / 1 | 2A n/a | n/a |
| hobby1.com / HobbyTown (Savox) | 1 / 1 | 2A n/a | n/a |
| Himax Motors | 1 / 1 | 2A n/a | n/a |
| KST Servos | 1 / 1 | 2A n/a | n/a |
| XFly Model | 1 / 1 | 2B n/a | n/a |
| CNHL (ChinaHobbyLine) | 1 / 1 | 2A n/a | n/a |
| APC Propellers | 1 / 1 | 2A n/a | n/a |
| RunCam | 2 / 2 | 2B n/a, 3-walk n/a | n/a |
| MaxBotix | 1 / 1 | 2B n/a | n/a |
| K&J Magnetics | 1 / 1 | 2B n/a | n/a |
| Matek via RCFPVDrone | 1 / 1 | 2B n/a | n/a |
| Raspberry Pi (approved reseller) | 2 / 2 | 3-walk n/a | n/a |
| DJI | 1 / 1 | 3-run n/a | n/a |
| Luxonis | 1 / 1 | 3-run n/a | n/a |
| Split / no single cart | 1 / 1 | 3-walk n/a | n/a |
| Already owned / ask (not in totals) | 0 / 3 | 1 n/a, 2A n/a | excluded |
| **Grand (in totals)** | **89 / 92** | 0 n/a; 1 n/a; 2 n/a (2A n/a, 2B n/a); 3 n/a (walk n/a, run n/a) | **n/a** |

All phase and grand totals match the manufacturing plan exactly.
