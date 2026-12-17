"""Mesh-based DFAM review of one Snoopy part. Usage: mesh_review.py <name> -> json in out/<name>.json"""
import sys, os, json, math, ast, csv, time
import numpy as np, trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

ROOT = "<repo>/cad/snoopy_1to40_printed"
STL = ROOT + "/exports_semi/stl/snoopy_1to40_printed_semi_%s.stl"
SP=ROOT+"/exports_semi/stl_print/"
PRE = {
    "REF_H1a_v3": SP+"snoopy_1to40_H1a_bow_PRINT_nose-up_centered_v3.stl",
    "REF_H1b_v3": SP+"snoopy_1to40_H1b_edf_PRINT_fwd-joint-down_centered_v3.stl",
    "REF_H2_v3": SP+"snoopy_1to40_H2_battery_PRINT_fwd-joint-down_centered_v3.stl",
    "REF_LID_ver2": SP+"snoopy_1to40_LID_battery_hatch_PRINT_outer-down_centered_ver2.stl",  # being fixed by another worker: review the ver2 print files as-is
    "H1_bow_edf_camera": ROOT + "/exports_semi/stl_print/snoopy_1to40_H1_bow_PRINT_nose-up_centered_ver2.stl",
    "H2_battery_avionics_bay": ROOT + "/exports_semi/stl_print/snoopy_1to40_H2_battery_PRINT_fwd-joint-down_centered_ver2.stl",
    "LID_battery_hatch": ROOT + "/exports_semi/stl_print/snoopy_1to40_LID_battery_hatch_PRINT_outer-down_centered.stl",
}
STEP_Z = 1.0

def load_table():
    rows = {}
    with open(ROOT + "/reports/snoopy_1to40_printed_semi_parts_print_table.csv") as f:
        for r in csv.DictReader(f):
            rows[r["part"]] = r
    return rows

def orient(name, row):
    if name in PRE:
        m = trimesh.load(PRE[name]); m.merge_vertices()
        src = PRE[name]
    else:
        key = {"PIN_P3_D3x12": "PIN_P3_D3x12"}.get(name, name)
        m = trimesh.load(STL % name); m.merge_vertices()
        src = STL % name
        up = np.array(ast.literal_eval(row["up"]), float)
        T = trimesh.geometry.align_vectors(up, [0, 0, 1])
        m.apply_transform(T)
    b = m.bounds
    m.apply_translation([-(b[0][0]+b[1][0])/2, -(b[0][1]+b[1][1])/2, -b[0][2]])
    return m, src

def polys_of(path):
    if path is None: return None, 0, 0
    try:
        P = path.polygons_full
    except Exception:
        P = []
    return P, len(path.dangling) if hasattr(path, "dangling") else 0, len(path.entities)

def main(name):
    t0 = time.time()
    T=load_table(); row = T[name] if name in T else T[{'REF_H1a_v3':'H1_bow_edf_camera','REF_H1b_v3':'H1_bow_edf_camera','REF_H2_v3':'H2_battery_avionics_bay','REF_LID_ver2':'LID_battery_hatch'}[name]]
    m, src = orient(name, row)
    out = {"part": name, "src": src, "material": row["material"], "up": row["up"], "table_height": float(row["height_mm"])}
    ext = m.extents
    out["bbox"] = [round(float(x), 2) for x in ext]
    out["height"] = round(float(ext[2]), 2)
    out["bed_fit"] = bool(ext[0] <= 216 and ext[1] <= 216 and ext[2] <= 250)
    # topology
    out["watertight"] = bool(m.is_watertight); out["winding_ok"] = bool(m.is_winding_consistent)
    out["volume_cm3"] = round(float(m.volume)/1000, 2) if m.is_watertight else round(float(abs(m.volume))/1000, 2)
    out["area_cm2"] = round(float(m.area)/100, 1)
    cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)))
    out["bodies"] = len(cc)
    out["faces"] = len(m.faces)
    # self-intersect proxy: euler number
    out["euler"] = int(m.euler_number)
    # --- face based overhang
    n = m.face_normals; A = m.area_faces; C = m.triangles_center
    nz = n[:, 2]
    ang = np.degrees(np.arcsin(np.clip(-nz, -1, 1)))
    ang[nz >= 0] = 0
    onbed = (nz < -0.999) & (C[:, 2] < 0.06)
    oh = (ang > 45.5) & ~onbed
    out["bed_contact_area_mm2"] = round(float(A[onbed].sum()), 1)
    out["oh_area_gt45_mm2"] = round(float(A[oh].sum()), 1)
    out["oh_area_gt60_mm2"] = round(float(A[(ang > 60) & ~onbed].sum()), 1)
    flat = (nz < -0.985) & ~onbed
    out["flat_ceiling_area_mm2"] = round(float(A[flat].sum()), 1)
    # flat ceilings clustered by z
    ceil = []
    if flat.any():
        zs = np.round(C[flat, 2] / 0.3).astype(int)
        for zk in np.unique(zs):
            sel = np.where(flat)[0][zs == zk]
            a = float(A[sel].sum())
            if a < 4: continue
            pts = C[sel]
            ceil.append({"z": round(float(np.average(pts[:, 2], weights=A[sel])), 2), "area_mm2": round(a, 1),
                         "x": [round(float(pts[:, 0].min()), 1), round(float(pts[:, 0].max()), 1)],
                         "y": [round(float(pts[:, 1].min()), 1), round(float(pts[:, 1].max()), 1)]})
    out["flat_ceilings"] = sorted(ceil, key=lambda c: -c["area_mm2"])[:12]
    # --- sections
    zmax = ext[2]
    hs = np.arange(0.1, zmax - 0.05, STEP_Z)
    secs = m.section_multiplane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], heights=hs)
    L = []
    prev = None
    mid_air = []; bridges = []
    for h, s in zip(hs, secs):
        if s is None:
            L.append({"z": float(h), "area": 0, "holes": 0, "bodies": 0, "dang": 0}); prev = None; continue
        try:
            P = s.polygons_full
        except Exception:
            P = []
        dang = len(s.dangling) if hasattr(s, "dangling") else 0
        U = unary_union(P) if P else None
        area = U.area if U is not None else 0
        holes = sum(len(p.interiors) for p in P)
        parts = list(U.geoms) if (U is not None and U.geom_type == "MultiPolygon") else ([U] if U is not None else [])
        rec = {"z": round(float(h), 2), "area": round(area, 2), "holes": holes, "bodies": len(parts), "dang": dang}
        hull = U.convex_hull.area if U is not None else 0
        rec["hull"] = round(hull, 1)
        if U is not None and prev is not None and prev.area > 0:
            tol = STEP_Z * 1.0  # 45 deg
            uns = U.difference(prev.buffer(tol))
            if not uns.is_empty:
                comps = list(uns.geoms) if uns.geom_type in ("MultiPolygon", "GeometryCollection") else [uns]
                for c in comps:
                    if c.geom_type != "Polygon" or c.area < 1.5: continue
                    mrr = c.minimum_rotated_rectangle
                    xy = np.array(mrr.exterior.coords)[:4]
                    e = sorted([np.linalg.norm(xy[i+1]-xy[i]) for i in range(3)])
                    cx, cy = c.centroid.x, c.centroid.y
                    bridges.append({"z": rec["z"], "area": round(c.area, 1), "long": round(e[-1], 1), "short": round(e[0], 1), "x": round(cx, 1), "y": round(cy, 1)})
            # islands: parts of U with no contact to prev
            for p in parts:
                if p.area > 0.5 and not p.intersects(prev.buffer(0.2)):
                    mid_air.append({"z": rec["z"], "area": round(p.area, 1), "x": round(p.centroid.x, 1), "y": round(p.centroid.y, 1)})
        # thin area
        if U is not None:
            for t in (0.4, 0.8, 1.0, 1.2):
                try:
                    op = U.buffer(-t/2, join_style=2).buffer(t/2, join_style=2)
                    th = U.difference(op.buffer(0.01))
                    rec["thin%.1f" % t] = round(th.area, 2)
                except Exception:
                    rec["thin%.1f" % t] = 0
        L.append(rec)
        prev = U
    out["layers"] = L
    # layer stats
    areas = np.array([l["area"] for l in L]); 
    out["first_layer_area_mm2"] = L[0]["area"] if L else 0
    out["first_layer_hull_mm2"] = L[0]["hull"] if L else 0
    if L and secs[0] is not None:
        try:
            U0 = unary_union(secs[0].polygons_full)
            mrr = U0.minimum_rotated_rectangle
            xy = np.array(mrr.exterior.coords)[:4]
            e = sorted([np.linalg.norm(xy[i+1]-xy[i]) for i in range(3)])
            out["first_layer_rect"] = [round(e[0], 1), round(e[-1], 1)]
            com = m.center_mass if m.is_watertight else m.centroid
            out["com_inside_base_hull"] = bool(U0.convex_hull.buffer(1).contains(__import__("shapely").geometry.Point(com[0], com[1])))
            out["com_z"] = round(float(com[2]), 1)
        except Exception as ex:
            out["first_layer_rect"] = None
    out["max_bridge"] = sorted(bridges, key=lambda b: -b["area"])[:15]
    out["n_bridge_events"] = len(bridges)
    out["mid_air_islands"] = sorted(mid_air, key=lambda b: -b["area"])[:15]
    out["n_mid_air"] = len(mid_air)
    out["dangling_layers"] = int(sum(1 for l in L if l["dang"] > 0))
    out["multi_body_layers"] = int(sum(1 for l in L if l["bodies"] > 1))
    # thin fractions
    tot = max(areas.sum(), 1e-9)
    for t in ("0.4", "0.8", "1.0", "1.2"):
        out["thin_frac_%s" % t] = round(float(sum(l.get("thin"+t, 0) for l in L)/tot), 3)
        out["thin_layers_%s" % t] = int(sum(1 for l in L if l.get("thin"+t, 0) > 0.3))
    # void/closure: layers with a hole (cavity enclosed)
    holes = np.array([l["holes"] for l in L]); 
    out["max_holes"] = int(holes.max()) if len(holes) else 0
    # --- wall thickness by ray cast
    try:
        pts, fi = trimesh.sample.sample_surface(m, 6000, seed=1)
        nn = m.face_normals[fi]
        o = pts - nn*0.01
        rc = trimesh.ray.ray_triangle.RayMeshIntersector(m)
        loc, ir, it = rc.intersects_location(o, -nn, multiple_hits=False)
        th = np.full(len(pts), np.nan); th[ir] = np.linalg.norm(loc - o[ir], axis=1) + 0.01
        v = th[~np.isnan(th)]
        out["wall_ray_n"] = int(len(v))
        if len(v):
            out["wall_p05"] = round(float(np.percentile(v, 5)), 2); out["wall_p25"] = round(float(np.percentile(v, 25)), 2)
            out["wall_median"] = round(float(np.median(v)), 2)
            out["wall_lt08_frac"] = round(float((v < 0.8).mean()), 3); out["wall_lt10_frac"] = round(float((v < 1.0).mean()), 3); out["wall_lt12_frac"] = round(float((v < 1.2).mean()), 3)
            # z of thin hits
            th_z = pts[~np.isnan(th)][:, 2]
            thin = v < 0.8
            out["thin08_z_range"] = [round(float(th_z[thin].min()), 0), round(float(th_z[thin].max()), 0)] if thin.any() else None
    except Exception as ex:
        out["wall_err"] = str(ex)
    out["secs"] = round(time.time()-t0, 1)
    os.makedirs(ROOT + "/tools_dfam/out", exist_ok=True)
    json.dump(out, open(ROOT + "/tools_dfam/out/%s.json" % name, "w"))
    m.export(ROOT + "/tools_dfam/out/%s_oriented.stl" % name)
    print(name, "ok", out["secs"], "s", "wt", out["watertight"], "bodies", out["bodies"], "h", out["height"])

if __name__ == "__main__":
    main(sys.argv[1])
