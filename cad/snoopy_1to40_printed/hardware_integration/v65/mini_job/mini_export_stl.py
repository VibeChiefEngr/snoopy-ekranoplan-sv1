"""Standalone v6.5 print-STL export for the Mac mini (same method as export_v65_stl.py / rebuild_hull_h1h5_v4.export_oriented + clean_mesh)."""
import os, sys, json, math, time
import numpy as np, cadquery as cq
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.ShapeFix import ShapeFix_Shape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)
def fuse_all(lst):
    out = lst[0]
    for s in lst[1:]: out = out.fuse(s)
    return out.clean()
def fix_solid(sh):
    sf = ShapeFix_Shape(sh.wrapped); sf.Perform()
    uni = ShapeUpgrade_UnifySameDomain(sf.Shape(), True, True, True); uni.Build()
    out = cq.Shape.cast(uni.Shape())
    try: out = out.clean()
    except Exception: pass
    sols = out.Solids() if hasattr(out, 'Solids') else []
    if not sols: return out
    return sols[0] if len(sols) == 1 else fuse_all(sols)
def rotation_mapping(up):
    up = np.asarray(up, float); up = up / np.linalg.norm(up); target = np.array([0.0, 0.0, 1.0])
    v = np.cross(up, target); c = float(np.dot(up, target))
    if np.linalg.norm(v) < 1e-12:
        if c > 0: return np.eye(3), np.array([1.0, 0.0, 0.0]), 0.0
        axis = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = axis - np.dot(axis, up) * up; axis = axis / np.linalg.norm(axis)
        return None, axis, 180.0
    s = np.linalg.norm(v)
    return None, v / s, math.degrees(math.atan2(s, c))
def orient_shape(sh, up):
    _, axis, angle = rotation_mapping(up)
    if abs(angle) > 1e-9: sh = sh.rotate((0, 0, 0), tuple(axis), angle)
    bb = sh.BoundingBox()
    return sh.translate((-(bb.xmin + bb.xmax) / 2.0, -(bb.ymin + bb.ymax) / 2.0, -bb.zmin))
def clean_mesh(path):
    import trimesh, scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    m = trimesh.load(path, force='mesh', process=False); m.merge_vertices()
    adj = m.face_adjacency; N = len(m.faces)
    if len(adj):
        A = sp.coo_matrix((np.ones(len(adj)), (adj[:, 0], adj[:, 1])), shape=(N, N)); A = A + A.T
        n, labels = connected_components(A, directed=False)
        keep = np.where(labels == np.argmax(np.bincount(labels)))[0]
        if len(keep) < N:
            log(f'  dropped {N-len(keep)} sliver faces from {os.path.basename(path)}')
            m = m.submesh([keep], append=True, repair=False); m.merge_vertices()
    c = np.bincount(m.edges_unique_inverse); bad = np.where(c != 2)[0]
    if len(bad):
        v = m.vertices.copy(); collapsed = 0
        for e in bad:
            i, j = m.edges_unique[e]
            if np.linalg.norm(v[j] - v[i]) < 1.2: v[i] = v[j] = 0.5 * (v[i] + v[j]); collapsed += 1
        if collapsed:
            m = trimesh.Trimesh(v, m.faces, process=False); m.merge_vertices()
            keep = np.where(m.area_faces > 1e-8)[0]
            if len(keep) < len(m.faces): m = m.submesh([keep], append=True, repair=False); m.merge_vertices()
            log(f'  collapsed {collapsed} short non-manifold edges in {os.path.basename(path)}')
    m.export(path); return m
D5 = 'v65/'; PD = 'stl_print'; os.makedirs(PD, exist_ok=True); J = []
for nm, up, tag, mat in [('H2_battery_avionics_bay_v65', [1, 0, 0], 'fwd-joint-down', 'LW-PLA'), ('H4a_servo_bay_v65', [1, 0, 0], 'fwd-joint-down', 'LW-PLA'),
                         ('W1L_wing_inboard_v65', [0, 1, 0], 'root-down', 'LW-PLA'), ('W1R_wing_inboard_v65', [0, -1, 0], 'root-down', 'LW-PLA'),
                         ('T0b_stub_pylon_v65', [0, 0, 1], 'fin-face-down', 'LW-PLA'), ('T0c_nacelle_cr2805_v65', [1, 0, 0], 'firewall-down', 'LW-PLA'),
                         ('PETG_tof_frame_v65', [0, 0, 1], 'flange-down', 'PETG')]:
    if len(sys.argv) > 1 and not any(a in nm for a in sys.argv[1:]): continue
    sh = cq.Shape.importBrep(D5 + nm + '.brep'); sh = fix_solid(sh)
    vol = float(sh.Volume()); valid = bool(BRepCheck_Analyzer(sh.wrapped).IsValid()); nsol = len(sh.Solids())
    sh = orient_shape(sh, up)
    path = os.path.join(PD, f"snoopy_1to40_{nm.replace('_v65', '')}_PRINT_{tag}_centered_v65.stl")
    cq.exporters.export(cq.Workplane().add(sh), path, exportType='STL', tolerance=0.01, angularTolerance=0.05)
    m = clean_mesh(path)
    J.append(dict(name=nm, stl=os.path.basename(path), up=up, material=mat, valid=valid, n_solids=nsol, watertight=bool(m.is_watertight),
                  extents=np.round(m.extents, 2).tolist(), zmin=float(m.bounds[0][2]), vol_cm3=round(vol / 1000, 3)))
    print(nm, J[-1]['extents'], 'vol', J[-1]['vol_cm3'], 'watertight', J[-1]['watertight'], 'valid', valid, flush=True)
    json.dump(J, open('stl_v65.json', 'w'), indent=1)
print('STL DONE')
