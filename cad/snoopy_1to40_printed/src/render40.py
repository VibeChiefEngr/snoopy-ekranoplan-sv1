"""Renders for the all-printed 1:40 Snoopy: assembly iso, exploded segment layout, print-plate layout (one 220 x 220 bed per part)."""
import os, sys, json, math
import numpy as np, pyvista as pv
pv.OFF_SCREEN = True
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SC = float(os.environ.get('SNOOPY_SCALE', '40'))
import geom40 as G
EXP = os.path.join(ROOT, ('exports' if SC == 40 else f'exports_1to{int(SC)}') + ('_semi' if G.WING == 'semi' else '')); RD = os.path.join(ROOT, 'renders'); os.makedirs(RD, exist_ok=True)
TAG = G.TAG
M = json.load(open(os.path.join(EXP, 'manifest.json'))); P = json.load(open(os.path.join(EXP, 'params.json')))
k = 40.0 / SC
COL = dict(H1=(0.93, 0.93, 0.88), H2=(0.80, 0.86, 0.95), H3=(0.95, 0.85, 0.75), H4=(0.80, 0.92, 0.80), H5=(0.92, 0.80, 0.92),
           W1=(0.98, 0.95, 0.70), W2=(0.98, 0.88, 0.60), CF=(0.55, 0.75, 0.95), CA=(0.45, 0.65, 0.95), F=(0.85, 0.85, 0.95),
           T0=(0.75, 0.75, 0.90), CR=(0.45, 0.65, 0.95), T1=(0.98, 0.95, 0.70), T2=(0.98, 0.88, 0.60), E1=(0.55, 0.75, 0.95), E2=(0.45, 0.65, 0.95),
           LID=(0.55, 0.55, 0.60))
PETG = (0.95, 0.55, 0.15)
def col(nm, v):
    if v['material'] == 'PETG': return PETG
    for kk in sorted(COL, key=len, reverse=True):
        if nm.startswith(kk): return COL[kk]
    return (0.8, 0.8, 0.8)
def offset(nm):
    import re
    mt = re.match(r'^(W1|W2|CF|CA|F|T1|T2|T3|E1|E2)([LR])', nm); side = (1 if mt.group(2) == 'L' else -1) if mt else 0
    hx = {'H1': -150, 'H2': -75, 'H3': 0, 'H4': 75, 'H5': 150}
    for h, dx in hx.items():
        if nm.startswith(h): return (dx * k, 0, 0)
    if nm.startswith('LID'): return (0, 0, 120 * k)
    if nm.startswith('W1') or nm.startswith('CF'): return (0, side * 90 * k, -60 * k) if nm.startswith('W1') else (40 * k, side * 90 * k, -60 * k)
    if nm.startswith('W2') or nm.startswith('CA'): return (0, side * 170 * k, -60 * k) if nm.startswith('W2') else (40 * k, side * 170 * k, -60 * k)
    if nm.startswith('F'): return ((-40 if 'a_' in nm else 40) * k, side * 240 * k, -60 * k)
    if nm.startswith('T0_fin_lower'): return (230 * k, 0, 60 * k)
    if nm.startswith('T0_fin_upper'): return (230 * k, 0, 120 * k)
    if nm.startswith('CR'): return (290 * k, 0, 90 * k)
    if nm.startswith('T0b'): return (230 * k, 0, 190 * k)
    if nm.startswith('T0c'): return (230 * k, 0, 280 * k)
    if nm.startswith('T1') or nm.startswith('E1'): return ((230 if nm.startswith('T1') else 270) * k, side * 60 * k, 190 * k)
    if nm.startswith('T2'): return (230 * k, side * 110 * k, 190 * k)
    if nm.startswith('T3'): return (230 * k, side * 160 * k, 190 * k)
    if nm.startswith('E2'): return (270 * k, side * 130 * k, 190 * k)
    return (0, 0, 0)
def rods(p, exploded=False):
    if exploded: return
    sp = P['spar_root']; ye = P['spar']['y_end']
    p.add_mesh(pv.Tube(pointa=(sp[0], -ye, sp[2]), pointb=(sp[0] + 0.0, ye, sp[2]), radius=4.0), color=(0.1, 0.1, 0.1))
def scene(fname, title, exploded=False, cam=None, zoom=1.15, size=(2400, 1500)):
    p = pv.Plotter(off_screen=True, window_size=size); p.set_background('white')
    for nm, v in M.items():
        if nm.startswith('PIN_'): continue
        m = pv.read(os.path.join(EXP, 'stl', v['file'] + '.stl'))
        if exploded: m = m.translate(np.array(offset(nm), float), inplace=False)
        p.add_mesh(m, color=col(nm, v), specular=0.25, smooth_shading=False)
    rods(p, exploded)
    p.add_text(title, font_size=11, color='black')
    p.camera_position = cam or [(-700 * k, -1000 * k, 700 * k), (600 * k, 0, 120 * k), (0, 0, 1)]
    p.enable_parallel_projection(); p.reset_camera(); p.camera.zoom(zoom)
    p.screenshot(os.path.join(RD, fname)); p.close(); print('wrote', fname)
def plates():
    """every printed part on its own 220 x 220 bed, in print orientation (top view), using the bed-fit rotation."""
    import csv, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, trimesh
    from bedfit40 import rot_to_z
    bf = {r['part']: r for r in csv.DictReader(open(os.path.join(ROOT, 'reports', os.path.basename(EXP) + '_bedfit.csv')))}
    names = [n for n in sorted(M) if n in bf]
    nc = 8; nr = math.ceil(len(names) / nc)
    fig, axs = plt.subplots(nr, nc, figsize=(nc * 2.4, nr * 2.6))
    for ax in axs.flat: ax.axis('off')
    for ax, nm in zip(axs.flat, names):
        v = M[nm]; mm = trimesh.load(os.path.join(EXP, 'stl', v['file'] + '.stl'))
        Pt = mm.vertices @ rot_to_z(v['up']).T
        a = math.radians(float(bf[nm]['rot_deg'])); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        xy = Pt[:, :2] @ R.T; xy -= (xy.min(0) + xy.max(0)) / 2
        ax.add_patch(plt.Rectangle((-110, -110), 220, 220, fill=False, ec='k', lw=0.8))
        ax.add_patch(plt.Rectangle((-108, -108), 216, 216, fill=False, ec='0.6', lw=0.5, ls='--'))
        f = mm.faces; tri = xy[f]
        from matplotlib.collections import PolyCollection
        ax.add_collection(PolyCollection(tri[::max(1, len(tri) // 4000)], facecolors=[col(nm, v)], edgecolors='none'))
        ax.set_xlim(-115, 115); ax.set_ylim(-115, 115); ax.set_aspect('equal')
        ok = bf[nm]['result']
        ax.set_title(f"{nm}\nh {float(bf[nm]['height_mm']):.0f} mm  x{v['qty']}  {ok}", fontsize=6.5, color='k' if ok == 'OK' else 'r')
    fig.suptitle(f'{TAG}: every print on an Ender 3 V3 SE bed (220 x 220, dashed = 4 mm margin), print orientation, top view', fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(RD, f'{TAG}_print_plates.png'), dpi=130); print('wrote plates')
def main():
    scene(f'{TAG}_iso_assembly.png', f'Snoopy 1:{int(SC)} all-printed LW-PLA (span {P["span"]:.0f} mm, hull {P["hull_len"]:.0f} mm) - PETG internals orange, 8 mm carbon spar black')
    scene(f'{TAG}_exploded.png', f'Snoopy 1:{int(SC)} all-printed - exploded segment layout (5 hull, 2+2 wing, 2+2 float, fin lower/upper, rudder, stub-pylon, nacelle, 3+3 tailplane, 4 elevators)',
          exploded=True, zoom=1.0, cam=[(-700 * k, -1100 * k, 900 * k), (600 * k, 0, 120 * k), (0, 0, 1)])
    scene(f'{TAG}_top.png', f'Snoopy 1:{int(SC)} all-printed - top view', cam=[(600 * k, 0, 3000), (600 * k, 0, 0), (1, 0, 0)], zoom=1.25)
    plates()
if __name__ == '__main__':
    main()
