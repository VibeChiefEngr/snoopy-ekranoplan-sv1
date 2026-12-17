"""Shared geometry + 2D output helpers for the Orlyonok 1:30 airframe (all mm)."""
import sys, os, math
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box, Point, LineString
from shapely import affinity
from shapely.ops import unary_union
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../analysis/ge-vlm'))
from geometry import a90_dims  # noqa: E402

D = {k: float(v) * (1000 if k not in ('AR', 'Vh', 'S', 'St') else 1) for k, v in a90_dims().items()}
D['S_mm2'] = D['S'] * 1e6
SPAN = D['b']; CR = D['cr']; CT = D['ct']; SEMI = SPAN / 2
LE_SWEEP = 15.0
TAN_LE = math.tan(math.radians(LE_SWEEP))

# ---------------- materials / stock (mm) ----------------
IN = 25.4
T_RIB = 3 / 32 * IN          # 2.38 balsa ribs
T_PLY = 3.0                  # lite ply joint/tip ribs
T_SHEET = 1 / 16 * IN        # 1.59 D-box sheet, cap strips, TE sheets
CAP = 1 / 4 * IN             # 6.35 sq spruce/basswood spar caps
RS_W, RS_H = 1 / 8 * IN, 3 / 8 * IN   # rear spar 3.2 x 9.5 basswood, slotted from bottom
X_SPAR = 0.28                # main spar (caps + tube) x/c
X_RSPAR = 0.66               # rear spar x/c
X_HINGE = 0.75               # flap/aileron hinge x/c
X_NOSE = 9.5                 # rib nose cut (3/8" LE stock glued in front, sanded)
TE_SHEET_W = 1.0 * IN        # top+bottom TE sheets 1/16 x 1"
TUBE_OD = 10.0               # carbon sleeve 10x8; joiner rod/tube 8 mm OD
PIN_D = 4.0                  # carbon anti-rotation pin
M3_CLR = 3.3
THICK = 0.14                 # airfoil t/c

# ---------------- airfoil: flat-bottom Clark Y, 14 % ----------------
def _clarky14():
    import aerosandbox as asb
    c = asb.Airfoil('clarky').coordinates.copy()
    i = int(np.argmin(c[:, 0]))
    up, lo = c[:i + 1][::-1], c[i:]
    # rebase so the aft lower surface (x>=0.3) is the flat datum y=0
    m = lo[:, 0] >= 0.3
    k, b0 = np.polyfit(lo[m, 0], lo[m, 1], 1)
    ang = -math.atan(k)
    R = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    up, lo = up @ R.T, lo @ R.T
    y0 = np.median(lo[lo[:, 0] > 0.4, 1])
    up[:, 1] -= y0; lo[:, 1] -= y0
    x0, x1 = min(up[:, 0].min(), lo[:, 0].min()), max(up[:, 0].max(), lo[:, 0].max())
    for a in (up, lo):
        a[:, 0] = (a[:, 0] - x0) / (x1 - x0)
    lo[:, 1] = np.minimum(lo[:, 1], np.interp(lo[:, 0], up[:, 0], up[:, 1]))
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 161)))
    yu = np.interp(xs, up[:, 0], up[:, 1]); yl = np.interp(xs, lo[:, 0], lo[:, 1])
    yl = np.where(xs > 0.3, np.maximum(yl, 0.0), yl)
    yl[xs > 0.3] = 0.0
    t = (yu - yl).max()
    s = THICK / t
    return xs, yu * s, yl * s, t

AF_X, AF_YU, AF_YL, AF_T_ORIG = _clarky14()

def naca00(t, n=121):
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    yt = 5 * t * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs**2 + 0.2843 * xs**3 - 0.1036 * xs**4)
    yt[-1] = 0
    return xs, yt, -yt

def airfoil_poly(chord, kind='clarky14'):
    if kind == 'clarky14':
        x, yu, yl = AF_X, AF_YU, AF_YL
    else:  # 'naca0009' etc
        x, yu, yl = naca00(int(kind[-2:]) / 100.0)
        yu, yl = yu + (-yl).max(), yl + (-yl).max()   # sit on z=0 like a building board
    pts = [(xi * chord, yi * chord) for xi, yi in zip(x, yu)]
    pts += [(xi * chord, yi * chord) for xi, yi in zip(x[::-1], yl[::-1])]
    return Polygon(pts).buffer(0)

def zrange(poly, x):
    seg = poly.intersection(LineString([(x, -1e3), (x, 1e3)]))
    if seg.is_empty:
        return None
    ys = [c[1] for g in getattr(seg, 'geoms', [seg]) for c in g.coords]
    return min(ys), max(ys)

# ---------------- planform ----------------
def chord_at(y):
    return CR + (CT - CR) * abs(y) / SEMI

def xle_at(y):
    return TAN_LE * abs(y)

def sweep_at(xc):
    """plan sweep (deg) of the constant-x/c line."""
    return math.degrees(math.atan(TAN_LE + (CT - CR) * xc / SEMI))

# ---------------- rib maker ----------------
def make_rib(chord, kind='clarky14', inset=T_SHEET, cap=CAP, x_spar=X_SPAR, x_rspar=X_RSPAR, x_hinge=X_HINGE, nose=X_NOSE, caps=True, rear_spar=True,
             tube=False, joint_holes=False, float_holes=False, split_hinge=False,
             lighten=True, min_web=5.0, te_sheet=True, dbox=True, min_hole=10.0, split_at=None, label=None, label_h=3.0):
    """Return dict(parts=[(name, Polygon)], engraves=[(Polygon)], info)."""
    af = airfoil_poly(chord, kind)
    xs_ = x_spar * chord
    x_dbox = xs_ + cap / 2            # D-box sheet ends on the aft face of the spar cap
    xa = chord - TE_SHEET_W            # TE sheets start here
    ins = af.buffer(-inset, join_style=1) if inset > 0 else af
    bands = [ins.intersection(box(nose, -1e3, x_dbox, 1e3)) if dbox else af.intersection(box(nose, -1e3, x_dbox, 1e3)),
             af.intersection(box(x_dbox, -1e3, xa, 1e3)),
             (ins if te_sheet else af).intersection(box(xa, -1e3, chord + 1, 1e3))]
    rib = unary_union(bands)
    xend = xa
    for x in np.linspace(xa, chord, 300):
        zr = zrange(rib, x)
        if zr and zr[1] - zr[0] >= 2.5:
            xend = x
    rib = rib.intersection(box(-1e3, -1e3, xend, 1e3))
    if rib.geom_type == 'MultiPolygon':
        rib = max(rib.geoms, key=lambda g: g.area)
    feats = []   # keep-out features (for lightening/label placement)
    info = dict(chord=chord, x_end=xend)
    zb, zt = zrange(rib, xs_)
    info['spar_depth'] = zt - zb
    if caps:
        n1 = box(xs_ - cap / 2, zt - cap, xs_ + cap / 2, 1e3)
        n2 = box(xs_ - cap / 2, -1e3, xs_ + cap / 2, zb + cap)
        rib = rib.difference(n1).difference(n2)
        feats += [n1, n2]
    zm = 0.5 * (zb + zt)
    if tube:
        lam = sweep_at(x_spar)
        e = affinity.scale(Point(0, 0).buffer(TUBE_OD / 2, 64), 1 / math.cos(math.radians(lam)), 1)
        e = affinity.translate(e, xs_, zm)
        clr = (zt - cap) - (zm + TUBE_OD / 2)
        info['tube_clear'] = clr
        rib = rib.difference(e); feats.append(e)
    if rear_spar:
        xr = x_rspar * chord
        zbr, _ = zrange(rib, xr)
        s = box(xr - RS_W / 2, -1e3, xr + RS_W / 2, zbr + RS_H)
        rib = rib.difference(s); feats.append(s)
    if joint_holes:
        for xc, d in ((0.45, M3_CLR), (0.56, PIN_D + 0.1), (0.60, M3_CLR)):
            zr = zrange(rib, xc * chord)
            h = Point(xc * chord, 0.5 * sum(zr)).buffer(d / 2, 32)
            rib = rib.difference(h); feats.append(h)
    if float_holes:
        for xc in (0.40, 0.58):
            zr = zrange(rib, xc * chord)
            h = Point(xc * chord, zr[0] + 6).buffer(M3_CLR / 2, 32)
            rib = rib.difference(h); feats.append(h)
    if split_at is not None:
        xsp = split_at * chord
        feats.append(box(xsp - 3, -1e3, xsp + 11, 1e3))
    hinge_cut = None
    if split_hinge:
        xh = x_hinge * chord
        hinge_cut = box(xh - RS_W, -1e3, xh + RS_W, 1e3)  # 1/8" false spar + 1/8" surface LE sheet
        feats.append(hinge_cut)
    # lightening holes
    holes = []
    if lighten:
        solid = rib if hinge_cut is None else rib.difference(hinge_cut)
        keep = unary_union(feats).buffer(min_web) if feats else Polygon()
        allowed = solid.buffer(-min_web).difference(keep)
        if label:
            pass
        x = nose + 10
        while x < chord - 20:
            zr = zrange(rib, x)
            if zr is None:
                x += 1; continue
            hgt = zr[1] - zr[0]
            d = min(0.62 * hgt, 45.0)
            placed = False
            if d >= min_hole:
                for dd in (d, 0.85 * d, 0.7 * d):
                    if dd < min_hole:
                        break
                    c = Point(x + dd / 2, 0.5 * sum(zrange(rib, x + dd / 2) or zr)).buffer(dd / 2, 48)
                    if c.within(allowed) and all(c.distance(h) >= min_web for h in holes):
                        holes.append(c); placed = True; x += dd + min_web; break
            if not placed:
                x += 1.0
        for h in holes:
            rib = rib.difference(h)
    parts = []
    if split_hinge:
        xh = x_hinge * chord
        front = rib.intersection(box(-1e3, -1e3, xh - RS_W, 1e3))
        aft = rib.intersection(box(xh + RS_W, -1e3, 1e4, 1e3))
        parts = [('F', front), ('A', aft)]
    elif split_at is not None:
        xsp = split_at * chord
        zr = zrange(rib, xsp); zc = 0.5 * sum(zr)
        tab = Polygon([(xsp - 0.01, zc - 3), (xsp + 6, zc - 4.5), (xsp + 6, zc + 4.5), (xsp - 0.01, zc + 3)])
        front = unary_union([rib.intersection(box(-1e3, -1e3, xsp, 1e3)), rib.intersection(tab)])
        aft = rib.intersection(box(xsp, -1e3, 1e4, 1e3)).difference(tab)
        parts = [('a', front), ('b', aft)]
    else:
        parts = [('', rib)]
    # labels
    engr = []
    if label:
        for nm, p in parts:
            txt = label + (('-' + nm) if nm else '')
            g = place_text(p, txt, label_h)
            if g is not None:
                engr.append(g)
    info['holes'] = len(holes)
    return dict(parts=parts, engraves=engr, info=info, outline=af)

# ---------------- text -> polygons ----------------
_FONT = None
def text_poly(s, h=3.0, x=0, y=0, angle=0, anchor='ll'):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    global _FONT
    if _FONT is None:
        _FONT = FontProperties(family='DejaVu Sans', weight='bold')
    tp = TextPath((0, 0), s, size=1.0, prop=_FONT)
    polys = [Polygon(p) for p in tp.to_polygons() if len(p) >= 3]
    g = Polygon()
    for p in polys:
        g = g.symmetric_difference(p.buffer(0))
    # scale so cap height ~ h  (DejaVu cap height ~0.73 em)
    g = affinity.scale(g, h / 0.73, h / 0.73, origin=(0, 0))
    minx, miny, maxx, maxy = g.bounds
    if anchor == 'c':
        g = affinity.translate(g, -(minx + maxx) / 2, -(miny + maxy) / 2)
    else:
        g = affinity.translate(g, -minx, -miny)
    if angle:
        g = affinity.rotate(g, angle, origin=(0, 0))
    return affinity.translate(g, x, y)

def place_text(poly, s, h=3.0, margin=1.2):
    """Find a spot inside poly (with holes) where text fits; try smaller sizes."""
    for hh in (h, h * 0.8, h * 0.65):
        t = text_poly(s, hh, anchor='c')
        allowed = poly.buffer(-margin)
        if allowed.is_empty:
            continue
        minx, miny, maxx, maxy = poly.bounds
        best = None
        for x in np.arange(minx, maxx, 1.5):
            zr = zrange(poly, x)
            if not zr:
                continue
            for z in np.linspace(zr[0], zr[1], 9):
                tt = affinity.translate(t, x, z)
                if tt.within(allowed):
                    best = tt; break
            if best is not None:
                break
        if best is not None:
            return best
    return None

# ---------------- nesting (bottom-left fill, rotations 0/180 to keep grain along chord) ----------------
def nest(items, W, H, gap=2.0, margin=3.0, step=3.0, rots=(0, 180, 'f0', 'f180')):
    """items: list of dict(name, geoms=[(layer, geom)]) ; returns sheets: list of list of placed items."""
    from shapely.prepared import prep
    sheets = []
    def orient(gg, r):
        if isinstance(r, str):
            gg = affinity.scale(gg, 1, -1, origin=(0, 0)); r = int(r[1:])
        return affinity.rotate(gg, r, origin=(0, 0))
    def outer(it, r):
        g = unary_union([gg for l, gg in it['geoms'] if l == 'cut'])
        g = Polygon(g.exterior) if g.geom_type == 'Polygon' else unary_union([Polygon(q.exterior) for q in g.geoms])
        return orient(g, r)
    order = sorted(items, key=lambda it: -outer(it, 0).area)
    for it in order:
        done = False
        for sh in sheets + [None]:
            if sh is None:
                sh = dict(placed=[], occ=Polygon()); sheets.append(sh)
            best = None
            for r in rots:
                g = outer(it, r)
                minx, miny, maxx, maxy = g.bounds
                w, h = maxx - minx, maxy - miny
                if w > W - 2 * margin + 1e-6 or h > H - 2 * margin + 1e-6:
                    continue
                gb = g.buffer(gap / 2)
                occ = prep(sh['occ']) if not sh['occ'].is_empty else None
                for yy in np.arange(margin, H - margin - h + 1e-6, 1.0):
                    found = None
                    for xx in np.arange(margin, W - margin - w + 1e-6, step):
                        cand = affinity.translate(gb, xx - minx, yy - miny)
                        if occ is None or not occ.intersects(cand):
                            found = xx; break
                    if found is not None:
                        if best is None or (yy, found) < (best[0], best[1]) and True:
                            best = (yy, found, r, minx, miny)
                        break
            if best is not None:
                yy, xx, r, minx, miny = best
                tf = lambda gg: affinity.translate(orient(gg, r), xx - minx, yy - miny)
                def tfe(l, gg):
                    g2 = tf(gg)
                    if l == 'engrave' and isinstance(r, str):   # keep labels readable on flipped parts
                        g2 = affinity.scale(g2, 1, -1, origin=g2.centroid)
                    return g2
                placed = dict(name=it['name'], geoms=[(l, tfe(l, gg)) for l, gg in it['geoms']])
                sh['placed'].append(placed)
                sh['occ'] = unary_union([sh['occ'], affinity.translate(outer(it, r), xx - minx, yy - miny).buffer(gap / 2)])
                done = True
                break
            elif not sh['placed']:
                raise ValueError(f"{it['name']} does not fit sheet {W}x{H}")
        assert done
    return sheets

# ---------------- writers ----------------
def _rings(g):
    for p in getattr(g, 'geoms', [g]):
        if p.is_empty or p.geom_type != 'Polygon':
            continue
        yield list(p.exterior.coords)
        for r in p.interiors:
            yield list(r.coords)

def write_svg(path, W, H, layers, title=''):
    """layers: list of (layer, geom). y flipped so +z is up on screen. Units mm, 1:1."""
    out = [f'<?xml version="1.0" encoding="UTF-8"?>',
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.3f}mm" height="{H:.3f}mm" viewBox="0 0 {W:.3f} {H:.3f}">',
           f'<title>{title}</title>',
           f'<!-- 1 user unit = 1 mm. RED hairline (#FF0000) = CUT. BLACK fill (#000000) = ENGRAVE (fill/scan). -->']
    def path_d(g):
        d = []
        for ring in _rings(g):
            d.append('M' + ' L'.join(f'{x:.3f},{H - y:.3f}' for x, y in ring) + ' Z')
        return ' '.join(d)
    cut = [g for l, g in layers if l == 'cut']
    lines = [g for l, g in layers if l == 'cutline']
    eng = [g for l, g in layers if l == 'engrave']
    out.append('<g id="ENGRAVE" fill="#000000" stroke="none" fill-rule="evenodd">')
    for g in eng:
        out.append(f'<path d="{path_d(g)}"/>')
    out.append('</g>')
    out.append('<g id="CUT" fill="none" stroke="#FF0000" stroke-width="0.05">')
    for g in cut:
        for ring in _rings(g):
            out.append('<path d="M' + ' L'.join(f'{x:.3f},{H - y:.3f}' for x, y in ring) + ' Z"/>')
    for g in lines:
        out.append('<path d="M' + ' L'.join(f'{x:.3f},{H - y:.3f}' for x, y in g.coords) + '"/>')
    out.append('</g></svg>')
    open(path, 'w').write('\n'.join(out))

def write_dxf(path, layers):
    import ezdxf
    doc = ezdxf.new('R2010'); doc.units = ezdxf.units.MM
    doc.header['$INSUNITS'] = 4
    doc.layers.add('CUT', color=1); doc.layers.add('ENGRAVE', color=7)
    msp = doc.modelspace()
    for l, g in layers:
        if l == 'cutline':
            msp.add_lwpolyline(list(g.coords), dxfattribs={'layer': 'CUT'}); continue
        for ring in _rings(g):
            msp.add_lwpolyline([(x, y) for x, y in ring[:-1]], close=True,
                               dxfattribs={'layer': 'CUT' if l == 'cut' else 'ENGRAVE'})
    doc.saveas(path)

def sheet_layers(sheet):
    return [lg for it in sheet['placed'] for lg in it['geoms']]
