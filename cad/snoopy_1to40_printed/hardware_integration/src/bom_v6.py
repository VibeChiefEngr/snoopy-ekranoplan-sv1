"""Master COTS BOM for v6 (nothing ordered). xyz = aircraft frame (mm) from the roll-up CSV. Status: CONFIRMED = spec read from a vendor/listing page today;
ASSUMED = estimate or not verifiable (flagged)."""
import csv, os
H = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); ROOT = os.path.abspath(H + '/..')
R = [r for r in csv.DictReader(open(ROOT + '/reports/v6_mass_cg_lw_7x5_v64_2026-12-05.csv')) if not r['item'].startswith('TOTAL')]
def xyz(sub):
    for r in R:
        if sub in r['item']: return r['x_mm'], r['y_mm'], r['z_mm']
    return '', '', ''
A = 'https://arkelectron.com/product/'
V = 'vendor_step/raw/'
B = [  # part, qty, model, mass_each_g, rollup key, step source, price_each_usd, url, status, note
 ('Flight controller', 1, 'ARK FPV (ArduPilot, STM32H743)', 7.5, 'ARK FPV FC', V + 'ARK_FPV_Rev_1.0.step (vendor, 885 solids)', 194.99, A + 'ark-fpv-flight-controller/', 'CONFIRMED', 'ships PX4; flash ArduPilot; 9 PWM, CAN, I2C on GPS port'),
 ('4-in-1 ESC', 1, 'ARK 4IN1 ESC, solder pads (ARK32)', 14.5, 'ARK 4IN1 ESC', V + 'ARK_4_IN_1_ESC_Rev_3.1_With_Solder_Pads.step', 218.50, A + 'ark-4in1-esc/', 'CONFIRMED', '50 A/ch cont, 3S-8S; includes dampers + FC cable; oversized'),
 ('Power module', 1, 'ARK 12S PAB (INA238, 5.2 V 6 A)', 11.5, 'ARK 12S PAB', V + 'ARK_12S_PAB_Power_Module_Rev_3.0.step', 100.00, A + 'ark-12s-pab-power-module/', 'CONFIRMED', 'spec 4S-12S: 3S pack is below spec late in flight (risk)'),
 ('GPS + mag', 1, 'ARK SAM GPS MINI (SAM-M10Q + IIS2MDC)', 8.0, 'ARK SAM GPS MINI', V + 'ARK_SAM_GPS_PCB_MINI_Rev_1.0.step', 75.00, A + 'ark-sam-gps-mini/', 'CONFIRMED', ''),
 ('RC receiver', 1, 'RadioMaster RP1 Ver.2 ELRS 2.4 GHz + 65 mm T antenna', 2.2, 'RadioMaster RP1', 'rough model vendor_step/modeled/radiomaster_rp1_v2_rx.step (13x11x3)', 18.99, 'https://radiomasterrc.com/products/rp1-expresslrs-2-4ghz-nano-receiver', 'CONFIRMED', 'RadioMaster n/a; Amazon/HobbyTown n/a'),
 ('EDF', 2, 'Turbines-RC AEO-XF3011B 30 mm 11-blade + M1306-8000KV (CCW)', 25.8, '2 x AEO', 'rough model vendor_step/modeled (58x32x32, length 40 ASSUMED)', 38.0, 'https://www.turbines-rc.com/en/edf-combos-configurator/3551-edf-shrouded-fan-aeo-rc-power-x-30mm-11-blades-2s-motor-8000kv-ccw.html', 'CONFIRMED (mass/current); length ASSUMED', '35.75 EUR incl tax (~n/a); 15.2 A/197 g at 11.1 V, 17.6 A/211 g at 12.6 V; 10600 Kv is a 2S unit - rejected'),
 ('Contra motor + props', 1, 'Himax CR2805-1430 contra combo with APC 7x5E/7x5EP', 62.8, 'Himax CR2805', 'rough model vendor_step/modeled (mass ESTIMATE)', 119.99, 'https://mpihobby.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo', 'ASSUMED (mass 62.8 g, per-rotor current 9-11 A)', 'weigh on receipt; props separate row'),
 ('Props', 1, 'APC 7x5E + 7x5EP pair (6x4 fallback)', 15.9, 'APC 7x5E', 'rough', 0.0, '(in the Himax combo)', 'ASSUMED', 'APC 0.28 oz each'),
 ('Battery', 1, 'CNHL Black Series Ver.2.0 3S 1300 mAh 130C with XT60 (stock no. 1301303BK)', 113.0, 'CNHL Black 3S', 'rough model vendor_step/modeled/cnhl_black_3s1300_v2_130c.step (78x39x19, 12 AWG leads, XT60)', 15.99, 'https://chinahobbyline.com/products/cnhl-black-series-1300mah-11-1v-3s-100c-lipo-battery-with-xt60-plug', 'CONFIRMED (listing: 78*39*19 mm +-1-5, 113 g +-5, 12# leads)', 'v6.4 choice (was 78x35x28 / 125 g); shoe/tray regenerated for the 39 mm width; weigh on receipt'),
 ('Servo BEC', 1, 'Pololu 5V 5A step-down regulator D24V50F5 (item 2851), 17.8x20.3x8.8 mm', 3.0, 'Pololu D24V50F5', 'box envelope 20.3x8.8x17.8 (no vendor STEP read)', 32.95, 'https://www.pololu.com/product/2851', 'CONFIRMED (price, mass, dims, 6-38 V in, 5 A typ); stock count not read (backorders allowed); alt D36V28F5 #3782 n/a 3.3 g 3.2 A 498 in stock', 'powers all 4 servos; 3S input 10-12.6 V is fine (dropout < 1 V); ~0.9 efficiency'),
 ('Servo', 4, 'EMAX ES08MA II 12 g metal gear (aileron, flap, rudder, elevator)', 13.0, 'ES08MA II aileron', 'rough 23x11.5x24 in v6 servo bay/fins', 8.99, 'https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html', 'CONFIRMED (spec); stall current ASSUMED 0.7 A', '12.0 g (12.9 with lead), stall 1.6/2.0 kg.cm at 4.8/6 V, 0.2 A/60 deg working; n/a.49 across stores; includes horns'),
 ('Camera', 1, 'RunCam Thumb (original, 52x19x13, 9.8 g) on PETG cradle', 9.8, 'RunCam Thumb', 'rough model vendor_step/modeled', 79.99, 'https://www.team-blacksheep.com/products/product:6150', 'ASSUMED (kept: original Thumb in the existing cradle; listing mixes Thumb/Thumb Pro)', 'Thumb Pro is 16 g, 54x25.5x21, needs 5 V 0.5 A: does NOT fit the v6 cradle. No VTX in baseline (records to SD)'),
 ('Height sensor (ToF)', 1, 'Pololu VL53L1X carrier #3415 (alt: VL53L4CD #3692, Adafruit 3967/5396)', 0.5, 'ToF module', 'rough 17.8x12.7x4.4 chip face down (chip offset ASSUMED)', 13.95, 'https://www.pololu.com/product/3415', 'CONFIRMED', 'ArduPilot RNGFND TYPE 16/28, I2C 0x29'),
 ('Wand angle sensor', 1, 'Adafruit AS5600 breakout #6357', 1.5, 'AS5600 board', 'rough in pod', 6.0, 'https://www.adafruit.com/product/6357', 'ASSUMED (price not reliably read)', 'I2C 0x36; needs ArduPilot Lua; in stock on page'),
 ('Wand magnets/spring/pin', 1, '6x2.5 diametric N42 + 6x3 + steel disc + music-wire torsion spring + 3 mm SS pin', 2.2, 'Diametric magnet', 'modeled (v6 wand)', 0.0, '(McMaster / K&J families, unverified)', 'ASSUMED', ''),
 ('ToF window', 1, 'PMMA/PC 1.2 mm clear, 12x10', 0.2, 'ToF PMMA window', 'modeled STDIN_tof_window', 0.0, '(cut from McMaster 8560K-type acrylic sheet, unverified)', 'ASSUMED', 'ST AN5231: window <1.5 mm, gasket required'),
 ('ToF gasket', 1, 'black closed-cell foam / printed TPU 0.8 mm with septum', 0.05, 'ToF black gasket', 'modeled STDIN_tof_gasket', 0.0, '(unsourced)', 'ASSUMED', ''),
 ('Hinge pins', 1, 'stainless spring wire 1.5 mm (and 2 mm), cut to length; SS dowel where short', 13.0, 'hinge-pin allowance', 'NOT modeled (hole clearance +0.15-0.2 mm in print)', 0.0, '(McMaster 9xxx families, JS-gated, unverified)', 'ASSUMED', 'allowance pending hinge-line audit'),
 ('Pushrods', 1, 'stainless spring wire 1.0-1.2 mm, Z-bend at servo + 6 metal clevises/EZ-connectors', 7.9, 'SS spring-wire pushrods', 'NOT modeled (straight runs 50-55 mm)', 0.0, '(hobby/McMaster, unverified)', 'ASSUMED', ''),
 ('Brass sleeves + PTFE dry lube', 1, 'brass tube sleeves (flap torque horn x2, wand hub) + dry PTFE spray', 0.9, 'brass sleeves', 'wand hub bore modeled', 0.0, '(unverified)', 'ASSUMED', ''),
 ('Wiring', 1, 'itemised: 12/18/20/22/28/30 AWG silicone + JST-GH/SH + XT60 + 3.5 mm bullets (see wire table)', 99.1, 'wiring P1', 'n/a', 0.0, '(unverified)', 'ASSUMED (estimates from copper area)', 'reports/wire_table_v6_2026-12-05.csv'),
 ('Pitot port (optional)', 1, 'MS4525-class sensor + 45x3x3 tube path reserved in the nose', 0.0, 'RESERVE', 'RESERVE_pitot_tube box', 0.0, '', 'ASSUMED', 'not in baseline mass (~1.7 g if fitted)'),
 ('Ballast', 1, 'lead in nose pod (BALLAST_POD_nose) + lead/steel trim in starboard float nose', 62.0, 'TRIM ballast', 'pod modeled', 0.0, '', 'ASSUMED', 'see roll-up for exact grams'),
]
out = ROOT + '/reports/master_bom_v64_2026-12-05.csv'
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['part', 'qty', 'model', 'mass_each_g', 'mass_total_g', 'x_mm', 'y_mm', 'z_mm', 'step_source', 'price_each_usd', 'url', 'status', 'note'])
    tot_price = 0
    for b in B:
        x, y, z = xyz(b[4]); w.writerow([b[0], b[1], b[2], b[3], round(b[3] * b[1], 2), x, y, z, b[5], b[6], b[7], b[8], b[9]]); tot_price += b[1] * b[6]
print(out, 'priced total (verified/estimated rows only) $%.2f' % tot_price)
