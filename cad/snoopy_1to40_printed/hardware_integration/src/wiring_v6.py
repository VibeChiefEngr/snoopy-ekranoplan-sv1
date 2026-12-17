"""v6 wiring: wire table (gauge, length, current, drop, connector, mass) + harness diagram + json for the mass roll-up.
All masses ESTIMATES from copper area + silicone insulation (flagged). Run: uvpy src/wiring_v6.py"""
import csv, json, math, os
H = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); ROOT = os.path.abspath(H + '/..')
# AWG: (mm2, ohm/m, insulation OD mm, chassis-wiring bundled ampacity A)
AWG = {12: (3.31, .00521, 3.4, 41), 14: (2.08, .00828, 3.0, 32), 16: (1.31, .0132, 2.5, 22), 18: (0.823, .0210, 2.0, 16), 20: (0.518, .0333, 1.7, 11),
       22: (0.326, .0530, 1.4, 7), 24: (0.205, .0842, 1.2, 3.5), 26: (0.129, .134, 1.05, 2.2), 28: (0.081, .213, .9, 1.4), 30: (0.051, .339, .75, .86)}
def gpm(a):   # g per metre per conductor
    s, r, od, _ = AWG[a]; return s * 8.96 * 0.92 + math.pi / 4 * (od ** 2 - (s * 4 / math.pi * 1.1)) * 1.15
# centroids: (x,y,z) of the run for CG
TAIL = (722.0, 0.0, 73.0)   # ESC (267,28) -> along hull floor to x 975 -> up the fin to the nacelle z 311
W = [  # id, name, awg, n_cond, len_mm, I_cruise_A (ASSUMED), I_burst_A, vbus, connector, centroid, waterproof note
 ('P1', 'Pack XT60 lead -> PAB battery pads (+/-)', 12, 2, 45, 25, 57, 12.6, 'XT60 (pack side) / soldered at PAB pads', (285, 0, 48), 'dry bay'),
 ('P2', 'PAB battery pass-through -> ESC power pads (+/-)', 12, 2, 50, 25, 57, 12.6, 'soldered both ends + heat-shrink', (267, 0, 40), 'dry bay'),
 ('P3', 'ESC M1 -> EDF-L phases (bow)', 18, 3, 160, 7, 17.6, 12.6, 'ESC: solder; EDF end: 3.5 mm bullets (3 pr)', (215, -10, 52), 'dry bay -> H1b dry'),
 ('P4', 'ESC M2 -> EDF-R phases (bow)', 18, 3, 165, 7, 17.6, 12.6, 'ESC: solder; EDF end: 3.5 mm bullets (3 pr)', (215, 10, 52), 'dry bay -> H1b dry'),
 ('P5', 'ESC M3 -> CR2805 front rotor phases (tail nacelle)', 20, 3, 1050, 4, 11, 12.6, 'ESC: solder; motor end: solder + shrink (no bullets: nacelle is wet)', TAIL, 'fin conduit + nacelle potting'),
 ('P6', 'ESC M4 -> CR2805 rear rotor phases (tail nacelle)', 20, 3, 1050, 4, 11, 12.6, 'ESC: solder; motor end: solder + shrink', TAIL, 'fin conduit + nacelle potting'),
 ('P7', 'Pack lead (at PAB input pads) -> servo BEC VIN (+/-), Pololu D24V50F5', 20, 2, 110, 0.3, 1.7, 12.6, 'soldered both ends + heat-shrink (BEC has reverse-voltage protection)', (335, 18, 50), 'dry bay'),
 ('B1', '5 V servo BEC out -> servo bus tap at wing-root bay (V+/GND)', 22, 2, 420, 0.4, 2.8, 5.0, 'soldered', (560, 0, 45), 'servo bay is closed; dry'),
 ('B2', '5 V servo bus -> rudder + elevator servos (V+/GND)', 22, 2, 650, 0.2, 1.4, 5.0, 'soldered; servo leads re-pinned to JR', (900, 0, 120), 'fin: hatch + conduit'),
 ('B3', '5.2 V PAB out -> RP1 (V+/GND, short; PAB rail no longer powers servos, FC regulator is the RP1 primary)', 22, 2, 90, 0.2, 0.5, 5.2, 'JST-GH pigtail', (290, -15, 50), 'dry bay'),
 ('S1', 'ARK FPV <-> ARK 4IN1 8-pin cable (VBAT, CURR, telem RX, CH1-4, GND) - vendor cable', 28, 8, 60, 0.05, 0.1, 3.3, 'JST-GH 8-pin both ends (vendor)', (267, 0, 36), 'dry bay'),
 ('S2', 'FC PWM-EXTRA -> aileron + flap servos signal+GND twisted pairs', 28, 4, 520, 0.01, 0.05, 3.3, 'JST-SH 6-pin at FC; solder to JR leads', (500, 0, 45), 'dry bay -> servo bay'),
 ('S3', 'FC PWM-EXTRA -> rudder servo signal+GND twisted pair', 28, 2, 860, 0.01, 0.05, 3.3, 'JST-SH 6-pin (shared housing); solder to JR lead', TAIL, 'fin conduit'),
 ('S4', 'FC PWM-EXTRA -> elevator servo signal+GND twisted pair', 28, 2, 1000, 0.01, 0.05, 3.3, 'JST-SH 6-pin (shared housing); solder to JR lead', TAIL, 'fin conduit'),
 ('S5', 'FC GPS port -> ARK SAM GPS MINI (5 V, TX, RX, SCL, SDA, GND) custom length', 28, 6, 250, 0.02, 0.03, 5.0, 'JST-GH 6-pin both ends', (350, 0, 85), 'dry bay'),
 ('S6', 'FC RC port -> RP1 (5 V, TX, RX, GND), CRSF', 28, 4, 70, 0.1, 0.15, 5.0, 'JST-GH 4-pin at FC; RP1 pads soldered', (285, -20, 48), 'dry bay'),
 ('I1', 'I2C trunk: GPS-port splice -> ToF VL53L1X (SDA, SCL, 3V3, GND)', 30, 4, 450, 0.02, 0.03, 3.3, 'solder to splice board + JST-SH 4-pin at ToF', (450, -25, 40), 'wing-stub void is semi-dry: conformal coat'),
 ('I2', 'I2C branch: ToF -> wing-root connector -> AS5600 in port-float wand pod (SDA, SCL, 3V3, GND)', 30, 4, 1000, 0.01, 0.02, 3.3, 'JST-SH 4-pin at wing root (wings detach); pod end potted', (640, 280, 20), 'wing root connector sealed; pod potted in 832C epoxy'),
 ('I3', 'PAB INA238 I2C (SDA, SCL) -> splice board', 28, 2, 90, 0.01, 0.02, 3.3, 'solder', (290, 0, 48), 'dry bay'),
]
EXTRA = [  # id, item, mass_g, centroid, note
 ('X1', '3.5 mm bullet connectors: 6 pairs (EDF leads)', 6 * 0.55, (200, 0, 50), 'ESTIMATE 0.55 g/pair'),
 ('X2', 'JST-GH/SH housings + crimps (8-pin x2, 6-pin x3, 4-pin x3, SH 6-pin, SH 4-pin x3)', 4.6, (300, 0, 50), 'ESTIMATE 0.2-0.45 g each'),
 ('X3', 'Solder (60/40 ~1.2 g/joint-cluster x 14), heat-shrink, 2 mm adhesive-lined shrink at pass-throughs', 3.2, (600, 0, 40), 'ESTIMATE'),
 ('X4', 'Hull pass-through glands / potting: wand pod + wing-root connector seal + fin conduit PTFE sleeve + nacelle potting (silicone/epoxy)', 4.0, (700, 0, 60), 'ESTIMATE'),
 ('X5', 'Wire ties / PETG clips / Kapton at stack', 0.8, (300, 0, 40), 'ESTIMATE'),
 ('X6', 'Servo-bus reservoir cap 470 uF low-ESR 10 V at the servo bay (BEC output transients)', 1.0, (700, 0, 45), 'ESTIMATE'),
 ('X7', 'BEC PETG pad + VHB/foam tape on the +y hull wall', 1.0, (365, 34, 50), 'ESTIMATE'),
]
rows = []; groups = {}
for w in W:
    i, n, a, nc, L, Ic, Ib, V, conn, cen, wp = w
    m = gpm(a) * nc * L / 1000
    if i.startswith(('P', 'B')): loop = 2 if nc == 2 else 2   # round-trip path (2 conductors carry I)
    drop = Ib * AWG[a][1] * (L / 1000) * 2
    amp = AWG[a][3]
    flag = 'OK' if Ib <= amp else ('BURST>AMPACITY (<=60 s, <=0.2 m run)' if Ib <= 1.5 * amp else 'UNDERSIZED')
    rows.append(dict(id=i, wire=n, awg=a, mm2=AWG[a][0], conductors=nc, length_mm=L, I_cruise_A=Ic, I_burst_A=Ib, ampacity_chassis_A=amp, v_drop_burst_V=round(drop, 3),
                     v_drop_pct=round(100 * drop / V, 1), connector=conn, mass_g=round(m, 2), x=cen[0], y=cen[1], z=cen[2], waterproofing=wp, check=flag))
for e in EXTRA:
    rows.append(dict(id=e[0], wire=e[1], awg='', mm2='', conductors='', length_mm='', I_cruise_A='', I_burst_A='', ampacity_chassis_A='', v_drop_burst_V='', v_drop_pct='',
                     connector='', mass_g=round(e[2], 2), x=e[3][0], y=e[3][1], z=e[3][2], waterproofing='', check=e[4]))
os.makedirs(ROOT + '/reports', exist_ok=True)
with open(ROOT + '/reports/wire_table_v6_2026-12-05.csv', 'w', newline='') as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
tot = sum(r['mass_g'] for r in rows)
cg = [sum(r['mass_g'] * r[k] for r in rows) / tot for k in 'xyz']
json.dump(dict(total_g=round(tot, 2), centroid=[round(c, 1) for c in cg], rows=rows), open(H + '/wiring_v6.json', 'w'), indent=1)
print(f'wiring total {tot:.1f} g, centroid {[round(c) for c in cg]}')
for r in rows:
    print(f"{r['id']:3} {str(r['awg']):>3} {r['mass_g']:6.2f} g  drop {r['v_drop_burst_V']}  {r['check']}")
