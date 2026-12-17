"""Concept CAD for config B (laser-cut lite-ply formers + keel, Depron skin outline, balsa ribs, spars, floats).
Writes cad_out/*.step|stl and cad_out/cad_volumes.json (volumes/areas the mass model reads)."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, cadquery as cq
from shapely.geometry import Polygon, Point, box as sbox
import geomb as B
G = B.G
OUT = os.path.join(ROOT, 'cad_out'); os.makedirs(OUT, exist_ok=True)
V = cq.Vector
def wire3(pts):
    pts = [V(*p) for p in pts]
    return cq.Wire.makePolygon(pts + [pts[0]])
def resample(poly, n):
    ext = poly.exterior; L = ext.length
    return [ext.interpolate(L * i / n).coords[0] for i in range(n)]
def plate_yz(poly, x, t):
    """extrude a (y,z) shapely polygon (with holes) along +x from station x, thickness t."""
    f = cq.Face.makeFromWires(wire3([(x, y, z) for y, z in poly.exterior.coords[:-1]]),
                              [wire3([(x, y, z) for y, z in r.coords[:-1]]) for r in poly.interiors])
    return cq.Solid.extrudeLinear(f, V(t, 0, 0))
def plate_xz(poly, y, t):
    f = cq.Face.makeFromWires(wire3([(x, y, z) for x, z in poly.exterior.coords[:-1]]),
                              [wire3([(x, y, z) for x, z in r.coords[:-1]]) for r in poly.interiors])
    return cq.Solid.extrudeLinear(f, V(0, t, 0))
def plate_xy(poly, z, t):
    f = cq.Face.makeFromWires(wire3([(x, y, z) for x, y in poly.exterior.coords[:-1]]),
                              [wire3([(x, y, z) for x, y in r.coords[:-1]]) for r in poly.interiors])
    return cq.Solid.extrudeLinear(f, V(0, 0, t))
parts = {}; vols = {}
def add(group, name, solid):
    parts.setdefault(group, []).append(solid); vols.setdefault(group, 0.0); vols[group] += solid.Volume()

# ---------------- hull: formers (3 mm lite ply, inside 6 mm Depron) ----------------
T_PLY = 3.0
X_FORMERS = [150, 215, 280, 345, 420, 495, 537, 600, 665, 730, 800, 869, 935, 1000, 1060, 1110]
HEAVY = {150: 'EDF/nose-module bulkhead', 537: 'front wing saddle (spar)', 665: 'rear wing saddle', 869: 'step frame', 935: 'fin front post', 1000: 'fin rear post'}
former_meta = []
for x in X_FORMERS:
    outer = B.sec(x, inset=B.T_FOAM)
    band = 12.0 if x in HEAVY else 6.0
    inner = outer.buffer(-band, join_style=2)
    poly = outer.difference(inner) if not inner.is_empty else outer
    if x in HEAVY:                                   # heavy frames: keep a floor web + lightening
        web = outer.intersection(sbox(-60, -40, 60, outer.bounds[1] + 22)); poly = poly.union(web).buffer(0)
    if poly.geom_type == 'MultiPolygon': poly = max(poly.geoms, key=lambda g: g.area)
    s = plate_yz(poly, x - T_PLY / 2, T_PLY); add('formers', f'F{x}', s)
    former_meta.append(dict(x=x, area_mm2=poly.area, heavy=HEAVY.get(x, '')))
# keel: 3 mm lite ply, 14 mm tall strip following the keel line from the nose module to the tailcone
xs = np.linspace(150, 1120, 60)
zk = np.array([B.sec(x, inset=B.T_FOAM).bounds[1] for x in xs])
keel = Polygon([(x, z) for x, z in zip(xs, zk)] + [(x, z + 14.0) for x, z in zip(xs[::-1], zk[::-1])]).buffer(0)
add('keel', 'keel', plate_xz(keel, -T_PLY / 2, T_PLY))
# crutch longerons (4 x 4 mm balsa) at the chines / deck edge, as thin sweeps (straight segments)
for (yy, zz) in [(1, 'deck'), (-1, 'deck'), (1, 'chine'), (-1, 'chine')]:
    pts = []
    for x in np.linspace(160, 1100, 24):
        p = B.sec(x, inset=B.T_FOAM); b = p.bounds
        pts.append((x, yy * (b[3] * 0 + (b[2] - 4)), (b[3] - 6) if zz == 'deck' else (b[1] + 0.35 * (b[3] - b[1]))))
    for a, c in zip(pts[:-1], pts[1:]):
        L = math.dist(a, c); d = V(*c) - V(*a)
        add('longerons', 'L', cq.Solid.makeBox(4, 4, L, V(*a) - V(2, 2, 0), d.normalized()))
# foam skin outline: loft of the outer mould line from the nose module to the tail
X_SK = [150] + list(np.arange(180, 1140, 30)) + [1145]
ws = [wire3([(x, y, z) for y, z in resample(B.sec(x), 72)]) for x in X_SK]
skin = cq.Solid.makeLoft(ws, True)
skin_area = sum(f.Area() for f in skin.Faces()) - B.sec(150).area - B.sec(1145).area
parts['skin'] = [skin]
X_NO = [0.6, 10, 25, 45, 70, 100, 125, 150]
nose = cq.Solid.makeLoft([wire3([(x, y, z) for y, z in resample(B.sec(x), 72)]) for x in X_NO], True)
parts['printed_nose'] = [nose]
# hull wetted strip table (mass distribution along x): perimeter per x
strip = [dict(x=float(x), perim=float(B.sec(x).length), bottom_w=float(2 * G.hull_params(x, x > G.X_STEP)[0])) for x in np.arange(150, 1150, 10)]

# ---------------- wing: balsa ribs (1.6 mm), lite-ply root/tip ribs (3 mm), flat sheeted bottom ----------------
def rib_poly(c, xl, y, full=True):
    p = B.clarky(c)
    if not full:                                     # stop at the hinge spar (flap/aileron behind it)
        p = p.intersection(sbox(-1, -5, c - B.HINGE_C - 1.6, 60))
    # main spar hole (8.3 mm round) where the 8/6 tube runs, else a 3 x 8 mm spruce spar notch from the top
    xs_ = B.SPAR_XC * c; zl, zu = B.af_z(c, B.SPAR_XC)
    if abs(y) <= B.SPAR_Y_END: p = p.difference(Point(xs_, 0.5 * (zl + zu)).buffer(4.15, 24))
    else: p = p.difference(sbox(xs_ - 1.5, zu - 8, xs_ + 1.5, zu + 1))
    # lightening holes (keep >= 5 mm webs)
    for xc, r in ((0.50, 0.30), (0.68, 0.25)):
        zl, zu = B.af_z(c, xc); h = zu - zl
        if h * r > 3.0 and xc * c < c - B.HINGE_C - 8: p = p.difference(Point(xc * c, zl + 0.5 * h).buffer(r * h, 20))
    from shapely import affinity
    return affinity.translate(p, xl, 0)
rib_rows = []
YR = list(np.linspace(B.Y_ROOT, G.SEMI - 3, 11))
for s in (1, -1):
    for i, y in enumerate(YR):
        c = B.chord(y); xl = B.xle(y); t = 3.0 if i == 0 else (1.5 if i == len(YR) - 1 else 1.6)
        full = y < G.FLAP_Y[0]
        poly = rib_poly(c, xl, y, full)
        add('wing_ribs_ply' if t != 1.6 else 'wing_ribs_balsa', f'R{i}', plate_xz(poly, s * y - (t if s > 0 else 0) * 0 - t / 2, t))
        if s == 1: rib_rows.append(dict(name=f'WR{i}', station_mm=round(y, 1), chord_mm=round(c, 1), t=t, area_mm2=round(poly.area, 1)))
    # flat bottom sheet (1.6 mm balsa), planform from root to tip up to the hinge line
    ya, yb = B.Y_ROOT, G.SEMI
    pl = Polygon([(B.xle(ya), s * ya), (B.xle(yb), s * yb), (B.xle(yb) + B.chord(yb) - B.HINGE_C, s * yb), (B.xle(ya) + B.chord(ya) - B.HINGE_C, s * ya)])
    add('wing_bottom_sheet', 'BS', plate_xy(pl, -1.6, 1.6))
    # flaps + ailerons (3 mm balsa sheet, tapered in reality)
    for (y0, y1) in (G.FLAP_Y, G.AIL_Y):
        cs = Polygon([(B.xle(y0) + B.chord(y0) - B.HINGE_C, s * y0), (B.xle(y1) + B.chord(y1) - B.HINGE_C, s * y1), (B.xle(y1) + B.chord(y1), s * y1), (B.xle(y0) + B.chord(y0), s * y0)])
        add('wing_controls', 'CS', plate_xy(cs, 0.0, 3.0))
    # LE stick (6x6), hinge spar web (1.6 x 15), D-box top sheet outline not modelled as a solid (area in mass model)
    for (xc_f, w, h, zoff) in ((0.0, 6, 6, 3), ):
        a = V(B.xle(ya) - 2, s * ya, zoff); b_ = V(B.xle(yb) - 2, s * yb, zoff); d = b_ - a
        add('wing_sticks', 'LE', cq.Solid.makeCylinder(3.0, d.Length, a, d.normalized()))
    a = V(B.xle(ya) + B.chord(ya) - B.HINGE_C - 1.6, s * ya, 0); b_ = V(B.xle(yb) + B.chord(yb) - B.HINGE_C - 1.6, s * yb, 0); d = b_ - a
    add('wing_sticks', 'HS', cq.Solid.makeCylinder(0.9, d.Length, a + V(0, 0, 4), d.normalized()))
# 8/6 carbon spar tube (hardware, same as v6) for the renders
yS = B.SPAR_Y_END
for s in (1, -1):
    a = V(B.xle(0) + B.SPAR_XC * B.chord(0), 0, 19.6); b_ = V(B.xle(yS) + B.SPAR_XC * B.chord(yS), s * yS, 0.5 * sum(B.af_z(B.chord(yS), B.SPAR_XC)))
    d = b_ - a; parts.setdefault('carbon', []).append(cq.Solid.makeCylinder(4.0, d.Length, a, d.normalized()))

# ---------------- tailplane: balsa ribs on the v6 4/2 carbon spar, -2.5 deg ----------------
Tb = G.TAIL['b'] / 2
for s in (1, -1):
    for i, y in enumerate(np.linspace(18.0, Tb - 3, 8)):
        c = B.tail_c(y); p = B.naca10(c); t = 3.0 if i == 0 else 1.6
        p = p.intersection(sbox(-1, -30, 0.7 * c - 1, 30))           # elevator (30 %) is sheet balsa
        pts = [B.tail_xform(px, pz, s * y) for px, pz in p.exterior.coords[:-1]]
        f = cq.Face.makeFromWires(wire3(pts)); add('tail_ribs', f'T{i}', cq.Solid.extrudeLinear(f, V(0, t, 0)).translate(V(0, -t / 2, 0)))
    ys = np.linspace(18.0, Tb, 2)
    el = [B.tail_xform(0.7 * B.tail_c(y), 0, s * y) for y in ys] + [B.tail_xform(B.tail_c(y), 0, s * y) for y in ys[::-1]]
    el2 = Polygon([(p[0], p[1]) for p in el])
    add('tail_elev', 'E', plate_xy(el2, G.TAIL['z'] - 1.5, 3.0))
    le = [B.tail_xform(0, 0, s * 18.0), B.tail_xform(0, 0, s * Tb)]; d = V(*le[1]) - V(*le[0])
    add('tail_sticks', 'TLE', cq.Solid.makeCylinder(2.0, d.Length, V(*le[0]), d.normalized()))
# ---------------- fin: lite-ply posts + balsa ribs (sheeted), rudder sheet ----------------
F = G.FIN
for i, z in enumerate(np.linspace(F['z_root'], F['z_top'] - 2, 6)):
    xl_, c = B.fin_at(z); p = B.naca10(c).intersection(sbox(-1, -30, 0.7 * c - 1, 30))
    from shapely import affinity
    p = affinity.translate(p, xl_, 0)
    add('fin_ribs', f'FR{i}', plate_xy(Polygon([(x, y) for x, y in p.exterior.coords]), z, 1.6))
for xc, w in ((0.25, 14), (0.68, 12)):                               # front post (spar) + rear post (hinge), lite ply 3 mm
    pts = []
    for z in (F['z_root'] - 30, F['z_top']):
        xl_, c = B.fin_at(min(max(z, F['z_root']), F['z_top'])); pts.append((xl_ + xc * c, z))
    post = Polygon([(pts[0][0] - w / 2, pts[0][1]), (pts[1][0] - w / 2, pts[1][1]), (pts[1][0] + w / 2, pts[1][1]), (pts[0][0] + w / 2, pts[0][1])])
    add('fin_posts', 'FP', plate_xz(post, -1.5, 3.0))
z0, z1 = F['z_root'], F['z_top']
(xa, ca), (xb, cb) = B.fin_at(z0), B.fin_at(z1)
rud = Polygon([(xa + 0.7 * ca, z0), (xb + 0.7 * cb, z1), (xb + cb, z1), (xa + ca, z0)])
add('rudder', 'RUD', plate_xz(rud, -1.5, 3.0))
# ---------------- floats: XPS core outline (glass skin), printed nose tips ----------------
FL = G.FLT
for s in (1, -1):
    yc = s * (G.SEMI + FL['w'] / 2)
    prof = Polygon([(FL['x0'], 0), (FL['x0'] + 25, FL['zb']), (FL['xs'], FL['zb']), (FL['xs'] + 3, FL['zb'] + 6), (FL['x1'], 2), (FL['x1'], FL['zt'] - 6), (FL['x0'] + 60, FL['zt']), (FL['x0'] + 15, FL['zt'] - 6)])
    s_ = plate_xz(prof, yc - FL['w'] / 2, FL['w']); add('floats_xps', 'FLT', s_)

# ---------------- export ----------------
summary = {}
for g, lst in parts.items():
    comp = cq.Compound.makeCompound(lst)
    cq.exporters.export(cq.Workplane().add(comp), os.path.join(OUT, f'{g}.stl'), tolerance=0.3, angularTolerance=0.3)
    summary[g] = dict(n=len(lst), volume_cm3=round(sum(s.Volume() for s in lst) / 1e3, 2))
asm = cq.Assembly()
for g, lst in parts.items(): asm.add(cq.Compound.makeCompound(lst), name=g)
asm.save(os.path.join(OUT, 'snoopy_1to40_woodfoam_configB_concept.step'))
out = dict(volumes_cm3={g: round(v / 1e3, 3) for g, v in vols.items()}, groups=summary, skin_area_m2=skin_area / 1e6,
           skin_volume_cm3=skin.Volume() / 1e3, formers=former_meta, ribs=rib_rows, hull_strips=strip, x_formers=X_FORMERS)
json.dump(out, open(os.path.join(OUT, 'cad_volumes.json'), 'w'), indent=1)
for g, v in summary.items(): print(g, v)
print('skin area m2', skin_area / 1e6)
