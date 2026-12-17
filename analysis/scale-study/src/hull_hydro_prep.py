"""Project Snoopy scale study - one-off prep: hydrostatic tables of the 1:30 rev2 hull (+ belly pans + floats)
from the CAD STLs. Sections every 5 mm in x; each section's closed rings are filled and unioned (shell -> solid
outline). Output: data/hull_hydro_1to30.csv = waterline z [mm] vs displaced volume [cm^3] and waterplane area [cm^2]."""
import glob, os, numpy as np, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
stl = os.path.join(ROOT, 'cad', 'cad_out_rev2', 'stl')
files = sorted(glob.glob(f'{stl}/hull_seg*.stl')) + sorted(glob.glob(f'{stl}/belly_pan*.stl')) + \
        sorted(glob.glob(f'{stl}/float_*.stl'))
m = trimesh.util.concatenate([trimesh.load(f) for f in files])
xs = np.arange(2.5, m.bounds[1][0], 5.0)
secs = []
for x in xs:
    s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    if s is None: secs.append(None); continue
    polys = []
    for d in s.discrete:
        if len(d) >= 4:
            p = Polygon(d[:, 1:3])          # (y, z)
            if p.is_valid and p.area > 1: polys.append(p)
            elif len(d) >= 4: polys.append(p.buffer(0))
    secs.append(unary_union(polys) if polys else None)
zs = np.arange(-30, 172, 1.0)
rows = []
for zw in zs:
    V = 0.0; Awp = 0.0
    for x, S in zip(xs, secs):
        if S is None: continue
        A = S.intersection(box(-1e4, -1e4, 1e4, zw)).area
        V += A * 5.0
        Awp += S.intersection(box(-1e4, zw - 0.5, 1e4, zw + 0.5)).area * 5.0   # 1 mm slab -> width*dx
    rows.append((zw, V / 1000.0, Awp / 100.0))
out = os.path.join(os.path.dirname(__file__), '..', 'data', 'hull_hydro_1to30.csv')
with open(out, 'w') as f:
    f.write('z_wl_mm,V_disp_cm3,A_wp_cm2\n')
    for r in rows: f.write('%.1f,%.2f,%.2f\n' % r)
print('parts', len(files), 'total enclosed volume to z=171: %.0f cm3' % rows[-1][1])
for r in rows[::10]: print(r)

# ---- hull outer width vs z at the bay stations (for rail / sled sizing), hull segments + belly pans only
hm = trimesh.util.concatenate([trimesh.load(f) for f in files if 'float' not in f])
st = [250, 420, 480, 540, 600, 820, 900, 980, 1100]
out2 = os.path.join(os.path.dirname(__file__), '..', 'data', 'hull_width_vs_z_1to30.csv')
with open(out2, 'w') as f:
    f.write('x_mm,z_mm,width_outer_mm\n')
    for x in st:
        s = hm.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        polys = [Polygon(d[:, 1:3]).buffer(0) for d in s.discrete if len(d) >= 4]
        S = unary_union(polys)
        for z in range(-30, 172, 2):
            w = S.intersection(box(-1e4, z - 0.25, 1e4, z + 0.25))
            wd = (w.bounds[2] - w.bounds[0]) if not w.is_empty else 0.0
            f.write('%d,%d,%.1f\n' % (x, z, wd))
print('wrote', out2)
