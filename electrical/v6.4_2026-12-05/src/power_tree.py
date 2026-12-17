import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
OUT = __file__.rsplit('/src/', 1)[0] + '/diagrams/'
C = dict(vbat='#c0392b', v52='#e67e22', vsrv='#8e44ad', v5fc='#2471a3', v33='#1e8449', sig='#7f8c8d', ph='#922b21')
fig, ax = plt.subplots(figsize=(18, 11.3), dpi=150); ax.set_xlim(0, 180); ax.set_ylim(0, 113); ax.axis('off')
def box(x, y, w, h, title, lines=(), ec='#333', fc='#fbfcfc', tsize=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.4,rounding_size=1.2', ec=ec, fc=fc, lw=1.8, zorder=3))
    ax.text(x + w / 2, y + h - 1.6, title, ha='center', va='top', fontsize=tsize, weight='bold', zorder=4)
    for i, l in enumerate(lines):
        ax.text(x + w / 2, y + h - 5.0 - i * 2.6, l, ha='center', va='top', fontsize=8.3, color='#333', zorder=4)
    return (x, y, w, h)
def line(pts, c, lw=3.0, ls='-', z=2):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle='round', zorder=z)
def arrow(p, q, c, lw=2.2):
    ax.annotate('', xy=q, xytext=p, arrowprops=dict(arrowstyle='-|>', color=c, lw=lw, mutation_scale=14), zorder=2)
def tag(x, y, s, c, size=8.2, ha='center'):
    ax.text(x, y, s, ha=ha, va='center', fontsize=size, color=c, zorder=5, bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=0.9))

ax.text(2, 112, 'Project Snoopy v6.4 - power tree and electrical bus', fontsize=17, weight='bold', va='top')
ax.text(2, 107.6, '1:40 all-printed RC A-90 Orlyonok  |  3S main bus: 11.1 V nominal, 12.6 V full, ~10.2-10.5 V sag at peak load late in flight  |  2026-12-05',
        fontsize=10, color='#444', va='top')
# main chain
box(2, 62, 20, 22, 'LiPo 3S 1300 mAh', ['CNHL Black Ver.2.0 130C', '113 g, 78x39x19 mm', '12.6 V full / 11.1 V nom', '~10.2-10.5 V under load'], ec=C['vbat'])
box(27, 66, 12, 14, 'XT60', ['blind-mate', 'in tray cage', '60 A cont'], ec=C['vbat'])
box(44, 60, 26, 26, 'ARK 12S PAB', ['INA238 V/I monitor, I2C 0x45', '0.1 mOhm shunt (IN -> OUT pads)', '100 A cont', '5.2 V 6 A buck (OCP)', 'spec 4S-12S: 10 V min @ 6 A', '! 3S late-flight dropout risk'], ec=C['vbat'], fc='#fdf2f0')
line([(22.4, 73), (26.6, 73)], C['vbat'], 5); tag(24.5, 76, 'P1 12 AWG\n45 mm', C['vbat'], 7.5)
line([(39.4, 73), (43.6, 73)], C['vbat'], 5)
# VBAT_SW bus
line([(70.4, 73), (78, 73)], C['vbat'], 6)
line([(78, 20), (78, 88)], C['vbat'], 6)
tag(76, 91, 'VBAT_SW bus (after shunt)\n10.2-12.6 V, ~25 A cruise / ~57 A burst', C['vbat'], 9, 'right')
# ESC
box(86, 71, 26, 23, 'ARK 4IN1 ESC', ['ESC-firmware/ARK32, DShot600 bidir', '50 A/ch, 450 uF bulk', 'onboard current shunt', 'P2 12 AWG 50 mm from PAB OUT', 'FC cable: VBAT, CURR, TELEM, M1-4'], ec=C['vbat'])
arrow((78, 85), (85.6, 85), C['vbat'], 3)
# motors
mot = [('EDF-L  M1', 'AEO 30 mm + M1306 8000 kV', '18 AWG 160 mm, 3.5 mm bullets', '7 A / 15.2-17.6 A'),
       ('EDF-R  M2', 'AEO 30 mm + M1306 8000 kV', '18 AWG 165 mm, 3.5 mm bullets', '7 A / 15.2-17.6 A'),
       ('Contra FRONT  M3', 'Himax CR2805-1430, 7x5E', '20 AWG 1.05 m twisted, soldered', '4 A / 10.5-13 A*'),
       ('Contra REAR  M4', 'Himax CR2805-1430, 7x5EP', '20 AWG 1.05 m twisted, soldered', '4 A / 10.5-13 A*')]
for i, (t, a, b, c) in enumerate(mot):
    y = 85 - i * 11.5
    box(122, y, 30, 9.0, t, [a, b], ec=C['ph'], tsize=9.5)
    arrow((112.4, 82.5), (121.6, y + 4.5), C['ph'], 1.8)
    tag(162, y + 4.5, c, C['ph'], 8.5)
ax.text(162, 95.5, 'cruise / peak', ha='center', fontsize=8.5, color=C['ph'], style='italic')
# BEC + servos
box(86, 40, 26, 17, 'Pololu D24V50F5', ['5.0 V 5 A typ buck, 6-38 V in', '3.0 g, H2 bay +y wall', 'P7 20 AWG 110 mm', 'from PAB OUT pads (move from IN)'], ec=C['vsrv'])
arrow((78, 50), (85.6, 50), C['vbat'], 3)
line([(112.4, 48.5), (118, 48.5), (118, 39)], C['vsrv'], 3)
box(122, 33.5, 30, 10.5, '4 x EMAX ES08MA II', ['CH5-8, 0.4 A / 2.8 A stall*', 'B1/B2 22 AWG 420 + 650 mm'], ec=C['vsrv'], tsize=9.5)
line([(118, 39), (121.6, 39)], C['vsrv'], 3)
tag(118, 52.5, '5V_SERVO', C['vsrv'], 7.5)
box(156, 33.5, 20, 10.5, 'C1 470 uF 10 V', ['low-ESR reservoir', 'at servo bay'], ec=C['vsrv'], tsize=9)
line([(152.4, 39), (155.6, 39)], C['vsrv'], 2)
# FC
box(86, 8, 26, 26, 'ARK FPV FC', ['STM32H743, ArduPilot Plane', 'VBAT in 5.5-54 V (via ESC cable)', '5.0 V 2 A rail, ~0.65 A used', '12 V 2 A VTX rail (unused)', '9 PWM: CH1-4 DShot, CH5-8 servos', 'CH9 spare'], ec=C['v5fc'])
arrow((78, 24), (85.6, 24), C['vbat'], 3); tag(80.5, 27.5, 'S1 VBAT', C['vbat'], 7.5)
# FC 5V rail loads
line([(112.4, 20), (118, 20), (118, 4), (118, 26)], C['v5fc'], 3)
loads = [('ARK SAM GPS MINI', '5 V 20 mA, mag IIS2MDC', 23.5), ('RadioMaster RP1 Ver.2', 'ELRS CRSF, ~0.1 A', 15.5), ('3.3 V LDO (splice)', '-> ToF 0x29, AS5600 0x36,\n    pitot 0x28 (DNP)', 4.5)]
for t, s, y in loads:
    box(122, y, 30, 6.5, t, [s], ec=C['v5fc'], tsize=9)
    line([(118, y + 3.25), (121.6, y + 3.25)], C['v5fc'], 3)
tag(115.2, 22.6, '5V_FC', C['v5fc'], 7)
line([(152.4, 7.75), (156, 7.75)], C['v33'], 2.5)
box(156, 2, 20, 11.5, '3V3_SENS', ['I2C1 100 kHz', 'twisted, 1.8 m total', 'ToF + wand (Lua)'], ec=C['v33'], tsize=9)
# PAB 5.2 V rail
line([(57, 59.6), (57, 50), (50, 50)], C['v52'], 3)
tag(57, 55.5, '5V2_PAB', C['v52'], 8)
box(44, 40, 22, 8.5, 'RunCam Thumb', ['5 V 280 mA, no battery', 'C2 26 AWG 150 mm (NEW)'], ec=C['v52'], tsize=9)
line([(57, 50), (57, 48.9)], C['v52'], 3)
box(44, 26, 22, 9, 'D1 Schottky OR', ['PAB 5.2 V backs up RP1', '(proposed)'], ec=C['v52'], tsize=9)
line([(50, 50), (50, 35.4)], C['v52'], 2.5)
line([(66.4, 30.5), (72, 30.5), (72, 2.5), (120, 2.5), (120, 18.75), (121.6, 18.75)], C['v52'], 1.8, ls='--')
# battery monitor / failsafe
box(2, 26, 38, 30, 'Battery failsafe (ArduPilot)', ['BATT_MONITOR 21 (INA2XX), addr 0x45', 'FS_VOLTSRC 1 (sag-compensated)', 'LOW 10.65 V = 3.55 V/cell, 10 s -> warn', 'CRITICAL 10.2 V = 3.40 V/cell -> Land', 'LOW_MAH 400 / CRT_MAH 200', 'ARM_VOLT 11.7 V', 'Pilot rule: land at first warning'], ec='#555', fc='#f4f6f6')
box(2, 2, 38, 21, 'Limits and protection', ['No main fuse; XT60 = disconnect', 'ESC 50 A/ch vs 17.6 A peak', 'PAB 5.2 V: 6 A OCP; BEC 5 A typ', 'FC 5 V rail 2 A, unfused', 'P5/P6 drop 6.1 % at 11 A (1.05 m)'], ec='#555', fc='#f4f6f6')
# signal hints
line([(99, 34.4), (99, 39.6)], C['sig'], 1.6, ls=':'); tag(101, 37, 'PWM CH5-8', C['sig'], 7.5, 'left')
line([(99, 57.4), (99, 70.6)], C['sig'], 1.6, ls=':'); tag(101, 64, 'DShot CH1-4, CURR, TELEM (S1)', C['sig'], 7.5, 'left')
line([(70.4, 64), (74, 64), (74, 17), (85.6, 17)], C['v33'], 1.4, ls=':'); tag(74, 44, 'I2C\n(I3)', C['v33'], 7.5)
# legend
lg = [('VBAT 3S', C['vbat']), ('5.2 V PAB', C['v52']), ('5.0 V servo', C['vsrv']), ('5.0 V FC', C['v5fc']), ('3.3 V / I2C', C['v33']), ('motor phases', C['ph']), ('signal', C['sig'])]
for i, (t, c) in enumerate(lg):
    x = 2 + i * 19; line([(x, 101), (x + 4, 101)], c, 4); ax.text(x + 5, 101, t, va='center', fontsize=8.5)
ax.text(178, 0.5, '* ASSUMED until bench-measured.  Wire ids per wire_table_v6 (C2 new).', ha='right', fontsize=8, color='#666', style='italic')
fig.savefig(OUT + 'power_tree_v6.4.png', bbox_inches='tight', facecolor='white')
fig.savefig(OUT + 'power_tree_v6.4.svg', bbox_inches='tight', facecolor='white')
fig.savefig(OUT + 'power_tree_v6.4.pdf', bbox_inches='tight', facecolor='white')
print('ok')
