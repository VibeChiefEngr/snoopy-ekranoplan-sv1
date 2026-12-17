import sys; sys.path.insert(0, 'src/rev2hw'); sys.path.insert(0, 'src'); sys.path.insert(0, 'src/rev2')
from hwlib import *
import params2 as P
import common as C
S = Struct()
def servo_meshes(key, tol=0.2):
    cache = os.path.join(CACHE, 'mesh_' + key + '.pkl')
    if os.path.exists(cache): return pickle.load(open(cache, 'rb'))
    sh = load_brep(key); m = mesh_of(sh, tol, 0.4); bb = sh.BoundingBox()
    d = dict(meshes=m, bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)); pickle.dump(d, open(cache, 'wb')); return d
def centre(d): b = d['bbox']; return np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
def clash_for(d, M, targets):
    mw = [(xf(v, M), f) for v, f in d['meshes']]
    m, bad = union_manifold(mw)
    out = {}
    for k in targets:
        sm = S.manifold(k)
        if sm is None: continue
        vv = (m ^ sm).volume()
        if vv > 1e-3: out[k] = round(vv, 2)
    return out
if __name__ == '__main__':
    d = servo_meshes('savox_SV1250MGP'); c = centre(d); print('SV centre', c, d['bbox'])
    poly = C.airfoil_poly(1.0)
    for ytag, yc in (('flap', 220.0), ('flap2', 267.0), ('ail', 408.0), ('ail2', 455.0)):
        chord = C.chord_at(yc); xle = P.X_WLE + C.xle_at(yc)
        best = []
        for fx in np.arange(0.30, 0.66, 0.02):
            for dz in (-2, 0, 2):
                xc = xle + fx * chord
                zr = C.zrange(C.airfoil_poly(chord), fx * chord)
                zc = 0.5 * (zr[0] + zr[1]) + dz
                M = make_M(c, [], (xc, yc, zc))
                cl = clash_for(d, M, ['wing_panel_L_structure', 'wing_center_structure'])
                best.append((sum(cl.values()), fx, dz, xc, zc, cl))
        best.sort(key=lambda t: t[0]); print(ytag, yc, 'chord', round(chord), 'thick', zr, best[:3])
