"""Likeness check: model silhouettes over the traced A-90 3-view (Kaboldy, CC BY-SA 3.0, Wikimedia Commons)."""
import os, sys, json
import numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'cad_out_rev2')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
IMG = Image.open(os.path.join(ROOT, 'reference/A-90_Orlyonok_3view.png')).convert('RGB')
S = IMG.size[0] / 1024.0
XN, ZW, YC = 1013.6, 222.0, 458.9
def crop(u0, u1, v0, v1):
    return np.asarray(IMG.crop((int(u0 * S), int(v0 * S), int(u1 * S), int(v1 * S)))), (u0, u1, v1, v0)
skip = ('gear_', 'cots_wheel', 'cots_gear', 'cots_battery', 'cots_fc', 'cots_esc', 'cots_pi5', 'bay_', 'lid_', 'esc_', 'cots_edf', 'edf_bulk', 'wand', 'cots_wand')
meshes = []
for m in M['parts']:
    if any(m['name'].startswith(s) for s in skip): continue
    t = trimesh.load(os.path.join(OUT, m['stl']))
    if len(t.faces) > 40000: t = t.simplify_quadric_decimation(face_count=40000) if hasattr(t, 'simplify_quadric_decimation') else t
    meshes.append(t)
def proj(view):
    polys = []
    for t in meshes:
        V = t.vertices
        if view == 'side': uv = np.c_[XN - V[:, 0] / 2.5, ZW - V[:, 2] / 2.5]
        else: uv = np.c_[XN - V[:, 0] / 2.5, YC - V[:, 1] / 2.547]
        polys.append(uv[t.faces])
    return np.concatenate(polys)
fig, ax = plt.subplots(2, 2, figsize=(22, 13))
for row, (view, box) in enumerate((('side', (300, 1030, 20, 250)), ('top', (300, 1030, 245, 675)))):
    im, ext = crop(*box)
    for col in range(2):
        a = ax[row, col]
        a.imshow(im, extent=ext, alpha=1.0 if col == 0 else 0.55)
        if col == 1:
            pc = PolyCollection(proj(view), facecolor=(0.1, 0.35, 0.85, 0.05), edgecolor='none')
            a.add_collection(pc)
            # silhouette outline: rasterize union via alpha
        a.set_xlim(box[0], box[1]); a.set_ylim(box[3], box[2]); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
        a.set_title(('A-90 3-view (reference)' if col == 0 else 'rev 2 CAD (blue) over the traced 3-view') + f' - {view}', fontsize=13)
fig.suptitle('Orlyonok 1:30 rev 2 likeness check. Reference: "A-90 Orlyonok.svg" by Kaboldy, Wikimedia Commons, CC BY-SA 3.0 '
             '(https://commons.wikimedia.org/wiki/File:A-90_Orlyonok.svg). Scale: 2.50 mm/unit (length), 2.547 mm/unit (span).', fontsize=12)
plt.tight_layout(); fn = os.path.join(ROOT, 'renders/rev2_likeness_3view.png'); plt.savefig(fn, dpi=90); print('wrote', fn)
