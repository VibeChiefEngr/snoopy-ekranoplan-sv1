"""Write the config-B wing + tailplane rib tables (laser-rib-sheets format) and the v6 airfoil .dat files."""
import os, sys, csv, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, geomb as B
G = B.G
L = os.path.join(ROOT, 'laser'); os.makedirs(L, exist_ok=True)
x, yu, yl = np.asarray(G.AF_X), np.asarray(G.AF_YU), np.asarray(G.AF_YL)
with open(os.path.join(L, 'clarky14_flat_v6.dat'), 'w') as f:
    f.write('Clark Y 14% flat bottom (Snoopy v6)\n')
    for xi, yi in zip(x[::-1], yu[::-1]): f.write(f'{xi:.6f} {yi:.6f}\n')
    for xi, yi in zip(x[1:], yl[1:]): f.write(f'{xi:.6f} {yi:.6f}\n')
hdr = ['name', 'station_mm', 'chord_mm', 'thickness_scale', 'qty', 'sheet_thickness_mm', 'airfoil'] + [f'n{i}_{k}' for i in (1, 2, 3) for k in ('x', 'w', 'd', 'side')]
YR = list(np.linspace(B.Y_ROOT, G.SEMI - 3, 11)); rows = []
for i, y in enumerate(YR):
    c = B.chord(y); t = 3.0 if i == 0 else (1.5 if i == len(YR) - 1 else 1.6)
    ts = 1.0 - 3.2 / (0.14 * c)            # inset 1.6 mm bottom sheet + 1.6 mm top D-box/cap strips: outer contour = v6 airfoil
    n = []
    if y <= B.SPAR_Y_END: n += [B.SPAR_XC, 8.3, '', 'round']                          # 8/6 carbon tube
    else: n += [B.SPAR_XC, 3.2, 8.0, 'top']                                           # spruce cap + web outboard
    xh = (c - B.HINGE_C - 0.8) / c
    zl, zu = B.af_z(c, xh); n += [round(xh, 4), 1.7, round(0.6 * (zu - zl) * ts, 1), 'hole']   # hinge-spar web notch (trim the rib tail after gluing)
    n += [0.0, '', '', ''] if False else ['', '', '', '']
    rows.append([f'WR{i}', round(y, 1), round(c, 1), round(ts, 4), 2, t, os.path.join(L, 'clarky14_flat_v6.dat')] + n)
with open(os.path.join(L, 'wing_ribs_configB.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
Tb = G.TAIL['b'] / 2; tr = []
for i, y in enumerate(np.linspace(18.0, Tb - 3, 8)):
    c = B.tail_c(y); t = 3.0 if i == 0 else 1.6
    n = [0.30, 4.3, '', 'round'] if y <= 262 else ['', '', '', '']                     # v6 4/2 carbon tail spar to y 262
    n += [0.70, 1.7, round(0.035 * c, 1), 'hole'] + ['', '', '', '']
    tr.append([f'TR{i}', round(y, 1), round(c, 1), 1.0, 2, t, 'naca0010'] + n)
with open(os.path.join(L, 'tail_ribs_configB.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(tr)
print(open(os.path.join(L, 'wing_ribs_configB.csv')).read()); print(open(os.path.join(L, 'tail_ribs_configB.csv')).read())
