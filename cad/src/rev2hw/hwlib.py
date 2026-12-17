"""helpers: vendor shape cache, placement (shared cq Location + numpy matrix), mesh clash tools (manifold3d)"""
import os, sys, math, json, time, pickle
import numpy as np, cadquery as cq
from cadquery import importers
from OCP.gp import gp_Trsf
V = cq.Vector
CAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW = os.path.join(CAD, 'vendor_step', 'raw'); CACHE = os.path.join(CAD, 'vendor_step', 'cache')
def load(path): return importers.importStep(path).val()
def load_brep(key): return cq.Shape.importBrep(os.path.join(CACHE, key + '.brep'))

def rot_mat(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'x': R = [[1, 0, 0], [0, c, -s], [0, s, c]]
    elif axis == 'y': R = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    else: R = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    return np.array(R, float)
def make_M(anchor, rots, pos):
    """p_world = R (p_local - anchor) + pos ; rots = [('x',90),...] applied in order about world axes"""
    R = np.eye(3)
    for ax, d in rots: R = rot_mat(ax, d) @ R
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.array(pos, float) - R @ np.array(anchor, float)
    return M
def loc_from_M(M):
    t = gp_Trsf(); t.SetValues(*[float(M[i, j]) for i in range(3) for j in range(4)])
    return cq.Location(t)
def mesh_of(shape, tol=0.15, ang=0.35):
    """list of (verts, faces) per solid"""
    out = []
    for so in shape.Solids():
        v, t = so.tessellate(tol, ang)
        if t: out.append((np.array([[p.x, p.y, p.z] for p in v]), np.array(t)))
    return out
def xf(verts, M): return verts @ M[:3, :3].T + M[:3, 3]

# ---------------- manifold helpers ----------------
import manifold3d as m3d
BAD = []
import trimesh
def to_manifold(verts, faces):
    tm = trimesh.Trimesh(np.asarray(verts, float), np.asarray(faces), process=True)
    tm.merge_vertices(merge_tex=True, merge_norm=True)
    mesh = m3d.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32))
    return m3d.Manifold(mesh)
def union_manifold(meshes):
    ms = []; bad = 0
    for v, f in meshes:
        try:
            m = to_manifold(v, f)
            if m.num_tri() > 0 and m.volume() > 1e-6: ms.append(m)
            else: bad += 1
        except Exception as e: bad += 1; BAD.append(repr(e)[:80])
    if not ms: return None, bad
    return m3d.Manifold.batch_boolean(ms, m3d.OpType.Add) if len(ms) > 1 else ms[0], bad
def bbox_of(meshes):
    a = np.vstack([v for v, f in meshes]); return a.min(0), a.max(0)

class Struct:
    """structure meshes (per solid) + lazily built manifold unions"""
    def __init__(self):
        self.raw = pickle.load(open(os.path.join(CACHE, 'struct_meshes.pkl'), 'rb'))
        self.man = {}; self.bb = {}
        for k, L in self.raw.items():
            a = np.vstack([v for v, f, vol in L]); self.bb[k] = (a.min(0), a.max(0))
    def manifold(self, k):
        if k not in self.man:
            m, bad = union_manifold([(v, f) for v, f, vol in self.raw[k]])
            self.man[k] = (m, bad)
        return self.man[k][0]
    def names(self): return list(self.raw)

def clash(S, hw_meshes_world, skip=(), hw_bb=None, min_vol=1e-3):
    """intersection volumes (mm3) of a hw part (list of (v,f) in world coords) with each structure part"""
    m, bad = union_manifold(hw_meshes_world)
    if m is None: return {}
    lo, hi = (np.vstack([v for v, f in hw_meshes_world]).min(0), np.vstack([v for v, f in hw_meshes_world]).max(0))
    res = {}
    for k in S.names():
        if k in skip: continue
        a, b = S.bb[k]
        if np.any(hi < a) or np.any(lo > b): continue
        sm = S.manifold(k)
        if sm is None: continue
        v = (m ^ sm).volume()
        if v > min_vol: res[k] = v
    return res
