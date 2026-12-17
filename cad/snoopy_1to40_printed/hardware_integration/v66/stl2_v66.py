"""Print STLs, route 2: OCC BRepMesh (fine) -> trimesh; if not a closed single body, pymeshfix repair. Accept only watertight, 1 body, |dV| < 1 %.
usage: stl2_v66.py name ...  (same names/orientation/outputs as stl_v66.py)"""
import os, sys, json, time, numpy as np, trimesh, cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.TopoDS import TopoDS_Shape
from OCP.BRep import BRep_Builder
from stl_v66_util import rot_to_z, TAG
J = json.load(open('v66_parts.json')); OUTJ = 'stl_v66.json'
names = [n for n, v in J.items() if v.get('up') and v['material'] != 'CF' and any(a in n for a in sys.argv[1:])]
for nm in names:
    t0 = time.time(); up = J[nm]['up']; bv = J[nm]['vol_cm3']
    s = TopoDS_Shape(); BRepTools.Read_s(s, nm + '.brep', BRep_Builder()); S = cq.Shape.cast(s)
    def shells(m):   # split into closed shells; shells nested inside another (sealed internal cells) get inward normals so the signed volume is right
        bs = m.split(only_watertight=False)
        for b in bs: b.fix_normals()
        bs.sort(key=lambda b: -abs(b.volume)); depth = []
        for i, b in enumerate(bs):
            p = b.vertices[0][None]; d = sum(1 for o in bs[:i] if o.is_watertight and o.contains(p)[0]); depth.append(d)
            if d % 2 == 1: b.invert()
        return trimesh.util.concatenate(bs), bs, depth
    route = 'occ'; best = None
    for tol, ang in [(0.02, 0.15), (0.01, 0.1), (0.005, 0.08)]:
        vs, fs = S.tessellate(tol, ang); m = trimesh.Trimesh(np.array([v.toTuple() for v in vs]), np.array(fs), process=True)
        m.merge_vertices(merge_tex=True, merge_norm=True); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
        if not m.is_watertight:
            trimesh.repair.fill_holes(m); route = f'occ {tol}+fill_holes'
        else: route = f'occ {tol}'
        if m.is_watertight:
            m, bs, depth = shells(m); best = m; break
    if best is None:
        import pymeshfix
        mf = pymeshfix.MeshFix(m.vertices, m.faces); mf.repair(joincomp=True, remove_smallest_components=False)
        m = trimesh.Trimesh(mf.points, mf.faces, process=True); m, bs, depth = shells(m); route = 'occ+pymeshfix'
    m.apply_transform(rot_to_z(up)); b = m.bounds; m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    nb = len(bs); v = m.volume / 1000 if m.is_watertight else None
    ok = bool(m.is_watertight and v is not None and abs(v - bv) / bv < 0.01 and max(depth) <= 1)
    tag = TAG.get(tuple(up), 'oriented'); path = f"stl_print/snoopy_1to40_{nm.replace('_v66', '')}_PRINT_{tag}_centered_v66.stl"; m.export(path)
    R = json.load(open(OUTJ)) if os.path.exists(OUTJ) else {}
    R[nm] = dict(stl=os.path.basename(path), up=up, route=route, watertight=bool(m.is_watertight), volume_cm3=round(v, 3) if v else None, brep_vol_cm3=bv,
                 faces=len(m.faces), extents=np.round(m.extents, 2).tolist(), bodies=nb, sealed_cells=int(sum(1 for d in depth if d % 2 == 1)), accepted=ok, s=round(time.time() - t0, 1))
    print(nm, R[nm], flush=True); json.dump(R, open(OUTJ, 'w'), indent=1)
print('STL2_V66_DONE')
