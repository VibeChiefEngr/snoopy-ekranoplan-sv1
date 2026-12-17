#!/usr/bin/env python3
"""One-page educational diagram: boat heel stability vs airplane pitch stability.

US Letter landscape, PDF + 200 dpi PNG.
No personal names on the page.

Run:
    python3 make_stability_boat_vs_plane.py
"""

from __future__ import annotations

import os
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import (
    Arc,
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
    PathPatch,
)
from matplotlib.path import Path as MPath
from matplotlib.lines import Line2D

# ---------------------------------------------------------------------------
# Fonts and PDF settings
# ---------------------------------------------------------------------------
FONT_DIR = Path("/usr/share/fonts/truetype/sand-box/custom/Source Sans Pro")
for fn in [
    "SourceSansPro-Regular.ttf",
    "SourceSansPro-Bold.ttf",
    "SourceSansPro-Semibold.ttf",
    "SourceSansPro-It.ttf",
    "SourceSansPro-BoldIt.ttf",
    "SourceSansPro-Light.ttf",
]:
    fp = FONT_DIR / fn
    if fp.exists():
        font_manager.fontManager.addfont(str(fp))

SERIF_DIR = Path("/usr/share/fonts/truetype/sand-box/custom/Source Serif Pro")
for fn in ["SourceSerifPro-Regular.ttf", "SourceSerifPro-Bold.ttf", "SourceSerifPro-Semibold.ttf"]:
    fp = SERIF_DIR / fn
    if fp.exists():
        font_manager.fontManager.addfont(str(fp))

mpl.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "Source Sans Pro",
        "font.size": 8,
        "text.usetex": False,
        "axes.unicode_minus": True,
        "mathtext.fontset": "dejavusans",
    }
)

# ---------------------------------------------------------------------------
# Page and color
# ---------------------------------------------------------------------------
PAGE_W, PAGE_H = 11.0, 8.5  # inches, US Letter landscape
DPI = 200

# Paper and ink
PAPER = "#F6F1E6"
INK = "#1C2833"
INK_SOFT = "#4D5656"
RULE = "#C5BDAE"

# Section fills
NAVY = "#1B3A4B"
NAVY_DEEP = "#122830"
BOAT_BG = "#E4F1F7"
BOAT_HEAD = "#1A6B8A"
PLANE_BG = "#E8EDF3"
PLANE_HEAD = "#3D4F7C"
MAP_BG = "#FFFFFF"
GE_BG = "#F8EDC8"
GE_EDGE = "#B7950B"
KID_BG = "#FFF8DC"
KID_EDGE = "#D4A017"
KID_HEAD = "#7A4F01"

# Color code (print-safe, distinct in grayscale by shape too)
RED = "#C0392B"       # CG / weight
RED_SOFT = "#F5D0CC"
BLUE = "#1A5276"      # buoyancy / lift / CB / CP / AC
BLUE_SOFT = "#D4E6F1"
GREEN = "#117A37"     # metacenter / NP
GREEN_SOFT = "#D5F5E3"
GOLD = "#9A7D0A"      # GM / static margin callouts
GOLD_SOFT = "#F9E79F"

WATER = "#7FB3D5"
WATER_DEEP = "#5DADE2"
WATERLINE = "#1A5276"
HULL_FILL = "#D5A06D"
HULL_EDGE = "#6E3B16"
HULL_WET = "#8FBDD0"
PLANE_FILL = "#AAB4C0"
PLANE_EDGE = "#2C3E50"
PLANE_WING = "#7F8C9A"
TAIL_FILL = "#95A3B3"

OUT = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
def rot2(points, deg, origin=(0.0, 0.0)):
    """Rotate Nx2 points by deg (CCW) about origin."""
    th = np.deg2rad(deg)
    c, s = np.cos(th), np.sin(th)
    o = np.asarray(origin, dtype=float)
    p = np.asarray(points, dtype=float) - o
    r = np.empty_like(p)
    r[:, 0] = c * p[:, 0] - s * p[:, 1]
    r[:, 1] = s * p[:, 0] + c * p[:, 1]
    return r + o


def clip_below(poly, y_wl=0.0):
    """Sutherland–Hodgman: keep the part of the polygon with y <= y_wl."""
    poly = np.asarray(poly, dtype=float)
    if len(poly) == 0:
        return poly
    out = []
    prev = poly[-1]
    for cur in poly:
        pin = prev[1] <= y_wl
        cin = cur[1] <= y_wl
        if cin:
            if not pin:
                # entered: add intersection then current
                t = (y_wl - prev[1]) / (cur[1] - prev[1] + 1e-16)
                out.append(prev + t * (cur - prev))
            out.append(cur)
        elif pin:
            t = (y_wl - prev[1]) / (cur[1] - prev[1] + 1e-16)
            out.append(prev + t * (cur - prev))
        prev = cur
    return np.asarray(out, dtype=float) if out else np.zeros((0, 2))


def area_centroid(poly):
    """Shoelace area (signed) and centroid of a simple polygon."""
    p = np.asarray(poly, dtype=float)
    if len(p) < 3:
        return 0.0, np.array([0.0, 0.0])
    x, y = p[:, 0], p[:, 1]
    x2 = np.roll(x, -1)
    y2 = np.roll(y, -1)
    cross = x * y2 - x2 * y
    A = 0.5 * np.sum(cross)
    if abs(A) < 1e-16:
        return 0.0, p.mean(axis=0)
    cx = np.sum((x + x2) * cross) / (6.0 * A)
    cy = np.sum((y + y2) * cross) / (6.0 * A)
    return abs(A), np.array([cx, cy])


def line_intersect_vertical(p1, p2, x):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    dx = p2[0] - p1[0]
    if abs(dx) < 1e-14:
        return None
    t = (x - p1[0]) / dx
    return np.array([x, p1[1] + t * (p2[1] - p1[1])])


# ---------------------------------------------------------------------------
# Drawing primitives (page inches)
# ---------------------------------------------------------------------------
def txt(ax, x, y, s, **kw):
    opts = dict(
        fontsize=8,
        color=INK,
        ha="left",
        va="center",
        fontname="Source Sans Pro",
        zorder=20,
    )
    opts.update(kw)
    # fontweight may be used; keep fontname
    return ax.text(x, y, s, **opts)


def rounded(ax, x, y, w, h, fc, ec, lw=0.7, r=0.06, z=1, ls="-"):
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=z,
        mutation_aspect=1,
        clip_on=False,
    )
    ax.add_patch(p)
    return p


def force_arrow(ax, tail, tip, color, lw=1.4, ms=11, z=12):
    arr = FancyArrowPatch(
        tail,
        tip,
        arrowstyle="-|>",
        mutation_scale=ms,
        lw=lw,
        color=color,
        zorder=z,
        shrinkA=0,
        shrinkB=0,
    )
    ax.add_patch(arr)
    return arr


def dim_h(ax, x1, x2, y, label, color=INK, fs=7, side="up", tick=0.05):
    """Horizontal dimension line with end ticks and centered label."""
    if x2 < x1:
        x1, x2 = x2, x1
    ax.plot([x1, x2], [y, y], color=color, lw=0.8, zorder=14, solid_capstyle="butt")
    ax.plot([x1, x1], [y - tick, y + tick], color=color, lw=0.8, zorder=14)
    ax.plot([x2, x2], [y - tick, y + tick], color=color, lw=0.8, zorder=14)
    # small arrowheads
    s = 0.06
    ax.annotate(
        "",
        xy=(x1, y),
        xytext=(x1 + s, y),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=0.7, mutation_scale=7),
        zorder=14,
    )
    ax.annotate(
        "",
        xy=(x2, y),
        xytext=(x2 - s, y),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=0.7, mutation_scale=7),
        zorder=14,
    )
    ty = y + (0.09 if side == "up" else -0.09)
    va = "bottom" if side == "up" else "top"
    txt(ax, 0.5 * (x1 + x2), ty, label, ha="center", va=va, fontsize=fs, color=color, fontweight="semibold")


def dim_v(ax, x, y1, y2, label, color=INK, fs=7, side="right", tick=0.05):
    if y2 < y1:
        y1, y2 = y2, y1
    ax.plot([x, x], [y1, y2], color=color, lw=0.9, zorder=14, solid_capstyle="butt")
    ax.plot([x - tick, x + tick], [y1, y1], color=color, lw=0.9, zorder=14)
    ax.plot([x - tick, x + tick], [y2, y2], color=color, lw=0.9, zorder=14)
    tx = x + (0.08 if side == "right" else -0.08)
    ha = "left" if side == "right" else "right"
    txt(
        ax,
        tx,
        0.5 * (y1 + y2),
        label,
        ha=ha,
        va="center",
        fontsize=fs,
        color=color,
        fontweight="semibold",
        rotation=0,
    )


def dot(ax, xy, color, r=0.055, ec="white", lw=0.8, z=16):
    c = Circle(xy, r, facecolor=color, edgecolor=ec, lw=lw, zorder=z, clip_on=False)
    ax.add_patch(c)
    return c


def pill(ax, x, y, w, h, text_, fc, ec, tc="white", fs=7.5, fw="bold"):
    rounded(ax, x, y, w, h, fc, ec, lw=0.6, r=0.05, z=8)
    txt(ax, x + w / 2, y + h / 2, text_, ha="center", va="center", fontsize=fs, color=tc, fontweight=fw)


# ---------------------------------------------------------------------------
# Boat hull section + hydrostatics
# ---------------------------------------------------------------------------
def make_hull_section():
    """Symmetric midship section. x to starboard, z up from keel. Units: arbitrary."""
    # Half-breadths from keel (z=0) to gunwale, then across the deck.
    # Wide dinghy / small boat: good metacentric height for a clear diagram.
    half = np.array(
        [
            [0.00, 0.00],
            [0.10, 0.02],
            [0.28, 0.08],
            [0.50, 0.16],
            [0.70, 0.26],
            [0.85, 0.38],
            [0.95, 0.50],
            [1.00, 0.62],  # waterline ~ here
            [1.04, 0.78],
            [1.06, 0.95],  # gunwale
        ],
        dtype=float,
    )
    # Deck: gunwale starboard -> center (slight camber) -> gunwale port -> back down
    z_deck_c = 1.02
    starboard = half
    deck_s_to_c = np.array([[1.06, 0.95], [0.55, 1.00], [0.00, z_deck_c]])
    port_down = half[::-1].copy()
    port_down[:, 0] *= -1
    # Full closed polygon: starboard up, deck to center, deck to port gunwale, port down, keel
    # Avoid duplicating the gunwale / keel points.
    poly = np.vstack(
        [
            half[:-1],
            [[1.06, 0.95]],
            [[0.55, 1.00]],
            [[0.00, z_deck_c]],
            [[-0.55, 1.00]],
            [[-1.06, 0.95]],
            port_down[1:],  # skip port gunwale already added
        ]
    )
    # Close implicitly for area (last to first through keel).
    z_wl = 0.62
    return poly, z_wl


def hydrostatic_upright(poly, z_wl, z_G):
    wet = clip_below(poly, z_wl)
    A, B = area_centroid(wet)
    # Metacentric radius for a prismatic unit-length hull: BM = I / A
    # Waterline half-beam:
    # find x at z=z_wl on the starboard side
    xs = []
    p = np.asarray(poly)
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        if (a[1] - z_wl) * (b[1] - z_wl) <= 0 and abs(b[1] - a[1]) > 1e-14:
            t = (z_wl - a[1]) / (b[1] - a[1])
            xs.append(a[0] + t * (b[0] - a[0]))
    beam = max(xs) - min(xs) if xs else 2.0
    I = (1.0 / 12.0) * beam ** 3  # unit length
    BM = I / A if A > 0 else 0.0
    KB = B[1] - p[:, 1].min()
    # B[1] is already from keel if keel is at 0
    z_B = B[1]
    z_M = z_B + BM
    z_K = p[:, 1].min()
    GM = z_M - z_G
    G = np.array([0.0, z_G])
    M = np.array([0.0, z_M])
    return dict(A=A, B=B, G=G, M=M, BM=BM, GM=GM, beam=beam, z_wl=z_wl, z_K=z_K)


def hydrostatic_heeled(poly, z_wl, z_G, heel_deg, target_A):
    """Heel starboard-down (clockwise, negative CCW). Shift vertically to keep area."""
    origin = np.array([0.0, z_wl])
    # clockwise: -heel
    ang = -heel_deg

    def immersed(dz):
        shifted = poly.copy()
        shifted[:, 1] += dz
        G = np.array([0.0, z_G + dz])
        hull_r = rot2(shifted, ang, origin)
        G_r = rot2(G[None, :], ang, origin)[0]
        wet = clip_below(hull_r, z_wl)
        A, B = area_centroid(wet)
        return hull_r, G_r, wet, A, B

    # binary search dz (positive dz = raise hull = less immersion)
    lo, hi = -0.35, 0.35
    hull_r = G_r = wet = A = B = None
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        hull_r, G_r, wet, A, B = immersed(mid)
        if A > target_A:
            lo = mid  # too much volume, raise more
        else:
            hi = mid
    # centerline in heeled frame: points (0, z_K+dz) and (0, z_deck+dz) rotated
    zmin = poly[:, 1].min()
    zmax = poly[:, 1].max()
    # use the final dz from last mid — reconstruct from hull? easier re-run midpoint
    dz = 0.5 * (lo + hi)
    hull_r, G_r, wet, A, B = immersed(dz)
    cl_pts = rot2(np.array([[0.0, zmin + dz - 0.3], [0.0, zmax + dz + 0.6]]), ang, origin)
    M = line_intersect_vertical(cl_pts[0], cl_pts[1], B[0])
    GZ = B[0] - G_r[0]  # horizontal righting arm; >0 is righting for starboard heel
    return dict(
        hull=hull_r,
        wet=wet,
        A=A,
        B=B,
        G=G_r,
        M=M,
        cl=cl_pts,
        GZ=GZ,
        dz=dz,
        origin=origin,
    )


# ---------------------------------------------------------------------------
# Airplane silhouette (Orlyonok-like ekranoplan, nose to the left)
# ---------------------------------------------------------------------------
def orlyonok_parts():
    """Return dict of local-coordinate polygons. x aft from bow, z up from keel."""
    # Hull side outline (closed), slightly boat-like bow, long afterbody.
    hull = np.array(
        [
            [0.15, 1.22],  # stem
            [0.00, 1.38],  # bow tip
            [0.18, 1.12],
            [0.70, 0.62],
            [1.50, 0.28],
            [2.60, 0.12],
            [4.20, 0.04],
            [6.50, 0.00],
            [9.20, 0.02],
            [11.6, 0.10],
            [13.6, 0.28],
            [15.2, 0.55],
            [16.15, 0.82],  # transom bottom
            [16.25, 1.55],  # transom deck
            [14.8, 1.52],
            [12.6, 1.48],
            [10.4, 1.50],
            [8.40, 1.55],
            [6.80, 1.62],
            [5.40, 1.70],
            # cockpit / canopy
            [4.20, 1.88],
            [3.35, 2.18],
            [2.70, 2.22],
            [2.15, 2.00],
            [1.50, 1.62],
            [0.70, 1.42],
            [0.15, 1.22],
        ]
    )
    # Clark-Y-ish 14% flat-bottom airfoil, chord=3.6, LE at x=6.15, bottom at z=0.72
    c = 3.60
    xle, zbot = 6.15, 0.72

    def clark_y(n=40):
        # Approximate Clark Y: flat bottom, camber ~3.5%, tmax 14% at 30% c
        xu = np.linspace(0, 1, n)
        # thickness-ish upper surface
        # simple camber + thickness closed at TE
        yt = 0.14 * (
            0.2969 * np.sqrt(np.clip(xu, 0, 1))
            - 0.1260 * xu
            - 0.3516 * xu ** 2
            + 0.2843 * xu ** 3
            - 0.1015 * xu ** 4
        )
        # Clark Y is basically a cambered 4-digit with a flat bottom from ~0.3c
        # Upper = flat bottom + thickness distribution, with LE radius
        z_upper = zbot + yt * c * 2 * 0.72  # scale to ~14% of chord visually
        # flatten scale: tmax should be 0.14*c ≈ 0.50
        z_upper = zbot + (yt / yt.max()) * 0.14 * c
        x = xle + xu * c
        upper = np.column_stack([x, z_upper])
        # Bottom: slightly sloped at LE then flat
        xl = np.linspace(1, 0, n)
        z_lo = np.where(xl < 0.08, zbot + 0.04 * (0.08 - xl) / 0.08, zbot)
        # LE underside rounds into the nose
        lower = np.column_stack([xle + xl * c, z_lo])
        # LE blunt: add a small nose arc by raising the first upper / last lower
        return np.vstack([upper, lower])

    wing = clark_y()
    # Vertical tail (slight sweep), from rear deck up to T-cap
    fin = np.array(
        [
            [14.55, 1.50],
            [15.05, 1.50],
            [15.95, 4.55],
            [15.15, 4.55],
            [14.55, 1.50],
        ]
    )
    # Horizontal stabilizer (T-tail), modest chord, seen edge-on
    stab = np.array(
        [
            [14.55, 4.48],
            [16.55, 4.42],
            [16.62, 4.72],
            [14.70, 4.80],
            [14.35, 4.68],
            [14.55, 4.48],
        ]
    )
    return dict(hull=hull, wing=wing, fin=fin, stab=stab, c=c, xle=xle, zbot=zbot)


def xform_parts(parts, origin, scale, rot_deg=0.0, pivot_local=None):
    """Map local parts to page inches. Optional rotation about pivot_local (local coords)."""
    out = {}
    for k, v in parts.items():
        if not isinstance(v, np.ndarray):
            out[k] = v
            continue
        pts = v.copy()
        if rot_deg != 0.0:
            pv = np.asarray(pivot_local, float)
            pts = rot2(pts, rot_deg, pv)
        out[k] = np.column_stack(
            [origin[0] + pts[:, 0] * scale, origin[1] + pts[:, 1] * scale]
        )
    # also scale scalars
    if "c" in parts:
        out["c"] = parts["c"] * scale
    out["_origin"] = np.asarray(origin, float)
    out["_scale"] = scale
    out["_rot"] = rot_deg
    out["_pivot"] = None if pivot_local is None else np.asarray(pivot_local, float)
    out["_local"] = parts
    return out


def loc_to_page(xf, x, z):
    pt = np.array([[x, z]], dtype=float)
    if xf["_rot"]:
        pt = rot2(pt, xf["_rot"], xf["_pivot"])
    return np.array(
        [xf["_origin"][0] + pt[0, 0] * xf["_scale"], xf["_origin"][1] + pt[0, 1] * xf["_scale"]]
    )


def draw_plane_body(ax, xf, alpha=1.0, lw=0.9, z=6):
    hull = Polygon(
        xf["hull"],
        closed=True,
        facecolor=PLANE_FILL,
        edgecolor=PLANE_EDGE,
        lw=lw,
        alpha=alpha,
        zorder=z,
        joinstyle="round",
    )
    ax.add_patch(hull)
    fin = Polygon(
        xf["fin"],
        closed=True,
        facecolor=TAIL_FILL,
        edgecolor=PLANE_EDGE,
        lw=lw,
        alpha=alpha,
        zorder=z + 1,
        joinstyle="round",
    )
    ax.add_patch(fin)
    stab = Polygon(
        xf["stab"],
        closed=True,
        facecolor=TAIL_FILL,
        edgecolor=PLANE_EDGE,
        lw=lw * 1.05,
        alpha=alpha,
        zorder=z + 2,
        joinstyle="round",
    )
    ax.add_patch(stab)
    wing = Polygon(
        xf["wing"],
        closed=True,
        facecolor=PLANE_WING,
        edgecolor=PLANE_EDGE,
        lw=lw * 1.1,
        alpha=alpha,
        zorder=z + 3,
        joinstyle="round",
    )
    ax.add_patch(wing)
    # windshield suggestion (only if nearly upright — skip when faint)
    if alpha >= 0.9 and abs(xf["_rot"]) < 1:
        a = loc_to_page(xf, 2.20, 1.95)
        b = loc_to_page(xf, 3.30, 2.16)
        c = loc_to_page(xf, 4.05, 1.85)
        ax.plot([a[0], b[0], c[0]], [a[1], b[1], c[1]], color=PLANE_EDGE, lw=0.6, alpha=0.7, zorder=z + 4)


# ---------------------------------------------------------------------------
# Page sections
# ---------------------------------------------------------------------------
def block(ax, x, y, text, fs=7.0, color=INK, ha="left", va="top", leading=1.30, **kw):
    """Multi-line text block. y is the top of the first line when va='top'."""
    return txt(
        ax, x, y, text, fontsize=fs, color=color, ha=ha, va=va, linespacing=leading, **kw
    )


def draw_header(ax):
    ax.add_patch(Rectangle((0, 7.92), 11.0, 0.58, facecolor=NAVY, edgecolor="none", zorder=2, clip_on=False))
    ax.add_patch(Rectangle((0, 7.92), 11.0, 0.025, facecolor=GOLD, edgecolor="none", zorder=3, clip_on=False))
    txt(
        ax, 0.30, 8.28,
        "Why Boats and Planes Don't Tip Over",
        fontsize=20, color="white", fontname="Source Serif Pro", fontweight="bold",
        va="center", ha="left",
    )
    txt(
        ax, 0.30, 8.05,
        "The same idea keeps a boat upright and an airplane flying straight",
        fontsize=9, color="#D6EAF8", va="center", ha="left",
    )
    # Compact color legend — must finish before the right edge (11.0)
    items = [
        (RED, "CG / weight"),
        (BLUE, "Lift / buoyancy"),
        (GREEN, "NP / metacenter"),
    ]
    x = 7.15
    for col, lab in items:
        ax.add_patch(Circle((x, 8.17), 0.050, facecolor=col, edgecolor="white", lw=0.55, zorder=5, clip_on=False))
        txt(ax, x + 0.09, 8.17, lab, fontsize=7.4, color="white", va="center", ha="left")
        x += 1.22


def _card(ax, x0, y0, w, h, fc, head, title):
    rounded(ax, x0, y0, w, h, fc, head, lw=0.85, r=0.07, z=2)
    rounded(ax, x0, y0 + h - 0.30, w, 0.30, head, head, lw=0.0, r=0.07, z=3)
    ax.add_patch(Rectangle((x0, y0 + h - 0.16), w, 0.08, facecolor=head, edgecolor="none", zorder=4, clip_on=False))
    txt(ax, x0 + 0.14, y0 + h - 0.15, title, fontsize=9.3, color="white", fontweight="bold", va="center")


def draw_boat_column(ax, box):
    x0, y0, w, h = box
    _card(ax, x0, y0, w, h, BOAT_BG, BOAT_HEAD, "ON THE WATER     —     a boat midship section")

    poly, z_wl = make_hull_section()
    z_G = 0.70  # slightly above the waterline: typical boat, B below G, M above G
    up = hydrostatic_upright(poly, z_wl, z_G)
    heel = hydrostatic_heeled(poly, z_wl, z_G, heel_deg=22.0, target_A=up["A"])

    assert up["GM"] > 0, f"GM should be positive, got {up['GM']}"
    assert up["M"][1] > up["G"][1] > up["B"][1]
    assert heel["GZ"] > 0, f"GZ should right the boat, got {heel['GZ']}"
    assert heel["M"] is not None and heel["M"][1] > heel["G"][1]

    mid_y = y0 + (h - 0.30) * 0.50
    ax.plot([x0 + 0.12, x0 + w - 0.12], [mid_y, mid_y], color="#B9D4E2", lw=0.7, zorder=4)

    _draw_boat_upright(ax, poly, z_wl, up, x0, mid_y, w, y0 + h - 0.30)
    _draw_boat_heeled(ax, z_wl, up, heel, x0, y0, w, mid_y)
    return up, heel


def _to_panel(pts, scale, origin):
    p = np.asarray(pts, float)
    return np.column_stack([origin[0] + p[:, 0] * scale, origin[1] + p[:, 1] * scale])


def _water_band(ax, x0, w, y_bottom, water_top, label, label_ha="right"):
    ax.add_patch(
        Rectangle(
            (x0 + 0.08, y_bottom),
            w - 0.16,
            max(0.04, water_top - y_bottom),
            facecolor=WATER, edgecolor="none", alpha=0.35, zorder=3, clip_on=False,
        )
    )
    ax.plot(
        [x0 + 0.10, x0 + w - 0.10], [water_top, water_top],
        color=WATERLINE, lw=0.8, ls=(0, (2.5, 1.4)), zorder=5,
    )
    if label:
        lx = x0 + w - 0.14 if label_ha == "right" else x0 + 0.14
        txt(ax, lx, water_top + 0.055, label, fontsize=6.2, color=WATERLINE,
            ha=label_ha, va="bottom", style="italic")


def _draw_boat_upright(ax, poly, z_wl, up, x0, y0, w, y1):
    txt(
        ax, x0 + 0.14, y1 - 0.12,
        "Upright    ·    weight and buoyancy line up    ·    M stands above G",
        fontsize=7.2, color=BOAT_HEAD, fontweight="bold", va="center",
    )

    scale = 1.18
    cx = x0 + 1.78
    wl_y = y0 + 0.80
    origin = np.array([cx, wl_y - z_wl * scale])

    def P(pt):
        pt = np.asarray(pt, float)
        return np.array([origin[0] + pt[0] * scale, origin[1] + pt[1] * scale])

    water_top = P([0, z_wl])[1]
    _water_band(ax, x0, w, y0 + 0.08, water_top, "", label_ha="left")

    hull_p = _to_panel(poly, scale, origin)
    ax.add_patch(Polygon(hull_p, closed=True, facecolor=HULL_FILL, edgecolor=HULL_EDGE, lw=1.1, zorder=6, joinstyle="round"))
    wet = clip_below(poly, z_wl)
    if len(wet) >= 3:
        ax.add_patch(Polygon(_to_panel(wet, scale, origin), closed=True,
                             facecolor=HULL_WET, edgecolor="none", lw=0.0, alpha=0.55, zorder=7))

    z_M = up["M"][1]
    cl_lo, cl_hi = P([0, -0.05]), P([0, z_M + 0.18])
    ax.plot([cl_lo[0], cl_hi[0]], [cl_lo[1], cl_hi[1]], color="#5D6D7E", lw=0.6, ls="--", zorder=8)

    G, B, M = P(up["G"]), P(up["B"]), P(up["M"])

    # Offset force arrows: weight left of CL, buoyancy right of CL. Labels sit at the tips, on the inboard side,
    # so they cannot collide with the left-hand G / B name labels.
    force_arrow(ax, (G[0] - 0.11, G[1]), (G[0] - 0.11, G[1] - 0.36), RED, lw=1.5, ms=12)
    force_arrow(ax, (B[0] + 0.11, B[1]), (B[0] + 0.11, B[1] + 0.36), BLUE, lw=1.5, ms=12)
    txt(ax, B[0] + 0.11, B[1] + 0.42, "buoyancy", fontsize=6.2, color=BLUE, fontweight="bold", ha="center", va="bottom")

    dot(ax, B, BLUE, r=0.050)
    dot(ax, G, RED, r=0.050)
    dot(ax, M, GREEN, r=0.050)

    # Labels to the left with leaders — these worked well in v1
    def leader(pt, ly, name, color):
        ax.plot([x0 + 0.78, pt[0] - 0.07], [ly, pt[1]], color=color, lw=0.55, zorder=11, alpha=0.9)
        txt(ax, x0 + 0.14, ly, name, fontsize=8.0, color=color, fontweight="bold", ha="left", va="center")

    leader(M, M[1], "M   metacenter", GREEN)
    leader(G, G[1], "G   center of gravity (CG)", RED)
    leader(B, B[1], "B   center of buoyancy (CB)", BLUE)

    # GM bracket close to the hull; short "GM" only, so the note box can start just after it.
    rx = max(hull_p[:, 0]) + 0.14
    dim_v(ax, rx, G[1], M[1], "GM", color=GREEN, fs=8, side="right", tick=0.04)

    # Waterline caption in the water, just to the right of the hull (not on the gunwale)
    hull_right = max(hull_p[:, 0])
    txt(ax, hull_right + 0.07, water_top - 0.055, "waterline",
        fontsize=6.0, color=WATERLINE, ha="left", va="top", style="italic")

    # Note card clearly to the right of the GM label
    nx = rx + 0.38
    nw = x0 + w - 0.12 - nx
    box_y = y0 + 0.16
    box_h = (y1 - 0.22) - box_y
    rounded(ax, nx, box_y, nw, box_h, "#F7FBFD", "#A9C8D8", lw=0.5, r=0.05, z=8)
    block(
        ax, nx + 0.08, y1 - 0.30,
        "For a boat to be stable,\n"
        "M must sit above G. That\n"
        "makes GM positive\n"
        "(metacentric height).\n"
        "\n"
        "G is often above B — the\n"
        "heavy bits sit higher than\n"
        "the underwater middle.\n"
        "That's OK: stability comes\n"
        "from M, not from putting G\n"
        "under B.",
        fs=6.5, color=INK, leading=1.20,
    )


def _draw_boat_heeled(ax, z_wl, up, heel, x0, y0, w, y1):
    txt(
        ax, x0 + 0.14, y1 - 0.12,
        "Heeled    ·    B slides downhill    ·    the two forces twist the boat back upright",
        fontsize=7.2, color=BOAT_HEAD, fontweight="bold", va="center",
    )

    scale = 1.08
    cx = x0 + 1.70
    wl_y = y0 + 0.74
    origin = np.array([cx, wl_y - z_wl * scale])

    def P(pt):
        pt = np.asarray(pt, float)
        return np.array([origin[0] + pt[0] * scale, origin[1] + pt[1] * scale])

    water_top = P([0, z_wl])[1]
    # No waterline caption on the right — the note lives there. Tiny label on the far left.
    _water_band(ax, x0, w, y0 + 0.08, water_top, "", label_ha="left")
    # waterline label is placed after the hull is drawn, so we can sit it clear of the gunwale

    hull_p = _to_panel(heel["hull"], scale, origin)
    ax.add_patch(Polygon(hull_p, closed=True, facecolor=HULL_FILL, edgecolor=HULL_EDGE, lw=1.1, zorder=6, joinstyle="round"))
    hull_left = float(min(hull_p[:, 0]))
    txt(ax, hull_left - 0.08, water_top + 0.07, "waterline stays level",
        fontsize=6.1, color=WATERLINE, ha="right", va="bottom", style="italic")
    wet_p = _to_panel(heel["wet"], scale, origin)
    if len(wet_p) >= 3:
        ax.add_patch(Polygon(wet_p, closed=True, facecolor=HULL_WET, edgecolor="none", lw=0.0, alpha=0.55, zorder=7))

    cl = _to_panel(heel["cl"], scale, origin)
    # Trim the dashed centerline to the card by intersecting with y = ymin / ymax
    ymin, ymax = y0 + 0.10, y1 - 0.22
    p1, p2 = cl[0].astype(float), cl[-1].astype(float)
    dy = p2[1] - p1[1]
    if abs(dy) > 1e-12:
        t0 = (ymin - p1[1]) / dy
        t1 = (ymax - p1[1]) / dy
        tlo, thi = min(t0, t1), max(t0, t1)
        tlo, thi = max(0.0, tlo), min(1.0, thi)
        q1 = p1 + tlo * (p2 - p1)
        q2 = p1 + thi * (p2 - p1)
        ax.plot([q1[0], q2[0]], [q1[1], q2[1]], color="#5D6D7E", lw=0.65, ls="--", zorder=8)
    else:
        ax.plot(cl[:, 0], cl[:, 1], color="#5D6D7E", lw=0.65, ls="--", zorder=8)

    G, B, M = P(heel["G"]), P(heel["B"]), P(heel["M"])

    # Buoyancy line (vertical through B' and M)
    y_top = max(M[1] + 0.16, G[1] + 0.30)
    ax.plot([B[0], B[0]], [B[1] - 0.06, y_top], color=BLUE, lw=0.7, ls=(0, (1.2, 1.0)), zorder=8)

    # Forces, slightly offset so arrowheads stay clear of dots
    force_arrow(ax, (G[0], G[1] - 0.02), (G[0], G[1] - 0.34), RED, lw=1.5, ms=12)
    txt(ax, G[0] - 0.08, G[1] - 0.30, "weight", fontsize=6.3, color=RED, fontweight="bold", ha="right")
    force_arrow(ax, (B[0], B[1] + 0.02), (B[0], B[1] + 0.36), BLUE, lw=1.5, ms=12)
    txt(ax, B[0] + 0.08, B[1] + 0.30, "buoyancy", fontsize=6.3, color=BLUE, fontweight="bold", ha="left")

    dot(ax, B, BLUE, r=0.050)
    dot(ax, G, RED, r=0.050)
    dot(ax, M, GREEN, r=0.050)

    txt(ax, B[0] + 0.09, B[1] - 0.09, "B′", fontsize=8.4, color=BLUE, fontweight="bold", ha="left", va="top")
    txt(ax, M[0] - 0.08, M[1] + 0.02, "M", fontsize=8.4, color=GREEN, fontweight="bold", ha="right", va="bottom")
    # G label above-left, away from the GZ bar
    txt(ax, G[0] - 0.08, G[1] + 0.10, "G", fontsize=8.4, color=RED, fontweight="bold", ha="right", va="bottom")

    # GZ righting arm at G height, label BELOW the bar and between G and B
    gz_y = G[1]
    ax.plot([G[0], B[0]], [gz_y, gz_y], color=GOLD, lw=1.15, zorder=13)
    ax.plot([B[0], B[0]], [gz_y - 0.03, gz_y + 0.03], color=GOLD, lw=1.0, zorder=13)
    ax.plot([G[0], G[0]], [gz_y - 0.03, gz_y + 0.03], color=GOLD, lw=1.0, zorder=13)
    # The GZ bar is short; put the name to the left of G, not on top of the arrows.
    txt(ax, G[0] - 0.10, gz_y - 0.055, "GZ", fontsize=6.6, color=GOLD, fontweight="bold",
        ha="right", va="top")

    # Righting-moment arc on the LEFT of G (outside the couple), clockwise-looking restore
    # Counter-clockwise around a point left of G
    cxm, cym = G[0] - 0.18, G[1] - 0.02
    arc = Arc((cxm, cym), 0.62, 0.52, angle=0, theta1=210, theta2=95, color=GREEN, lw=1.55, zorder=13)
    ax.add_patch(arc)
    th = np.deg2rad(95)
    hx, hy = cxm + 0.31 * np.cos(th), cym + 0.26 * np.sin(th)
    tx, ty = -np.sin(th), np.cos(th)
    force_arrow(ax, (hx - 0.02 * tx, hy - 0.02 * ty), (hx + 0.03 * tx, hy + 0.03 * ty), GREEN, lw=1.3, ms=10)
    txt(ax, cxm - 0.08, cym + 0.34, "righting\nmoment", fontsize=6.8, color=GREEN, fontweight="bold",
        ha="center", va="bottom", linespacing=1.12)

    # Note card on the right, fully inside the panel
    nx = x0 + 3.40
    nw = w - (nx - x0) - 0.12
    box_y = y0 + 0.16
    box_h = (y1 - 0.22) - box_y
    rounded(ax, nx, box_y, nw, box_h, "#F7FBFD", "#A9C8D8", lw=0.5, r=0.05, z=8)
    block(
        ax, nx + 0.08, y1 - 0.30,
        "Tip the boat and the\n"
        "underwater shape changes,\n"
        "so B moves toward the\n"
        "low side (B′).\n"
        "\n"
        "A vertical through B′\n"
        "crosses the centerline at M.\n"
        "Weight down at G and\n"
        "buoyancy up at B′ form a\n"
        "righting couple.",
        fs=6.55, color=INK, leading=1.22,
    )
    # Formula on the figure, under the hull, inside the card
    txt(ax, x0 + 1.15, y0 + 0.13, "Righting moment  ≈  Weight × GM × sin θ",
        fontsize=6.5, color=GREEN, fontweight="bold", ha="center", va="bottom")


def draw_plane_column(ax, box):
    x0, y0, w, h = box
    _card(ax, x0, y0, w, h, PLANE_BG, PLANE_HEAD, "IN THE AIR     —     a ground-effect airplane, side view")

    mid_y = y0 + (h - 0.30) * 0.50
    ax.plot([x0 + 0.12, x0 + w - 0.12], [mid_y, mid_y], color="#C5CDD8", lw=0.7, zorder=4)

    parts = orlyonok_parts()
    c, xle = parts["c"], parts["xle"]
    # CG at 0.52 MAC, NP at 0.86 MAC  →  SM = 0.34 MAC  (matches the twin analysis)
    x_cg = xle + 0.52 * c
    x_np = xle + 0.86 * c
    x_ac = xle + 0.25 * c
    z_wing = 0.95
    z_cg = 1.05

    _draw_plane_side(ax, parts, x_cg, x_np, x_ac, xle, c, z_wing, z_cg, x0, mid_y, w, y0 + h - 0.30)
    _draw_plane_disturbance(ax, parts, x_cg, x_np, xle, c, z_cg, x0, y0, w, mid_y)


def _draw_plane_side(ax, parts, x_cg, x_np, x_ac, xle, c, z_wing, z_cg, x0, y0, w, y1):
    txt(
        ax, x0 + 0.14, y1 - 0.12,
        "Cruise attitude    ·    CG stays ahead of the neutral point    ·    that is a positive static margin",
        fontsize=7.05, color=PLANE_HEAD, fontweight="bold", va="center",
    )

    # Leave generous sky above the fuselage for SM / CP labels (T-tail occupies only the right side)
    scale = 0.225
    origin = np.array([x0 + 0.20, y0 + 0.30])
    xf = xform_parts(parts, origin, scale, rot_deg=0.0)
    draw_plane_body(ax, xf, alpha=1.0)

    keel = loc_to_page(xf, 6.5, 0.0)
    ax.plot(
        [x0 + 0.16, x0 + w - 0.16], [keel[1] - 0.035, keel[1] - 0.035],
        color="#A9A59A", lw=0.55, ls=(0, (1.5, 1.2)), zorder=5,
    )

    G = loc_to_page(xf, x_cg, z_cg)
    AC = loc_to_page(xf, x_ac, z_wing + 0.06)
    CP = loc_to_page(xf, xle + 0.33 * c, z_wing + 0.20)
    NP = loc_to_page(xf, x_np, z_cg + 0.02)
    LE = loc_to_page(xf, xle, parts["zbot"])
    TE = loc_to_page(xf, xle + c, parts["zbot"])

    # Forces — short, so they stay inside the panel and off the SM dimension
    force_arrow(ax, G, (G[0], G[1] - 0.22), RED, lw=1.4, ms=11)
    force_arrow(ax, CP, (CP[0], CP[1] + 0.20), BLUE, lw=1.4, ms=11)

    dot(ax, G, RED, r=0.046)
    dot(ax, AC, BLUE, r=0.042)
    ax.add_patch(Circle(CP, 0.048, facecolor="white", edgecolor=BLUE, lw=1.15, zorder=16, clip_on=False))
    ax.add_patch(Circle(CP, 0.016, facecolor=BLUE, edgecolor=BLUE, lw=0, zorder=17, clip_on=False))
    dot(ax, NP, GREEN, r=0.046)

    # CP travel band
    cp_lo = loc_to_page(xf, xle + 0.18 * c, z_wing + 0.20)
    cp_hi = loc_to_page(xf, xle + 0.55 * c, z_wing + 0.20)
    ax.plot([cp_lo[0], cp_hi[0]], [cp_lo[1], cp_hi[1]], color=BLUE, lw=0.8, zorder=12, alpha=0.75)
    for p in (cp_lo, cp_hi):
        ax.plot([p[0], p[0]], [p[1] - 0.025, p[1] + 0.025], color=BLUE, lw=0.7, zorder=12)

    # 25% chord tick
    ac_tick_top = loc_to_page(xf, x_ac, parts["zbot"] + 0.14 * c + 0.02)
    ac_tick_bot = loc_to_page(xf, x_ac, parts["zbot"] - 0.02)
    ax.plot([ac_tick_bot[0], ac_tick_top[0]], [ac_tick_bot[1], ac_tick_top[1]],
            color=BLUE, lw=0.5, ls=":", zorder=12)

    # --- Labels in reserved sky / ground zones ---
    # Static margin HIGH in the open sky, left of the T-tail, with vertical leaders
    sm_y = y1 - 0.50
    ax.plot([G[0], G[0]], [G[1] + 0.05, sm_y], color=RED, lw=0.45, ls=(0, (1.0, 1.0)), zorder=10, alpha=0.7)
    ax.plot([NP[0], NP[0]], [NP[1] + 0.05, sm_y], color=GREEN, lw=0.45, ls=(0, (1.0, 1.0)), zorder=10, alpha=0.7)
    dim_h(ax, G[0], NP[0], sm_y, "static margin", color=GREEN, fs=7.0, side="up", tick=0.035)
    # Formula centered under the SM bar, still in the open sky, well above the fuselage
    txt(ax, 0.5 * (G[0] + NP[0]), sm_y - 0.10,
        "(x_NP  −  x_CG)  /  MAC     ·     positive when CG is ahead of NP",
        fontsize=6.3, color=GREEN, ha="center", va="top", fontweight="bold")

    # T-tail callout above the stabilizer, no box over it
    stab = loc_to_page(xf, 15.7, 4.62)
    txt(ax, stab[0] + 0.10, stab[1] + 0.07, "T-tail", fontsize=6.5, color=PLANE_HEAD,
        ha="left", va="bottom", fontweight="bold")

    # CG sits in the sky, left of the red SM leader, well above the CP / lift markers
    cg_lab = (G[0] - 0.10, G[1] + 0.40)
    ax.plot([G[0], cg_lab[0] + 0.03], [G[1] + 0.05, cg_lab[1]], color=RED, lw=0.55, zorder=11)
    txt(ax, cg_lab[0], cg_lab[1], "CG", fontsize=8.0, color=RED, fontweight="bold", ha="right", va="center")

    # NP just above the green dot; "whole airplane" further right in the open sky, with a leader
    txt(ax, NP[0] + 0.07, NP[1] + 0.18, "NP", fontsize=8.0, color=GREEN, fontweight="bold", ha="left", va="bottom")
    wa = (NP[0] + 0.42, NP[1] + 0.28)
    ax.plot([NP[0] + 0.05, wa[0] - 0.02], [NP[1] + 0.04, wa[1] - 0.04], color=GREEN, lw=0.55, zorder=11)
    txt(ax, wa[0], wa[1], "whole airplane", fontsize=6.0, color=GREEN, ha="left", va="bottom")

    # CP callout in the sky over the nose; "lift (now)" tucked under that callout, left of the body
    txt(ax, CP[0] - 0.18, CP[1] + 0.36, "CP   (moves with\nangle of attack)",
        fontsize=6.3, color=BLUE, ha="right", va="bottom", linespacing=1.12, fontweight="bold")
    # "lift (now)" sits in the sky under the CP callout, not on the fuselage
    txt(ax, CP[0] - 0.18, CP[1] + 0.18, "lift (now)", fontsize=6.1, color=BLUE, fontweight="bold", ha="right")
    ax.plot([CP[0] - 0.04, CP[0] - 0.16], [CP[1] + 0.05, CP[1] + 0.16], color=BLUE, lw=0.5, zorder=11)

    # MAC / AC below the hull and the ground tick, so they never run into the body
    mac_y = keel[1] - 0.11
    dim_h(ax, LE[0], TE[0], mac_y, "", color=INK_SOFT, fs=6.2, side="down", tick=0.028)
    txt(ax, TE[0] + 0.08, mac_y, "MAC  (mean aerodynamic chord)",
        fontsize=6.15, color=INK_SOFT, ha="left", va="center")

    # AC left of the MAC bar, with a leader up to the 25% chord tick on the wing
    ac_labx = LE[0] - 0.10
    txt(ax, ac_labx, mac_y, "AC  ≈ 25% chord", fontsize=6.3, color=BLUE, fontweight="bold",
        ha="right", va="center")
    ax.plot([AC[0], AC[0]], [AC[1] - 0.03, mac_y + 0.05], color=BLUE, lw=0.55, zorder=11)

    nose = loc_to_page(xf, 0.05, 1.50)
    txt(ax, nose[0] + 0.02, nose[1] + 0.16, "nose", fontsize=6.0, color=INK_SOFT, ha="left", style="italic")


def _draw_plane_disturbance(ax, parts, x_cg, x_np, xle, c, z_cg, x0, y0, w, y1):
    txt(
        ax, x0 + 0.14, y1 - 0.12,
        "Nose-up disturbance    ·    extra lift acts at the NP, behind the CG    ·    the nose comes back down",
        fontsize=7.05, color=PLANE_HEAD, fontweight="bold", va="center",
    )

    # Leave a reserved text column on the right (~1.95")
    scale = 0.185
    origin = np.array([x0 + 0.16, y0 + 0.42])
    pivot = np.array([x_cg, z_cg])
    xf0 = xform_parts(parts, origin, scale, rot_deg=0.0, pivot_local=pivot)
    draw_plane_body(ax, xf0, alpha=0.25, lw=0.55, z=5)
    xf = xform_parts(parts, origin, scale, rot_deg=12.0, pivot_local=pivot)
    draw_plane_body(ax, xf, alpha=1.0, lw=0.85, z=7)

    G = loc_to_page(xf, x_cg, z_cg)
    NP = loc_to_page(xf, x_np, z_cg + 0.05)

    dot(ax, G, RED, r=0.044)
    dot(ax, NP, GREEN, r=0.044)
    txt(ax, G[0] - 0.07, G[1] - 0.01, "CG", fontsize=7.3, color=RED, fontweight="bold", ha="right", va="top")
    txt(ax, NP[0] + 0.07, NP[1] - 0.01, "NP", fontsize=7.3, color=GREEN, fontweight="bold", ha="left", va="top")

    force_arrow(ax, NP, (NP[0], NP[1] + 0.32), BLUE, lw=1.45, ms=11)
    txt(ax, NP[0] + 0.07, NP[1] + 0.26, "extra lift", fontsize=6.4, color=BLUE, fontweight="bold", ha="left")
    force_arrow(ax, G, (G[0], G[1] - 0.24), RED, lw=1.15, ms=10)

    # Restoring moment: CCW from upper-left through left to lower-left (nose, on the left, going down)
    arc = Arc((G[0], G[1]), 0.74, 0.60, angle=0, theta1=115, theta2=225, color=GREEN, lw=1.55, zorder=14)
    ax.add_patch(arc)
    th = np.deg2rad(225)
    hx, hy = G[0] + 0.37 * np.cos(th), G[1] + 0.30 * np.sin(th)
    tx, ty = -np.sin(th), np.cos(th)
    force_arrow(ax, (hx - 0.02 * tx, hy - 0.02 * ty), (hx + 0.03 * tx, hy + 0.03 * ty), GREEN, lw=1.3, ms=10)
    # Label INSIDE the panel, left of the arc, above the bottom
    txt(ax, G[0] - 0.48, G[1] + 0.06, "restoring\nmoment", fontsize=6.8, color=GREEN, fontweight="bold",
        ha="right", va="center", linespacing=1.12)

    nose = loc_to_page(xf, 0.15, 1.45)
    force_arrow(ax, (nose[0] + 0.06, nose[1] - 0.16), (nose[0] - 0.01, nose[1] + 0.10), "#6C3483", lw=1.1, ms=9)
    txt(ax, nose[0] + 0.10, nose[1] - 0.18, "nose tips up", fontsize=6.3, color="#6C3483",
        fontweight="bold", ha="left", va="top")

    # Explanation column — measured to stay inside the card
    nx = x0 + 3.28
    nw = w - (nx - x0) - 0.12
    rounded(ax, nx, y0 + 0.08, nw, (y1 - 0.22) - (y0 + 0.08), "#F7F9FC", "#B0B8C8", lw=0.5, r=0.05, z=8)
    txt(ax, nx + 0.09, y1 - 0.34, "Why it rights itself", fontsize=8.0, color=PLANE_HEAD, fontweight="bold",
        ha="left", va="top")
    block(
        ax, nx + 0.09, y1 - 0.48,
        "A nose-up bump makes more\n"
        "lift. That extra lift acts at\n"
        "the NP.\n"
        "\n"
        "If the NP is behind the CG,\n"
        "the extra lift lifts the tail\n"
        "and lowers the nose — the\n"
        "airplane straightens out.\n"
        "\n"
        "CG behind the NP would be\n"
        "unstable — like M below G.",
        fs=6.4, color=INK, leading=1.15,
    )


def draw_mapping_row(ax, box):
    x0, y0, w, h = box
    rounded(ax, x0, y0, w, h, "#FFFCF6", RULE, lw=0.8, r=0.06, z=2)

    # Positive = stable badge on the right
    badge_w = 1.22
    bx = x0 + w - 0.08 - badge_w
    by, bh = y0 + 0.07, h - 0.14
    rounded(ax, bx, by, badge_w, bh, GREEN, GREEN, lw=0.0, r=0.05, z=6)
    cx = bx + badge_w / 2
    # Four explicit rows so nothing overprints (the old two-line blocks shared a y band)
    txt(ax, cx, by + bh - 0.10, "POSITIVE",
        fontsize=8.0, color="white", fontweight="bold", ha="center", va="center")
    txt(ax, cx, by + bh - 0.23, "= STABLE",
        fontsize=8.0, color="white", fontweight="bold", ha="center", va="center")
    txt(ax, cx, by + 0.20, "M above G",
        fontsize=5.8, color="#E8F8F0", ha="center", va="center")
    txt(ax, cx, by + 0.10, "CG ahead of NP",
        fontsize=5.8, color="#E8F8F0", ha="center", va="center")

    # Table to the left of the badge
    tx0 = x0 + 0.10
    tw = bx - 0.10 - tx0
    ty0 = y0 + 0.07
    th = h - 0.14
    # columns: boat, plane, idea
    c1, c2, c3 = tw * 0.22, tw * 0.26, tw * 0.52
    rows = [
        ("header", "ON A BOAT", "ON AN AIRPLANE", "THE IDEA"),
        (RED, "CG", "CG", "Where all the weight pulls down.  Same point on either craft."),
        (BLUE, "CB   center of buoyancy", "CP   center of pressure", "Where the supporting push acts.  CB (water) ≈ CP (air).  CP can slide."),
        (GREEN, "Metacenter   M", "Neutral point   NP", "The stability pivot of the whole craft  (heeled hull, or wing plus tail)."),
        (GOLD, "GM   metacentric height", "Static margin", "How strongly it straightens out.  A length, or a fraction of MAC."),
    ]
    n = len(rows)
    rh = th / n
    for i, row in enumerate(rows):
        ry = ty0 + th - (i + 1) * rh
        if i == 0:
            ax.add_patch(Rectangle((tx0, ry), tw, rh, facecolor=NAVY, edgecolor="none", zorder=5, clip_on=False))
            xs = [tx0 + 0.08, tx0 + c1 + 0.08, tx0 + c1 + c2 + 0.08]
            for x, t in zip(xs, row[1:]):
                txt(ax, x, ry + rh / 2, t, fontsize=6.4, color="white", fontweight="bold", ha="left", va="center")
            continue
        col, a, b, idea = row
        bg = "#FFFFFF" if i % 2 else "#F3EEE4"
        ax.add_patch(Rectangle((tx0, ry), tw, rh, facecolor=bg, edgecolor="none", zorder=5, clip_on=False))
        # left color bar
        ax.add_patch(Rectangle((tx0, ry), 0.06, rh, facecolor=col, edgecolor="none", zorder=6, clip_on=False))
        txt(ax, tx0 + 0.10, ry + rh / 2, a, fontsize=6.7, color=col, fontweight="bold", ha="left", va="center")
        txt(ax, tx0 + c1 + 0.08, ry + rh / 2, b, fontsize=6.7, color=col, fontweight="bold", ha="left", va="center")
        txt(ax, tx0 + c1 + c2 + 0.08, ry + rh / 2, idea, fontsize=6.4, color=INK, ha="left", va="center")
    # hairline grid
    ax.plot([tx0, tx0 + tw], [ty0, ty0], color=RULE, lw=0.4, zorder=7)
    ax.plot([tx0, tx0 + tw], [ty0 + th, ty0 + th], color=RULE, lw=0.4, zorder=7)


def draw_ground_effect(ax, box):
    x0, y0, w, h = box
    rounded(ax, x0, y0, w, h, GE_BG, GE_EDGE, lw=0.9, r=0.06, z=2)

    # Pill in the upper-left corner
    pill(ax, x0 + 0.10, y0 + h - 0.21, 1.70, 0.15, "GROUND EFFECT  ·  a twist", GE_EDGE, GE_EDGE,
         tc="white", fs=6.3, fw="bold")

    # Mini sketch under the pill, left side
    sx, sy = x0 + 0.14, y0 + 0.08
    ax.plot([sx, sx + 1.62], [sy + 0.06, sy + 0.06], color="#8D6E3F", lw=1.05, zorder=6)
    ax.add_patch(Polygon(
        [[sx + 0.18, sy + 0.06], [sx + 1.22, sy + 0.06], [sx + 1.12, sy + 0.15], [sx + 0.28, sy + 0.15]],
        closed=True, facecolor="#FDEBD0", edgecolor="#D4A017", lw=0.5, zorder=6,
    ))
    ax.plot([sx + 0.22, sx + 1.26], [sy + 0.22, sy + 0.22], color=PLANE_EDGE, lw=2.0, solid_capstyle="round", zorder=7)
    ax.plot([sx + 1.26, sx + 1.26], [sy + 0.22, sy + 0.40], color=PLANE_EDGE, lw=1.4, zorder=7)
    ax.plot([sx + 1.14, sx + 1.40], [sy + 0.40, sy + 0.40], color=PLANE_EDGE, lw=1.6, zorder=7)
    h_ac = (sx + 0.50, sy + 0.22)
    p_np = (sx + 0.98, sy + 0.22)
    dot(ax, h_ac, BLUE, r=0.030)
    dot(ax, p_np, GREEN, r=0.030)
    txt(ax, h_ac[0], h_ac[1] + 0.10, "Xh  height AC", fontsize=5.6, color=BLUE, ha="center", fontweight="bold")
    txt(ax, p_np[0], p_np[1] + 0.10, "NP  pitch", fontsize=5.6, color=GREEN, ha="center", fontweight="bold")

    # Example badge on the right — y positions measured from the badge box itself
    badge_w = 2.00
    bx = x0 + w - 0.10 - badge_w
    by, bh = y0 + 0.08, h - 0.16
    rounded(ax, bx, by, badge_w, bh, "white", GE_EDGE, lw=0.75, r=0.05, z=5)
    cxm = bx + badge_w / 2
    txt(ax, cxm, by + bh - 0.08, "1:30 Orlyonok model",
        fontsize=6.4, color=GOLD, ha="center", va="center", fontweight="bold")
    txt(ax, cxm, by + bh - 0.21, "pitch static margin",
        fontsize=6.1, color=INK_SOFT, ha="center", va="center")
    txt(ax, cxm, by + 0.22, "+ 0.34  MAC",
        fontsize=12.5, color=GREEN, ha="center", va="center", fontweight="bold", fontname="Source Serif Pro")
    txt(ax, cxm, by + 0.08, "comfortably stable",
        fontsize=6.2, color=GREEN, ha="center", va="center", style="italic")

    # Body text to the right of the sketch / pill, left of the badge, three lines that fit the strip
    tx = x0 + 1.90
    block(
        ax, tx, y0 + h - 0.12,
        "Near the ground or water, lift also shifts when the height changes, not just when the nose tilts.\n"
        "So a ground-effect craft has a second neutral point for height — the aerodynamic center of height (Xh).\n"
        "Irodov's rule:  Xh must sit ahead of the pitch NP.  That's why the Orlyonok has a tall T-tail, up out of the cushion.",
        fs=7.15, color=INK, leading=1.30,
    )


def draw_kid_box(ax, box):
    x0, y0, w, h = box
    rounded(ax, x0, y0, w, h, KID_BG, KID_EDGE, lw=1.0, r=0.07, z=2)
    pill(ax, x0 + 0.12, y0 + h - 0.24, 1.28, 0.16, "KID VERSION", KID_HEAD, KID_HEAD, tc="white", fs=7.2, fw="bold")
    txt(ax, x0 + 1.50, y0 + h - 0.16,
        "Plain words for every term, plus two things you can try at home.",
        fontsize=7.2, color=KID_HEAD, va="center", style="italic")

    ex_w = 3.90
    ex_x = x0 + w - 0.10 - ex_w
    rounded(ax, ex_x, y0 + 0.06, ex_w, h - 0.14, "white", KID_EDGE, lw=0.7, r=0.05, z=5)
    txt(ax, ex_x + 0.12, y0 + h - 0.26, "TRY THIS AT HOME",
        fontsize=7.4, color=KID_HEAD, fontweight="bold", va="center", ha="left")
    block(
        ax, ex_x + 0.12, y0 + h - 0.38,
        "1.  Paper airplane.  Balance it on a finger —\n"
        "     that's the CG.  Clip a paperclip on the\n"
        "     nose (CG moves forward).  It usually flies\n"
        "     straighter — more static margin.\n"
        "2.  Toy boat.  A coin on the floor (G low): tip it,\n"
        "     and it rights itself.  A coin taped high on a\n"
        "     stick (G high, maybe above M): it tips over easily.",
        fs=6.45, color=INK, leading=1.14,
    )

    terms_right = ex_x - 0.12
    mid = x0 + 0.14 + 0.5 * (terms_right - (x0 + 0.14))
    # Short one-liners that fit on a single line after a 0.95" name column
    col1 = [
        (RED, "CG", "The balance point. Finger here, it balances."),
        (BLUE, "CB", "The water's push-up that keeps a boat afloat."),
        (GREEN, "M  and  GM", "If G stays below M, a tipped boat stands up."),
        (BLUE, "CP", "Where the air is pushing up now. It can slide."),
    ]
    col2 = [
        (BLUE, "AC", "A special spot on the wing, about ¼ back."),
        (GREEN, "NP", "The air's balance point for wing plus tail."),
        (GOLD, "Static margin", "How far the weight sits in front of the NP."),
    ]

    def draw_col(items, tx, top):
        y = top
        for col, name, line in items:
            ax.add_patch(Circle((tx + 0.045, y), 0.038, facecolor=col, edgecolor="white", lw=0.4, zorder=8, clip_on=False))
            txt(ax, tx + 0.12, y, name, fontsize=7.0, color=col, fontweight="bold", va="center", ha="left")
            txt(ax, tx + 1.08, y, line, fontsize=6.45, color=INK, va="center", ha="left")
            y -= 0.24

    top = y0 + h - 0.44
    draw_col(col1, x0 + 0.16, top)
    draw_col(col2, mid + 0.08, top)
    # Four rows * 0.24 = 0.96; top is 0.44 below the card top; card is 1.50; 0.44+0.96=1.40, plus 0.08 pad — fits.


def _wrap(s, nchar):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if len(trial) <= nchar:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "\n".join(lines) if lines else s


def draw_footer(ax):
    txt(
        ax, 0.26, 0.11,
        "Heel stability (water)   ·   Pitch stability (air)   ·   Educational diagram   ·   Not to scale",
        fontsize=6.2, color="#7B7D7E", ha="left", va="center",
    )
    txt(ax, 10.74, 0.11, "US Letter  ·  landscape", fontsize=6.2, color="#7B7D7E", ha="right", va="center")


# ---------------------------------------------------------------------------
# Build the page
# ---------------------------------------------------------------------------
def build(path_pdf: Path, path_png: Path):
    fig = plt.figure(figsize=(PAGE_W, PAGE_H), dpi=DPI, facecolor=PAPER)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=PAPER)
    ax.set_xlim(0, PAGE_W)
    ax.set_ylim(0, PAGE_H)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), PAGE_W, PAGE_H, facecolor=PAPER, edgecolor="none", zorder=0))

    draw_header(ax)

    # Layout, inches from lower left, 0.26" margins
    # Kid 0.20–1.70; GE 1.78–2.56; Mapping 2.64–3.32; Columns 3.40–7.86
    M = 0.26
    kid = (M, 0.20, PAGE_W - 2 * M, 1.50)
    ge = (M, 1.78, PAGE_W - 2 * M, 0.78)
    mapping = (M, 2.64, PAGE_W - 2 * M, 0.68)
    col_y, col_h = 3.40, 7.86 - 3.40
    gap = 0.14
    col_w = (PAGE_W - 2 * M - gap) / 2
    boat = (M, col_y, col_w, col_h)
    plane = (M + col_w + gap, col_y, col_w, col_h)

    up, heel = draw_boat_column(ax, boat)
    draw_plane_column(ax, plane)
    draw_mapping_row(ax, mapping)
    draw_ground_effect(ax, ge)
    draw_kid_box(ax, kid)
    draw_footer(ax)

    print(
        f"Upright: B={up['B']}, G={up['G']}, M={up['M']}, "
        f"GM={up['GM']:.3f}, BM={up['BM']:.3f}, A={up['A']:.3f}, beam={up['beam']:.3f}"
    )
    print(
        f"Heeled 22°: B={heel['B']}, G={heel['G']}, M={heel['M']}, "
        f"GZ={heel['GZ']:.3f}, A={heel['A']:.3f}, dz={heel['dz']:.3f}"
    )
    assert heel["M"][1] > heel["G"][1]
    assert up["G"][1] > up["B"][1]

    path_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path_pdf, dpi=DPI, facecolor=fig.get_facecolor(), edgecolor="none")
    fig.savefig(path_png, dpi=DPI, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
    print(f"Wrote {path_pdf}")
    print(f"Wrote {path_png}")


def main():
    build(OUT / "stability_boat_vs_plane.pdf", OUT / "stability_boat_vs_plane.png")


if __name__ == "__main__":
    main()
