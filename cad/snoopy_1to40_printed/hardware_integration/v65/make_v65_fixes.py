"""v6.5 structural fixes, built as boolean additions on copies of the v6.4 STEPs (v6.4 files untouched).
usage: make_v65_fixes.py [part ...]   parts: T0b T0c H2 H4a W1 TOF SLEEVE   (default all)
writes v65/<name>_v65.step/.brep and v65/v65_parts.json (vol, centroid, bbox, valid, note)"""
import os, sys, json, math
import numpy as np, cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); OUT = os.path.join(HI, 'v65')
HULL = os.path.join(HI, '..', 'shop_next', 'hull_v6_parts')
JP = os.path.join(OUT, 'v65_parts.json'); META = json.load(open(JP)) if os.path.exists(JP) else {}
V = cq.Vector
ARGS = sys.argv[1:] or ['T0b', 'T0c', 'H2', 'H4a', 'W1', 'TOF', 'SLEEVE']
VARIANT = os.environ.get('VARIANT', '')
def imp(p): return cq.importers.importStep(p).val()
def box(x0, x1, y0, y1, z0, z1): return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def cyl(p0, p1, r):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0; L = np.linalg.norm(d)
    return cq.Solid.makeCylinder(r, L, V(*p0), V(*(d / L)))
def clean(s0):
    try:
        s = s0.clean()
        if not s.isValid(): s = s0
    except Exception: s = s0
    if isinstance(s, cq.Compound) and len(s.Solids()) == 1: s = s.Solids()[0]
    return s
def save(nm, sh, material, rho, note, up, src):
    sh = clean(sh)
    cq.exporters.export(sh, f'{OUT}/{nm}.step'); sh.exportBrep(f'{OUT}/{nm}.brep')
    c = sh.Center(); v = sh.Volume() / 1000; bb = sh.BoundingBox()
    META[nm] = dict(material=material, rho=rho, up=up, vol_cm3=round(v, 3), mass_g=round(v * rho, 2), centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)],
                    bbox=[round(q, 2) for q in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], n_solids=len(sh.Solids()), valid=sh.isValid(), source=src, note=note)
    M2 = json.load(open(JP)) if os.path.exists(JP) else {}; M2[nm] = META[nm]; json.dump(M2, open(JP, 'w'), indent=1)
    print(nm, META[nm], flush=True)
    return sh
def sec_segments(shape, axis, val, n=40):
    o = [0, 0, 0]; o[axis] = val; d = [0, 0, 0]; d[axis] = 1
    s = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*o), gp_Dir(*d))); s.Build()
    return [np.array([e.positionAt(t).toTuple() for t in np.linspace(0, 1, n)]) for e in cq.Shape.cast(s.Shape()).Edges()]
def sec_polys(shape, axis, val, ij):
    """closed loops of a planar section as shapely polygons in the (ij) coordinates"""
    import shapely
    lines = [LineString(np.round(s[:, ij], 3)) for s in sec_segments(shape, axis, val)]
    u = shapely.set_precision(unary_union(lines), 0.002)
    return list(polygonize(u))
def prism_xy(poly, z0, z1):   # shapely polygon (x,y) -> solid
    pts = list(poly.exterior.coords)[:-1]
    w = cq.Workplane('XY', origin=(0, 0, z0)).polyline(pts).close().extrude(z1 - z0).val()
    for h in poly.interiors: w = w.cut(cq.Workplane('XY', origin=(0, 0, z0 - 0.1)).polyline(list(h.coords)[:-1]).close().extrude(z1 - z0 + 0.2).val())
    return w
def prism_xz(pts, y0, y1):     # polygon in (x,z), extruded y0..y1
    w = cq.Workplane('XZ', origin=(0, y1, 0)).polyline(pts).close().extrude(y1 - y0).val()   # XZ normal is -y
    return w

# ---------------------------------------------------------------- T0b stub pylon: bosses + top fillet (flare) + 2 walls
if 'T0b' in ARGS:
    T = imp(f'{HI}/v6_parts/T0b_stub_pylon_v6.step'); orig_v = T.Volume()
    W2 = float(os.environ.get('T0B_WALL', 1.0))       # +2 walls = +1.0 mm inward
    RF = float(os.environ.get('T0B_FILLET', 3.0))
    add = []
    # 1.5 mm bosses (radial, added outside the existing boss) at the base screw holes
    add.append(cyl((1088.5, 0, 262.0), (1088.5, 0, 271.5), 3.4 + 1.5))           # P4 pivot socket, existing boss r3.4
    add.append(cyl((1166.8, 0, 262.0), (1166.8, 0, 268.0), 4.5 + 1.5))           # P3 screw boss, existing r4.5 (head seat stays at z 268)
    wa = np.array([0.73, 0, -0.69]); wa /= np.linalg.norm(wa); wp = np.array([1093.5, 0, 295.6])
    ring = cyl(wp - 60 * wa, wp + 60 * wa, 3.5 + 1.5).intersect(box(1100, 1150, -10, 10, 262.0, 266.0)); add.append(ring)   # wire-hole ring at the base
    # +2 walls: thicken the pylon cavity walls inward over the top 10 mm (z 283.6-293.6), and the lower fairing skin (z 263-276) if asked
    zones = [(283.6, 293.6)] + ([(263.2, 276.0)] if os.environ.get('T0B_FAIR', '0') == '1' else [])
    DZ = 2.0
    def cavities(z):
        polys = sec_polys(T, 2, z, [0, 1])
        fill = [Polygon(p.exterior) for p in polys]
        depth = [sum(1 for j, f in enumerate(fill) if j != i and f.area > fill[i].area and f.contains(polys[i].representative_point())) for i in range(len(polys))]
        return unary_union([Polygon(p.exterior) for p, dd in zip(polys, depth) if dd % 2 == 1 and p.area >= 30])
    for za, zb in zones:
        for z0 in np.arange(za, zb - 1e-6, DZ):
            z1 = min(z0 + DZ, zb)
            cv = cavities(z0 + 0.05).intersection(cavities(z1 - 0.05))
            band = cv.difference(cv.buffer(-W2, join_style=2)).buffer(0.05, join_style=2).simplify(0.03)
            for g in getattr(band, 'geoms', [band]):
                if g.area > 0.5: add.append(prism_xy(g, z0 - 0.03, z1 + 0.03))
    # concave fillet (flare) at the nacelle junction: offset the pylon outline outward by r - sqrt(r^2 - dz^2) toward the top face z 293.6
    ZT = 293.6; wires = []
    for k, th in enumerate(np.linspace(0, math.pi / 2, 7)):
        z = ZT - RF + RF * math.sin(th) if k < 6 else ZT
        zs = min(z, ZT - 0.05); off = RF - RF * math.cos(th)
        polys = sec_polys(T, 2, zs, [0, 1]); outer = max(polys, key=lambda p: p.area)
        o = Polygon(outer.exterior).buffer(off, join_style=1).simplify(0.1)
        ring = LineString(list(o.exterior.coords)); n = 120
        pts = [ring.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n, endpoint=False)]
        wires.append(cq.Wire.assembleEdges([cq.Edge.makeSpline([V(x, y, z) for x, y in pts], periodic=True)]))
    try:
        flare = cq.Solid.makeLoft(wires, False)
    except Exception as e:
        print('loft failed', e); flare = None
    if flare is not None and flare.isValid(): add.append(flare)
    elif flare is not None: print('flare invalid -> stepped slabs'); 
    import time; t0 = time.time()
    S = T.fuse(*add, glue=False)
    print('fused', len(add), 'tools in', round(time.time() - t0), 's valid', S.isValid(), flush=True)
    if not S.isValid(): S = S.fix(); print('fixed ->', S.isValid())
    # re-cut every hole that the additions could have filled
    cuts = [cyl((1088.5, 0, 261.0), (1088.5, 0, 270.5), 2.2), cyl((1166.8, 0, 261.0), (1166.8, 0, 268.05), 1.7),
            cyl((1166.8, 0, 268.0), (1166.8, 0, 281.0), 3.0),
            cyl(wp - 60 * wa, wp + 60 * wa, 3.5).intersect(box(1080, 1150, -10, 10, 261, 263.05)),
            cyl(wp - 60 * wa, wp + 60 * wa, 3.5).intersect(box(1080, 1150, -10, 10, 283.0, 294)),
            cyl((1073.5, 0, 283.0), (1073.5, 0, 294.0), 2.2), cyl((1116.5, 0, 283.0), (1116.5, 0, 294.0), 1.7)]
    S = S.cut(*cuts)
    S = S.intersect(box(1000, 1300, -40, 40, 262.0, ZT))
    if not S.isValid(): S = S.fix(); print('fixed2 ->', S.isValid())     # nothing below the fin mating face or above the nacelle face
    save('T0b_stub_pylon_v65', S, 'LWPLA', 0.62, f'v6.5: base-hole bosses +1.5 mm (P4 r4.9, P3 r6.0, wire-hole ring), {RF:g} mm concave flare at the nacelle face, +{W2:g} mm (2 walls) inward over the top 10 mm' + (' and the lower fairing' if len(zones) > 1 else '') + f'; dV {(S.Volume()-orig_v)/1000:+.2f} cm3', [0, 0, 1], 'v6_parts/T0b_stub_pylon_v6.step')

# ---------------------------------------------------------------- T0c nacelle: +2 walls on the bottom skin over the pylon footprint
if 'T0c' in ARGS:
    N = imp(f'{HI}/v6_parts/T0c_nacelle_cr2805_v6.step'); orig_v = N.Volume()
    W2 = float(os.environ.get('T0C_WALL', 1.0))
    S = N.fuse(box(1050.0, 1140.0, -12.0, 12.0, 294.4, 294.6 + W2))
    for c in (cyl((1073.5, 0, 293.0), (1073.5, 0, 302.1), 2.2), cyl((1116.5, 0, 293.0), (1116.5, 0, 300.1), 1.7), cyl((1093.5, 0, 293.0), (1093.5, 0, 296.0), 3.5)):
        S = S.cut(c)
    save('T0c_nacelle_cr2805_v65', S, 'LWPLA', 0.62, f'v6.5: bottom skin +{W2:g} mm (2 walls) inside over x 1050-1140, y +-12 (pylon footprint + flare); pin bores and wire hole re-cut; dV {(S.Volume()-orig_v)/1000:+.2f} cm3', [1, 0, 0], 'v6_parts/T0c_nacelle_cr2805_v6.step')

# ---------------------------------------------------------------- H2: 2 x 4 keel stringer (+ optional mid-bay floor frame)
if 'H2' in ARGS:
    H = imp(f'{HULL}/H2_battery_avionics_bay.step'); orig_v = H.Volume()
    SW, SH = float(os.environ.get('H2_SW', 2.0)), float(os.environ.get('H2_SH', 4.0))
    segs = sec_segments(H, 1, 0.0, 80); P = np.vstack([s for s in segs if s[:, 2].max() < 5])
    xs = np.arange(252.0, 456.01, 2.0); zin = []
    for x in xs:
        m = np.abs(P[:, 0] - x) < 1.2
        zin.append(P[m, 2].max())
    zin = np.array(zin); x0, x1 = 252.5, 455.5
    top = [(x, z + SH) for x, z in zip(xs, zin) if x0 <= x <= x1]; bot = [(x, z - 0.3) for x, z in zip(xs, zin) if x0 <= x <= x1]
    top = [(x0, np.interp(x0, xs, zin) + SH)] + top + [(x1, np.interp(x1, xs, zin) + SH)]
    bot = [(x0, np.interp(x0, xs, zin) - 0.3)] + bot + [(x1, np.interp(x1, xs, zin) - 0.3)]
    pts = bot + top[::-1]
    st = prism_xz(pts, -SW / 2, SW / 2)
    S = H.fuse(st); note = f'v6.5: keel stringer {SW:g} wide x {SH:g} tall above the inner keel line, x {x0}-{x1}, bonded/printed in'
    if os.environ.get('H2_FRAME', '0') == '1':      # floor frame at mid-bay: 1.6 thick, 6 mm deep normal to the V, chine to chine, stays below the tray (z 22)
        XF = float(os.environ.get('H2_XF', 354.0)); D = 6.0; th = math.radians(34.7)
        segs2 = sec_segments(H, 0, XF, 80); Q = np.vstack([s for s in segs2 if s[:, 2].max() < 35])
        ys = np.arange(-44.0, 44.01, 1.0); zi = []
        for y in ys:
            m = np.abs(Q[:, 1] - y) < 0.6
            zi.append(Q[m, 2].max() if m.any() else np.nan)
        zi = np.array(zi); ok = ~np.isnan(zi) & (zi < 26)
        ys, zi = ys[ok], zi[ok]
        top = [(y, z + D / math.cos(th)) for y, z in zip(ys, zi)]; bot = [(y, z - 0.3) for y, z in zip(ys, zi)]
        pts = bot + top[::-1]
        fr = cq.Workplane('YZ', origin=(XF - 0.8, 0, 0)).polyline(pts).close().extrude(1.6).val()
        fr = fr.intersect(box(XF - 1, XF + 1, -60, 60, -20, 21.0))
        S = S.fuse(fr); note += f' + mid-bay floor frame x {XF:g} (1.6 thick, {D:g} deep, top <= z 21, under the tray)'
    save('H2_battery_avionics_bay_v65', S, 'LWPLA', 0.62, note + f'; dV {(S.Volume()-orig_v)/1000:+.2f} cm3', [1, 0, 0], 'shop_next/hull_v6_parts/H2_battery_avionics_bay.step')

# ---------------------------------------------------------------- H4a: one fore-aft rib under each wing-root stub floor
if 'H4a' in ARGS:
    H = imp(f'{HULL}/H4a_servo_bay.step'); orig_v = H.Volume()
    YR, TR = float(os.environ.get('H4A_Y', 38.5)), float(os.environ.get('H4A_T', 1.2))
    S = H
    for sg in (1, -1):
        y = sg * YR
        segs = sec_segments(H, 1, y, 60)
        # sloped wing-root top skin underside and the shelf underside, sampled in x
        xs = np.arange(690.5, 752, 0.5); ztop = []
        for x in xs:
            pts = np.vstack([s[np.abs(s[:, 0] - x) < 0.3] for s in segs if len(s)])
            pts = pts[(pts[:, 2] > 1.25) & (pts[:, 2] < 14)]
            # remove the teardrop sleeve (x 711-723, z 2-10)
            pts = pts[~((pts[:, 0] > 710.5) & (pts[:, 0] < 723.5) & (pts[:, 2] < 9.5))]
            ztop.append(pts[:, 2].min() if len(pts) else np.nan)
        ztop = np.array(ztop); ok = ~np.isnan(ztop) & (ztop > 1.6); xs, ztop = xs[ok], ztop[ok]
        xe = min(xs[-1], 742.0)
        m = xs <= xe; poly = [(690.5, 0.9)] + [(xe, 0.9)] + [(x, z + 0.3) for x, z in zip(xs[m][::-1], ztop[m][::-1])]
        pl = sec_polys(H, 1, y, [0, 2]); cand = [Polygon(p.exterior) for p in pl if p.distance(Point(716.5, 5.5)) < 4 and p.area < 120]
        outer = max(cand, key=lambda p: p.area); inner = min(cand, key=lambda p: p.area)
        rp = Polygon(poly).buffer(0).difference(outer.buffer(-0.4, join_style=2)).simplify(0.02)
        rp = max(getattr(rp, 'geoms', [rp]), key=lambda g: g.area) if rp.geom_type != 'Polygon' else rp
        rib = prism_xz(list(rp.exterior.coords)[:-1], y - TR / 2, y + TR / 2)
        for h in rp.interiors: rib = rib.cut(prism_xz(list(h.coords)[:-1], y - TR, y + TR))
        S = S.fuse(rib)
        print('rib', y, 'x', 690.5, '-', round(xe, 1), 'bore area', round(inner.area, 1))
    save('H4a_servo_bay_v65', S, 'LWPLA', 0.62, f'v6.5: one fore-aft rib {TR:g} thick at y +-{YR:g} under each wing-root stub floor (floor -> shelf / root skin, x 690.5-742), torque-tube bore re-opened; dV {(S.Volume()-orig_v)/1000:+.2f} cm3', [1, 0, 0], 'shop_next/hull_v6_parts/H4a_servo_bay.step')

# ---------------------------------------------------------------- W1L/W1R: aft 40 mm of the bottom skin 0.8 -> 1.2 mm (fill only inside the closed cells)
if 'W1' in ARGS:
    TS, LA = float(os.environ.get('W1_T', 1.2)), float(os.environ.get('W1_L', 40.0))
    for side, sg in (('L', 1), ('R', -1)):
        W = imp(f'{HI}/regen_v6/W1{side}_wing_inboard.step'); orig_v = W.Volume()
        shells = W.Shells(); vols = [abs(cq.Solid.makeSolid(s).Volume()) for s in shells]; io = int(np.argmax(vols))
        voids = [cq.Solid.makeSolid(s) for i, s in enumerate(shells) if i != io]
        # aft band: x > x_te(y) - LA, with the flap cut-out step at |y| 148.5
        def band(ya, yb, a, b):
            pts = [(a + 0.07362 * ya - LA, ya), (a + 0.07362 * yb - LA, yb), (a + 0.07362 * yb + 30, yb), (a + 0.07362 * ya + 30, ya)]
            if sg < 0: pts = [(x, -y) for x, y in pts]
            return prism_xy(Polygon(pts).buffer(0), -0.5, TS)
        B = band(49.0, 148.5, 746.0, 0).fuse(band(148.5, 277.0, 746.0 - 37.95, 0))
        add = None
        for v in voids:
            v = cq.Solid(v.wrapped)
            if v.Volume() < 0: v = cq.Solid(v.wrapped.Reversed())
            a = v.intersect(B)
            if a.Volume() > 1e-3: add = a if add is None else add.fuse(a)
        S = W.fuse(add) if add is not None else W
        save(f'W1{side}_wing_inboard_v65', S, 'LWPLA', 0.62, f'v6.5: bottom skin {TS:g} mm (was 0.8) over the aft {LA:g} mm (inboard and flap-cutout trailing edges), added inside the closed cells only; dV {(S.Volume()-orig_v)/1000:+.2f} cm3', [0, 1, 0], f'regen_v6/W1{side}_wing_inboard.step')

# ---------------------------------------------------------------- ToF frame -> bonded doubler (0.8 mm flange, 36 x 16.6)
if 'TOF' in ARGS:
    F = imp(f'{HI}/v6_parts/PETG_tof_frame_v6.step'); orig_v = F.Volume()
    fl = cq.Workplane('XY', origin=(640.0, -40.0, 1.2)).rect(36.0, 16.6).extrude(0.8).edges('|Z').fillet(3.0).val()
    S = F.fuse(fl).cut(box(640 - 6.2, 640 + 6.2, -40 - 5.2, -40 + 5.2, 1.19, 2.01))
    save('PETG_tof_frame_v65', S, 'PETG', 1.27, f'v6.5: frame + bonded 0.8 mm doubler flange 36 x 16.6 (r3 corners) epoxied to the skin around the 12.4 x 10.4 window hole; opening = hole; dV {(S.Volume()-orig_v)/1000:+.3f} cm3', [0, 0, 1], 'v6_parts/PETG_tof_frame_v6.step')

# ---------------------------------------------------------------- CF 6/4 sleeve inside the 8/6 spar root, |y| <= 150, following the spar path
if 'SLEEVE' in ARGS:
    SP0 = np.array([547.80, 49.625, 19.60]); SP1 = np.array([621.77, 396.05, 14.89]); d = (SP1 - SP0) / np.linalg.norm(SP1 - SP0)
    YE = float(os.environ.get('SLV_Y', 150.0))
    pE = SP0 + d * (YE - SP0[1]) / d[1]
    def tube(a, b, ext=0.0):
        a, b = np.array(a), np.array(b); u = (b - a) / np.linalg.norm(b - a)
        return cyl(a - ext * u, b + ext * u, 3.0).cut(cyl(a - ext * u - u, b + ext * u + u, 2.0))
    mid = tube([547.8, -49.625, 19.6], [547.8, 49.625, 19.6])
    pR = pE * np.array([1, -1, 1]); s0R = SP0 * np.array([1, -1, 1])
    S = mid.fuse(tube(SP0, pE)).fuse(tube(s0R, pR))
    L = 2 * 49.625 + 2 * np.linalg.norm(pE - SP0); m = math.pi / 4 * (36 - 16) * L * 1.55e-3
    save('CF_sleeve_6x4_v65', S, 'CF', 1.55, f'v6.5: pultruded carbon tube 6/4, bonded (epoxy) inside the 8/6 spar over |y| <= {YE:g} (3 legs: hull 99.3 + 2 x {np.linalg.norm(pE-SP0):.1f} mm, L {L:.0f} mm, {m:.1f} g). NOTE: follows the CAD spar path, which kinks {math.degrees(math.acos(d[1])):.1f} deg at each wing root', None, 'new')
    M2 = json.load(open(JP)); M2['CF_sleeve_6x4_v65'].update(length_mm=round(L, 1), mass_calc_g=round(m, 2)); json.dump(M2, open(JP, 'w'), indent=1)
