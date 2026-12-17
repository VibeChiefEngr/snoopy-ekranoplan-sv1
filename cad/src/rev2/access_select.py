"""Choose reachable screw positions per hull joint and write joint_hw.json (screws, keys) + access_ports.json.
Reachability = L-key (2.5 mm hex, short arm 14-18 mm) can enter the head from INSIDE the forward segment through a 9 mm radial skin port, or, for the
deck-corner screws of joints 3 and 5, from above through the (removable) hatch1 / hatch2 opening.  Probes the final parts of the previous build.
Input : joint_cand.json (validated flange candidates from gen_joint_hw.py).  Run:  venv/bin/python src/rev2/access_select.py"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '../rev2hw'), ROOT]
os.chdir(ROOT)
import numpy as np
import params2 as P
from shapely.geometry import Polygon, Point
import cadquery as cq
CAND = json.load(open(os.path.join(HERE, 'joint_cand.json'))); OLD = json.load(open(os.path.join(HERE, 'joint_hw.json')))
man = json.load(open('cad_out_rev2/manifest.json'))['parts']; OUT = 'cad_out_rev2/'
STEPDIR = OUT + ('step_pre_joint_bak/' if os.environ.get('USE_PRE') else 'step/')
S = {}
def shape(n):
    if n not in S: S[n] = cq.importers.importStep((OUT + 'step/' if not n.startswith('hull_seg') or not os.environ.get('USE_PRE') else STEPDIR) + f'{n}.step').val()
    return S[n]
others = [p['name'] for p in man if not p['name'].startswith('hull_seg') and not p['name'].startswith('cots_') and 'film' not in p['name'] and not p['name'].startswith(('glazing', 'hull_plug', 'gear_blank'))]
others += [n for n in ('cots_edf_L', 'cots_edf_R', 'cots_battery', 'cots_lipo_bag', 'cots_fc_esc_stack', 'cots_esc_on_plate', 'cots_pi5') if any(p['name'] == n for p in man)]
bbs = {n: shape(n).BoundingBox() for n in others}
try:
    from hw_common import load_layout, world_meshes
    L, _ = load_layout(); hwbox = []
    for it in L['items']:
        if it['proxy'] or it['group'] in ('fastener', 'gear', 'seal'): continue
        a = np.vstack([v for v, f in world_meshes(it)]); hwbox.append((it['name'], a.min(0), a.max(0)))
except Exception as e:
    print('hw boxes unavailable', e); hwbox = []
HATCH_Z = 140.0
def hit(x, y, z, own, ledge_ok):
    for n in others:
        b = bbs[n]
        if b.xmin <= x <= b.xmax and b.ymin <= y <= b.ymax and b.zmin <= z <= b.zmax and shape(n).isInside(cq.Vector(x, y, z), 1e-3): return n
    for n, lo, hi in hwbox:
        if all(lo[i] <= v <= hi[i] for i, v in enumerate((x, y, z))): return 'HW:' + n
    if shape(own).isInside(cq.Vector(x, y, z), 1e-3):
        return None if ledge_ok(x, z) else own          # own hatch seat ledge is trimmed by a corridor in the build
    return None
def test(j, x1, y, z, kbs=(14.0, 18.0), rev=False):
    own = f'hull_seg{j + 1 if rev else j}'; aft = (x1 > P.X_STEP + 1e-6) or rev and x1 >= P.X_STEP - 1e-6
    sgn = 1.0 if rev else -1.0
    ledge_ok = (lambda x, zz: zz > HATCH_Z - 6 and x1 - 14 - 4.5 - 4 <= x <= x1 + 1) if j in (3, 5) else (lambda x, zz: False)
    last = None
    for kb in kbs:
        xc = x1 + sgn * -1.0 * 0 + (4.5 + kb if rev else -(4.5 + kb))
        sec = Polygon(P.sec_yz(xc, 0.0, aft)); bd = sec.exterior; q = bd.interpolate(bd.project(Point(y, z)))
        v = np.array([q.x - y, q.y - z]); dist = float(np.linalg.norm(v)); v /= dist
        hits = []
        for xs in np.linspace(x1 + (5.5 if rev else -5.5), xc, 4):
            for dy, dz in [(0, 0), (1.8, 0), (-1.8, 0), (0, 1.8), (0, -1.8)]:
                h = hit(xs, y + dy, z + dz, own, ledge_ok)
                if h: hits.append((round(float(xs)), h)); break
            if hits: break
        if not hits:
            for t in np.linspace(0, max(dist - 2.5, 0.2), 4):
                for off in (0.0, 2.0, -2.0):
                    h = hit(xc + off, y + v[0] * t, z + v[1] * t, own, ledge_ok)
                    if h: hits.append((round(float(t), 1), h)); break
                if hits: break
        r = dict(ok=not hits, key_back=kb, x_port=round(xc, 2), dir=[round(float(v[0]), 4), round(float(v[1]), 4)], skin_dist=round(dist, 2), hits=hits[:3])
        if r['ok']: return r
        last = r
    return last
ONLY = [a for a in sys.argv[1:]]
newhw = json.load(open(os.path.join(HERE, 'joint_hw.json'))) if ONLY else {}; ports = json.load(open(os.path.join(HERE, 'access_ports.json'))) if ONLY else {}
for j, c in CAND.items():
    if ONLY and j not in ONLY: continue
    jj = int(j); x1 = c['x']; pts = [tuple(p) for p in c['cand']]
    keys = OLD[j]['keys']
    half = max(p[0] for p in pts); chosen = []
    def spaced(p):
        ok = all(math.hypot(p[1] - q[1], p[2] - q[2]) >= 14 for q in chosen)
        ok &= all(math.hypot(p[1] - k[0], p[2] - k[1]) >= 14 for k in keys)
        return ok
    results = {}
    for frac in (0.40, 0.88):
        order = sorted([p for p in pts if spaced(p)], key=lambda p: abs(p[0] - frac * half))
        tried = 0
        for p in order:
            if tried >= 14: break
            tried += 1
            REV = (j == '1'); r1 = test(jj, x1, p[1], p[2], rev=REV); r2 = test(jj, x1, -p[1], p[2], rev=REV) if r1['ok'] else None
            if r1['ok'] and r2['ok']:
                chosen.append(p); results[(p[1], p[2])] = (r1, r2); print(j, 'frac', frac, 'chosen', p, r1['key_back'], flush=True); break
            else: print(j, 'frac', frac, 'blocked', p, r1.get('hits'), flush=True)
    if len(chosen) < 2: print(j, 'WARNING only', len(chosen), 'reachable screws'); 
    scr = [[round(p[1], 2), round(p[2], 2)] for p in chosen] + [[round(-p[1], 2), round(p[2], 2)] for p in chosen]
    newhw[j] = dict(x=x1, screws=scr, keys=keys)
    if j == '1': newhw[j]['rev'] = True
    pl = []
    for p in chosen:
        for sgn, r in ((1, results[(p[1], p[2])][0]), (-1, results[(p[1], p[2])][1])):
            deck = jj in (3, 5) and p[2] > HATCH_Z - 6
            d = dict(r); d['screw'] = [round(sgn * p[1], 2), round(p[2], 2)]; d['mode'] = 'hatch' if deck else 'port'
            if sgn < 0: d['dir'] = [-r['dir'][0], r['dir'][1]] if False else r['dir']
            pl.append(d)
    ports[j] = dict(x=x1, ports=pl)
    if j == '1': ports[j]['rev'] = True
json.dump(newhw, open(os.path.join(HERE, 'joint_hw.json'), 'w'), indent=1)
json.dump(ports, open(os.path.join(HERE, 'access_ports.json'), 'w'), indent=1)
print('done')
