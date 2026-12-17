"""Generate the Project Snoopy v6.4 electrical system schematic (KiCad 9, hierarchical, 3 sub-sheets).
Custom block symbols per module (lib 'snoopy'), labelled pins grouped by connector; nets by labels."""
import uuid, os, re, json
OUT = os.path.join(os.path.dirname(__file__), '..', 'kicad')
PROJ = 'snoopy_electrical'
NS = uuid.UUID('7d5c1f6e-1a2b-4c3d-9e8f-000000006400')
def U(s): return str(uuid.uuid5(NS, s))
def q(s): return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
G = 2.54
LIBDESC = {}
def snap(v): return round(v / 1.27) * 1.27
FONT = '(effects (font (size 1.27 1.27)))'
HIDE = '(effects (font (size 1.27 1.27)) (hide yes))'

POWER_LIB = open('/usr/share/kicad/symbols/power.kicad_sym').read()
def lib_extract(name):
    i = POWER_LIB.find('(symbol "%s"' % name); d = 0
    for j in range(i, len(POWER_LIB)):
        if POWER_LIB[j] == '(': d += 1
        elif POWER_LIB[j] == ')':
            d -= 1
            if d == 0: break
    return POWER_LIB[i:j + 1].replace('(symbol "%s"' % name, '(symbol "power:%s"' % name, 1)

# ---------------- module (block symbol) definitions ----------------
# rows: ('pin', name, etype, net, number)  net None -> no-connect ; ('hdr', text) ; ('gap',)
class Mod:
    def __init__(s, lib, ref, value, left, right, desc='', ds='', note='', dnp=False, fill='background'):
        s.lib, s.ref, s.value, s.left, s.right, s.desc, s.ds, s.note, s.dnp = lib, ref, value, left, right, desc, ds, note, dnp
        s.fill = fill
        nl = max([len(r[1]) for r in left if r[0] in ('pin', 'hdr')] + [0])
        nr = max([len(r[1]) for r in right if r[0] in ('pin', 'hdr')] + [0])
        w = (nl + nr) * 1.05 + 6
        w = max(w, 20)
        s.W = (int(w / 5.08) + 1) * 5.08
        s.rows = max(len(left), len(right))
        s.H = (s.rows + 1) * G
    def pin_list(s):
        out = []
        for side, rows in (('L', s.left), ('R', s.right)):
            for i, r in enumerate(rows):
                y = s.H / 2 - G * (i + 1)
                if r[0] == 'pin':
                    x = -s.W / 2 - G if side == 'L' else s.W / 2 + G
                    nm = re.sub(r'^\d+ ', '', r[1]).replace(' (', '(')
                    out.append(dict(side=side, name=nm, etype=r[2], net=r[3], num=r[4], x=x, y=y))
        return out
    def libsym(s):
        L = [f'(symbol "snoopy:{s.lib}" (pin_names (offset 0.762)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
             f'(property "Reference" {q(s.ref.rstrip("0123456789"))} (at {-s.W/2} {s.H/2 + 1.27} 0) (effects (font (size 1.27 1.27)) (justify left)))',
             f'(property "Value" {q(s.lib)} (at {-s.W/2} {-s.H/2 - 1.27} 0) (effects (font (size 1.27 1.27)) (justify left)))',
             f'(property "Footprint" "" (at 0 0 0) {HIDE})',
             f'(property "Datasheet" {q(s.ds)} (at 0 0 0) {HIDE})',
             f'(property "Description" {q(LIBDESC.setdefault(s.lib, s.desc))} (at 0 0 0) {HIDE})',
             f'(symbol "{s.lib}_0_1" (rectangle (start {-s.W/2} {s.H/2}) (end {s.W/2} {-s.H/2}) (stroke (width 0.254) (type default)) (fill (type {s.fill})))']
        for side, rows in (('L', s.left), ('R', s.right)):
            for i, r in enumerate(rows):
                y = s.H / 2 - G * (i + 1)
                if r[0] == 'hdr':
                    x = -s.W / 2 + 0.8 if side == 'L' else s.W / 2 - 0.8
                    j = 'left' if side == 'L' else 'right'
                    L.append(f'(text {q(r[1])} (at {x} {y} 0) (effects (font (size 1.0 1.0) (italic yes) (color 0 90 160 1)) (justify {j})))')
        L.append(')')
        L.append(f'(symbol "{s.lib}_1_1"')
        for p in s.pin_list():
            ang = 0 if p['side'] == 'L' else 180
            L.append(f'(pin {p["etype"]} line (at {p["x"]} {p["y"]} {ang}) (length {G}) (name {q(p["name"])} {FONT}) (number {q(p["num"])} (effects (font (size 1.0 1.0)))))')
        L.append(')')
        L.append('(embedded_fonts no))')
        return '\n'.join(L)

def P(name, etype, net, num): return ('pin', name, etype, net, str(num))
H = lambda t: ('hdr', t)
GAP = ('gap',)

# ---------------- the system ----------------
S2, S3, S4 = 'power', 'fc_comms', 'actuators'
sheets = {S2: [], S3: [], S4: []}
place = {}
def add(sheet, m, x, y):
    sheets[sheet].append(m); place[m.ref] = (x, y)

# Battery
bt = Mod('LiPo_3S_XT60', 'BT1', 'CNHL Black Ver.2.0 3S 1300 mAh 130C',
         [], [H('11.1 V nom / 12.6 V full'), P('BAT+', 'power_out', 'PACK_P', 1), P('BAT-', 'power_out', 'PACK_N', 2), H('12 AWG leads, XT60 male')],
         desc='3S1P LiPo 1300 mAh 130C, 78x39x19 mm, 113 g, 12 AWG, XT60',
         ds='https://chinahobbyline.com/products/cnhl-black-series-1300mah-11-1v-3s-100c-lipo-battery-with-xt60-plug')
j1 = Mod('XT60_pair', 'J1', 'XT60 (blind-mate in tray)',
         [H('pack side'), P('PACK+', 'passive', 'PACK_P', '1a'), P('PACK-', 'passive', 'PACK_N', '2a')],
         [H('harness side'), P('VBAT_RAW', 'passive', 'VBAT_RAW', '1b'), P('GND', 'passive', 'GND', '2b')],
         desc='XT60 male on pack / XT60 female holder in PETG tray cage, 60 A cont')
pab = Mod('ARK_12S_PAB', 'U1', 'ARK 12S PAB (INA238)',
          [H('battery IN pads (12 AWG)'), P('BAT_IN+', 'power_in', 'VBAT_RAW', 1), P('BAT_IN-', 'power_in', 'GND', 2), GAP,
           H('battery OUT pads (12 AWG)'), P('BAT_OUT+ (via shunt)', 'power_out', 'VBAT_SW', 3), P('BAT_OUT-', 'passive', 'GND', 4)],
          [H('CLIK-Mate 6p 2.0 mm'), P('VBRICK 5.2V (p1+2)', 'power_out', '5V2_PAB', 5), P('SCL (p3)', 'bidirectional', 'I2C1_SCL', 6),
           P('SDA (p4)', 'bidirectional', 'I2C1_SDA', 7), P('GND (p5+6)', 'power_in', 'GND', 8), GAP, H('INA238 0x45, 0.1 mOhm'), H('spec 4S-12S, 10 V min @ 6 A')],
          desc='Power module: INA238 digital V/I monitor (I2C 0x45), 5.2 V 6 A buck, 100 A pads',
          ds='https://docs.arkelectron.com/products/power/ark-12s-pab-power-module/hardware')
bec = Mod('Pololu_D24V50F5', 'U2', 'Pololu D24V50F5 5V 5A',
          [H('20 AWG from PAB OUT pads'), P('VIN 6-38V', 'power_in', 'VBAT_SW', 1), P('GND', 'power_in', 'GND', 2), P('EN (open=on)', 'input', None, 3)],
          [H('22 AWG servo bus'), P('VOUT 5V', 'power_out', '5V_SERVO', 4), P('GND', 'passive', 'GND', 5), P('PG', 'open_collector', None, 6)],
          desc='Synchronous buck 5 V 5 A typ, 6-38 V in, reverse-voltage protected, 17.8x20.3x8.8 mm, 3.0 g',
          ds='https://www.pololu.com/product/2851')
c1 = Mod('CAP_470u', 'C1', '470 uF 10 V low-ESR',
         [P('+', 'passive', '5V_SERVO', 1)], [P('-', 'passive', 'GND', 2)],
         desc='Servo-bus reservoir at the servo bay (x~700), absorbs BEC transients')
d1 = Mod('Schottky_OR', 'D1', 'Schottky diode-OR (proposed)',
         [P('A (5V2_PAB)', 'passive', '5V2_PAB', 1)], [P('K (5V_RX)', 'passive', '5V_RX', 2)],
         desc='e.g. SS14 / BAT60A: lets the PAB 5.2 V back up the RP1 without back-feeding the FC 5 V regulator')
esc = Mod('ARK_4IN1_ESC', 'U3', 'ARK 4IN1 ESC (ARK32)',
          [H('battery pads (12 AWG)'), P('VBAT+', 'power_in', 'VBAT_SW', 'B+'), P('GND', 'power_in', 'GND', 'B-'), GAP,
           H('FC 8p JST-SH (vendor cable)'), P('1 VBAT', 'power_out', 'VBAT_FC', 1), P('2 CURR', 'output', 'ESC_CURR', 2), P('3 TELEM', 'output', 'ESC_TELEM', 3),
           P('4 MOTOR1', 'input', 'DSHOT1', 4), P('5 MOTOR2', 'input', 'DSHOT2', 5), P('6 MOTOR3', 'input', 'DSHOT3', 6), P('7 MOTOR4', 'input', 'DSHOT4', 7), P('8 GND', 'passive', 'GND', 8),
           GAP, P('DEBUG 10p SH', 'passive', None, 'D')],
          [H('M1 EDF-L 18 AWG'), P('M1 A', 'output', 'M1_A', 'M1A'), P('M1 B', 'output', 'M1_B', 'M1B'), P('M1 C', 'output', 'M1_C', 'M1C'),
           H('M2 EDF-R 18 AWG'), P('M2 A', 'output', 'M2_A', 'M2A'), P('M2 B', 'output', 'M2_B', 'M2B'), P('M2 C', 'output', 'M2_C', 'M2C'),
           H('M3 contra FRONT 20 AWG'), P('M3 A', 'output', 'M3_A', 'M3A'), P('M3 B', 'output', 'M3_B', 'M3B'), P('M3 C', 'output', 'M3_C', 'M3C'),
           H('M4 contra REAR 20 AWG'), P('M4 A', 'output', 'M4_A', 'M4A'), P('M4 B', 'output', 'M4_B', 'M4B'), P('M4 C', 'output', 'M4_C', 'M4C')],
          desc='4-in-1 ESC 3S-8S, 50 A/ch cont, 450 uF bulk, DShot300/600 + bidir DShot, onboard current shunt',
          ds='https://docs.arkelectron.com/products/electronic-speed-controller/ark-4in1-esc/hardware')
add(S2, bt, 40.64, 63.5); add(S2, j1, 93.98, 62.23); add(S2, pab, 172.72, 63.5); add(S2, bec, 172.72, 121.92)
add(S2, c1, 274.32, 121.92); add(S2, d1, 274.32, 53.34); add(S2, esc, 101.6, 177.8)

fc = Mod('ARK_FPV', 'U4', 'ARK FPV (STM32H743, ArduPilot Plane)',
         [H('PWM UART4 8p JST-GH (to ESC)'), P('1 VBAT IN', 'power_in', 'VBAT_FC', 'P1'), P('2 CURR_IN', 'input', 'ESC_CURR', 'P2'), P('3 UART4_RX', 'input', 'ESC_TELEM', 'P3'),
          P('4 CH1 DShot', 'output', 'DSHOT1', 'P4'), P('5 CH2 DShot', 'output', 'DSHOT2', 'P5'), P('6 CH3 DShot', 'output', 'DSHOT3', 'P6'), P('7 CH4 DShot', 'output', 'DSHOT4', 'P7'), P('8 GND', 'power_in', 'GND', 'P8'),
          H('PWM EXTRA 6p JST-SH'), P('CH5 aileron', 'output', 'PWM5', 'X1'), P('CH6 flap', 'output', 'PWM6', 'X2'), P('CH7 rudder', 'output', 'PWM7', 'X3'), P('CH8 elevator', 'output', 'PWM8', 'X4'),
          P('CH9 spare', 'output', None, 'X5'), P('GND', 'passive', 'GND', 'X6')],
         [H('RC 4p JST-GH (CRSF, USART6)'), P('5.0V', 'power_out', '5V_RX', 'R1'), P('RX (from RP1 TX)', 'input', 'CRSF_RX2FC', 'R2'), P('TX (to RP1 RX)', 'output', 'CRSF_FC2RX', 'R3'), P('GND', 'passive', 'GND', 'R4'),
          H('GPS 6p JST-GH (USART1 + I2C1)'), P('5.0V', 'power_out', '5V_FC', 'G1'), P('TX', 'output', 'GPS_FC2GPS', 'G2'), P('RX', 'input', 'GPS_GPS2FC', 'G3'),
          P('SCL', 'bidirectional', 'I2C1_SCL', 'G4'), P('SDA', 'bidirectional', 'I2C1_SDA', 'G5'), P('GND', 'passive', 'GND', 'G6'),
          H('spare ports'), P('TELEM 6p GH', 'passive', None, 'X1'), P('CAN 4p GH', 'passive', None, 'X2'), P('VTX 12V 6p GH', 'passive', None, 'X3'), P('POWER AUX 3p GH', 'passive', None, 'X4'), P('USB-C (setup)', 'passive', None, 'X5')],
         desc='FC: STM32H743, IIM-42653, BMP390, IIS2MDC (off), 3S-12S in, 5 V 2 A rail (no fuse), 9 PWM',
         ds='https://docs.arkelectron.com/products/flight-controller/ark-fpv/hardware')
rx = Mod('RadioMaster_RP1_Ver2', 'U5', 'RadioMaster RP1 Ver.2 ELRS 2.4 GHz',
         [H('pads, 28 AWG 70 mm'), P('5V', 'power_in', '5V_RX', 1), P('TX', 'output', 'CRSF_RX2FC', 2), P('RX', 'input', 'CRSF_FC2RX', 3), P('GND', 'power_in', 'GND', 4)],
         [H('65 mm T antenna'), H('CRSF RC + telemetry'), H('(ELRS MAVLink mode optional)')],
         desc='ELRS nano receiver, CRSF serial', ds='https://radiomasterrc.com/products/rp1-expresslrs-2-4ghz-nano-receiver')
gps = Mod('ARK_SAM_GPS_MINI', 'U6', 'ARK SAM GPS MINI (SAM-M10Q + IIS2MDC)',
          [H('6p JST-GH 250 mm'), P('1 5V', 'power_in', '5V_FC', 1), P('2 RX', 'input', 'GPS_FC2GPS', 2), P('3 TX', 'output', 'GPS_GPS2FC', 3),
           P('4 SCL', 'bidirectional', 'I2C1_SCL', 4), P('5 SDA', 'bidirectional', 'I2C1_SDA', 5), P('6 GND', 'power_in', 'GND', 6)],
          [H('mag IIS2MDC 0x1E (primary)'), H('5 V, 20 mA max')],
          desc='GNSS + compass', ds='https://docs.arkelectron.com/products/gps/ark-sam-gps/hardware')
spl = Mod('I2C_splice_3V3', 'U7', 'I2C splice board + 3.3 V LDO (proposed)',
          [H('from FC GPS harness'), P('5V in', 'power_in', '5V_FC', 1), P('GND', 'power_in', 'GND', 2), P('SCL', 'passive', 'I2C1_SCL', 3), P('SDA', 'passive', 'I2C1_SDA', 4)],
          [H('sensor trunk 30 AWG twisted'), P('3V3 out (LDO)', 'power_out', '3V3_SENS', 5), P('GND', 'passive', 'GND', 6), P('SCL', 'passive', 'I2C1_SCL', 7), P('SDA', 'passive', 'I2C1_SDA', 8)],
          desc='Small perfboard/flex splice in H2: taps I2C1 for PAB, ToF, AS5600, pitot; 3.3 V LDO (e.g. AP2112K-3.3, 600 mA)')
tof = Mod('Pololu_VL53L1X', 'U8', 'Pololu VL53L1X #3415 (ToF, window)',
          [H('JST-SH 4p, I1 450 mm'), P('VIN', 'power_in', '3V3_SENS', 1), P('GND', 'power_in', 'GND', 2), P('SCL', 'bidirectional', 'I2C1_SCL', 3), P('SDA', 'bidirectional', 'I2C1_SDA', 4)],
          [H('0x29, RNGFND1_TYPE 16'), P('XSHUT', 'input', None, 5), P('GPIO1', 'output', None, 6)],
          desc='Time-of-flight height sensor behind 1.2 mm PMMA window (x 636, y -40)', ds='https://www.pololu.com/product/3415')
jw = Mod('JST_SH_4_inline', 'J2', 'Wing-root JST-SH 4p (wing detach)',
         [P('1 3V3', 'passive', '3V3_SENS', 1), P('2 SCL', 'passive', 'I2C1_SCL', 2), P('3 SDA', 'passive', 'I2C1_SDA', 3), P('4 GND', 'passive', 'GND', 4)],
         [H('hull side <-> port wing side'), H('sealed, conformal coat')], desc='Inline disconnect at port wing root')
asx = Mod('Adafruit_AS5600', 'U9', 'Adafruit AS5600 #6357 (wand angle)',
          [H('I2 1000 mm 30 AWG, potted'), P('VIN', 'power_in', '3V3_SENS', 1), P('GND', 'power_in', 'GND', 2), P('SCL', 'bidirectional', 'I2C1_SCL', 3), P('SDA', 'bidirectional', 'I2C1_SDA', 4)],
          [H('0x36, ArduPilot Lua driver'), P('OUT (analog)', 'output', None, 5), P('DIR', 'input', None, 6)],
          desc='12-bit magnetic angle sensor in port-float wand pod (x 745, y 537)', ds='https://www.adafruit.com/product/6357')
pit = Mod('MS4525DO_pitot', 'U10', 'MS4525DO pitot (DNP, reserved)',
          [P('VDD', 'power_in', '3V3_SENS', 1), P('GND', 'power_in', 'GND', 2), P('SCL', 'bidirectional', 'I2C1_SCL', 3), P('SDA', 'bidirectional', 'I2C1_SDA', 4)],
          [H('0x28, ARSPD_TYPE 1'), H('not fitted v6.4')], desc='Optional airspeed sensor; nose tube path reserved', dnp=True)
cam = Mod('RunCam_Thumb', 'U11', 'RunCam Thumb (SD recording)',
          [H('1.25 mm 2p, 26 AWG 150 mm'), P('5V (280 mA)', 'power_in', '5V2_PAB', 1), P('GND', 'power_in', 'GND', 2)],
          [H('no VTX; micro-USB'), H('for offload')], desc='1080p60 camera, 5 V 280 mA, no internal battery',
          ds='https://www.team-blacksheep.com/products/product:6150')
add(S3, fc, 106.68, 104.14); add(S3, rx, 248.92, 40.64); add(S3, gps, 248.92, 83.82); add(S3, spl, 248.92, 132.08)
add(S3, tof, 365.76, 106.68); add(S3, jw, 365.76, 147.32); add(S3, asx, 365.76, 182.88); add(S3, pit, 248.92, 182.88); add(S3, cam, 248.92, 218.44)

def bul(ref, n, which, val):
    return Mod('Bullet_3p5mm_x3', ref, val, [P(f'ESC_{c}', 'passive', f'{which}_{c}', f'{i}a') for i, c in ((1, 'A'), (2, 'B'), (3, 'C'))],
               [P(f'MOT_{c}', 'passive', f'{which}_{c}_EDF', f'{i}b') for i, c in ((1, 'A'), (2, 'B'), (3, 'C'))], desc='3 x 3.5 mm bullets (only bullets on board)')
def mot(ref, which, val, desc, rows, suf=''):
    return Mod('BLDC_3ph', ref, val, [P('A', 'passive', f'{which}_A{suf}', 1), P('B', 'passive', f'{which}_B{suf}', 2), P('C', 'passive', f'{which}_C{suf}', 3)],
               [], desc=desc + ' | ' + '; '.join(rows))
def srv(ref, net, val, rows):
    return Mod('Servo_JR', ref, val, [P('SIG', 'input', net, 1), P('V+ 5V', 'power_in', '5V_SERVO', 2), P('GND', 'power_in', 'GND', 3)],
               [], desc='ES08MA II, ' + '; '.join(rows) + ' | stall ~0.7 A assumed', ds='https://www.scaleflying.com/Emax-12g-ES08MAII-Metal-Gear-Sub-Micro-Servo_p_4299.html')
J3 = bul('J3', 3, 'M1', 'EDF-L bullets'); J4 = bul('J4', 3, 'M2', 'EDF-R bullets')
M1 = mot('M1', 'M1', 'EDF-L AEO 30 mm + M1306 8000 kV', 'Turbines-RC AEO-XF3011B, 15.2 A @ 11.1 V', ['bow, x 162 y +19', '18 AWG 160 mm'], '_EDF')
M2 = mot('M2', 'M2', 'EDF-R AEO 30 mm + M1306 8000 kV', 'Turbines-RC AEO-XF3011B', ['bow, x 162 y -19', '18 AWG 165 mm'], '_EDF')
M3 = mot('M3', 'M3', 'Himax CR2805 FRONT rotor (7x5E)', 'Himax CR2805-1430 contra, front motor', ['tail nacelle x 974 z 311', '20 AWG 1050 mm twisted', 'solder + shrink, potted'])
M4 = mot('M4', 'M4', 'Himax CR2805 REAR rotor (7x5EP)', 'Himax CR2805-1430 contra, rear motor', ['tail nacelle x 974 z 311', '20 AWG 1050 mm twisted', 'solder + shrink, potted'])
SV = [srv('SRV1', 'PWM5', 'Servo aileron (CH5)', ['H4a bay x 735', 'drives both ailerons']), srv('SRV2', 'PWM6', 'Servo flap (CH6)', ['H4a bay x 710']),
      srv('SRV3', 'PWM7', 'Servo rudder (CH7)', ['fin x 995 z 145']), srv('SRV4', 'PWM8', 'Servo elevator (CH8)', ['fin top x 1110 z 240'])]
add(S4, J3, 66.04, 50.8); add(S4, M1, 132.08, 50.8); add(S4, J4, 66.04, 81.28); add(S4, M2, 132.08, 81.28)
add(S4, M3, 66.04, 119.38); add(S4, M4, 66.04, 152.4)
for i, s in enumerate(SV): add(S4, s, 254.0, 50.8 + i * 30.48)

# ---------------- notes ----------------
WIRES = [l.strip() for l in open('<repo>/cad/snoopy_1to40_printed/reports/wire_table_v6_2026-12-05.csv')]
notes = {
 S2: [(20.32, 215.9, """POWER DISTRIBUTION (main bus = 3S pack: 11.1 V nom, 12.6 V full, ~10.2-10.5 V under peak load late in flight)
Harness (id, gauge, length, ends):
 P1  12 AWG 45 mm   pack XT60 -> PAB IN pads (solder)            burst 57 A <=60 s, 25 A cruise
 P2  12 AWG 50 mm   PAB OUT pads -> ESC battery pads (solder)     all loads must be on the PAB OUT side (INA238 only measures IN->OUT)
 P7  20 AWG 110 mm  PAB OUT pads -> BEC VIN (solder + shrink)     v6.4 wire table taps the IN pads: MOVE to OUT pads so servo current is counted
 B1  22 AWG 420 mm  BEC 5V -> servo bus tap in wing-root bay;  B2 22 AWG 650 mm -> fin servos;  C1 at the servo bay
 C2  26 AWG 150 mm  PAB VBRICK 5.2 V -> RunCam Thumb (NEW: the Thumb has no battery, 5 V 280 mA)
 P3/P4 18 AWG 160/165 mm ESC M1/M2 -> EDF bullets;  P5/P6 20 AWG twisted triples ESC M3/M4 -> tail nacelle (table 1050 mm; routed 1073 mm -> cut ~1.15 m; 6.1 % drop at 11 A)
Limits: ESC 50 A/ch (motors 11-17.6 A peak); PAB 5.2 V 6 A (OCP), 10 V min input at 6 A (3S late-flight risk); BEC 5 A typ; FC 5 V rail 2 A, unfused.
No fuse in the main bus (typical RC practice); the XT60 is the disconnect. Failsafe: BATT_LOW_VOLT 10.65 V (3.55 V/cell, sag-comp, 10 s), BATT_CRT_VOLT 10.2 V (3.40 V/cell)."""), (233.68, 147.32, """POWER BUDGET (7x5 props; * = ASSUMED)   typ / peak
VBAT 3S main bus, all through the PAB shunt:
 - EDF-L + EDF-R (M1306 8000 kV): 2 x 7 A / 2 x 15.2-17.6 A
 - contra front + rear (CR2805)*: 2 x 4 A / 2 x 10.5-13 A (throttle cap 85-90 %)
 - servo BEC input (P7): 0.3 A / 1.7 A
 - FC on VBAT (own 5 V 2 A regulator): 0.3 A / 0.5 A
 - PAB 5.2 V regulator input: 0.15 A / 0.25 A
 - TOTAL pack: ~25 A / ~57 A (bursts <= 60 s)
5.2 V PAB rail (6 A max): RunCam Thumb 0.28 A + RP1 backup via D1 0.1 A
5.0 V servo rail (BEC 5 A): 4 x ES08MA II, 0.4 A cruise / 2.8 A stall*
5.0 V FC rail (2 A, unfused): FC 0.3 + heater 0.2 + GPS 0.02 + RP1 0.1
   + 3V3 LDO 0.03 (ToF, AS5600, pitot) = ~0.65 A
Endurance at the wire-table cruise current: 1300 mAh x 0.8 / 25 A = ~2.5 min
Capacity triggers: 400 / 200 mAh left.""")],
 S3: [(20.32, 238.76, """FLIGHT CONTROL AND COMMS (ARK FPV pinout per ARK docs; 3.3 V logic)
 S1  vendor 8p cable 60 mm: ESC JST-SH 8p <-> FC PWM-UART4 JST-GH 8p (VBAT powers the FC; CURR analog; ESC telemetry on UART4 RX)
 S5  JST-GH 6p 250 mm FC GPS -> splice -> GPS shelf (x 424, z 110);  I3 28 AWG 90 mm PAB SCL/SDA -> splice;  S6 JST-GH 4p 70 mm FC RC -> RP1
 I1  30 AWG twisted 450 mm splice -> ToF;  I2 30 AWG twisted 1000 mm ToF -> J2 wing root -> AS5600 wand pod (potted, 832C)
I2C1 bus (100 kHz, 3.3 V pull-ups on FC/GPS): IIS2MDC 0x1E, INA238 0x45, VL53L1X 0x29, AS5600 0x36, (MS4525 0x28). No address conflicts.
Total I2C run ~1.8 m: keep 100 kHz, twisted SCL/GND + SDA/3V3 pairs; add 2.2 kOhm pull-ups at the splice only if the scope shows slow edges.
AS5600 has no ArduPilot driver: Lua script reads 0x36 and feeds the height estimate (wand primary, ToF secondary).
RP1 powered from FC RC 5 V; PAB 5.2 V backs it up through D1 (proposed). Do not tie the PAB 5.2 V rail straight to the FC 5 V rail.""")],
 S4: [(20.32, 190.5, """ACTUATORS
DShot600 (bidirectional) on CH1-4 via the ESC cable: CH1 EDF-L, CH2 EDF-R, CH3 contra front, CH4 contra rear (ARK32; set spin direction in the ESC).
Servos on CH5-8 (PWM EXTRA, 3.3 V signal; ES08MA II accept 3.3 V logic), CH9 spare. Servo V+ from the separate 5 V BEC bus;
servo GND returns to the BEC; signal GND twisted with each signal wire (S2-S4) back to the FC PWM EXTRA GND.
S2 28 AWG 520 mm (aileron + flap), S3 860 mm (rudder), S4 1000 mm (elevator); servo leads re-pinned to JR, soldered at the bay.
Tail phase leads P5/P6: 2 x 3 x 20 AWG, routed 1.07 m (cut ~1.15 m), twisted triples through the fin conduit (PTFE sleeve), soldered + potted in the nacelle.
OPEN: long-lead desync test (bench, full throttle steps); consider 18 AWG if the drop (6.1 % at 11 A) or ESC heating is an issue.""")]}

# ---------------- writer ----------------
ROOT = U('root')
SHEET_UUID = {k: U('sheet-' + k) for k in sheets}
TITLES = {S2: 'Power distribution', S3: 'Flight control, comms and sensors', S4: 'Actuators (motors, EDFs, servos)'}
PAGE = {S2: '2', S3: '3', S4: '4'}
def title_block(sub, page_comment=''):
    return f'''(title_block (title {q("Project Snoopy electrical system - " + sub)}) (date "2026-12-05") (rev "v6.4")
 (company "Project Snoopy - 1:40 all-printed RC A-90 Orlyonok ekranoplan")
 (comment 1 "3S main bus; ARK FPV / 4IN1 / PAB stack in the H2 bay")
 (comment 2 "Blocks = COTS modules; nets by labels; wire ids per wire_table_v6 + C2")
 (comment 3 {q(page_comment)}))'''

nets_by_sheet = {}
for sh, mods in sheets.items():
    for m in mods:
        for p in m.pin_list():
            if p['net']: nets_by_sheet.setdefault(p['net'], set()).add(sh)

def label_sx(net, x, y, side, sh):
    ang = 180 if side == 'L' else 0
    j = 'right' if side == 'L' else 'left'
    if net == 'GND': return None
    if len(nets_by_sheet[net]) > 1:
        return f'(global_label {q(net)} (shape bidirectional) (at {x} {y} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {j})) (uuid {q(U("gl"+sh+net+str(x)+str(y)))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) {HIDE}))'
    return f'(global_label {q(net)} (shape passive) (at {x} {y} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {j})) (uuid {q(U("gl"+sh+net+str(x)+str(y)))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) {HIDE}))'

pwr_n = [0]
def gnd_sym(x, y, sh, path, rot=0):
    pwr_n[0] += 1; ref = f'#PWR0{pwr_n[0]:02d}'; uid = U(f'gnd{sh}{x}{y}')
    return f'''(symbol (lib_id "power:GND") (at {x} {y} {rot}) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {q(uid)})
 (property "Reference" {q(ref)} (at {x} {y+6.35} 0) {HIDE}) (property "Value" "GND" (at {x + (3.0 if rot == 90 else -3.0 if rot == 270 else 0)} {y + (0 if rot else 3.81)} 0) (effects (font (size 1.0 1.0)) (justify {'left' if rot == 90 else 'right' if rot == 270 else ''})))
 (property "Footprint" "" (at {x} {y} 0) {HIDE}) (property "Datasheet" "" (at {x} {y} 0) {HIDE}) (property "Description" "" (at {x} {y} 0) {HIDE})
 (pin "1" (uuid {q(U(uid+'p'))})) (instances (project {q(PROJ)} (path {q(path)} (reference {q(ref)}) (unit 1)))))'''
def flag_sym(x, y, sh, path, n):
    ref = f'#FLG0{n}'; uid = U(f'flg{sh}{x}{y}')
    return f'''(symbol (lib_id "power:PWR_FLAG") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {q(uid)})
 (property "Reference" {q(ref)} (at {x} {y-1.905} 0) {HIDE}) (property "Value" "PWR_FLAG" (at {x} {y-3.81} 0) {HIDE})
 (property "Footprint" "" (at {x} {y} 0) {HIDE}) (property "Datasheet" "~" (at {x} {y} 0) {HIDE}) (property "Description" "" (at {x} {y} 0) {HIDE})
 (pin "1" (uuid {q(U(uid+'p'))})) (instances (project {q(PROJ)} (path {q(path)} (reference {q(ref)}) (unit 1)))))'''
def wire(x1, y1, x2, y2, key):
    return f'(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid {q(U("w"+key))}))'
def text(t, x, y, key, size=1.27, bold=False):
    b = ' (bold yes)' if bold else ''
    return f'(text {q(t)} (exclude_from_sim no) (at {x} {y} 0) (effects (font (face "KiCad Font") (size {size} {size}){b}) (justify left top)) (uuid {q(U("t"+key))}))'

def pin_xy(ref, num):
    for sh in sheets:
        for m in sheets[sh]:
            if m.ref == ref:
                for p in m.pin_list():
                    if p['num'] == str(num):
                        sx, sy = place[ref]; return (round(sx + p['x'], 2), round(sy - p['y'], 2), p['net'])
    raise KeyError((ref, num))
ROUTES = {S2: [(('BT1', '1'), ('J1', '1a'), False), (('BT1', '2'), ('J1', '2a'), False), (('J1', '1b'), ('U1', '1'), True)],
          S4: [((f'J{j}', str(k)+'b'), (f'M{j-2}', str(k)), False) for j in (3, 4) for k in (1, 2, 3)]}
ROUTED = {(r, n) for v in ROUTES.values() for a, b, f in v for (r, n) in (a, b)}
def write_sheet(sh):
    path = f'/{ROOT}/{SHEET_UUID[sh]}'
    used_libs = {}
    body = []
    for m in sheets[sh]:
        used_libs[m.lib] = m
        sx, sy = place[m.ref]
        uid = U('sym' + m.ref)
        pins = m.pin_list()
        props = [f'(property "Reference" {q(m.ref)} (at {sx - m.W/2} {sy - m.H/2 - 1.27} 0) (effects (font (size 1.4 1.4) (bold yes)) (justify left)))',
                 f'(property "Value" {q(m.value)} (at {sx - m.W/2 + 8} {sy - m.H/2 - 1.27} 0) (effects (font (size 1.27 1.27) (bold yes)) (justify left)))',
                 f'(property "Footprint" "" (at {sx} {sy} 0) {HIDE})', f'(property "Datasheet" {q(m.ds)} (at {sx} {sy} 0) {HIDE})',
                 f'(property "Description" {q(m.desc)} (at {sx} {sy} 0) {HIDE})']
        dnp = 'yes' if m.dnp else 'no'
        body.append(f'(symbol (lib_id "snoopy:{m.lib}") (at {sx} {sy} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {dnp}) (uuid {q(uid)})\n ' + '\n '.join(props) + '\n ' +
                    ' '.join(f'(pin {q(p["num"])} (uuid {q(U(uid+p["num"]))}))' for p in pins) +
                    f'\n (instances (project {q(PROJ)} (path {q(path)} (reference {q(m.ref)}) (unit 1)))))')
        for p in pins:
            px, py = sx + p['x'], sy - p['y']
            if (m.ref, p['num']) in ROUTED: continue
            if p['net'] is None:
                body.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid {q(U("nc"+m.ref+p["num"]))}))'); continue
            dx = -1 if p['side'] == 'L' else 1
            L = 5.08 if p['net'] != 'GND' else 2.54
            ex = px + dx * L
            body.append(wire(px, py, ex, py, m.ref + p['num']))
            if p['net'] == 'GND':
                body.append(gnd_sym(round(ex, 2), round(py, 2), sh, path, 90 if p['side'] == 'R' else 270))
            else:
                body.append(label_sx(p['net'], round(ex, 2), round(py, 2), p['side'], sh))
    # explicit point-to-point routes (local 2-pin nets)
    nflag = 0
    for (ra, na), (rb, nb), flag in ROUTES.get(sh, []):
        A = pin_xy(ra, na); B = pin_xy(rb, nb)
        v1 = (A[0] + (7.62 if flag else 2.54), A[1]); xm = snap((v1[0] + B[0] - 2.54) / 2) if A[1] != B[1] else None
        pts = [A[:2], v1] + ([(xm, A[1]), (xm, B[1])] if xm is not None else []) + [B[:2]]
        for k in range(len(pts) - 1):
            body.append(wire(pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1], f'r{ra}{na}{k}'))
        net = A[2]
        body.append(f'(label {q(net)} (at {v1[0]:.2f} {v1[1]:.2f} 0) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid {q(U("rl"+ra+na))}))')
        if flag:
            nflag += 1; body.append(flag_sym(round(v1[0], 2), round(v1[1], 2), sh, path, nflag))
    if sh == S2:
        m = j1; sx, sy = place[m.ref]
        p = [pp for pp in m.pin_list() if pp['net'] == 'GND'][0]
        fx, fy = 50.8, 91.44
        body.append(flag_sym(fx, fy, sh, path, 9)); body.append(wire(fx, fy, fx, fy + 2.54, 'gflag')); body.append(gnd_sym(fx, fy + 2.54, sh, path, 0))
        body.append(text('PWR_FLAGs: tell ERC that VBAT_RAW and GND are driven by the pack through J1', fx + 3, fy - 1, 'flagnote', 1.0))
    for k, (x, y, t) in enumerate(notes[sh]):
        body.append(text(t, x, y, sh + str(k)))
    # per-symbol small notes (desc) under each block
    for m in sheets[sh]:
        sx, sy = place[m.ref]
        body.append(f'(text {q(m.desc)} (exclude_from_sim no) (at {sx - m.W/2} {sy + m.H/2 + 1.0} 0) (effects (font (size 1.0 1.0) (italic yes) (color 90 90 90 1)) (justify left top)) (uuid {q(U("d"+m.ref))}))')
    libs = [lib_extract('GND')] + ([lib_extract('PWR_FLAG')] if sh == S2 else []) + [m.libsym() for m in used_libs.values()]
    s = f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(SHEET_UUID[sh]+"-file") if False else q(U("file"+sh))})
(paper "A3")
{title_block(TITLES[sh], "Sheet: " + TITLES[sh])}
(lib_symbols
{chr(10).join(libs)}
)
{chr(10).join(b for b in body if b)}
(embedded_fonts no)
)
'''
    open(f'{OUT}/{sh}.kicad_sch', 'w').write(s)

def write_root():
    body = []
    x0 = 30.48
    for i, sh in enumerate([S2, S3, S4]):
        x = x0 + i * 127.0; y = 45.72; w, h = 106.68, 38.1
        body.append(f'''(sheet (at {x} {y}) (size {w} {h}) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)
 (stroke (width 0.2) (type solid)) (fill (color 235 245 255 1.0000)) (uuid {q(SHEET_UUID[sh])})
 (property "Sheetname" {q(TITLES[sh])} (at {x} {y - 0.7} 0) (effects (font (size 1.6 1.6) (bold yes)) (justify left bottom)))
 (property "Sheetfile" {q(sh + ".kicad_sch")} (at {x} {y + h + 0.6} 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (instances (project {q(PROJ)} (path {q("/" + ROOT)} (page {q(PAGE[sh])})))))''')
    summary = {S2: "BT1 3S LiPo -> J1 XT60 -> U1 ARK 12S PAB (INA238)\n-> U3 ARK 4IN1 ESC (4 x DShot)\n-> U2 Pololu D24V50F5 5 V servo BEC + C1 470 uF\nD1 diode-OR: PAB 5.2 V backs up the RP1",
               S3: "U4 ARK FPV (ArduPilot Plane)\nU5 RP1 ELRS (CRSF), U6 SAM GPS MINI (+mag)\nU7 I2C splice + 3V3 LDO -> U8 VL53L1X ToF,\nJ2 wing root -> U9 AS5600 wand, U10 pitot (DNP)\nU11 RunCam Thumb (5.2 V from PAB)",
               S4: "M1/M2 bow EDFs (18 AWG, J3/J4 3.5 mm bullets)\nM3/M4 Himax CR2805 contra rotors\n(20 AWG 1.05 m twisted, soldered, potted)\nSV1-SRV4 ES08MA II servos on CH5-8"}
    for i, sh in enumerate([S2, S3, S4]):
        body.append(text(summary[sh], x0 + i * 127.0 + 2.54, 45.72 + 5.08, 'sum' + sh, 1.4))
    ov = """PROJECT SNOOPY v6.4 - ELECTRICAL SYSTEM OVERVIEW (2026-12-05)
Main bus: 3S LiPo 11.1 V nominal / 12.6 V full / ~10.2-10.5 V sag at peak load.  Rails: 5.2 V PAB (6 A, camera + RX backup), 5.0 V servo BEC (5 A), FC 5.0 V (2 A: GPS, RX, sensor LDO), 3.3 V sensor rail (LDO).
Loads at full throttle (7x5 props, capped 85-90 %): EDFs 2 x 15.2-17.6 A, contra rotors 2 x ~10.5-13 A (ASSUMED), avionics ~0.9 A @ 5 V, servos up to ~2.8 A stall (ASSUMED).  Pack burst ~57 A.
Failsafes (ArduPilot): BATT_MONITOR 21 (INA2XX), BATT_I2C_ADDR 0x45 (ARK docs; the v6.4 param notes say 0x40 - fix), LOW 10.65 V / 10 s, CRITICAL 10.2 V, LOW_MAH 400, CRT_MAH 200, ARM 11.7 V.
Connectors: XT60 (pack), JST-GH (FC ports), JST-SH (ESC cable at ESC end, PWM EXTRA, I2C sensors), Molex CLIK-Mate 6p (PAB), 3.5 mm bullets at the EDFs only. Everything else soldered + heat-shrink. No WAGO.
Wire ids P*/B*/S*/I* follow reports/wire_table_v6_2026-12-05.csv; C2 (camera power) is new in this pack.  See README.md for open items."""
    body.append(text(ov, 30.48, 101.6, 'overview', 1.5))
    import base64
    png = os.path.join(os.path.dirname(__file__), '..', 'diagrams', 'power_tree_v6.4.png')
    if os.path.exists(png):
        d = base64.b64encode(open(png, 'rb').read()).decode()
        chunks = ' '.join(q(d[i:i + 76]) for i in range(0, len(d), 76))
        body.append(f'(image (at 152.4 193.04) (scale 0.52) (uuid {q(U("img"))}) (data {chunks}))')
    s = f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(ROOT)})
(paper "A3")
{title_block("top level", "Top: hierarchical sheets 2-4")}
(lib_symbols)
{chr(10).join(body)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
'''
    open(f'{OUT}/{PROJ}.kicad_sch', 'w').write(s)

def write_lib_and_project():
    seen = {}
    for sh in sheets:
        for m in sheets[sh]: seen.setdefault(m.lib, m)
    syms = [m.libsym().replace('(symbol "snoopy:', '(symbol "', 1) for m in seen.values()]
    open(f'{OUT}/snoopy.kicad_sym', 'w').write('(kicad_symbol_lib (version 20241209) (generator "snoopy_gen") (generator_version "9.0")\n' + '\n'.join(syms) + '\n)\n')
    open(f'{OUT}/sym-lib-table', 'w').write('(sym_lib_table\n  (version 7)\n  (lib (name "power")(type "KiCad")(uri "/usr/share/kicad/symbols/power.kicad_sym")(options "")(descr "KiCad power symbols"))\n  (lib (name "snoopy")(type "KiCad")(uri "${KIPRJMOD}/snoopy.kicad_sym")(options "")(descr "Project Snoopy COTS module blocks"))\n)\n')
    pro = {"meta": {"filename": f"{PROJ}.kicad_pro", "version": 3}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
           "sheets": [[ROOT, "Root"]] + [[SHEET_UUID[k], TITLES[k]] for k in [S2, S3, S4]],
           "text_variables": {}, "boards": [], "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}}
    json.dump(pro, open(f'{OUT}/{PROJ}.kicad_pro', 'w'), indent=2)

os.makedirs(OUT, exist_ok=True)
for sh in sheets: write_sheet(sh)
write_root(); write_lib_and_project()
# netlist summary for the README
nets = {}
for sh in sheets:
    for m in sheets[sh]:
        for p in m.pin_list():
            if p['net']: nets.setdefault(p['net'], []).append(f'{m.ref}.{p["name"]}')
json.dump(nets, open(f'{OUT}/net_summary.json', 'w'), indent=1)
print('ok', {k: len(v) for k, v in sheets.items()}, len(nets), 'nets')
