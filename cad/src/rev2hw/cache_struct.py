"""Tessellate every structure part (per solid) from cad_out_rev2/step -> vendor_step/cache/struct_meshes.pkl"""
import sys, glob, pickle
sys.path.insert(0, 'src/rev2hw')
from hwlib import *
OUT = os.path.join(CAD, 'cad_out_rev2', 'step')
res = {}
for f in sorted(glob.glob(OUT + '/*.step')):
    nm = os.path.basename(f)[:-5]
    if nm.startswith('cots_') or nm.endswith('_film'): continue
    t = time.time(); s = load(f); L = []
    for so in s.Solids():
        v, tr = so.tessellate(0.08, 0.2)
        if not tr: continue
        L.append((np.array([[p.x, p.y, p.z] for p in v]), np.array(tr), so.Volume()))
    res[nm] = L; print(nm, len(L), f'{time.time()-t:.1f}s', flush=True)
pickle.dump(res, open(os.path.join(CAD, 'vendor_step', 'cache', 'struct_meshes.pkl'), 'wb'))
print('DONE')
