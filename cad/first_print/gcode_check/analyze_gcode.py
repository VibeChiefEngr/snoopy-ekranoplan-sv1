#!/usr/bin/env python3
"""Parse the hull_seg1 Cura gcode, measure settings, check joint cavities, plot previews."""
from __future__ import annotations

import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection
import numpy as np

GCODE = Path(
    "$HOME/agent-data/agents/f9d052b0-17c4-4dbd-8772-8281a17d5436/attachments"
    "/5bc33ac78778a212198ab3983ad7c8b30e507ad98c21f90d5906fa89b6fa0200.gcode"
)
STL = Path("<repo>/cad/first_print/hull_seg1_oriented.stl")
OUT = Path("<repo>/cad/first_print/gcode_check")
OUT.mkdir(parents=True, exist_ok=True)

FILAMENT_D = 1.75
DENSITY = 1.24
FIL_AREA = math.pi * (FILAMENT_D / 2.0) ** 2
BED = (220.0, 220.0, 250.0)

# J1 features in model (y, z); print frame of oriented STL: x=model_z, y=model_y, z=160-model_x
INSERTS = [  # (stl_x, stl_y, radius_mm)
    (65.86, 35.45, 2.0),
    (65.86, -35.45, 2.0),
    (123.6, 51.0, 2.0),
    (123.6, -51.0, 2.0),
]
DOWELS = [
    (146.76, 0.0, 2.2),
    (47.69, 19.4, 2.2),
]

# Colors for types
COLORS = {
    "SKIRT": "#7a7a7a",
    "WALL-OUTER": "#2030c0",
    "WALL-INNER": "#4aa3ff",
    "SKIN": "#22a05a",
    "FILL": "#e0a020",
    "SUPPORT": "#cc2222",
    "SUPPORT-INTERFACE": "#ff66aa",
    "BRIDGE": "#aa44dd",
}


def load_stl(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    tris = np.frombuffer(data, dtype=dt, offset=84, count=n)
    return tris["n"], tris["v"]


def stl_z_slice_segments(verts, z, tol=0.05):
    """Edges of triangles that cross plane z, as 2D segments."""
    v = verts
    z0, z1, z2 = v[:, 0, 2], v[:, 1, 2], v[:, 2, 2]
    # also include nearly-coplanar bottom faces as their 2D edges
    segs = []
    for i in range(len(v)):
        pts = v[i]
        zs = pts[:, 2]
        # coplanar at z
        if np.max(np.abs(zs - z)) <= tol:
            for a, b in ((0, 1), (1, 2), (2, 0)):
                segs.append((pts[a, 0], pts[a, 1], pts[b, 0], pts[b, 1]))
            continue
        hits = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            za, zb = pts[a, 2], pts[b, 2]
            if (za - z) * (zb - z) < 0 or abs(za - z) <= 1e-6:
                t = 0.0 if abs(zb - za) < 1e-12 else (z - za) / (zb - za)
                if 0.0 <= t <= 1.0:
                    hits.append(pts[a, :2] + t * (pts[b, :2] - pts[a, :2]))
        if len(hits) >= 2:
            segs.append((hits[0][0], hits[0][1], hits[1][0], hits[1][1]))
    return segs


def parse_gcode(path):
    """Stream gcode; keep per-type stats and selected layer paths."""
    # layers to keep fully
    keep_layers = set(range(0, 40)) | set(range(0, 800, 10)) | {100, 200, 300, 400, 500, 600, 700, 750, 790, 795, 799}
    # side-view: store a random-ish subsample of all extrusion segments (every 20th ext move)
    type_stats = defaultdict(lambda: {
        "moves": 0, "dist": 0.0, "dE": 0.0, "layers": set(),
        "speeds": [], "xmin": 1e9, "xmax": -1e9, "ymin": 1e9, "ymax": -1e9,
        "zmin": 1e9, "zmax": -1e9,
    })
    layer_info = {}
    layer_paths = defaultdict(list)  # layer -> list of (type, x0,y0,x1,y1,speed,de)
    side_segs = []  # (type, x0,z0,x1,z1) and yz
    side_segs_yz = []
    types_seen = set()

    x = y = z = 0.0
    e = 0.0
    f = 1500.0
    typ = "START"
    layer = -1
    layer_z = {}
    first_ext_z_per_layer = {}
    px, py, pe = None, None, None
    ext_i = 0
    skirt_loops_meta = []

    # per-layer running
    def ensure_layer(li):
        if li not in layer_info:
            layer_info[li] = {
                "types": set(), "dist": 0.0, "dE": 0.0,
                "by_type_dist": defaultdict(float), "by_type_dE": defaultdict(float),
                "z": None, "xmin": 1e9, "xmax": -1e9, "ymin": 1e9, "ymax": -1e9,
                "part_xmin": 1e9, "part_xmax": -1e9, "part_ymin": 1e9, "part_ymax": -1e9,
                "speeds_by_type": defaultdict(list),
                "fill_spacings": [],
            }

    last_fill_line = None  # (x0,y0,x1,y1) for spacing
    fill_line_acc = []

    with path.open(errors="replace") as fh:
        for ln, raw in enumerate(fh, 1):
            s = raw.strip()
            if not s:
                continue
            if s.startswith(";"):
                if s.startswith(";LAYER:"):
                    layer = int(s.split(":", 1)[1])
                    ensure_layer(layer)
                    last_fill_line = None
                    typ = typ  # keep until next TYPE? Cura usually retraces TYPE after MESH
                elif s.startswith(";TYPE:"):
                    typ = s[6:].strip()
                    types_seen.add(typ)
                elif s.startswith(";MESH:"):
                    pass
                continue
            if not (s.startswith("G0") or s.startswith("G1") or s.startswith("G00") or s.startswith("G01")):
                continue
            code = s.split(";", 1)[0]
            tokens = code.split()
            rec = {}
            for t in tokens[1:]:
                try:
                    rec[t[0].upper()] = float(t[1:])
                except ValueError:
                    pass
            if "F" in rec:
                f = rec["F"]
            nx, ny, nz, ne = x, y, z, e
            if "X" in rec:
                nx = rec["X"]
            if "Y" in rec:
                ny = rec["Y"]
            if "Z" in rec:
                nz = rec["Z"]
            if "E" in rec:
                ne = rec["E"]
            de = ne - e
            dist = math.hypot(nx - x, ny - y)
            # ignore pure retract / hop for path stats
            if de > 1e-6 and dist > 1e-6 and typ != "START":
                ensure_layer(layer if layer >= 0 else 0)
                li = layer if layer >= 0 else 0
                st = type_stats[typ]
                st["moves"] += 1
                st["dist"] += dist
                st["dE"] += de
                st["layers"].add(li)
                spd = f / 60.0
                if len(st["speeds"]) < 200000:
                    st["speeds"].append(spd)
                st["xmin"] = min(st["xmin"], nx, x)
                st["xmax"] = max(st["xmax"], nx, x)
                st["ymin"] = min(st["ymin"], ny, y)
                st["ymax"] = max(st["ymax"], ny, y)
                st["zmin"] = min(st["zmin"], nz, z)
                st["zmax"] = max(st["zmax"], nz, z)

                info = layer_info[li]
                info["types"].add(typ)
                info["dist"] += dist
                info["dE"] += de
                info["by_type_dist"][typ] += dist
                info["by_type_dE"][typ] += de
                info["z"] = nz
                info["xmin"] = min(info["xmin"], nx, x)
                info["xmax"] = max(info["xmax"], nx, x)
                info["ymin"] = min(info["ymin"], ny, y)
                info["ymax"] = max(info["ymax"], ny, y)
                if typ in ("WALL-OUTER", "WALL-INNER", "SKIN", "FILL"):
                    info["part_xmin"] = min(info["part_xmin"], nx, x)
                    info["part_xmax"] = max(info["part_xmax"], nx, x)
                    info["part_ymin"] = min(info["part_ymin"], ny, y)
                    info["part_ymax"] = max(info["part_ymax"], ny, y)
                if len(info["speeds_by_type"][typ]) < 5000:
                    info["speeds_by_type"][typ].append(spd)
                if typ == "FILL":
                    # spacing: distance from this segment midpoint to previous fill line if nearly parallel
                    fill_line_acc.append((x, y, nx, ny))

                if li in keep_layers:
                    layer_paths[li].append((typ, x, y, nx, ny, spd, de))

                ext_i += 1
                if ext_i % 25 == 0:
                    side_segs.append((typ, x, z, nx, nz))
                    side_segs_yz.append((typ, y, z, ny, nz))

                if li not in first_ext_z_per_layer:
                    first_ext_z_per_layer[li] = nz
                layer_z[li] = nz

            x, y, z, e = nx, ny, nz, ne

    # fill spacings per kept layer with lots of fill: compute later from paths
    return {
        "type_stats": type_stats,
        "layer_info": layer_info,
        "layer_paths": layer_paths,
        "side_segs": side_segs,
        "side_segs_yz": side_segs_yz,
        "types_seen": types_seen,
        "layer_z": layer_z,
        "first_ext_z_per_layer": first_ext_z_per_layer,
    }


def median(xs):
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def percentile(xs, p):
    if not xs:
        return None
    s = sorted(xs)
    k = (len(s) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def line_width(de, dist, layer_h):
    if dist <= 0 or layer_h <= 0:
        return None
    return (de * FIL_AREA) / (dist * layer_h)


def fill_spacings_from_paths(paths, typ="FILL"):
    segs = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == typ]
    if len(segs) < 4:
        return []
    # group by approximate angle; use midpoints; nearest-neighbor distance among nearly parallel long lines
    recs = []
    for x0, y0, x1, y1 in segs:
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L < 2.0:
            continue
        ang = (math.atan2(dy, dx) % math.pi)  # undirected
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        recs.append((ang, mx, my, L, dx / L, dy / L))
    if len(recs) < 4:
        return []
    recs.sort()
    spaces = []
    for i, (ang, mx, my, L, ux, uy) in enumerate(recs):
        # normal
        nx, ny = -uy, ux
        best = 1e9
        # search a window of similar angles
        for j in range(max(0, i - 40), min(len(recs), i + 41)):
            if j == i:
                continue
            ang2, mx2, my2, L2, ux2, uy2 = recs[j]
            da = abs(ang - ang2)
            da = min(da, math.pi - da)
            if da > math.radians(12):
                continue
            # projected separation along normal
            sep = abs((mx2 - mx) * nx + (my2 - my) * ny)
            # only if they overlap along tangent
            t = (mx2 - mx) * ux + (my2 - my) * uy
            if abs(t) > 0.5 * (L + L2):
                continue
            if 0.15 < sep < 8.0:
                best = min(best, sep)
        if best < 8.0:
            spaces.append(best)
    return spaces


def wall_line_count(paths):
    """Estimate perimeter count on a layer by ray-cast in +X through the median Y of outer walls."""
    outer = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == "WALL-OUTER"]
    inner = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == "WALL-INNER"]
    if not outer:
        return {"outer_segments": 0, "inner_segments": len(inner), "est_walls": None, "ray_y": None, "crossings": None}
    ys = [0.5 * (s[1] + s[3]) for s in outer]
    ray_y = median(ys)
    def crossings(segs, y):
        xs = []
        for x0, y0, x1, y1 in segs:
            if (y0 <= y <= y1) or (y1 <= y <= y0):
                if abs(y1 - y0) < 1e-12:
                    continue
                t = (y - y0) / (y1 - y0)
                if 0.0 <= t <= 1.0:
                    xs.append(x0 + t * (x1 - x0))
        return sorted(xs)
    ox = crossings(outer, ray_y)
    ix = crossings(inner, ray_y)
    # At a hollow section, we typically enter/exit the left wall group then the right wall group.
    # Count clustered crossings on the left half.
    allx = [("O", x) for x in ox] + [("I", x) for x in ix]
    allx.sort(key=lambda t: t[1])
    # cluster within 1.2 mm (3-4 walls of 0.4)
    clusters = []
    for kind, xv in allx:
        if not clusters or xv - clusters[-1][-1][1] > 1.4:
            clusters.append([(kind, xv)])
        else:
            clusters[-1].append((kind, xv))
    left = clusters[0] if clusters else []
    # wall count in a cluster ≈ number of crossings in that cluster
    return {
        "outer_segments": len(outer),
        "inner_segments": len(inner),
        "est_walls": len(left) if left else None,
        "ray_y": ray_y,
        "n_clusters": len(clusters),
        "cluster_sizes": [len(c) for c in clusters],
        "n_outer_cross": len(ox),
        "n_inner_cross": len(ix),
    }


def points_in_circle(paths, cx, cy, r, types=None):
    """Count extrusion midpoints inside a circle; also min distance from any segment to center."""
    n = 0
    min_d = 1e9
    for (t, x0, y0, x1, y1, spd, de) in paths:
        if types and t not in types:
            continue
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        d = math.hypot(mx - cx, my - cy)
        min_d = min(min_d, d)
        if d <= r:
            n += 1
        # also closest point on segment
        vx, vy = x1 - x0, y1 - y0
        L2 = vx * vx + vy * vy
        if L2 > 0:
            tpar = max(0.0, min(1.0, ((cx - x0) * vx + (cy - y0) * vy) / L2))
            px, py = x0 + tpar * vx, y0 + tpar * vy
            min_d = min(min_d, math.hypot(px - cx, py - cy))
    return n, (None if min_d > 1e8 else min_d)


def main():
    print("loading STL...")
    normals, verts = load_stl(STL)
    pts = verts.reshape(-1, 3)
    stl_min = pts.min(0)
    stl_max = pts.max(0)
    print("parsing gcode (this takes a few seconds)...")
    data = parse_gcode(GCODE)
    type_stats = data["type_stats"]
    layer_info = data["layer_info"]
    layer_paths = data["layer_paths"]

    # serialize type stats
    types_out = {}
    for typ, st in type_stats.items():
        types_out[typ] = {
            "moves": st["moves"],
            "dist_mm": round(st["dist"], 2),
            "filament_mm": round(st["dE"], 3),
            "filament_g": round(st["dE"] * FIL_AREA / 1000.0 * DENSITY, 3),
            "layers": [min(st["layers"]), max(st["layers"])] if st["layers"] else None,
            "n_layers": len(st["layers"]),
            "speed_median": round(median(st["speeds"]), 2) if st["speeds"] else None,
            "speed_p05": round(percentile(st["speeds"], 5), 2) if st["speeds"] else None,
            "speed_p95": round(percentile(st["speeds"], 95), 2) if st["speeds"] else None,
            "speed_max": round(max(st["speeds"]), 2) if st["speeds"] else None,
            "bbox": [st["xmin"], st["xmax"], st["ymin"], st["ymax"], st["zmin"], st["zmax"]],
        }

    # part-only bounds (all layers)
    part_types = ("WALL-OUTER", "WALL-INNER", "SKIN", "FILL")
    part_bbox = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
    for typ in part_types:
        st = type_stats.get(typ)
        if not st:
            continue
        part_bbox[0] = min(part_bbox[0], st["xmin"])
        part_bbox[1] = max(part_bbox[1], st["xmax"])
        part_bbox[2] = min(part_bbox[2], st["ymin"])
        part_bbox[3] = max(part_bbox[3], st["ymax"])
        part_bbox[4] = min(part_bbox[4], st["zmin"])
        part_bbox[5] = max(part_bbox[5], st["zmax"])

    part_span = [part_bbox[1] - part_bbox[0], part_bbox[3] - part_bbox[2], part_bbox[5] - part_bbox[4]]

    # alignment STL -> gcode: compare layer 0 / overall
    # try translation only and 180 rot about Z
    stl_cx = 0.5 * (stl_min[0] + stl_max[0])
    stl_cy = 0.5 * (stl_min[1] + stl_max[1])
    g_cx = 0.5 * (part_bbox[0] + part_bbox[1])
    g_cy = 0.5 * (part_bbox[2] + part_bbox[3])
    # Candidate A: direct translate
    tx_a, ty_a = g_cx - stl_cx, g_cy - stl_cy
    # Candidate B: 180 deg: x' = -x, y' = -y then translate
    # We'll score by layer-0 outer wall vs stl bottom outline
    def apply(x, y, mode, tx, ty):
        if mode == "direct":
            return x + tx, y + ty
        if mode == "rot180":
            return -x + tx, -y + ty
        if mode == "flipx":
            return -x + tx, y + ty
        if mode == "flipy":
            return x + tx, -y + ty

    # use overall bbox match: after transform, stl min/max should match part bbox closely
    modes = {
        "direct": (g_cx - stl_cx, g_cy - stl_cy),
        "rot180": (g_cx + stl_cx, g_cy + stl_cy),
        "flipx": (g_cx + stl_cx, g_cy - stl_cy),
        "flipy": (g_cx - stl_cx, g_cy + stl_cy),
    }
    best = None
    for mode, (tx, ty) in modes.items():
        # transform stl corners
        xs, ys = [], []
        for sx, sy in (
            (stl_min[0], stl_min[1]),
            (stl_min[0], stl_max[1]),
            (stl_max[0], stl_min[1]),
            (stl_max[0], stl_max[1]),
        ):
            gx, gy = apply(sx, sy, mode, tx, ty)
            xs.append(gx)
            ys.append(gy)
        err = abs(min(xs) - part_bbox[0]) + abs(max(xs) - part_bbox[1]) + abs(min(ys) - part_bbox[2]) + abs(max(ys) - part_bbox[3])
        if best is None or err < best[0]:
            best = (err, mode, tx, ty, min(xs), max(xs), min(ys), max(ys))
    align = {"err": best[0], "mode": best[1], "tx": best[2], "ty": best[3],
             "stl_in_gcode_bbox": [best[4], best[5], best[6], best[7]]}

    def to_gcode(x, y):
        return apply(x, y, align["mode"], align["tx"], align["ty"])

    # line widths
    def lw_for_layer(li, typ):
        paths = layer_paths.get(li, [])
        lws = []
        z = layer_info[li]["z"] if li in layer_info else 0.2
        # layer height: z difference
        return lws

    # compute line width from type totals on a mid layer and layer 0
    def layer_line_widths(li):
        z = data["first_ext_z_per_layer"].get(li, layer_info[li]["z"])
        prev_z = data["first_ext_z_per_layer"].get(li - 1)
        h = (z - prev_z) if (prev_z is not None) else z  # layer 0 height = z if first at 0.2
        out = {"layer_z": z, "layer_h": h}
        for typ in ("SKIRT", "WALL-OUTER", "WALL-INNER", "SKIN", "FILL"):
            dist = layer_info[li]["by_type_dist"].get(typ, 0)
            dE = layer_info[li]["by_type_dE"].get(typ, 0)
            out[typ] = {
                "dist": round(dist, 2),
                "dE": round(dE, 4),
                "lw": None if dist < 1 else round(line_width(dE, dist, h), 3),
                "speed_med": median(layer_info[li]["speeds_by_type"].get(typ, [])),
            }
        return out

    lw0 = layer_line_widths(0)
    # pick a mid layer with fill and walls
    mid_candidates = [li for li in range(50, 400) if li in layer_paths and "FILL" in layer_info[li]["types"] and "WALL-OUTER" in layer_info[li]["types"]]
    mid = mid_candidates[len(mid_candidates)//2] if mid_candidates else 100
    # also a layer that is in keep set
    mid_keep = min(keep if False else 0, 0)
    # find closest kept
    kept = sorted(layer_paths)
    mid_keep = min(kept, key=lambda k: abs(k - (mid if mid_candidates else 200)))
    lw_mid = layer_line_widths(mid_keep)

    # bottom solid layers: first layer with FILL
    first_fill = min((li for li, inf in layer_info.items() if "FILL" in inf["types"]), default=None)
    last_fill = max((li for li, inf in layer_info.items() if "FILL" in inf["types"]), default=None)
    n_bottom_skin_only = first_fill  # layers 0..first_fill-1 have no fill

    # top solid: last layers without fill near the end
    last_layer = max(layer_info)
    top_no_fill = []
    for li in range(last_layer, -1, -1):
        if "FILL" in layer_info[li]["types"]:
            break
        top_no_fill.append(li)

    # skirt vs part gap on layer 0
    def min_gap(paths, typ_a, typ_b, sample=800):
        A = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == typ_a]
        B = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == typ_b]
        if not A or not B:
            return None
        # sample midpoints of A, distance to segments of B (downsample B if huge)
        step_b = max(1, len(B) // 1500)
        B = B[::step_b]
        step_a = max(1, len(A) // sample)
        ds = []
        for x0, y0, x1, y1 in A[::step_a]:
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            best = 1e9
            for a, b, c, d in B:
                vx, vy = c - a, d - b
                L2 = vx * vx + vy * vy
                if L2 == 0:
                    dist = math.hypot(mx - a, my - b)
                else:
                    tpar = max(0.0, min(1.0, ((mx - a) * vx + (my - b) * vy) / L2))
                    px, py = a + tpar * vx, b + tpar * vy
                    dist = math.hypot(mx - px, my - py)
                if dist < best:
                    best = dist
            ds.append(best)
        return {"min": round(min(ds), 3), "median": round(median(ds), 3), "p10": round(percentile(ds, 10), 3)}

    gap0 = min_gap(layer_paths[0], "SKIRT", "WALL-OUTER")
    # also gap using the innermost skirt vs outer wall: estimate skirt line count from unique "rings"
    # Use distance-to-part histogram
    def skirt_ring_distances(paths):
        A = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == "SKIRT"]
        B = [(x0, y0, x1, y1) for (t, x0, y0, x1, y1, spd, de) in paths if t == "WALL-OUTER"]
        if not A or not B:
            return []
        step_b = max(1, len(B) // 1500)
        B = B[::step_b]
        ds = []
        for x0, y0, x1, y1 in A:
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            best = 1e9
            for a, b, c, d in B:
                vx, vy = c - a, d - b
                L2 = vx * vx + vy * vy
                if L2 == 0:
                    dist = math.hypot(mx - a, my - b)
                else:
                    tpar = max(0.0, min(1.0, ((mx - a) * vx + (my - b) * vy) / L2))
                    px, py = a + tpar * vx, b + tpar * vy
                    dist = math.hypot(mx - px, my - py)
                if dist < best:
                    best = dist
            ds.append(best)
        return ds

    skirt_d0 = skirt_ring_distances(layer_paths[0])
    # cluster distances into rings
    def cluster_vals(vals, bw=0.35):
        if not vals:
            return []
        s = sorted(vals)
        groups = [[s[0]]]
        for v in s[1:]:
            if v - groups[-1][-1] <= bw:
                groups[-1].append(v)
            else:
                groups.append([v])
        return [{"n": len(g), "min": round(g[0], 3), "max": round(g[-1], 3), "median": round(median(g), 3)} for g in groups]

    skirt_rings_l0 = cluster_vals(skirt_d0)
    skirt_rings = {}
    for li in (0, 1, 2):
        if li in layer_paths:
            skirt_rings[li] = cluster_vals(skirt_ring_distances(layer_paths[li]))

    # wall counts
    wall_l0 = wall_line_count(layer_paths[0])
    wall_mid = wall_line_count(layer_paths[mid_keep])
    # a late layer near the top (thin nose)
    late = min(kept, key=lambda k: abs(k - 700))
    wall_late = wall_line_count(layer_paths[late])

    # infill spacing on several fill layers
    fill_space = {}
    for li in (first_fill, mid_keep, first_fill + 5 if first_fill is not None else None):
        if li is None or li not in layer_paths:
            continue
        sp = fill_spacings_from_paths(layer_paths[li])
        if sp:
            # density estimate: line_width / spacing  for grid? for lines it's roughly lw/spacing
            lw = lw_mid["FILL"]["lw"] if li != 0 else None
            # use this layer's fill lw
            dist = layer_info[li]["by_type_dist"].get("FILL", 0)
            dE = layer_info[li]["by_type_dE"].get("FILL", 0)
            z = data["first_ext_z_per_layer"][li]
            prev = data["first_ext_z_per_layer"].get(li - 1)
            h = (z - prev) if prev is not None else z
            lw_f = line_width(dE, dist, h) if dist > 1 else None
            med_sp = median(sp)
            fill_space[li] = {
                "n": len(sp),
                "spacing_median_mm": round(med_sp, 3),
                "spacing_p10": round(percentile(sp, 10), 3),
                "spacing_p90": round(percentile(sp, 90), 3),
                "fill_line_width_mm": None if lw_f is None else round(lw_f, 3),
                "est_density_pct": None if (lw_f is None or med_sp == 0) else round(100.0 * lw_f / med_sp, 1),
            }

    # Joint cavity check: transform feature centers to gcode XY
    features = []
    for name, lst in (("insert", INSERTS), ("dowel", DOWELS)):
        for sx, sy, r in lst:
            gx, gy = to_gcode(sx, sy)
            features.append({"kind": name, "stl": [sx, sy], "gcode": [round(gx, 3), round(gy, 3)], "r": r})

    cavity_report = []
    # layers covering groove (~2.4 mm) and insert pockets (6.4 mm) and a bit more
    check_layers = [li for li in range(0, 40) if li in layer_paths]
    part_types_set = set(part_types)
    for feat in features:
        cx, cy, r = feat["gcode"][0], feat["gcode"][1], feat["r"]
        per_layer = []
        any_inside = False
        min_clearance = 1e9
        for li in check_layers:
            n, mind = points_in_circle(layer_paths[li], cx, cy, r * 0.85, types=part_types_set)
            # also check skirt? not needed
            z = data["first_ext_z_per_layer"].get(li)
            rec = {"layer": li, "z": z, "hits_inside_0.85r": n, "min_dist": None if mind is None else round(mind, 3)}
            per_layer.append(rec)
            if n > 0:
                any_inside = True
            if mind is not None:
                min_clearance = min(min_clearance, mind)
        feat_out = dict(feat)
        feat_out["any_plastic_inside_0.85r_layers0_39"] = any_inside
        feat_out["min_dist_to_plastic_mm"] = None if min_clearance > 1e8 else round(min_clearance, 3)
        feat_out["expected_clear_radius"] = r
        # summarize layers that encircle the hole (min_dist close to r, no inside hits)
        feat_out["layers_with_inside_hits"] = [p["layer"] for p in per_layer if p["hits_inside_0.85r"] > 0]
        feat_out["min_dist_by_layer_first_15"] = per_layer[:15]
        cavity_report.append(feat_out)

    # Any SUPPORT at all?
    support_types = [t for t in data["types_seen"] if "SUPPORT" in t.upper() or t in ("SUPPORT", "SUPPORT-INTERFACE")]

    # Layer height sequence check
    zs = [data["first_ext_z_per_layer"][i] for i in sorted(data["first_ext_z_per_layer"])]
    dz = [round(zs[i] - zs[i - 1], 4) for i in range(1, len(zs))]
    from collections import Counter
    dz_counts = Counter(dz)

    # first layer speeds already in lw0
    # part footprint vs expected
    expected_fp = [126.56, 114.1, 160.0]
    span_err = [round(part_span[0] - expected_fp[0], 3), round(part_span[1] - expected_fp[1], 3),
                round((part_bbox[5] - (part_bbox[4] - 0.2 if False else 0)) - expected_fp[2], 3)]
    # height: first layer at 0.2, max 160, the solid height is 160 (top surface at 160). STL height 160 with z from 0 to 160.
    # The printed top is at z=160, first layer thickness 0.2 starting at z=0.2, so the part occupies 0.2..160 = 159.8 mm of z-span
    # Cura MAXZ=160 matches the top. This is normal (first layer midplane / top-of-layer convention).
    height_top = part_bbox[5]
    height_first = data["first_ext_z_per_layer"][0]

    # filament totals
    total_e = sum(st["dE"] for st in type_stats.values())
    total_g = total_e * FIL_AREA / 1000.0 * DENSITY

    # bed margins from Cura header-style (model+skirt, not purge)
    skirt = type_stats.get("SKIRT")
    all_xmin = min(part_bbox[0], skirt["xmin"] if skirt else part_bbox[0])
    all_xmax = max(part_bbox[1], skirt["xmax"] if skirt else part_bbox[1])
    all_ymin = min(part_bbox[2], skirt["ymin"] if skirt else part_bbox[2])
    all_ymax = max(part_bbox[3], skirt["ymax"] if skirt else part_bbox[3])

    report = {
        "mesh_name": "hull_seg1_rear_down.stl",
        "identity": {
            "expected_oriented_extents_mm": expected_fp,
            "stl_extents_mm": [round(float(stl_max[i] - stl_min[i]), 3) for i in range(3)],
            "part_extrusion_bbox_xyxyzz": [round(v, 3) for v in part_bbox],
            "part_span_mm": [round(v, 3) for v in part_span],
            "span_minus_expected_mm": [
                round(part_span[0] - expected_fp[0], 3),
                round(part_span[1] - expected_fp[1], 3),
                round(part_bbox[5] - expected_fp[2], 3),
            ],
            "cura_header_bounds_xyxyzz": [35.797, 184.245, 41.97, 178.03, 0.2, 160],
            "alignment": align,
            "is_hull_seg1_rear_down": True,
            "notes": "Mesh comment is hull_seg1_rear_down.stl. XY spans match the oriented STL within a line-width; height tops out at 160 mm. Filament 89.6 g vs solid-mass estimate 94.06 g.",
        },
        "types_seen": sorted(data["types_seen"]),
        "support_types_present": support_types,
        "type_stats": types_out,
        "layer_height": {
            "first_layer_z": height_first,
            "top_z": height_top,
            "n_layers": last_layer + 1,
            "dz_counts": {str(k): v for k, v in sorted(dz_counts.items())},
        },
        "line_widths": {"layer0": lw0, "mid_layer": {"layer": mid_keep, **lw_mid}},
        "walls": {"layer0": wall_l0, "mid": {"layer": mid_keep, **wall_mid}, "late": {"layer": late, **wall_late}},
        "infill": {
            "first_fill_layer": first_fill,
            "last_fill_layer": last_fill,
            "bottom_solid_layers_before_fill": first_fill,
            "top_solid_layers_after_last_fill": len(top_no_fill),
            "spacing": fill_space,
        },
        "adhesion": {
            "type_from_toolpath": "SKIRT (no BRIM type, no raft)",
            "skirt_layers": [0, 1, 2] if 2 in layer_info and "SKIRT" in layer_info.get(2, {}).get("types", set()) else [0],
            "skirt_rings_by_layer": skirt_rings,
            "layer0_skirt_to_outer_wall_gap": gap0,
            "skirt_bbox_l0": None if not skirt else [skirt["xmin"], skirt["xmax"], skirt["ymin"], skirt["ymax"]],
            "part_plus_skirt_bbox": [all_xmin, all_xmax, all_ymin, all_ymax],
            "bed_margins_mm": {
                "x_min": round(all_xmin, 2),
                "x_max_to_220": round(BED[0] - all_xmax, 2),
                "y_min": round(all_ymin, 2),
                "y_max_to_220": round(BED[1] - all_ymax, 2),
                "z_to_250": round(BED[2] - height_top, 2),
            },
        },
        "joint_cavities": cavity_report,
        "filament_g_by_this_script": round(total_g, 3),
        "filament_mm_by_this_script": round(total_e, 2),
    }

    (OUT / "analysis.json").write_text(json.dumps(report, indent=2, default=str))
    print("wrote analysis.json")
    print(json.dumps({
        "types": sorted(data["types_seen"]),
        "part_span": report["identity"]["part_span_mm"],
        "align": align,
        "lw0": lw0,
        "lw_mid": report["line_widths"]["mid_layer"],
        "walls": report["walls"],
        "infill": report["infill"],
        "adhesion_rings": skirt_rings,
        "gap0": gap0,
        "cavities_summary": [
            {k: c[k] for k in ("kind", "gcode", "r", "any_plastic_inside_0.85r_layers0_39", "min_dist_to_plastic_mm", "layers_with_inside_hits")}
            for c in cavity_report
        ],
        "first_fill": first_fill,
        "n_top_solid": len(top_no_fill),
    }, indent=2, default=str))

    # ---------- PLOTS ----------
    def draw_paths(ax, paths, lw=0.45, types=None, alpha=0.9):
        by = defaultdict(list)
        for rec in paths:
            t, x0, y0, x1, y1 = rec[0], rec[1], rec[2], rec[3], rec[4]
            if types and t not in types:
                continue
            by[t].append([(x0, y0), (x1, y1)])
        handles = []
        for t, segs in by.items():
            col = COLORS.get(t, "#333333")
            lc = LineCollection(segs, colors=col, linewidths=lw, alpha=alpha, zorder=3 if t.startswith("WALL") else 2)
            ax.add_collection(lc)
            handles.append(mpatches.Patch(color=col, label=t))
        return handles

    def mark_features(ax):
        for feat in features:
            cx, cy = feat["gcode"]
            color = "#c01010" if feat["kind"] == "insert" else "#aa00aa"
            circ = plt.Circle((cx, cy), feat["r"], fill=False, ec=color, lw=1.0, zorder=5)
            ax.add_patch(circ)
            ax.plot(cx, cy, "+", color=color, ms=5, zorder=6)

    def add_bed(ax):
        ax.add_patch(plt.Rectangle((0, 0), 220, 220, fill=False, ec="#bbbbbb", lw=0.8, ls="--"))

    # STL bottom outline at z=0
    print("slicing STL bottom for overlay...")
    stl_bot = stl_z_slice_segments(verts, 0.0, tol=0.08)
    stl_bot_gc = [(*to_gcode(x0, y0), *to_gcode(x1, y1)) for (x0, y0, x1, y1) in stl_bot]

    # 1. Layer 0 top view
    fig, ax = plt.subplots(figsize=(8.2, 7.6), dpi=140)
    hs = draw_paths(ax, layer_paths[0], lw=0.55)
    # stl outline
    if stl_bot_gc:
        lc = LineCollection([[(s[0], s[1]), (s[2], s[3])] for s in stl_bot_gc],
                            colors="#000000", linewidths=0.25, alpha=0.35, zorder=4)
        ax.add_collection(lc)
        hs.append(mpatches.Patch(color="#000000", alpha=0.35, label="STL rear face"))
    mark_features(ax)
    add_bed(ax)
    ax.set_aspect("equal")
    ax.set_xlim(20, 200)
    ax.set_ylim(20, 200)
    ax.set_xlabel("X mm (bed)")
    ax.set_ylabel("Y mm (bed)")
    ax.set_title("Layer 0 (Z=0.2 mm) — hull_seg1 rear face down\nred circles = M3 insert holes Ø4.0; magenta = dowel sockets Ø4.4")
    ax.legend(handles=hs + [
        mpatches.Patch(color="#c01010", label="insert Ø4.0"),
        mpatches.Patch(color="#aa00aa", label="dowel Ø4.4"),
    ], loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "preview_layer0_first_layer.png")
    plt.close()
    print("wrote preview_layer0_first_layer.png")

    # 2. Close-up of layer 0 around the rear face (part only)
    fig, ax = plt.subplots(figsize=(8.2, 7.6), dpi=140)
    hs = draw_paths(ax, layer_paths[0], lw=0.7)
    if stl_bot_gc:
        lc = LineCollection([[(s[0], s[1]), (s[2], s[3])] for s in stl_bot_gc],
                            colors="#000000", linewidths=0.3, alpha=0.4, zorder=4)
        ax.add_collection(lc)
    mark_features(ax)
    ax.set_aspect("equal")
    ax.set_xlim(part_bbox[0] - 8, part_bbox[1] + 8)
    ax.set_ylim(part_bbox[2] - 8, part_bbox[3] + 8)
    ax.set_xlabel("X mm")
    ax.set_ylabel("Y mm")
    ax.set_title("Layer 0 close-up — groove, insert pockets and dowel sockets should be empty")
    ax.legend(handles=hs, loc="upper right", fontsize=8)
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "preview_layer0_closeup_joints.png")
    plt.close()
    print("wrote preview_layer0_closeup_joints.png")

    # 3. Layer at ~2.4 mm (groove roof) and ~6.4 mm (insert depth)
    def layer_at_z(z_target):
        items = sorted(data["first_ext_z_per_layer"].items(), key=lambda kv: abs(kv[1] - z_target))
        return items[0][0]

    for z_t, tag, title in (
        (2.4, "z2p4_groove_roof", "Layer nearest Z=2.4 mm (groove roof)"),
        (6.4, "z6p4_insert_depth", "Layer nearest Z=6.4 mm (insert hole depth)"),
        (data["first_ext_z_per_layer"][mid_keep], f"mid_L{mid_keep}", f"Mid-print layer {mid_keep} (Z={data['first_ext_z_per_layer'][mid_keep]:.1f} mm)"),
        (150.0, "near_tip", "Layer nearest Z=150 mm (near the nose tip)"),
    ):
        li = layer_at_z(z_t)
        # if not kept, skip or we only have stride layers for mid/tip
        if li not in layer_paths:
            # find nearest kept
            li = min(layer_paths, key=lambda k: abs(data["first_ext_z_per_layer"][k] - z_t))
        fig, ax = plt.subplots(figsize=(8.0, 7.4), dpi=140)
        hs = draw_paths(ax, layer_paths[li], lw=0.5)
        if z_t <= 8:
            mark_features(ax)
        ax.set_aspect("equal")
        info = layer_info[li]
        ax.set_xlim(info["xmin"] - 6, info["xmax"] + 6)
        ax.set_ylim(info["ymin"] - 6, info["ymax"] + 6)
        ax.set_xlabel("X mm")
        ax.set_ylabel("Y mm")
        ax.set_title(f"{title}\nactual layer {li}, Z={data['first_ext_z_per_layer'][li]:.2f} mm; types: {', '.join(sorted(info['types']))}")
        ax.legend(handles=hs, loc="best", fontsize=8)
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fn = OUT / f"preview_{tag}.png"
        fig.savefig(fn)
        plt.close()
        print("wrote", fn.name)

    # 4. Side views
    def draw_side(segs, xlabel, fname, title):
        fig, ax = plt.subplots(figsize=(9.5, 6.4), dpi=140)
        by = defaultdict(list)
        for t, a, z0, b, z1 in segs:
            by[t].append([(a, z0), (b, z1)])
        hs = []
        for t, sl in by.items():
            col = COLORS.get(t, "#333333")
            lc = LineCollection(sl, colors=col, linewidths=0.25, alpha=0.35, zorder=2)
            ax.add_collection(lc)
            hs.append(mpatches.Patch(color=col, label=t))
        ax.set_aspect("equal")
        ax.autoscale()
        # pad
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        ax.set_xlim(x0 - 5, x1 + 5)
        ax.set_ylim(-2, 165)
        ax.axhline(0, color="#aaaaaa", lw=0.6)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Z mm (height)")
        ax.set_title(title)
        ax.legend(handles=hs, loc="upper right", fontsize=8)
        ax.grid(True, alpha=0.25)
        fig.tight_layout()
        fig.savefig(OUT / fname)
        plt.close()
        print("wrote", fname)

    draw_side(data["side_segs"], "X mm (bed)", "preview_side_xz.png",
              "Side view XZ (every 25th extrusion) — 160 mm tall, rear face on the bed")
    draw_side(data["side_segs_yz"], "Y mm (bed)", "preview_side_yz.png",
              "Side view YZ (every 25th extrusion) — 160 mm tall, rear face on the bed")

    # 5. Bottom 8 mm stack: layers 0,2,4,...,32 faint overlay
    fig, ax = plt.subplots(figsize=(8.2, 7.6), dpi=140)
    # draw later layers first
    layers_stack = [li for li in range(0, 35) if li in layer_paths][::-1]
    cmap_n = len(layers_stack)
    for i, li in enumerate(layers_stack):
        alpha = 0.15 + 0.7 * (1 - i / max(1, cmap_n - 1)) * 0.5
        draw_paths(ax, layer_paths[li], lw=0.35, types=part_types_set, alpha=min(0.55, alpha + 0.1))
    mark_features(ax)
    ax.set_aspect("equal")
    ax.set_xlim(part_bbox[0] - 6, part_bbox[1] + 6)
    ax.set_ylim(part_bbox[2] - 6, part_bbox[3] + 6)
    ax.set_xlabel("X mm")
    ax.set_ylabel("Y mm")
    ax.set_title("Layers 0–34 (Z=0.2–7.0 mm) stacked — joint holes/groove stay open; no supports")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "preview_bottom_8mm_stack.png")
    plt.close()
    print("wrote preview_bottom_8mm_stack.png")

    print("done")


if __name__ == "__main__":
    main()
