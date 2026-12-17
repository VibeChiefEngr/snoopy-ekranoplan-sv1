"""Print STLs for the v6.6 changed parts: gmsh surface mesh of the healed BRep (watertight by construction), oriented 'up'->+z, centred, z-min 0.
usage: stl_v66.py [name ...]  -> stl_print/snoopy_1to40_<name>_PRINT_<tag>_centered_v66.stl + stl_v66.json"""
import os, sys, json, math, time, numpy as np, trimesh, gmsh
J = json.load(open('v66_parts.json')); os.makedirs('stl_print', exist_ok=True)
TAG = {(1, 0, 0): 'fwd-joint-down', (0, 1, 0): 'root-down', (0, -1, 0): 'root-down', (0, 0, 1): 'base-down'}
OUTJ = 'stl_v66.json'; R = json.load(open(OUTJ)) if os.path.exists(OUTJ) else {}
names = [n for n, v in J.items() if v.get('up') and v['material'] != 'CF']
if len(sys.argv) > 1: names = [n for n in names if any(a in n for a in sys.argv[1:])]
def rot_to_z(up):
    up = np.asarray(up, float); up /= np.linalg.norm(up); z = np.array([0, 0, 1.0]); v = np.cross(up, z); c = up @ z
    if np.linalg.norm(v) < 1e-12: return np.eye(4) if c > 0 else trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])
    return trimesh.transformations.rotation_matrix(math.atan2(np.linalg.norm(v), c), v / np.linalg.norm(v))
for nm in names:
    t0 = time.time(); up = J[nm]['up']
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.option.setNumber('General.NumThreads', 4)
    gmsh.model.occ.importShapes(nm + '.brep'); gmsh.model.occ.synchronize()
    try: gmsh.model.occ.healShapes(); gmsh.model.occ.synchronize()
    except Exception as e:
        print(nm, 'heal failed, meshing the raw BRep:', e, flush=True); gmsh.clear(); gmsh.model.occ.importShapes(nm + '.brep'); gmsh.model.occ.synchronize()
    gmsh.option.setNumber('Mesh.MeshSizeMin', 0.15); gmsh.option.setNumber('Mesh.MeshSizeMax', 1.2)
    gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 20); gmsh.option.setNumber('Mesh.Algorithm', 6)
    try:
        gmsh.model.mesh.generate(2)
        nt, xyz, _ = gmsh.model.mesh.getNodes(); idx = {int(t): i for i, t in enumerate(nt)}; P = xyz.reshape(-1, 3)
        F = []
        for et, tags, en in zip(*gmsh.model.mesh.getElements(2)):
            if et == 2: F.append(np.array([idx[int(q)] for q in en]).reshape(-1, 3))
        F = np.vstack(F); err = ''
    except Exception as e:
        F = None; err = str(e)
    gmsh.finalize()
    if F is None: R[nm] = dict(error=err); print(nm, 'MESH FAIL', err, flush=True); json.dump(R, open(OUTJ, 'w'), indent=1); continue
    m = trimesh.Trimesh(P, F, process=True); m.merge_vertices(); m.fix_normals()
    m.apply_transform(rot_to_z(up)); b = m.bounds; m.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    tag = TAG.get(tuple(up), 'oriented'); path = f"stl_print/snoopy_1to40_{nm.replace('_v66', '')}_PRINT_{tag}_centered_v66.stl"; m.export(path)
    R[nm] = dict(stl=os.path.basename(path), up=up, watertight=bool(m.is_watertight), volume_cm3=round(m.volume / 1000, 3) if m.is_watertight else None,
                 brep_vol_cm3=J[nm]['vol_cm3'], faces=len(m.faces), extents=np.round(m.extents, 2).tolist(), bodies=len(m.split(only_watertight=False)), s=round(time.time() - t0, 1))
    print(nm, R[nm], flush=True); json.dump(R, open(OUTJ, 'w'), indent=1)
print('STL_V66_DONE')
