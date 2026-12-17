import sys; sys.path.insert(0, 'src/rev2hw')
from hwlib import *
keys = [os.path.basename(f)[:-5] for f in sorted(os.listdir(CACHE)) if f.endswith('.brep')]
for k in keys:
    out = os.path.join(CACHE, 'mesh_' + k + '.pkl')
    if os.path.exists(out): continue
    t = time.time(); sh = load_brep(k); bb = sh.BoundingBox()
    m = mesh_of(sh, 0.25 if 'rpi' in k or 'luxonis' in k else 0.12, 0.5)
    pickle.dump(dict(meshes=m, bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)), open(out, 'wb')); print(k, len(m), f'{time.time()-t:.1f}s', flush=True)
