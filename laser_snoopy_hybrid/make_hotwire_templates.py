"""Project Snoopy Rev A hybrid (1:60) - laser-cut 3 mm ply/MDF hot-wire templates + spar-notch jig (Creality Falcon).
Conventions (laser-rib-sheets skill): 1 SVG unit = 1 mm, RED #FF0000 hairline = CUT, BLACK fill = ENGRAVE,
DXF layers CUT/ENGRAVE, outlines offset outward by half the LASER kerf; template airfoil edges are additionally
offset outward by the hot-wire MELT gap (EPP: test, default 0.5 mm) so the cut core comes out at true size.
Run: <repo>/cad/venv/bin/python make_hotwire_templates.py [--kerf 0.15] [--melt 0.5]"""
import os, sys, math, argparse, json
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, '$HOME/agent-data/workflows/laser-rib-sheets/scripts')
sys.path.insert(0, '<repo>/cad/snoopy_1to60/src')
from laser_io import text_poly, write_svg, write_dxf, write_preview_png, layers_bounds_ok
import geom60 as G

ap = argparse.ArgumentParser()
ap.add_argument('--kerf', type=float, default=0.15, help='measured LASER kerf in 3 mm ply (mm)')
ap.add_argument('--melt', type=float, default=0.5, help='hot-wire melt gap in EPP (mm), from your test coupon')
ap.add_argument('--out', default=os.path.dirname(os.path.abspath(__file__)))
a = ap.parse_args()
HK = a.kerf / 2; MELT = a.melt
SHEET = (380.0, 380.0)      # fits the Falcon 400 x 415 bed with margin; 3 mm ply
HY = json.load(open('<repo>/cad/snoopy_1to60/exports_hybrid/hybrid_params.json'))

def pin(x, y, d=3.2): return Point(x, y).buffer(d / 2, 48)

def airfoil_template(c, kind, label, sub, spar=None, hinge=None, sym=False, tick=True):
    """Template plate = airfoil (+melt) + 10 mm TE lead-out tab; holes: 2 alignment pins, optional spar guide."""
    p = G.af_poly(c, kind)
    if sym:
        p = affinity.translate(p, 0, -0.05 * c) if kind != 'clarky14' else p
    xmin, ymin, xmax, ymax = p.bounds
    tab = sbox(c - 2, -0.9, c + 10, 0.9) if not sym else sbox(c - 2, -0.9, c + 10, 0.9)
    if kind == 'clarky14':
        tab = sbox(c - 2, 0.0, c + 10, 1.6)
    plate = unary_union([p, tab]).buffer(MELT + HK, join_style=1)
    # lead-in: wire starts on the TE tab, goes over the top to the LE and back under the bottom -> mark START
    holes = []
    t = lambda xc: (LineString([(xc * c, -100), (xc * c, 100)]).intersection(p))
    for xc in (0.30, 0.62):
        seg = t(xc); yb = seg.bounds
        holes.append(pin(xc * c, 0.5 * (yb[1] + yb[3]), 3.2 if c > 60 else 1.6))
    if spar is not None:
        seg = t(spar); yb = seg.bounds
        holes.append(Point(spar * c, 0.5 * (yb[1] + yb[3]) + 0.5).buffer(6.2 / 2 - HK, 64))
    eng = []
    if hinge is not None:
        xh = hinge
        seg = t(xh / c) if xh < c else None
        if seg is not None and not seg.is_empty:
            yb = seg.bounds; eng.append(sbox(xh - 0.25, yb[1] + 0.6, xh + 0.25, yb[3] - 0.6))
    if tick:      # 10 % chord sync ticks on both surfaces (call them out to your helper on the other end)
        for k in range(1, 10):
            seg = t(k / 10.0); yb = seg.bounds
            for yy, sgn in ((yb[3], -1), (yb[1], 1)):
                if c * 0.1 < 9: continue
                eng.append(sbox(k / 10 * c - 0.2, yy + sgn * 0.6, k / 10 * c + 0.2, yy + sgn * 2.4).intersection(p.buffer(-0.4)))
    h = max(1.6, min(3.2, 0.11 * (ymax - ymin) + 0.6))
    lab = text_poly(label, h=h, x=0.12 * c, y=0.5 * (ymin + ymax) - h / 2 if not sym else -h / 2)
    lab = lab.intersection(p.buffer(-0.8)).difference(unary_union(holes).buffer(0.8))
    eng.append(lab)
    plate = plate.difference(unary_union(holes))
    return plate, unary_union([e for e in eng if not e.is_empty]).intersection(plate), sub

def float_templates():
    F = G.FLT; L = F['x1'] - F['x0']; wsc = G.FLOAT_W_SCALE; xs = np.linspace(F['x0'], F['x1'], 121)
    def env(x):
        f = (x - F['x0']) / L
        k = min(1.0, (max(f, 0) / 0.22) ** 0.55) * min(1.0, ((1 - min(f, 1)) / 0.20) ** 0.7); k = max(k, 0.12)
        hw = F['w'] * wsc / 2 * (0.55 + 0.45 * k)
        zb = F['zb'] + 15 * max(0.0, (0.25 - f) / 0.25) ** 2
        zt = F['zt'] - 11 * max(0.0, (0.15 - f) / 0.15) ** 2 - 4 * max(0.0, (f - 0.85) / 0.15) ** 2
        return hw, zb, max(zt, zb + 3)
    E = [env(x) for x in xs]
    side = Polygon([(x - F['x0'], e[2]) for x, e in zip(xs, E)] + [(x - F['x0'], e[1]) for x, e in zip(xs[::-1], E[::-1])]).buffer(0)
    plan = Polygon([(x - F['x0'], e[0]) for x, e in zip(xs, E)] + [(x - F['x0'], -e[0]) for x, e in zip(xs[::-1], E[::-1])]).buffer(0)
    out = []
    for nm, p in (('FLOAT SIDE', side), ('FLOAT PLAN', plan)):
        p = affinity.translate(p, 0, -p.bounds[1] + 0.0)
        pl = p.buffer(MELT + HK, join_style=1)
        xa, xb = 0.30 * L, 0.70 * L
        holes = unary_union([pin(xa, 0.5 * (p.bounds[1] + p.bounds[3]), 1.6), pin(xb, 0.5 * (p.bounds[1] + p.bounds[3]), 1.6)])
        lab = text_poly(nm, h=2.4, x=0.38 * L, y=0.5 * (p.bounds[1] + p.bounds[3]) - 1.2).intersection(p.buffer(-0.6))
        out.append((pl.difference(holes), lab, f'{L:.0f} mm long, cut 2'))
    return out

def flat_template(poly, label, h=2.4):
    pl = poly.buffer(HK, join_style=2)
    c = poly.representative_point()
    lab = text_poly(label, h=h, x=poly.bounds[0] + 4, y=c.y - h / 2).intersection(poly.buffer(-0.8))
    return pl, lab, 'knife template (5 mm EPP sheet)'

def spar_slot_plate(s=1):
    """bottom-planform plate of one wing panel (root y35 -> y205); window = 3.2 mm strip notch along the 28 % line."""
    y0, y1 = HY['y_rf'], 205.0
    def le(y): return G.xle_at(y) - G.xle_at(y0)
    pts = [(0.0, le(y0)), (0.0, le(y0) + G.chord_at(y0)), (y1 - y0, le(y1) + G.chord_at(y1)), (y1 - y0, le(y1))]
    plate = Polygon([(u, v) for u, v in pts])
    sp = lambda y: le(y) + G.X_SPAR * G.chord_at(y)
    win = LineString([(2.0, sp(y0 + 2)), (155.0, sp(y0 + 155))]).buffer(1.6 + HK, cap_style=2)
    holes = unary_union([pin(20, le(y0 + 20) + 0.62 * G.chord_at(y0 + 20)), pin(150, le(y0 + 150) + 0.62 * G.chord_at(y0 + 150)),
                         Point(8, le(y0 + 8) + 0.85 * G.chord_at(y0 + 8)).buffer(5)])
    lab = unary_union([text_poly('SPAR NOTCH JIG  W1 port (flip for W2)', h=3.2, x=8, y=le(y0) + 0.42 * G.chord_at(y0)),
                       text_poly('ROOT EDGE  ->  align to core root face', h=2.4, x=8, y=le(y0) + 0.50 * G.chord_at(y0)),
                       text_poly('notch 3.2 wide x 1.2 deep, 1x3 carbon', h=2.4, x=8, y=le(y0) + 0.18 * G.chord_at(y0))])
    pl = plate.buffer(HK, join_style=2).difference(win).difference(holes)
    # LE locating lip line (engrave) + spar line engrave beyond window
    eng = unary_union([lab, LineString([(155, sp(y0 + 155)), (y1 - y0 - 3, sp(y1 - 3))]).buffer(0.25)]).intersection(plate.buffer(-0.5))
    return pl, eng

def kerf_coupon():
    """60x24 coupon: 5 notches 5.6..6.4 mm (spar tube fit) + 3 pin holes 3.0/3.2/3.4."""
    p = sbox(0, 0, 60, 24)
    hs = [Point(8 + 10 * i, 15).buffer((5.8 + 0.1 * i) / 2, 48) for i in range(5)] + [Point(10 + 12 * i, 5).buffer((3.0 + 0.2 * i) / 2, 32) for i in range(3)]
    eng = unary_union([text_poly(f'{5.8 + 0.1 * i:.1f}', h=1.6, x=4.5 + 10 * i, y=19.6) for i in range(5)])
    return p.buffer(HK, join_style=2).difference(unary_union(hs)), eng

def place(items, W, H, gap=6.0, title=''):
    layers = []; x = gap; y = H - gap; rowh = 0.0
    for pl, eng, *_ in items:
        b = pl.bounds; w, h = b[2] - b[0], b[3] - b[1]
        if x + w > W - gap:
            x = gap; y -= rowh + gap; rowh = 0.0
        dx, dy = x - b[0], y - h - b[1]
        layers.append(('cut', affinity.translate(pl, dx, dy)))
        if eng is not None and not eng.is_empty:
            layers.append(('engrave', affinity.translate(eng, dx, dy)))
        x += w + gap; rowh = max(rowh, h)
    assert y - rowh > 0, f'{title}: does not fit'
    return layers

def main():
    rep = dict(kerf=a.kerf, melt=a.melt, sheets={})
    yr, yt = HY['y_rf'], G.SEMI
    cr, ct = G.chord_at(yr), G.chord_at(yt); off = G.xle_at(yt) - G.xle_at(yr)
    hr, ht = HY['x_hinge'] - G.xle_at(yr), HY['x_hinge'] + 1.7 - G.xle_at(yt)
    wr = airfoil_template(cr, 'clarky14', f'WING ROOT y35 c{cr:.0f}', 'W', spar=G.X_SPAR, hinge=hr)
    wt = airfoil_template(ct, 'clarky14', f'WING TIP y262 c{ct:.0f} LE+{off:.0f}', 'W', spar=None, hinge=ht)
    # spar guide only at y 200 (tube stops there): separate small guide plate
    c200 = G.chord_at(200.0)
    wg = airfoil_template(c200, 'clarky14', f'SPAR STOP y200 c{c200:.0f}', 'W', spar=G.X_SPAR, tick=False)
    Tl = G.TAIL; semi = Tl['b'] / 2; y0t = G.TAIL_STUB_Y + 0.2
    ctr = Tl['cr'] + (Tl['ct'] - Tl['cr']) * y0t / semi
    tr = airfoil_template(ctr, 'naca0010', f'TAIL ROOT c{ctr:.0f}', 'T', sym=True, hinge=0.7 * ctr)
    tt = airfoil_template(Tl['ct'], 'naca0010', 'TIP', 'T', sym=True, tick=False)
    sj = spar_slot_plate()
    kc = kerf_coupon()
    s1 = place([wr, wt, wg, kc, (sj[0], sj[1])], *SHEET, title='S1')
    fl = float_templates()
    # elevator + rudder knife templates (flat 5 mm EPP) from the CAD planforms
    # elevator planform in (span u, chordwise v): hinge line at 0.7c, TE at c, both swept 45 deg -> parallelogram-ish
    def tail_c(u): return Tl['cr'] + (Tl['ct'] - Tl['cr']) * u / semi
    us = np.linspace(y0t + 0.4, semi - 0.4, 12); tn = math.tan(math.radians(45))
    elev = Polygon([(u, tn * u + 0.7 * tail_c(u)) for u in us] + [(u, tn * u + tail_c(u)) for u in us[::-1]])
    elev = affinity.translate(elev, -elev.bounds[0], -elev.bounds[1])
    F = G.FIN; zs = np.linspace(F['z_root'] + 0.5, F['z_top'] - 0.5, 10)
    fx = lambda z: (F['x_le_root'] + (z - F['z_root']) / F['h'] * (F['x_le_top'] - F['x_le_root']), F['c_root'] + (z - F['z_root']) / F['h'] * (F['c_top'] - F['c_root']))
    rud = Polygon([(fx(z)[0] + 0.7 * fx(z)[1], z) for z in zs] + [(fx(z)[0] + fx(z)[1], z) for z in zs[::-1]])
    rud = affinity.translate(rud, -rud.bounds[0], -rud.bounds[1])
    s2 = place([tr, tt] + fl + [flat_template(elev, 'ELEVATOR P (flip S)', 2.0), flat_template(rud, 'RUDDER', 2.4)], *SHEET, title='S2')
    for nm, layers in (('S1_wing_hotwire_templates_spar_jig', s1), ('S2_tail_float_templates', s2)):
        W, H = SHEET
        assert layers_bounds_ok(W, H, layers)
        layers.append(('engrave', text_poly(f'Project Snoopy Rev A hybrid 1:60  {nm[:2]}  3 mm ply  kerf {a.kerf} melt {a.melt}', h=3.0, x=6, y=2.5)))
        base = os.path.join(a.out, f'snoopy_1to60_revA_hybrid_{nm}')
        write_svg(base + '.svg', W, H, layers, title=nm); write_dxf(base + '.dxf', layers)
        write_preview_png(base + '_preview.png', W, H, layers, title=nm + '  (red = cut, black = engrave)')
        rep['sheets'][nm] = dict(svg=base + '.svg', dxf=base + '.dxf', png=base + '_preview.png', n_cut=sum(1 for l, _ in layers if l == 'cut'))
    rep['notes'] = dict(wing_root_chord=cr, wing_tip_chord=ct, tip_LE_offset_mm=off, panel_span_mm=yt - yr,
                        tail_root_chord=ctr, tail_tip_chord=Tl['ct'], tail_sweep_offset_mm=math.tan(math.radians(45)) * (semi - y0t), tail_span_mm=semi - y0t)
    json.dump(rep, open(os.path.join(a.out, 'templates_report.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))

if __name__ == '__main__':
    main()
