"""interference (boolean intersect volume) + clearance (<1 mm, KD-tree surface sampling) between hardware and structure / other hardware"""
import sys; sys.path[:0] = ['src/rev2hw']
from hw_common import *
from scipy.spatial import cKDTree
import trimesh
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CAD, 'cad_out_rev2', 'hw_clash_report.json')
L, _ = load_layout(os.environ.get('HW_LAYOUT'))
S = Struct()
MATING = {'fastener', 'gland', 'seal'}
def sample(v, f, spacing=0.6, cap=60000):
    tm = trimesh.Trimesh(v, f, process=False); a = tm.area
    n = int(min(cap, max(200, a / spacing ** 2)))
    return trimesh.sample.sample_surface(tm, n, seed=1)[0]
def sub_struct(k, lo, hi):
    out = []
    for v, f, vol in S.raw[k]:
        if np.any(v.max(0) < lo) or np.any(v.min(0) > hi): continue
        c = v[f].mean(1); sel = np.all((c >= lo - 4) & (c <= hi + 4), axis=1)
        if sel.any(): out.append((v, f[sel]))
    return out
rows = []; items = [i for i in L['items'] if not i['proxy']]
proxies = [i for i in L['items'] if i['proxy']]
Wm = {}
def wm(it):
    if it['name'] not in Wm: Wm[it['name']] = world_meshes(it)
    return Wm[it['name']]
def union_of(it):
    return union_manifold(wm(it))[0]
UM = {}
def um(it):
    if it['name'] not in UM: UM[it['name']] = union_of(it)
    return UM[it['name']]
def bb(it):
    a = np.vstack([v for v, f in wm(it)]); return a.min(0), a.max(0)
t0 = time.time()
BB = {i['name']: bb(i) for i in items + proxies}
for n, it in enumerate(items + proxies):
    lo, hi = BB[it['name']]; m = um(it)
    if m is None: print('no manifold', it['name']); continue
    pts_hw = None
    # --- vs structure
    for k in S.names():
        a, b = S.bb[k]
        if np.any(hi + 1.2 < a) or np.any(lo - 1.2 > b): continue
        sm = S.manifold(k)
        if sm is None: continue
        v = (m ^ sm).volume() if not (np.any(hi < a) or np.any(lo > b)) else 0.0
        if v > 0.5: rows.append(dict(a=it['name'], b=k, kind='clash_mm3', value=round(v, 2), cat=it['cat'], group=it['group']))
        elif it['group'] not in MATING and it['group'] != 'proxy':
            if pts_hw is None: pts_hw = np.vstack([sample(v_, f_) for v_, f_ in wm(it)])
            sub = sub_struct(k, lo - 1.5, hi + 1.5)
            if sub:
                ps = np.vstack([sample(v_, f_) for v_, f_ in sub]); d = cKDTree(ps).query(pts_hw, k=1)[0].min()
                if d < 1.0: rows.append(dict(a=it['name'], b=k, kind='clearance_mm', value=round(float(d), 2), cat=it['cat'], group=it['group']))
    # --- vs other hw
    for o in items:
        if o['name'] <= it['name'] and not it['proxy']: continue
        if o is it: continue
        if it['proxy'] and o['cat'] == it['cat']: continue
        olo, ohi = BB[o['name']]
        if np.any(hi + 1.2 < olo) or np.any(lo - 1.2 > ohi): continue
        pair_mating = (it['group'] in MATING or o['group'] in MATING or {it['group'], o['group']} <= {'battery'} or {it['group'], o['group']} <= {'propulsion'} or {it['group'], o['group']} <= {'gear'} or {it['group'], o['group']} <= {'wand'})
        v = 0.0
        if not (np.any(hi < olo) or np.any(lo > ohi)):
            om = um(o)
            if om is not None: v = (m ^ om).volume()
        if v > 0.5: rows.append(dict(a=it['name'], b=o['name'], kind='clash_hw_mm3', value=round(v, 2), cat=it['cat'], group=it['group']))
        elif not pair_mating:
            if pts_hw is None: pts_hw = np.vstack([sample(v_, f_) for v_, f_ in wm(it)])
            po = np.vstack([sample(v_, f_) for v_, f_ in wm(o)]); d = cKDTree(po).query(pts_hw, k=1)[0].min()
            if d < 1.0: rows.append(dict(a=it['name'], b=o['name'], kind='clearance_hw_mm', value=round(float(d), 2), cat=it['cat'], group=it['group']))
    if n % 20 == 0: print(n, it['name'], f'{time.time()-t0:.0f}s', flush=True)
json.dump(rows, open(OUT, 'w'), indent=1)
print('DONE', len(rows), 'rows ->', OUT)
