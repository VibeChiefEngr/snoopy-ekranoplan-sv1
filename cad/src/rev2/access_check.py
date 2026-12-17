"""Install-access check for every hull joint screw (M3 socket-head, 2.5 mm hex).  Head sits on the forward flange interior face (x1-4.5), so the
tool must enter FROM INSIDE.  With a closed hull the only way is an L-key through a radial access port in the forward segment skin:
short arm along the screw axis (corner at x1-4.5-KEY_BACK), long arm radial outward through a PORT_D hole in the skin.
This script probes the final parts for obstacles along both arms and writes src/rev2/access_ports.json (port x, direction, ok/blocked)."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '../rev2hw'), ROOT]
os.chdir(ROOT)
import numpy as np
import params2 as P
from shapely.geometry import Polygon, Point
import cadquery as cq
HW = json.load(open(os.path.join(HERE, 'joint_hw.json')))
man = json.load(open('cad_out_rev2/manifest.json'))['parts']
OUT = 'cad_out_rev2/'
S = {}
def shape(n):
    if n not in S: S[n] = cq.importers.importStep(OUT + f'step/{n}.step').val()
    return S[n]
# obstacle shapes: everything except cots_/film skins and this joint's own hull skin handled separately
others = [p['name'] for p in man if not p['name'].startswith('hull_seg') and not p['name'].startswith('cots_') and 'film' not in p['name'] and not p['name'].startswith('glazing')]
others += [p['name'] for p in man if p['name'].startswith('cots_') and p['name'] in ('cots_edf_L', 'cots_edf_R', 'cots_battery', 'cots_lipo_bag', 'cots_fc_esc_stack', 'cots_esc_on_plate', 'cots_pi5')]
bbs = {n: shape(n).BoundingBox() for n in others}
# hardware envelopes (AABB of the placed hardware)
try:
    import hwlib
    from hw_common import load_layout, world_meshes
    L, _ = load_layout(); hwbox = []
    for it in L['items']:
        if it['proxy'] or it['group'] in ('fastener', 'gear', 'seal'): continue
        a = np.vstack([v for v, f in world_meshes(it)]); hwbox.append((it['name'], a.min(0), a.max(0)))
except Exception as e:
    print('hw boxes unavailable', e); hwbox = []
def blocked_by(x, y, z, own_seg, pad=0.0):
    for n in others:
        b = bbs[n]
        if b.xmin - pad <= x <= b.xmax + pad and b.ymin - pad <= y <= b.ymax + pad and b.zmin - pad <= z <= b.zmax + pad:
            if shape(n).isInside(cq.Vector(x, y, z), 1e-3): return n
    for n, lo, hi in hwbox:
        if all(lo[i] - pad <= v <= hi[i] + pad for i, v in enumerate((x, y, z))): return 'HW:' + n
    if shape(own_seg).isInside(cq.Vector(x, y, z), 1e-3): return own_seg
    return None
KEY_BACK = [14.0, 18.0, 10.0, 22.0]      # corner distance behind the head face to try (mm)
res = {}
for j, d in HW.items():
    j = int(j); x1 = d['x']; own = f'hull_seg{j}'; aft = x1 > P.X_STEP + 1e-6
    rows = []
    for (y, z) in d['screws']:
        best = None
        for kb in KEY_BACK:
            xc = x1 - 4.5 - kb
            sec = Polygon(P.sec_yz(xc, 0.0, aft))
            p = Point(y, z); bd = sec.exterior; q = bd.interpolate(bd.project(p))
            v = np.array([q.x - y, q.y - z]); dist = float(np.linalg.norm(v)); v /= dist
            # outward normal direction = from the screw towards the nearest outer-skin point
            hits = []
            # short arm along the axis (x1-4.5 -> xc), centre + 4 points at r=2
            for xs in np.linspace(x1 - 4.5 - 1.0, xc, 6):
                for dy, dz in [(0, 0), (2, 0), (-2, 0), (0, 2), (0, -2)]:
                    h = blocked_by(xs, y + dy, z + dz, own)
                    if h: hits.append((round(xs), h)); break
            # long arm radial from the corner to the inner skin face (inset 1.2)
            for t in np.linspace(0, max(dist - 1.3, 0.1), 5):
                for off in (0, 2.0, -2.0):
                    xq = xc + off
                    h = blocked_by(xq, y + v[0] * t, z + v[1] * t, own)
                    if h: hits.append((round(t, 1), h)); break
            if not hits:
                best = dict(ok=True, key_back=kb, x_port=round(xc, 2), dir=[round(float(v[0]), 4), round(float(v[1]), 4)], skin_dist=round(dist, 2)); break
            if best is None: best = dict(ok=False, key_back=kb, x_port=round(xc, 2), dir=[round(float(v[0]), 4), round(float(v[1]), 4)], skin_dist=round(dist, 2), hits=hits[:4])
        best['screw'] = [y, z]; rows.append(best)
        print(j, (y, z), 'OK' if best['ok'] else 'BLOCKED', best.get('key_back'), best.get('hits', ''), flush=True)
    res[str(j)] = dict(x=x1, ports=rows)
json.dump(res, open(os.path.join(HERE, 'access_ports.json'), 'w'), indent=1)
