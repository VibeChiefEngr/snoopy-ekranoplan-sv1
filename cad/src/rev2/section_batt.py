"""Rev 2.1 section through the LiPo-bag cradle (x = BATT.x) and a side section at y = 0."""
import os, sys, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from params2 import BATT
ROOT = os.path.join(HERE, '../..')
parts = dict(hull_seg3='#999999', hatch1='#4a7fd0', batt_cradle='#2a9d6f', cots_lipo_bag='#d98a1c', cots_battery='#222222', wing_center_structure='#e5c04a')
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5), gridspec_kw=dict(width_ratios=[1, 1.8]))
def draw(a, origin, normal, proj):
    for n, c in parts.items():
        p = f'{ROOT}/cad_out_rev2/stl/{n}.stl'
        if not os.path.exists(p): continue
        m = trimesh.load(p); s = m.section(plane_origin=origin, plane_normal=normal)
        if s is None: continue
        for e in s.discrete:
            a.plot(e[:, proj[0]], e[:, proj[1]], color=c, lw=1.4, label=n)
x0 = BATT['x']
draw(ax[0], [x0, 0, 0], [1, 0, 0], (1, 2)); ax[0].set_title(f'Section X = {x0:.0f} mm (bag orange, pack black)', fontsize=9); ax[0].set_xlabel('Y (mm)'); ax[0].set_ylabel('Z (mm)')
draw(ax[1], [0, 0, 0], [0, 1, 0], (0, 2)); ax[1].set_xlim(x0 - 130, x0 + 130); ax[1].set_ylim(-30, 180)
ax[1].set_title('Side section Y = 0: cradle floor + 2 window ribs, hatch1 above', fontsize=9); ax[1].set_xlabel('X (mm)')
for a in ax: a.set_aspect('equal'); a.grid(alpha=.3)
h, l = ax[1].get_legend_handles_labels(); u = dict(zip(l, h)); ax[1].legend(u.values(), u.keys(), fontsize=7, loc='upper right')
plt.tight_layout(); plt.savefig(f'{ROOT}/renders/rev2_batt_section.png', dpi=130); print('ok')
