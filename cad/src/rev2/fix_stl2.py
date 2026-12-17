"""Repair non-watertight STL tessellations (floats) with pymeshfix; run after airframe.py."""
import os, glob, numpy as np, trimesh, pymeshfix
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
for p in sorted(glob.glob(os.path.join(ROOT, 'cad_out_rev2/stl/*.stl'))):
    t = trimesh.load(p)
    if t.is_watertight or '_film' in p or '_structure' in p:
        continue
    v, f = pymeshfix.clean_from_arrays(np.ascontiguousarray(t.vertices, dtype=np.float64), np.ascontiguousarray(t.faces, dtype=np.int32))
    m = trimesh.Trimesh(v, f)
    print(os.path.basename(p), 'repaired watertight=', m.is_watertight, 'vol cm3 %.2f -> %.2f' % (t.volume / 1000, m.volume / 1000))
    if m.is_watertight and abs(m.volume - t.volume) < 0.02 * abs(t.volume):
        m.export(p)
