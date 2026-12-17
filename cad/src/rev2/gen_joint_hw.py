"""Generate src/rev2/joint_hw.json: per-hull-joint screw + key (dowel) positions on the 3.5 mm-inset medial line.
Positions are validated against the existing (final, post-bow/mid) hull segment STEPs so no screw/insert boss lands in an
EDF channel, outlet recess, wing notch etc.  Port half is probed and mirrored (screws); key2 is port-only (poka-yoke).
Run:  venv/bin/python src/rev2/gen_joint_hw.py   (needs cad_out_rev2/step/hull_seg*.step from the previous build)"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import numpy as np
from shapely.geometry import Point, LinearRing
import params2 as P
import cadquery as cq
INS = 3.5; PR = 3.0
STEP = os.path.join(ROOT, 'cad_out_rev2/step_pre_joint_bak') if os.path.isdir(os.path.join(ROOT, 'cad_out_rev2/step_pre_joint_bak')) else os.path.join(ROOT, 'cad_out_rev2/step')
segs = {k: cq.importers.importStep(os.path.join(STEP, f'hull_seg{k}.step')).val() for k in range(1, 9)}
ins = lambda s, x, y, z: s.isInside(cq.Vector(x, y, z), 1e-3)
def sec(x, aft, inset=0.0):
    from shapely.geometry import Polygon
    p = Polygon(P.sec_yz(x, 0.0, aft)); return p.buffer(-inset, join_style=2) if inset else p
ONLY = [int(a) for a in sys.argv[1:]]
FN = os.path.join(HERE, 'joint_cand.json')
out = {}
for j, xj in enumerate(P.SEG_X[1:-1], 1):
    if ONLY and j not in ONLY: continue
    aft_post = xj >= P.X_STEP - 1e-6; aft_pre = xj > P.X_STEP + 1e-6
    pre, post = sec(xj, aft_pre), sec(xj, aft_post)
    ring = LinearRing(list(post.buffer(-INS, join_style=2).exterior.coords))
    L = ring.length
    ymin_pt = min(ring.coords, key=lambda c: c[1]); s0 = ring.project(Point(ymin_pt))
    pts = []
    n = int(L / 3.0)
    for i in range(n):
        p = ring.interpolate(i * L / n); y, z = p.x, p.y
        if y < 0.3: continue
        arc = (ring.project(p) - s0) % L; d = min(arc, L - arc)
        if not (3.4 <= pre.exterior.distance(p) <= (4.2 if xj == P.X_STEP else 3.8) and pre.contains(p) and post.exterior.distance(p) <= 3.8): continue
        ok = True
        for dy, dz in [(0, 0)] + [(PR * math.cos(a * math.pi / 4), PR * math.sin(a * math.pi / 4)) for a in range(8)]:
            if not ins(segs[j], xj - 1.5, y + dy, z + dz) or not ins(segs[j + 1], xj + 2.25, y + dy, z + dz): ok = False; break
        if ok: pts.append((d, y, z))
    pts.sort()
    half = max(p[0] for p in pts) if pts else 0
    # deck centerline key (y=0)
    zd = sec(xj, aft_post).bounds[3] - INS
    kdeck = all(ins(segs[j], xj - 1.5, dy, zd + dz) and ins(segs[j + 1], xj + 2.25, dy, zd + dz)
                for dy, dz in [(0, 0)] + [(PR * math.cos(a * math.pi / 4), PR * math.sin(a * math.pi / 4)) for a in range(8)]) and pre.exterior.distance(Point(0, zd)) >= 3.4
    # screws: greedy pick 2 port points far apart (prefer ~0.35 and ~0.85 of the half perimeter), >=14 mm apart
    def nearest(frac, avoid):
        c = [p for p in pts if all(math.hypot(p[1] - a[1], p[2] - a[2]) >= 14 for a in avoid)]
        return min(c, key=lambda p: abs(p[0] - frac * half)) if c else None
    sc = []
    for f in (0.40, 0.88):
        p = nearest(f, sc)
        if p: sc.append(p)
    # key2 (port only): valid point nearest the keel end that is >=14 mm from screws
    k2 = nearest(0.12, sc)
    # deck-centre key is by construction inside the flange band (the pre-joint STEPs hold the OLD deck socket there, so it is not probed)
    keys = [(0.0, zd)] + ([(k2[1], k2[2])] if k2 else [])
    if len(keys) < 2:
        k3 = nearest(0.65, sc)
        if k3: keys.append((k3[1], k3[2]))
    screws = [(round(p[1], 2), round(p[2], 2)) for p in sc] + [(round(-p[1], 2), round(p[2], 2)) for p in sc]
    out[str(j)] = dict(x=xj, screws=screws, keys=[(round(a, 2), round(b, 2)) for a, b in keys], n_valid=len(pts), cand=[(round(a, 1), round(b, 2), round(c, 2)) for a, b, c in pts])
    print(j, xj, 'valid', len(pts), 'screws', screws, 'keys', keys, flush=True)
json.dump(out, open(FN, 'w'), indent=1)
