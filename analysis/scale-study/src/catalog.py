"""Project Snoopy: Orlyonok A-90 scale study - real A-90 data, 1:30 baseline, and the COTS hardware catalog.
Tags: (V) verified from a listing/datasheet on 2026-12-04 (URL given); (B) carried from the 1:30 study
(analysis/propulsion-sizing, cad/); (A) assumption or estimate. Prices are USD as listed, not quotes."""

# ------------------------------------------------------------------ the real A-90 (full size)
A90 = dict(
    length_m=58.1, span_m=31.5, height_m=16.3, wing_area_m2=304.0, mtow_kg=140000.0,
    prop_d_m=5.61,            # (B) 187 mm true-scale at 1:30 (cad/README.md likeness notes)
    cruise_kmh=360.0, ge_height_m=(0.5, 5.0), wave_limit_m=(1.5, 2.0),
    src=["https://en.wikipedia.org/wiki/A-90_Orlyonok (L 58.1 m, b 31.5 m, H 16.3 m, S 304 m2, MTOW 140 t)",
         "https://ru.wikipedia.org/wiki/Орлёнок_(экраноплан) (cruise 360 km/h, AR 3.25, LE sweep 15 deg, takeoff in waves to 2 m; "
         "lists 600 m2 wing area - conflicts with 304 m2; the traced 3-view planform gives 304.6 m2, used here)",
         "https://oldmachinepress.com/2019/11/20/alexeyev-sm-6-and-a-90-orlyonok-ekranoplans/ (GE height 0.5-5 m, 2 m waves)",
         "https://www.dror-aero.com/ac/samson_fr.pdf (WIG table: Orlenok max wave height 1.5 m)",
         "https://commons.wikimedia.org/wiki/File:A-90_Orlyonok.svg (3-view traced for the CAD, Kaboldy, CC BY-SA 3.0)"],
)

# ------------------------------------------------------------------ 1:30 baseline geometry (B, shared_params.json / GA)
G30 = dict(L_overall_mm=1950.9, L_hull_mm=1534.0, span_mm=1050.0, S_m2=0.3384, mac_mm=327.2, root_c_mm=390.7,
           tip_c_mm=254.0, AR=3.26, hull_beam_mm=119.0, bow_width_mm=190.4, hull_depth_mm=160.0,
           box_z_lo_mm=35.0, box_z_hi_mm=135.0,   # parallel-sided hull box at the bays (hull_width_vs_z_1to30.csv)
           deck_z_mm=146.0, saddle_top_z_mm=41.0, keel_z_mm=-21.5,
           tail_span_mm=876.0, tail_root_c_mm=241.0, fin_h_mm=198.0, fin_root_c_mm=260.0,
           float_len_mm=385.0, height_mm=545.6, prop_d_mm=203.2,
           hull_joints_mm=[0, 380, 600, 1000, 1350, 1534])   # functional module stations (see README)

# mass groups at 1:30, walk tier (B: analysis/propulsion-sizing/results/weight_buildup.csv)
M30 = {"printed hull + hatches": 764.4, "printed internal (bays, outlets, cradle)": 226.2,
       "printed floats + wand": 95.0, "printed tail nacelle + pylon": 98.7,
       "balsa wing structure": 319.5, "wing film": 31.2, "tail + fin (balsa + film)": 104.6,
       "linkages, wing joiners": 95.0, "fasteners, inserts, sealant": 168.0, "wiring + harness": 281.0,
       "avionics": 141.5, "servos (9)": 241.4, "nose EDFs": 150.0, "tail motor + props": 188.0,
       "battery": 369.0, "perception tier": 106.5}
WALL30_MM = 1.2      # (B) rev2 printed wall (cad/src/rev2/params2.py WALL = 1.2)
WALL_MIN_MM = 1.0    # (A) 2 x 0.5 mm foamed LW-PLA lines: the README's floor for a handleable, sealable skin
RIB30_MM = 2.4       # (B) 3/32 in balsa ribs at 1:30
RIB_MIN_MM = 1.6     # (A) 1/16 in balsa: thinnest sheet that survives laser cutting + handling

# ------------------------------------------------------------------ tail propulsors (contra-rotating, like the NK-12MK AV-60)
# per-rotor motor data; R/I0 for HC2805 are Himax's published values; CR2816 R/I0 assumed in the 1:30 study.
TAILS = {
    "CR2816+8x6E": dict(name="Himax CR2816-1100 contra + APC 8x6E/8x6EP", Kv=1100, R=0.048, I0=0.6, Imax=20.0,
                        prop="8x6E", D_in=8.0, mass_g=188.0, can_d_mm=27.8, price="n/a (combo)",
                        url="https://himaxmotors.com/products/himax-cr28161100-contra-rotating-motor-and-propeller-combo",
                        note="(B) 1:30 pick; R 48 mOhm / I0 0.6 A ASSUMED; 20 A/rotor 15 s burst"),
    "CR2805+7x5E": dict(name="Himax CR2805-1430 contra + APC 7x5E/7x5EP", Kv=1430, R=0.245, I0=0.6, Imax=11.0,
                        prop="7x5E", D_in=7.0, mass_g=77.0, can_d_mm=28.0, price="n/a combo, in stock (2026-12-04)",
                        url="https://himaxmotors.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo",
                        note="(V) Himax: default combo APC 7x5E + 7x5EP on 3S; HC2805-1430 Kv 1430, Rm 0.245, Io 0.6, 11 A max 15 s, "
                             "27 g per motor (manual). Contra assembly mass 77 g is an ESTIMATE (2 x 27 g + shaft/adapters + props)"),
    "CR2805+6x4E": dict(name="Himax CR2805-1430 contra + APC 6x4E/6x4EP", Kv=1430, R=0.245, I0=0.6, Imax=11.0,
                        prop="6x4E", D_in=6.0, mass_g=73.0, can_d_mm=28.0, price="n/a combo + ~2 APC 6x4E/EP (price not checked)",
                        url="https://himaxmotors.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo",
                        note="(A) non-designated prop for this motor: Himax says monitor current/temperature"),
}

# ------------------------------------------------------------------ bow EDFs (pair, like the 2 x NK-8-4K start engines)
EDFS = {
    "XFly50": dict(name="XFly Galaxy 50 mm 12-blade 4600Kv", T_ref_g=900, I_ref=40.0, V_ref=14.8, mass_g=75.0,
                   od_mm=54.0, len_mm=75.0, duct_mm=50.0, cells=(4,), price="n/a each (xfly-model.eu, 1:30 order list)",
                   url="https://www.xfly-model.eu/en/xfly-galaxy/2967-edf-shrouded-fan-xfly-galaxy-x5-xfly-model-50m",
                   note="(B) 900 gf / 40 A @ 14.8 V; OD 54 mm is the CAD assumption"),
    "XFly40": dict(name="XFly Galaxy X4 40 mm 12-blade 1413-5000Kv", T_ref_g=360, I_ref=15.0, V_ref=12.5, mass_g=40.0,
                   od_mm=43.0, len_mm=28.0, duct_mm=40.0, cells=(3, 4), price="n/a each, in stock (rc-castle 2026-12-04)",
                   url="https://www.rc-castle.com/index.php?product_id=10363&route=product%2Fproduct",
                   note="(V) 360 g @ 12.5 V 15 A (3S), 500 g @ 16.5 V 20 A (4S), 40 g, OD 43 mm, L 28 mm"),
    "AEO30": dict(name="AEO RC Power-X 30 mm 11-blade M1306-8000Kv", T_ref_g=197, I_ref=15.2, V_ref=11.1, mass_g=25.8,
                  od_mm=32.0, len_mm=40.0, duct_mm=30.0, cells=(3,), price="n/a each, available (turbines-rc 2026-12-04)",
                  url="https://www.turbines-rc.com/en/edf-combos-configurator/3551-edf-shrouded-fan-aeo-rc-power-x-30mm-11-blades-2s-motor-8000kv-ccw.html",
                  note="(V) 197 g / 15.2 A @ 11.1 V, 25.8 g, OD 32 mm (40 mm with lip); length ASSUMED 40 mm"),
}

# ------------------------------------------------------------------ batteries (LiPo)
BATTS = {
    "4S3300": dict(name="CNHL 4S 3300 mAh 40C", s=4, Ah=3.3, C=40, mass_g=369.0, dims=(138, 43, 33), conn="XT60",
                   price="n/a", url="https://chinahobbyline.com/products/cnhl-3300mah-14-8v-4s-40c-lipo-battery-with-xt60-plug",
                   note="(B) 1:30 pick"),
    "4S1500": dict(name="CNHL Black 4S 1500 mAh 100C", s=4, Ah=1.5, C=100, mass_g=183.0, dims=(75, 37, 35), conn="XT60",
                   price="n/a (flyhighfpv) to n/a", url="https://flyhighfpv.com/products/cnhl-black-lipo-4s-1500mah",
                   note="(V) 183 g incl. leads, ~37x35x75 mm"),
    "3S2200": dict(name="CNHL Black 3S 2200 mAh 40C", s=3, Ah=2.2, C=40, mass_g=183.0, dims=(108, 34.5, 25), conn="XT60",
                   price="An/a.99 (AU listings; US price not checked)",
                   url="https://www.chinahobbyline.com.au/cnhl-black-series-2200mah-3s-11-1v-40c-lipo-battery.html",
                   note="(V) 25x34.5x108 mm, ~183 g"),
    "3S1500": dict(name="CNHL Black 3S 1500 mAh 100C", s=3, Ah=1.5, C=100, mass_g=143.5, dims=(74, 34, 28.5), conn="XT60",
                   price="n/a (techrolk, out of stock) / An/a (CNHL AU, in stock)",
                   url="https://www.chinahobbyline.com.au/cnhl-black-series-1500mah-11-1v-3s-100c-lipo-battery.html",
                   note="(V) 28.5x34x74 mm, 143.5 g incl. leads"),
    "3S850": dict(name="CNHL MiniStar 3S 850 mAh 70C", s=3, Ah=0.85, C=70, mass_g=86.0, dims=(62, 30, 25), conn="XT30/XT60",
                  price="n/a, in stock (Pyrodrone 2026-12-04)",
                  url="https://pyrodrone.com/products/cnhl-ministar-850mah-11-1v-3s-70c-lipo-battery",
                  note="(V) 25x30x62 mm, 86 g incl. leads (one EU listing says 33 mm thick)"),
}

# ------------------------------------------------------------------ servos
SERVOS = {
    "SavoxKST": dict(name="Savox SV-1250MGP / SW-0250MGP / KST X10 (1:30 set)", mass_g=26.8, dims=(40, 14, 34),
                     torque_kgcm=7.0, price="n/a each", url="https://savox-servo.com/en/product/SW-0250MGplus/",
                     note="(B) 241.4 g for 9; waterproof (SW) / HV"),
    "ES08MAII": dict(name="EMAX ES08MA II 12 g metal gear", mass_g=12.9, dims=(23, 11.5, 24), torque_kgcm=1.6,
                     price="n/a, in stock (scaleflying)", url="https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html",
                     note="(V) 23x11.5x24 mm, 12 g (12.9 g with lead), 1.6 kg-cm @ 4.8 V; not waterproof"),
    "ES9051": dict(name="EMAX ES9051 4.1 g digital", mass_g=4.6, dims=(19.7, 8.3, 23.2), torque_kgcm=0.8,
                   price="n/a, in stock (EMAX USA)", url="https://shop.emax-usa.com/products/emx-sv-0272-es9051",
                   note="(V) 19.74x8.34x23.25 mm, 4.1 g (+0.5 g lead est.), 0.8 kg-cm @ 4.8 V, plastic gears; not waterproof"),
}

# ------------------------------------------------------------------ avionics tiers (g)
AVIONICS = {
    "full": dict(mass_g=141.5, P_W=6.0, fc_dims=(43, 41, 8),
                 desc="(B) 1:30 stack: ARK FPV + ARK 4IN1 + ARK PAB + CANnode + GPS + SiK + RX + sonar + Holybro UBEC"),
    "compact": dict(mass_g=57.0, P_W=3.0, fc_dims=(43, 41, 8),
                    desc="(A) ARK FPV 7.5 g + ARK 4IN1 14.5 g + ARK PAB 11.5 g + ARK SAM GPS MINI 8 g (all B, vendor_parts.csv) "
                         "+ RadioMaster RP1 ELRS RX ~1 g + 5 A BEC ~7 g + AS5600 wand 1.5 g + mounts ~6 g (estimates). "
                         "Drops the SiK radio (ELRS telemetry), CANnode, sonar and 48 g UBEC."),
    "micro": dict(mass_g=35.0, P_W=2.5, fc_dims=(30, 30, 8),
                  desc="(A) 20x20/30x30 wing FC + 4x 20-30 A individual ESCs + ELRS RX + mini GPS (no ARK carry-over)"),
}
ARK_4IN1_DIMS = (43.0, 41.0, 7.6)   # (B) vendor STEP
ARK_FPV_DIMS = (36.5, 36.0, 8.3)    # (B)

# ------------------------------------------------------------------ access / human factors (A, ergonomic estimates)
ACCESS = dict(finger_mm=20.0, two_finger_pinch_mm=40.0, hand_entry_mm=(60.0, 80.0),
              hex_driver_shaft_mm=3.0, hex_driver_len_mm=100.0, xt60_body_mm=(16.0, 8.2), xt30_body_mm=(10.0, 5.0))
BED_MM = (220.0, 220.0, 250.0)   # Ender-3 V3 SE build volume (B, cad/README.md)
