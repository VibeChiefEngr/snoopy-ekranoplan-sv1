#!/usr/bin/env python3
"""Creality Falcon 10 W test + hull-cradle sheet for Project Snoopy 1:40.

One SVG (1 unit = 1 mm) + DXF + preview PNG on a 300 x 200 mm sheet:
  (a) power/speed cut-grid for 3 mm ply, labels engraved
  (b) kerf coupons: two 20.00 mm squares, a 20 mm ladder, notch comb 2.8-3.4 mm
  (c) 3 ply saddles at H1/H2 joint stations + two notched base rails

Paths are nominal (kerf = 0). Cut the coupons first, measure, then cut the jigs.
"""
from __future__ import annotations
import os, sys, json, math
import numpy as np
from shapely.geometry import box, LineString, Polygon, Point
from shapely.ops import unary_union

SKILL_SCRIPTS = '$HOME/agent-data/workflows/laser-rib-sheets/scripts'
sys.path.insert(0, SKILL_SCRIPTS)
import laser_io as IO

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, SRC)
os.chdir(SRC)
import geom40 as G

SHOP = os.path.abspath(os.path.join(os.path.dirname(__file__)))
OUT = SHOP
W, H = 300.0, 200.0
MARGIN = 3.5

# Hull stations: 15 mm inboard of the H1/H2 and H2/H3 joints so the
# saddles clear the 7 mm joint lands and pin bosses.
# Joints are at x=240 (H1-H2) and x=456 (H2-H3).
STATIONS = [
    dict(name='H1', x=225.0, tag='H1  x225', note='15 mm fwd of H1/H2 joint'),
    dict(name='H2-fwd', x=255.0, tag='H2  x255', note='15 mm aft of H1/H2 joint'),
    dict(name='H2-aft', x=441.0, tag='H2  x441', note='15 mm fwd of H2/H3 joint'),
]
Z_SUPPORT = 58.0          # open top, on the vertical side (chine is at z~38)
FLANGE = 3.6              # mm of ply outside the hull beam
SOLE = 8.0                # mm of ply under the keel
TAB_W = 22.0
TAB_D = 12.0
TAB_GAP = 40.0            # centre-to-centre of the two tabs / rails
RAIL_W = 16.0
SLOT_W = 3.20             # drawn notch (uncompensated). physical ≈ 3.20 − kerf
SLOT_L = TAB_W + 0.4


def hull_section(x):
    aft = x > G.X_STEP + 1e-6
    return np.array(G.sec_yz(x, 0.0, aft), float)


def lower_profile(pts, z_sup):
    """(y,z) polyline of the outer hull from left z=z_sup around the keel to the right."""
    # close
    if np.linalg.norm(pts[0] - pts[-1]) > 1e-9:
        pts = np.vstack([pts, pts[0]])
    # intersections with z = z_sup on the vertical sides (max |y|)
    hits = []
    for i in range(len(pts) - 1):
        z0, z1 = pts[i, 1], pts[i + 1, 1]
        if (z0 - z_sup) * (z1 - z_sup) <= 0 and z0 != z1:
            t = (z_sup - z0) / (z1 - z0)
            y = pts[i, 0] + t * (pts[i + 1, 0] - pts[i, 0])
            hits.append((float(y), float(z_sup), i + t))
    if len(hits) < 2:
        raise RuntimeError(f'z_sup={z_sup} does not cross the section twice')
    # leftmost and rightmost crossings
    hits.sort(key=lambda h: h[0])
    yL, zL, sL = hits[0]
    yR, zR, sR = hits[-1]
    # walk from left hit, in the direction that goes DOWN (toward the keel)
    def point_at(s):
        n = len(pts) - 1
        i = int(math.floor(s)) % n
        t = s - math.floor(s)
        return pts[i] * (1 - t) + pts[i + 1] * t

    # two directions from sL; pick the one whose next step has lower z
    nseg = len(pts) - 1
    def walk(start, step_sign):
        out = [np.array([yL, zL])]
        # start just off the hit
        s = start
        for _ in range(nseg + 2):
            s = s + step_sign * 0.001
            s = s % nseg
            # advance to next vertex in that direction
            if step_sign > 0:
                nxt = math.floor(s) + 1
                out.append(pts[nxt % (nseg + 1)].copy())
                s = float(nxt)
            else:
                nxt = math.ceil(s) - 1
                out.append(pts[nxt % (nseg + 1)].copy())
                s = float(nxt)
            # stop when we pass the right hit and are near z_sup on the right
            if len(out) > 4 and out[-1][0] > 0 and abs(out[-1][1] - z_sup) < 0.6 and out[-1][0] > 0.5 * yR:
                # check we went via the keel (min z of path is near keel)
                if min(p[1] for p in out) < z_sup - 10:
                    out.append(np.array([yR, zR]))
                    return out
        return None

    # try both ways; keep the one that goes via min-z (keel)
    cands = []
    for sgn in (+1, -1):
        # more careful vertex walk
        n = nseg
        # start index just after the left crossing, in direction sgn
        if sgn > 0:
            i0 = int(math.floor(sL)) + 1
        else:
            i0 = int(math.ceil(sL)) - 1
        path = [np.array([yL, zL])]
        i = i0
        for _ in range(n + 3):
            path.append(pts[i % n].copy())
            # have we reached the right crossing?
            # the right crossing lies on segment floor(sR) .. ceil
            i_next = (i + sgn) % n
            # stop if this vertex is on the right side near z_sup after visiting keel
            if min(p[1] for p in path) < z_sup - 8 and path[-1][0] > 10:
                # if we have passed yR at z near z_sup, or crossed the right segment
                ir = int(math.floor(sR)) % n
                if (i % n) == ((ir + (1 if sgn > 0 else 0)) % n) or (
                    path[-1][0] >= yR - 0.2 and abs(path[-1][1] - z_sup) < 8 and path[-1][0] > 20
                ):
                    path.append(np.array([yR, zR]))
                    cands.append(path)
                    break
            i = i_next
        else:
            cands.append(path)
    # pick candidate with lowest keel and endpoints near (±beam, z_sup)
    def score(p):
        zmin = min(pt[1] for pt in p)
        end_ok = abs(p[-1][0] - yR) + abs(p[-1][1] - z_sup)
        return (end_ok, zmin)  # prefer ending at right hit, then going via keel
    # prefer the one that ends closest to (yR,z_sup) AND went via keel
    good = [p for p in cands if min(pt[1] for pt in p) < z_sup - 8]
    if not good:
        good = cands
    path = min(good, key=lambda p: abs(p[-1][0] - yR) + abs(p[-1][1] - z_sup))
    # force exact ends
    path[0] = np.array([yL, zL])
    path[-1] = np.array([yR, zR])
    # drop duplicate consecutive points
    out = [path[0]]
    for p in path[1:]:
        if np.linalg.norm(p - out[-1]) > 0.05:
            out.append(p)
    return np.array(out), yL, yR


def saddle_polygon(x, z_sup=Z_SUPPORT, flange=FLANGE, sole=SOLE):
    pts = hull_section(x)
    profile, yL, yR = lower_profile(pts, z_sup)
    z_keel = float(profile[:, 1].min())
    y_min = yL - flange
    y_max = yR + flange
    z_bot = z_keel - sole
    # two tabs, centred on y=0, spaced TAB_GAP
    tab_cs = (-TAB_GAP / 2.0, TAB_GAP / 2.0)
    # bottom outline left -> right with tabs downward
    bottom = [(y_min, z_bot)]
    for c in tab_cs:
        a, b = c - TAB_W / 2, c + TAB_W / 2
        bottom += [(a, z_bot), (a, z_bot - TAB_D), (b, z_bot - TAB_D), (b, z_bot)]
    bottom.append((y_max, z_bot))
    # up the right flange to z_sup, then along hull profile from right to left, close
    ring = bottom + [(y_max, z_sup)]
    # profile is left-to-right; append reversed (right-to-left) 
    for p in profile[::-1]:
        ring.append((float(p[0]), float(p[1])))
    # already ends at left z_sup; close to left flange top then down? profile[0] is (yL,z_sup)
    ring.append((y_min, z_sup))
    ring.append((y_min, z_bot))
    poly = Polygon(ring).buffer(0)
    if poly.geom_type == 'MultiPolygon':
        poly = max(poly.geoms, key=lambda g: g.area)
    info = dict(x=x, yL=yL, yR=yR, beam=yR - yL, z_keel=z_keel,
                width=y_max - y_min, height=(z_sup - (z_bot - TAB_D)),
                z_bot=z_bot, z_sup=z_sup)
    return poly, info


def place(geom, x, y):
    from shapely import affinity
    minx, miny, _, _ = geom.bounds
    return affinity.translate(geom, x - minx, y - miny)


def engrave_text(s, h, x, y, anchor='ll'):
    return ('engrave', IO.text_poly(s, h, x=x, y=y, anchor=anchor))


def build():
    layers = []
    # sheet outline is not cut (it's the stock). Skip.

    # ---------- rails at the bottom
    # station spacing along the hull
    xs = [s['x'] for s in STATIONS]
    span = xs[-1] - xs[0]  # 216
    rail_end_margin = 18.0
    rail_len = span + 2 * rail_end_margin  # 252
    rail_x0 = MARGIN + 6
    rail_y0 = MARGIN
    rail_ys = [rail_y0, rail_y0 + RAIL_W + 6.0]

    def rail_poly(y0):
        # notch centres at rail_x0 + rail_end_margin + (x - xs[0])
        body = box(rail_x0, y0, rail_x0 + rail_len, y0 + RAIL_W)
        holes = []
        for xst in xs:
            cx = rail_x0 + rail_end_margin + (xst - xs[0])
            holes.append(box(cx - SLOT_L / 2, y0 + (RAIL_W - SLOT_W) / 2,
                             cx + SLOT_L / 2, y0 + (RAIL_W + SLOT_W) / 2))
        p = body
        for h in holes:
            p = p.difference(h)
        return p, [(rail_x0 + rail_end_margin + (xst - xs[0])) for xst in xs]

    slot_centres = None
    for i, y0 in enumerate(rail_ys):
        p, slot_centres = rail_poly(y0)
        layers.append(('cut', p))
        layers.append(engrave_text(f'RAIL {i+1}  Snoopy 1:40  notches 3.20 mm drawn', 1.8,
                                   rail_x0 + 4, y0 + RAIL_W / 2 - 0.7))
        # station ticks engraved next to notches
        for cx, st in zip(slot_centres, STATIONS):
            layers.append(engrave_text(st['name'], 1.6, cx, y0 + RAIL_W + 0.6, anchor='c')
                          if i == 1 else
                          engrave_text(f"x{st['x']:.0f}", 1.5, cx, y0 - 2.4, anchor='c'))

    # ---------- saddles, in a row above the rails
    saddle_y = rail_ys[1] + RAIL_W + 8.0
    # measure one to get size
    sample, sinfo = saddle_polygon(STATIONS[0]['x'])
    sw, sh = sinfo['width'], sinfo['height']
    gap = 3.0
    total = 3 * sw + 2 * gap
    saddle_x0 = (W - total) / 2.0
    saddle_infos = []
    for i, st in enumerate(STATIONS):
        poly, info = saddle_polygon(st['x'])
        x = saddle_x0 + i * (sw + gap)
        placed = place(poly, x, saddle_y)
        layers.append(('cut', placed))
        minx, miny, maxx, maxy = placed.bounds
        # labels on the sole (below the keel cutout, above the tabs)
        cx = 0.5 * (minx + maxx)
        # sole band is about SOLE mm under the keel
        layers.append(engrave_text(st['tag'], 2.4, cx, miny + TAB_D + 2.2, anchor='c'))
        layers.append(engrave_text('keel  v', 1.6, cx, miny + TAB_D + 5.2, anchor='c'))
        info.update(name=st['name'], tag=st['tag'], note=st['note'],
                    placed_bounds=[minx, miny, maxx, maxy])
        saddle_infos.append(info)

    saddles_top = saddle_y + sh

    # ---------- power / speed grid (top-left)
    # 5 powers x 5 speeds, 6 mm cut squares
    powers = [60, 70, 80, 90, 100]
    speeds = [150, 200, 250, 300, 350]  # mm/min, slow -> fast down the rows
    cell, cgap = 6.0, 2.8
    label_col = 16.0
    label_row = 5.0
    grid_x = MARGIN
    grid_y = saddles_top + 6.0
    # column headers (power) above, row labels (speed) to the left
    # place squares
    for r, spd in enumerate(speeds):
        for c, pwr in enumerate(powers):
            x = grid_x + label_col + c * (cell + cgap)
            y = grid_y + (len(speeds) - 1 - r) * (cell + cgap)
            layers.append(('cut', box(x, y, x + cell, y + cell)))
    # labels
    for c, pwr in enumerate(powers):
        x = grid_x + label_col + c * (cell + cgap) + cell / 2
        y = grid_y + len(speeds) * (cell + cgap) + 1.0
        layers.append(engrave_text(f'{pwr}%', 1.8, x, y, anchor='c'))
    layers.append(engrave_text('POWER', 1.6,
                               grid_x + label_col + 2.5 * (cell + cgap),
                               grid_y + len(speeds) * (cell + cgap) + 3.6, anchor='c'))
    for r, spd in enumerate(speeds):
        x = grid_x + 0.5
        y = grid_y + (len(speeds) - 1 - r) * (cell + cgap) + cell / 2 - 0.7
        layers.append(engrave_text(f'{spd}', 1.7, x, y, anchor='ll'))
    layers.append(engrave_text('mm/min', 1.5, grid_x + 0.5, grid_y - 4.0))
    layers.append(engrave_text('3 mm ply  CUT grid  (square drops = through)', 1.7,
                               grid_x, grid_y + len(speeds) * (cell + cgap) + 6.0))

    grid_right = grid_x + label_col + len(powers) * (cell + cgap) + 2
    grid_top = grid_y + len(speeds) * (cell + cgap) + 10

    # ---------- kerf coupons (top-right)
    kx = grid_right + 8.0
    ky = saddles_top + 9.0
    # two 20 mm squares
    layers.append(('cut', box(kx, ky, kx + 20, ky + 20)))
    layers.append(engrave_text('20.00', 2.0, kx + 10, ky + 8.5, anchor='c'))
    layers.append(('cut', box(kx + 24, ky, kx + 44, ky + 20)))
    layers.append(engrave_text('20.00', 2.0, kx + 34, ky + 8.5, anchor='c'))
    # ladder: 20 x 20 block, 10 slices of 2.00 mm
    lx, ly = kx + 50, ky
    layers.append(('cut', box(lx, ly, lx + 20, ly + 20)))
    for i in range(1, 10):
        layers.append(('cutline', LineString([(lx + 2.0 * i, ly), (lx + 2.0 * i, ly + 20)])))
    layers.append(engrave_text('2.00 x10', 1.6, lx + 10, ly + 21.2, anchor='c'))
    # comb 2.8 .. 3.4 step 0.1
    widths = [round(2.8 + 0.1 * i, 2) for i in range(7)]
    slot_depth = 6.0
    pitch = 11.0
    comb_h = 12.0
    cx, cy = kx, ky + 28.0
    # orientation notch at the narrow end (left)
    pts = [(cx, cy), (cx + 3, cy), (cx + 3, cy + 2), (cx + 5, cy + 2), (cx + 5, cy)]
    sx0 = cx + 8
    for i, w in enumerate(widths):
        xslot = sx0 + i * pitch
        pts += [(xslot, cy), (xslot, cy + slot_depth), (xslot + w, cy + slot_depth), (xslot + w, cy)]
    cl = 8 + pitch * len(widths) + 2
    pts += [(cx + cl, cy), (cx + cl, cy + comb_h), (cx, cy + comb_h), (cx, cy)]
    layers.append(('cut', Polygon(pts)))
    for i, w in enumerate(widths):
        layers.append(engrave_text(f'{w:.1f}', 1.6, sx0 + i * pitch + 1.5, cy - 3.6, anchor='c'))
    layers.append(engrave_text('COMB 2.8-3.4  (3 mm ply)', 1.7, cx, cy + comb_h + 1.0))
    # tab 6 x 30 for feel-testing the notches, next to the comb if space
    tx, ty = cx + cl + 5, cy - 2
    if tx + 6 < W - MARGIN:
        layers.append(('cut', box(tx, ty, tx + 6, ty + 30)))
        layers.append(engrave_text('TAB', 1.5, tx + 3, ty + 31, anchor='c'))

    layers.append(engrave_text('KERF  kerf=20-meas  or  (20-stack)/10', 1.6, kx, ky - 5.0))

    # ---------- short title only (full settings live in falcon_settings_and_import.md)
    layers.append(engrave_text('Snoopy 1:40   Falcon 10 W   300x200 mm   1 unit=1 mm   IMPORT AT 100%', 2.0, 3.5, 196.2))
    layers.append(engrave_text('3 mm ply: cut coupons first.  CUT start 100%  200 mm/min  2-3 passes   ENGRAVE 25%  3000   Focus on top. Engrave first, cut last.', 1.5, 3.5, 193.3))

    # sheet border as a light cutline? No — don't cut the sheet outline (waste). Skip.

    info = dict(
        sheet_mm=[W, H],
        units='mm',
        kerf_comp_mm=0.0,
        stations=[{**st, **{k: info[k] for k in ('beam', 'z_keel', 'width', 'height') if k in info}}
                  for st, info in zip(STATIONS, saddle_infos)],
        saddle_infos=saddle_infos,
        rail=dict(length=rail_len, width=RAIL_W, slot_w_drawn=SLOT_W, slot_l=SLOT_L,
                  slot_spacing_mm=[xs[i] - xs[0] for i in range(len(xs))],
                  tab_gap=TAB_GAP, n_rails=2),
        coupons=dict(squares_mm=20.0, ladder='10 slices of 2.00 mm in a 20 mm block; kerf=(20-stack)/10',
                     comb_mm=widths),
        power_grid=dict(power_pct=powers, speed_mm_per_min=speeds, square_mm=cell),
        how_to_read=dict(
            square='kerf = 20.00 − measured side (average 2-3 places, both squares)',
            ladder='stack all 10 slices on edge; kerf = (20 − stack width) / 10',
            comb='tightest notch that accepts 3 mm ply with finger pressure; physical notch = label − kerf',
            grid='the slowest/lowest-power square that falls free with a clean edge is your starting cut',
        ),
    )
    return W, H, layers, info


def main():
    W, H, layers, info = build()
    name = 'snoopy_1to40_falcon_test_and_hull_cradle'
    svg = os.path.join(OUT, name + '.svg')
    dxf = os.path.join(OUT, name + '.dxf')
    png = os.path.join(OUT, name + '_preview.png')
    IO.write_svg(svg, W, H, layers, title='Snoopy 1:40 Falcon test + hull cradle (1 unit = 1 mm)')
    IO.write_dxf(dxf, layers)
    IO.write_preview_png(png, W, H, layers, title='Snoopy 1:40  Falcon 10 W  test + hull cradle   300 x 200 mm   1 unit = 1 mm', px_per_mm=5)
    json.dump(info, open(os.path.join(OUT, name + '_info.json'), 'w'), indent=2, default=float)
    print('wrote', svg)
    print('wrote', dxf)
    print('wrote', png)
    print('sheet', W, 'x', H, 'mm')
    print('saddles:')
    for s in info['saddle_infos']:
        print(' ', s['name'], 'x=', s['x'], 'beam=', round(s['beam'], 2),
              'size=', round(s['width'], 2), 'x', round(s['height'], 2),
              'keel z=', round(s['z_keel'], 2))
    print('rail length', info['rail']['length'], 'notch spacing', info['rail']['slot_spacing_mm'])


if __name__ == '__main__':
    main()
