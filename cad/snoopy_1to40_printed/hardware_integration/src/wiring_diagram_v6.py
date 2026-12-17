import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(17, 11)); ax.set_xlim(0, 170); ax.set_ylim(-8, 110); ax.axis('off')
def box(x, y, w, h, t, c='#e8eef8', fs=8, ec='k'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3', fc=c, ec=ec, lw=1.2)); ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs)
    return (x, y, w, h)
def ctr(b, side):
    x, y, w, h = b
    return {'l': (x, y + h / 2), 'r': (x + w, y + h / 2), 't': (x + w / 2, y + h), 'b': (x + w / 2, y)}[side]
def wire(a, sa, b, sb, lab, col, lw=1.6, off=(0, 0), ls='-'):
    p, q = ctr(a, sa), ctr(b, sb); ax.annotate('', p, q, arrowprops=dict(arrowstyle='-', color=col, lw=lw, ls=ls))
    ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], lab, fontsize=6.5, color=col, ha='center', va='center', bbox=dict(fc='white', ec='none', pad=0.6, alpha=.85))
PW, SG, I2, PH = '#c00000', '#0050c0', '#008040', '#8000a0'
bat = box(5, 80, 22, 12, 'CNHL 3S 1300\n12.6 V full / ~10 V late\nXT60 pack lead 12 AWG', '#ffe9c0')
pab = box(40, 80, 24, 12, 'ARK 12S PAB\nINA238 (I2C 0x40)\n5.2 V 6 A out (3S = low-V risk)', '#dce8ff')
esc = box(40, 52, 24, 16, 'ARK 4IN1 ESC (ARK32)\n450 uF built-in, 50 A/ch\nM1 M2 M3 M4  (DShot, bidir)', '#dcdcdc')
fc = box(78, 52, 26, 16, 'ARK FPV FC (H743, ArduPilot)\nIMU IIM-42653, BMP390 baro\nPWM CH1-4 DShot | CH5-8 servos', '#d6f0d6')
gps = box(78, 82, 26, 10, 'ARK SAM GPS MINI\nM10Q + IIS2MDC (0x1E)', '#fff2cc')
bec = box(5, 60, 26, 10, 'Pololu D24V50F5 servo BEC\n5 V 5 A typ, 3.0 g, 6-38 V in', '#fff2cc')
rx = box(112, 82, 22, 8, 'RadioMaster RP1 Ver.2\nELRS + CRSF telem', '#fff2cc')
edfl = box(5, 30, 24, 8, 'EDF-L 30 mm 8000 Kv\n17.6 A burst', '#f0f0f0'); edfr = box(5, 18, 24, 8, 'EDF-R 30 mm 8000 Kv\n17.6 A burst', '#f0f0f0')
crf = box(60, 22, 26, 8, 'CR2805 FRONT rotor (tail)\n11 A burst, 1.05 m', '#f0f0f0'); crr = box(60, 10, 26, 8, 'CR2805 REAR rotor (tail)\n11 A burst, 1.05 m', '#f0f0f0')
sv = [box(125, 40, 40, 7, 'Aileron servo ES08MA II   S2 520 mm 28 AWG pair', '#fbe5d6', 7), box(125, 31, 40, 7, 'Flap servo   S2 520 mm 28 AWG pair', '#fbe5d6', 7),
      box(125, 22, 40, 7, 'Rudder servo (fin)   S3 860 mm', '#fbe5d6', 7), box(125, 13, 40, 7, 'Elevator servo (fin)   S4 1000 mm', '#fbe5d6', 7)]
tof = box(130, 62, 22, 8, 'ToF VL53L1X (0x29)\nstarboard wing-stub window', '#e2f0d9')
as5 = box(130, 48, 22, 8, 'AS5600 wand (0x36)\nport float pod (potted)', '#e2f0d9')
spl = box(115, 66, 10, 6, 'I2C splice\n(GPS-port bus)', '#ffffff', fs=6.5)
pit = box(140, 82, 24, 8, 'RESERVED: MS4525 pitot port\n(optional, not in baseline)', '#ffffff', fs=7, ec='gray')
cam = box(140, 92, 24, 8, 'RunCam Thumb (own battery,\nrecords to SD; no wiring)', '#ffffff', fs=7, ec='gray')
wire(bat, 'r', pab, 'l', 'P1  12 AWG x2  45 mm  57 A burst', PW, 2.4, (0, 2))
wire(bat, 'b', bec, 't', 'P7  20 AWG x2  110 mm', PW, 1.4, (8, 0))
ax.plot([5, 2, 2, 123, 123], [65, 65, 3, 3, 16], color=PH, lw=1.6); ax.plot([123, 123], [16, 43.5], color=PH, lw=1.6)
for yy in (43.5, 34.5, 25.5, 16.5): ax.plot([123, 125], [yy, yy], color=PH, lw=1.6)
ax.text(70, 5.6, 'B1/B2  5 V servo bus 22 AWG x2: 420 mm to the wing-root tap, +650 mm to the fin servos; 470 uF reservoir at the servo bay', fontsize=6.5, color=PH, ha='center', bbox=dict(fc='white', ec='none', pad=0.5))
wire(pab, 'b', esc, 't', 'P2  12 AWG x2  50 mm', PW, 2.4, (9, 0))
wire(esc, 'l', edfl, 'r', 'P3  18 AWG x3  160 mm\n3.5 mm bullets', PW, 1.8, (-11, 4))
wire(esc, 'l', edfr, 'r', 'P4  18 AWG x3  165 mm', PW, 1.8, (-11, -4))
wire(esc, 'b', crf, 't', 'P5  20 AWG x3  1050 mm\ntwisted, solder+shrink,\n0.77 V drop @ 11 A', PW, 1.8, (0, 0))
wire(esc, 'b', crr, 't', 'P6  20 AWG x3  1050 mm', PW, 1.8, (-12, -2), '--')
wire(esc, 'r', fc, 'l', 'S1  vendor 8-pin GH\nVBAT CURR telem CH1-4', SG, 1.6, (0, 4))
wire(fc, 't', gps, 'b', 'S5  6-pin GH 250 mm\nUART+I2C+5 V', SG, 1.6, (12, 0))
wire(fc, 'r', rx, 'l', 'S6  4-pin GH  70 mm (CRSF)', SG, 1.4, (4, 8))
for k, b in enumerate(sv): wire(fc, 'b', b, 'l', '', SG, 1.0)
wire(pab, 'r', spl, 'l', 'I3  PAB INA238 SDA/SCL', I2, 1.0, (0, -10))
wire(gps, 'r', spl, 'b', 'GPS-port I2C1 (3.3 V)', I2, 1.0, (6, -3))
wire(spl, 'r', tof, 'l', 'I1  30 AWG x4  450 mm', I2, 1.4, (0, 3))
wire(tof, 'b', as5, 't', 'I2  30 AWG x4  1000 mm\nJST-SH at wing root', I2, 1.4, (14, 0))
ax.text(5, 96, '5 V servo BEC (Pololu D24V50F5) feeds ALL servos: stall budget ~2.8 A (ASSUMED); PAB 5.2 V now only backs up RP1 (B3). FC battery failsafe 3.55 V/cell (see param notes)', color=PH, fontsize=8, ha='left')
ax.text(5, 106, 'Snoopy 1:40 v6.4 harness (nothing ordered)  -  NO WAGO: soldered + heat-shrink, XT60, 3.5 mm bullets (EDF only), JST-GH/SH', fontsize=11, weight='bold')
for t, c, y in (('power (VBAT / phase)', PW, 11), ('5 V servo bus (BEC)', PH, 8), ('signal / UART / PWM / DShot', SG, 5), ('I2C bus (100 kHz, one bus, 4 devices)', I2, 2)):
    ax.plot([128, 134], [y, y], color=c, lw=2); ax.text(136, y, t, fontsize=7, va='center')
ax.text(5, -4, 'Waterproofing: wing-root JST-SH sealed, wand pod epoxy-potted, ToF window silicone, fin conduit + nacelle PTFE sleeve + potting.\nKeep motor phase wires away from I2C/PWM runs (opposite hull side).', fontsize=7)
plt.savefig('renders_v6/wiring_diagram_v6.png', dpi=130, bbox_inches='tight')
