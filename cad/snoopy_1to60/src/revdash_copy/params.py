"""Airframe layout + rib schedules (mm). Assembly frame: X aft from bow tip, Y to port(+)/stbd(-), Z up.
Wing bottom (flat Clark Y datum) is Z=0; hull planing bottom Z=-30."""
import math
import numpy as np
from common import *

# ---------- placement ----------
X_WLE = 680.0                      # wing root LE station on the hull
TAIL = dict(b=D['bt'], cr=D['crt'], ct=D['ctt'], sweep=30.0, x_le=X_WLE + D['xt0'], z=D['zt'],
            kind='naca0010', x_hinge=0.70)
HULL_LEN = 58.1 / 30 * 1000        # 1937 mm
WALL = 1.0                         # printed shell wall
# hull stations: x, width, height, z_bottom   (ASSUMED shape, see README)
HULL_ST = [(0, 36, 46, 40), (40, 90, 118, -5), (130, 130, 165, -30), (1250, 130, 170, -30),
           (1550, 110, 150, 5), (1800, 80, 120, 40), (HULL_LEN, 50, 80, 60)]
N_SEG = 9
SEG_X = list(np.linspace(0, HULL_LEN, N_SEG + 1))
BED = (220, 220, 250)

def hull_sec(x):
    xs = [s[0] for s in HULL_ST]
    w, h, zb = (float(np.interp(x, xs, [s[i] for s in HULL_ST])) for i in (1, 2, 3))
    return w, h, zb

# ---------- fin (built-up balsa, horizontal ribs) ----------
FIN = dict(c_top=250.0, c_root=280.0, le_sweep=35.0, kind='naca0010', x_hinge=0.70)
FIN['x_le_top'] = TAIL['x_le'] + 20.0
FIN['z_top'] = TAIL['z']
def fin_root():
    # iterate: root at hull top under the fin
    zr = 150.0
    for _ in range(20):
        xle = FIN['x_le_top'] - (FIN['z_top'] - zr) * math.tan(math.radians(FIN['le_sweep']))
        w, h, zb = hull_sec(xle + FIN['c_root'] * 0.4)
        zr = zb + h - 2.0
    return xle, zr
FIN['x_le_root'], FIN['z_root'] = fin_root()
FIN['h'] = FIN['z_top'] - FIN['z_root']

# ---------- propulsion (follows parallel electrical task; parametric) ----------
EDF = dict(d_fan=50.0, housing_od=54.0, housing_len=75.0, nacelle_len=125.0, x0=70.0, y=46.0)
POD = dict(d=40.0, len=150.0, motor_d=28.0)   # 2216-class motor on the fin top

# ---------- wing rib schedule ----------
CS_Y = [0.0, 50.0, 100.0, 150.0]
PANEL_Y = list(np.linspace(150.0, SEMI, 9))
FLAP_Y = (150.0, PANEL_Y[4]); AIL_Y = (PANEL_Y[4], SEMI)
SLEEVE_END_Y = 300.0               # outer-panel 10x8 sleeve length 150 mm

def wing_ribs():
    """list of dict(name, y, chord, kw, material, qty, side) ; y>=0 (mirror for the other side)."""
    R = []
    for i, y in enumerate(CS_Y):
        ply = (i == 3)
        R.append(dict(name=f'C{i}', y=y, chord=chord_at(y), qty=1 if i == 0 else 2,
                      material='ply3' if ply else 'balsa2.4', panel='center',
                      kw=dict(tube=(i > 0), joint_holes=ply, lighten=True)))
    for j, y in enumerate(PANEL_Y):
        n = j + 1
        ply = n in (1, 9)
        R.append(dict(name=f'W{n}', y=y, chord=chord_at(y), qty=2, panel='outer',
                      material='ply3' if ply else 'balsa2.4', aft_material='balsa2.4',
                      aft_qty=4 if n == 5 else 2,
                      kw=dict(tube=(y <= SLEEVE_END_Y + 1), joint_holes=(n == 1), float_holes=(n == 9),
                              split_hinge=True)))
    return R

def tail_ribs():
    R = []
    ys = [0.0, 30.0, 85.0, 140.0, 195.0, 250.0, TAIL['b'] / 2]
    for i, y in enumerate(ys):
        c = TAIL['cr'] + (TAIL['ct'] - TAIL['cr']) * y / (TAIL['b'] / 2)
        ply = i in (0, 1)
        R.append(dict(name=f'H{i}', y=y, chord=c, qty=1 if i == 0 else 2, panel='tailplane',
                      material='ply3' if ply else 'balsa1.6', aft_material='balsa1.6',
                      kw=dict(kind=TAIL['kind'], inset=0, dbox=False, te_sheet=True, cap=IN / 8, x_spar=0.25,
                              rear_spar=False, split_hinge=(i >= 1), x_hinge=TAIL['x_hinge'], min_web=4.0,
                              min_hole=8.0)))
    return R

def fin_ribs():
    R = []
    n = 5
    for i in range(n):
        f = i / (n - 1)
        z = FIN['z_root'] + f * FIN['h']
        c = FIN['c_root'] + (FIN['c_top'] - FIN['c_root']) * f
        ply = i in (0, n - 1)
        R.append(dict(name=f'V{i}', z=z, chord=c, qty=1, panel='fin', material='ply3' if ply else 'balsa1.6',
                      aft_material='balsa1.6', aft_qty=1,
                      x_le=FIN['x_le_root'] + f * (FIN['x_le_top'] - FIN['x_le_root']),
                      kw=dict(kind=FIN['kind'], inset=0, dbox=False, te_sheet=True, cap=IN / 8, x_spar=0.25,
                              rear_spar=False, split_hinge=True, x_hinge=FIN['x_hinge'], min_web=4.0, min_hole=8.0)))
    return R

if __name__ == '__main__':
    print('wing', {k: round(v, 1) for k, v in dict(span=SPAN, cr=CR, ct=CT).items()})
    print('tail', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in TAIL.items()})
    print('fin', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in FIN.items()})
    for x in SEG_X: print(round(x, 1), [round(v, 1) for v in hull_sec(x)])
    for r in wing_ribs(): print(r['name'], round(r['y'], 1), round(r['chord'], 1), r['material'])
