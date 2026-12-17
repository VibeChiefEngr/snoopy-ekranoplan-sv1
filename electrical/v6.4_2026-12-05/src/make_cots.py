import csv, json, os
R = '<repo>/cad/snoopy_1to40_printed'
OUT = os.path.abspath(os.path.dirname(__file__) + '/../cots')
cg = {r['instance']: r for r in csv.DictReader(open(R + '/hardware_integration/asm_v10_v64_7x5/mass_cg.csv'))}
def pos(*names):
    ps = [cg[n] for n in names]
    m = sum(float(p['mass_g']) for p in ps)
    return tuple(round(sum(float(p[k]) * float(p['mass_g']) for p in ps) / m, 1) for k in ('cgx', 'cgy', 'cgz'))
wire = [r for r in csv.DictReader(open(R + '/reports/wire_table_v6_2026-12-05.csv'))]
wire_mass = round(sum(float(r['mass_g']) for r in wire), 1)
VS = 'vendor_step'  # relative to hardware_integration/
E = 'electrical/v6.4_2026-12-05/cad/snoopy_electrical_v6.4.step'
rows = [
 # item, qty, part number, vendor url, price_each_usd, mass_each_g, dims_mm, position (instances or xyz), connector, supply, current, status, step, note
 ('Battery 3S LiPo 1300 mAh 130C', 1, 'CNHL Black Series Ver.2.0, stock no. 1301303BK', 'https://chinahobbyline.com/products/cnhl-black-series-1300mah-11-1v-3s-100c-lipo-battery-with-xt60-plug', 15.99, 113.0, '78 x 39 x 19', pos('BATT_3S1300'), 'XT60 male, 12 AWG', 'source: 11.1 V nom / 12.6 V full', '25 A cruise / 57 A burst', 'VERIFIED (listing, v6.4 lock); weight +-5 g', f'{VS}/modeled/cnhl_black_3s1300_v2_130c.step (rough)', 'weigh on receipt'),
 ('XT60 pair (pack male + tray female holder)', 1, 'XT60 (Amass or equivalent)', '(generic)', 0.0, 0.0, '15.8 x 8.2 x 16', (300.0, 0.0, 36.0), 'XT60, 60 A cont', 'VBAT', '57 A burst', 'ASSUMED (mass in pack + P1)', 'in PETG_tray_xt60_v6.step (holder)', 'blind-mate in the tray cage'),
 ('Power module, INA238 + 5.2 V 6 A', 1, 'ARK 12S PAB Power Module Rev 3.0', 'https://arkelectron.com/product/ark-12s-pab-power-module/', 100.00, 11.5, '37 x 22 x 13', pos('ARK_PAB_12S'), 'solder pads (12 AWG) + 6p Molex CLIK-Mate 2.0 mm', 'in 4S-12S (10 V min @ 6 A out) -> 3S is out of spec late in flight', '5.2 V 6 A out (OCP), 100 A pass-through', 'VERIFIED (ARK docs 2026-12-05: INA238 at 0x45, CLIK-Mate output)', f'{VS}/raw/ARK_12S_PAB_Power_Module_Rev_3.0.step (vendor)', 'Param notes say INA238 0x40: ARK docs say 0x45'),
 ('4-in-1 ESC', 1, 'ARK 4IN1 ESC Rev 3.1 (solder pads), ESC-firmware/ARK32', 'https://arkelectron.com/product/ark-4in1-esc/', 218.50, 14.5, '43.0 x 40.5 x 7.6', pos('ARK_ESC_4IN1'), 'battery pads, motor pads, 8p JST-SH FC (vendor cable)', '3S-8S', '50 A/ch cont, 75 A burst; 450 uF bulk', 'VERIFIED (ARK docs)', f'{VS}/raw/ARK_4_IN_1_ESC_Rev_3.1_With_Solder_Pads.step (vendor)', 'ESC end of the FC cable is JST-SH 8p, FC end JST-GH 8p'),
 ('Flight controller', 1, 'ARK FPV Rev 1.0 (STM32H743), ArduPilot Plane', 'https://arkelectron.com/product/ark-fpv-flight-controller/', 194.99, 7.5, '36 x 36 x 8', pos('ARK_FPV_FC'), 'JST-GH (PWM-UART4 8p, RC 4p, GPS 6p, TELEM, CAN, VTX), JST-SH (PWM EXTRA 6p, SPI)', 'VBAT 5.5-54 V via ESC cable', '0.5 A (incl. heater); 5 V rail 2 A out, unfused', 'VERIFIED (ARK docs pinout)', f'{VS}/raw/ARK_FPV_Rev_1.0.step (vendor)', '9 PWM: CH1-4 DShot, CH5-8 servos, CH9 spare'),
 ('GPS + compass', 1, 'ARK SAM GPS MINI (SAM-M10Q + IIS2MDC)', 'https://arkelectron.com/product/ark-sam-gps-mini/', 75.00, 8.0, '32.25 x 16 x 8', pos('ARK_SAM_GPS_MINI'), 'JST-GH 6p (UART + I2C)', '5 V', '20 mA max', 'VERIFIED (ARK docs)', f'{VS}/raw/ARK_SAM_GPS_PCB_MINI_Rev_1.0.step (vendor)', 'primary compass; FC mag off'),
 ('RC receiver ELRS 2.4 GHz', 1, 'RadioMaster RP1 Ver.2 + 65 mm T antenna', 'https://radiomasterrc.com/products/rp1-expresslrs-2-4ghz-nano-receiver', 18.99, 2.2, '13 x 11 x 3', pos('RX_RP1'), 'solder pads -> JST-GH 4p (FC RC)', '5 V', '~0.1 A (ASSUMED)', 'VERIFIED price/mass (v6.3 lock)', f'{VS}/modeled/radiomaster_rp1_v2_rx.step (rough)', 'CRSF; ELRS MAVLink mode optional'),
 ('Servo BEC 5 V 5 A', 1, 'Pololu D24V50F5 (item 2851)', 'https://www.pololu.com/product/2851', 32.95, 3.0, '17.8 x 20.3 x 8.8', pos('BEC_5V_D24V50F5'), 'solder (VIN/GND/VOUT), EN + PG unused', '6-38 V in', '5 A typ out', 'VERIFIED (Pololu page, v6.4); stock count not read', 'box envelope in placements (no vendor STEP)', 'alt D36V28F5 #3782 n/a, 3.2 A'),
 ('Servo-bus reservoir capacitor', 1, '470 uF 10 V low-ESR electrolytic (e.g. Panasonic FR series)', '(generic)', 0.50, 1.0, 'dia 8 x 12', None, 'solder on servo bus', '5 V', 'transient', 'ASSUMED (part, price)', 'rough cylinder in snoopy_electrical_v6.4.step', 'at the servo bay'),
 ('Diode-OR for RP1 backup (PROPOSED)', 1, 'Schottky SS14 / BAT60A', '(generic)', 0.30, 0.1, 'SMA / SOD-323', None, 'solder inline in the B3 lead', '5.2 V', '<0.2 A', 'ASSUMED (new in this pack)', 'not modelled (inline)', 'stops the PAB 5.2 V back-feeding the FC 5 V rail'),
 ('I2C splice + 3.3 V LDO (PROPOSED)', 1, 'perfboard splice + AP2112K-3.3 (600 mA) or similar', '(generic)', 3.00, 1.0, '15 x 10 x 3', None, 'JST-GH 6p in/out (GPS), JST-SH 4p (sensor trunk)', '5 V in, 3.3 V out', '~30 mA', 'ASSUMED (new in this pack)', 'rough box in snoopy_electrical_v6.4.step', 'wire table says the trunk carries 3V3; this is where it comes from'),
 ('Servo aileron (CH5)', 1, 'EMAX ES08MA II 12 g metal gear', 'https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html', 8.99, 13.0, '23 x 11.5 x 24', pos('SERVO_aileron'), 'JR 3-pin, re-pinned/soldered', '4.8-6 V (5 V bus)', '0.2 A working, ~0.7 A stall (ASSUMED)', 'VERIFIED spec (v6.3 lock); stall current ASSUMED', f'{VS}/modeled/emax_es08ma2_servo.step (rough)', 'CH5 PWM from FC PWM EXTRA'),
 ('Servo flap (CH6)', 1, 'EMAX ES08MA II 12 g metal gear', 'https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html', 8.99, 13.0, '23 x 11.5 x 24', pos('SERVO_flap'), 'JR 3-pin, re-pinned/soldered', '4.8-6 V (5 V bus)', '0.2 A working, ~0.7 A stall (ASSUMED)', 'VERIFIED spec (v6.3 lock); stall current ASSUMED', f'{VS}/modeled/emax_es08ma2_servo.step (rough)', 'CH6 PWM from FC PWM EXTRA'),
 ('Servo rudder (CH7)', 1, 'EMAX ES08MA II 12 g metal gear', 'https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html', 8.99, 13.0, '23 x 11.5 x 24', pos('SERVO_rudder'), 'JR 3-pin, re-pinned/soldered', '4.8-6 V (5 V bus)', '0.2 A working, ~0.7 A stall (ASSUMED)', 'VERIFIED spec (v6.3 lock); stall current ASSUMED', f'{VS}/modeled/emax_es08ma2_servo.step (rough)', 'CH7 PWM from FC PWM EXTRA'),
 ('Servo elevator (CH8)', 1, 'EMAX ES08MA II 12 g metal gear', 'https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html', 8.99, 13.0, '23 x 11.5 x 24', pos('SERVO_elevator'), 'JR 3-pin, re-pinned/soldered', '4.8-6 V (5 V bus)', '0.2 A working, ~0.7 A stall (ASSUMED)', 'VERIFIED spec (v6.3 lock); stall current ASSUMED', f'{VS}/modeled/emax_es08ma2_servo.step (rough)', 'CH8 PWM from FC PWM EXTRA'),
 ('EDF 30 mm 11-blade + 8000 kV', 2, 'Turbines-RC AEO-XF3011B + M1306-8000KV (CCW)', 'https://www.turbines-rc.com/en/edf-combos-configurator/3551-edf-shrouded-fan-aeo-rc-power-x-30mm-11-blades-2s-motor-8000kv-ccw.html', 38.00, 25.8, '58 x 32 x 32 (length 40 ASSUMED)', pos('EDF_L', 'EDF_R'), '3 x 3.5 mm bullets', 'VBAT via ESC', '15.2 A @ 11.1 V, 17.6 A @ 12.6 V', 'VERIFIED mass/current; length ASSUMED', f'{VS}/modeled/aeo_powerx_30mm_edf.step (rough)', '10600 kV is a 2S unit, rejected'),
 ('Contra-rotating motor combo', 1, 'Himax CR2805-1430 + APC 7x5E/7x5EP', 'https://mpihobby.com/products/himax-cr28051430-contra-rotating-motor-and-propeller-combo', 119.99, 62.8, 'dia 28 x 70 (rough)', pos('CONTRA_CR2805'), '2 x 3 phase leads, soldered + potted', 'VBAT via ESC', '9-11 A per rotor (ASSUMED), 10.5-13 A with 7x5', 'ASSUMED (mass, current)', f'{VS}/modeled/himax_cr2805_contra.step (rough)', 'props listed in the master BOM'),
 ('ToF height sensor', 1, 'Pololu VL53L1X carrier #3415 (alt VL53L4CD #3692)', 'https://www.pololu.com/product/3415', 13.95, 0.5, '17.8 x 12.7 x 4.4', pos('TOF_module'), 'JST-SH 4p (I2C)', '3.3 V (2.6-5.5 V)', '~20 mA', 'VERIFIED price (v6.3 lock)', 'v6_parts/STDIN_tof_module.step (rough)', 'I2C 0x29, behind 1.2 mm PMMA window'),
 ('Wand angle sensor', 1, 'Adafruit AS5600 breakout #6357', 'https://www.adafruit.com/product/6357', 6.00, 1.5, '25 x 18 x 2 (approx)', pos('WAND_as5600'), '30 AWG soldered, potted in pod', '3.3 V', '~10 mA', 'ASSUMED (price not read reliably)', 'v6_parts/STDIN_as5600_wall.step (rough)', 'I2C 0x36, ArduPilot Lua driver'),
 ('Camera (records to SD)', 1, 'RunCam Thumb (original)', 'https://www.team-blacksheep.com/products/product:6150', 79.99, 9.8, '52 x 19 x 13', pos('CAM_runcam_thumb'), '1.25 mm 2-pin power lead + micro-USB', '5 V', '280 mA', 'VERIFIED power (RunCam manual: 5 V 280 mA, no battery); price varies n/a', 'v6_parts/STDIN_runcam_thumb.step (rough)', 'needs a 5 V feed: C2 from PAB 5.2 V (new)'),
 ('Pitot / airspeed (OPTIONAL, not fitted)', 0, 'MS4525DO-class I2C sensor + tube', '(not sourced)', 0.0, 1.7, 'tube path 45 x 3 x 3 reserved', (-22.5, 0.0, 71.0), 'JST-GH 4p (I2C)', '3.3-5 V', '~3 mA', 'ASSUMED (reserve only)', 'RESERVE_pitot_tube box', 'I2C 0x28, ARSPD_TYPE 1'),
 ('Wiring harness (wire table v6, 21 rows + P7)', 1, '12/18/20/22/28/30 AWG silicone, JST-GH/SH, 3.5 mm bullets, shrink, potting', '(generic)', 25.00, wire_mass, 'see wire table', (567.0, 9.8, 62.8), 'soldered + heat-shrink; no WAGO', '-', '-', 'ASSUMED (masses from copper area, price estimate)', 'harness tubes in snoopy_electrical_v6.4.step', 'reports/wire_table_v6_2026-12-05.csv'),
 ('Wing-root disconnect J2 (I2C to the port wing)', 1, 'JST-SH 4-pin inline pair', '(generic)', 0.50, 0.0, '8 x 6 x 4', None, 'JST-SH 4p, sealed + conformal coat', '3.3 V', '<30 mA', 'ASSUMED (mass in harness X2)', 'rough box in snoopy_electrical_v6.4.step', 'wings detach here'),
 ('Camera power lead C2 (NEW)', 1, '26 AWG twisted pair 150 mm + 1.25 mm 2p plug', '(generic)', 0.50, 0.6, '150 mm', (243.0, 8.0, 100.0), 'CLIK-Mate tap at PAB / 1.25 mm 2p at camera', '5.2 V', '0.28 A', 'ASSUMED (new in this pack)', 'harness tube in STEP', 'not in the v6.4 mass roll-up'),
]
# rough positions for the proposed/rough items (set by cad_phase2.py, read back if present)
extra = {}
pf = os.path.abspath(os.path.dirname(__file__) + '/../cad/extra_parts.json')
if os.path.exists(pf): extra = json.load(open(pf))
EXTRA_MAP = {'Wing-root disconnect J2 (I2C to the port wing)': 'J2_wingroot_JST_SH4', 'Servo-bus reservoir capacitor': 'C1_cap_470uF', 'I2C splice + 3.3 V LDO (PROPOSED)': 'U7_splice_3v3', 'Diode-OR for RP1 backup (PROPOSED)': 'U7_splice_3v3'}
hdr = ['id', 'item', 'qty', 'part_number', 'vendor_url', 'price_each_usd', 'price_total_usd', 'mass_each_g', 'mass_total_g', 'dims_mm', 'x_mm', 'y_mm', 'z_mm',
       'connector', 'supply_voltage', 'current', 'status', 'step_or_rough_model', 'note']
out = []
for i, r in enumerate(rows, 1):
    item, qty, pn, url, pr, m, dims, p, conn, sup, cur, st, step, note = r
    if p is None:
        e = extra.get(EXTRA_MAP.get(item, ''), {})
        p = tuple(e.get('xyz', ('', '', '')))
    out.append([f'E{i:02d}', item, qty, pn, url, f'{pr:.2f}', f'{pr*qty:.2f}', m, round(m * qty, 1), dims, *p, conn, sup, cur, st, step, note])
mt = round(sum(float(o[8]) for o in out), 1); ct = round(sum(float(o[6]) for o in out), 2)
av = [o for o in out if not o[1].startswith(('Battery', 'EDF', 'Contra', 'Servo a', 'Servo f', 'Servo r', 'Servo e', 'Wiring', 'Camera power', 'Camera'))]
mav = round(sum(float(o[8]) for o in av), 1); cav = round(sum(float(o[6]) for o in av), 2)
with open(OUT + '/electrical_cots_v64.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(out)
    w.writerow(['TOTAL', 'all electrical (incl. battery, motors, servos, harness)', '', '', '', '', f'{ct:.2f}', '', mt] + [''] * 10)
    w.writerow(['SUBTOTAL', 'avionics + power electronics + sensors only', '', '', '', '', f'{cav:.2f}', '', mav] + [''] * 10)
# markdown
L = ['# Project Snoopy v6.4 - electrical COTS table (2026-12-05)', '',
     'Positions are aircraft coordinates in mm (x aft from the bow tip, y + to port, z up from the hull datum), taken from the v6.4 7x5 assembly centroids (`asm_v10_v64_7x5/mass_cg.csv`) unless marked rough. '
     'Prices are the v6.3/v6.4 COTS-lock figures in USD (not re-checked tonight); specs for the ARK parts and the RunCam were re-checked against the vendor docs tonight. Nothing ordered.', '',
     f'**Total electrical mass {mt} g, cost ${ct:.2f}** (incl. battery, motors, servos, harness). Avionics + power + sensors only: **{mav} g, ${cav:.2f}**.', '',
     '| id | item | qty | part number | $ each | g total | dims mm | x, y, z mm | connector | supply / current | status | model |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
for o in out:
    xyz = ', '.join(str(v) for v in o[10:13]) if o[10] != '' else '-'
    L.append(f'| {o[0]} | [{o[1]}]({o[4]}) | {o[2]} | {o[3]} | {o[5]} | {o[8]} | {o[9]} | {xyz} | {o[13]} | {o[14]}; {o[15]} | {o[16]} | {o[17]} |' if o[4].startswith('http') else
             f'| {o[0]} | {o[1]} | {o[2]} | {o[3]} | {o[5]} | {o[8]} | {o[9]} | {xyz} | {o[13]} | {o[14]}; {o[15]} | {o[16]} | {o[17]} |')
L += ['', 'Notes: ' + '; '.join(f'{o[0]}: {o[18]}' for o in out if o[18])]
open(OUT + '/electrical_cots_v64.md', 'w').write('\n'.join(L) + '\n')
json.dump(dict(mass_total_g=mt, cost_total_usd=ct, mass_avionics_g=mav, cost_avionics_usd=cav, wire_mass_g=wire_mass), open(OUT + '/totals.json', 'w'), indent=1)
print(mt, ct, mav, cav, wire_mass)
