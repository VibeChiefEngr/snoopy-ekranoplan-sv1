"""v6 non-hull parts (assembly frame, new files only) -> hardware_integration/v6_parts/<name>.step/.brep + v6_parts.json
  petg : PETG_battery_shoe_v6 (88 long, 37.0 inner, bail +1.5, XT60 holder), PETG_tray_v6 (XT60 cage, guides +-21.7,
         stack M3 20x20 at x 266), PETG_gps_shelf_v6, PETG_camera_cradle_thumb_v6, std-ins (camera, 7in prop disc)
  tail : T0_fin_lower_v6 / T0_fin_upper_v6 (24.5 pockets, tab ledges, M2 pilots, shim ramp + M3 insert boss),
         FAIRING_rudder_servo_v6 / FAIRING_elevator_servo_v6, T0b_stub_pylon_v6 (P3 -> M3 clearance + access,
         P4 notch), T0c_nacelle_cr2805_v6 (from regen_v6, sockets 3.4/4.4)
usage: make_v6_parts.py petg|tail"""
import os, sys, math, json
SRC = '<repo>/cad/snoopy_1to40_printed/src'
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(HI, 'v6_parts'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SRC); os.chdir(SRC)
import numpy as np
import cadquery as cq
from cadquery import Vector as V
import geom40 as G
import build40 as B
from cadlib import cyl, bx, largest_solid
what = sys.argv[1]
JP = os.path.join(OUT, 'v6_parts.json')
META = json.load(open(JP)) if os.path.exists(JP) else {}
RHO = dict(PETG=1.27, LWPLA=0.62, PLA=1.24)


def save(nm, sh, material, up, note):
    sh = sh.clean() if hasattr(sh, 'clean') else sh
    cq.exporters.export(cq.Workplane().add(sh), os.path.join(OUT, nm + '.step'))
    sh.exportBrep(os.path.join(OUT, nm + '.brep'))
    c = sh.Center(); bb = sh.BoundingBox()
    META[nm] = dict(material=material, up=up, vol_cm3=round(sh.Volume() / 1000, 3),
                    mass_g=round(sh.Volume() / 1000 * RHO.get(material, 1.24), 2) if material else None,
                    centroid=[round(c.x, 2), round(c.y, 2), round(c.z, 2)], n_solids=len(sh.Solids()), valid=sh.isValid(),
                    bbox=[round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)], note=note)
    print(nm, META[nm], flush=True)
    json.dump(META, open(JP, 'w'), indent=1)


def cylx(x0, x1, r, y=0, z=0): return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


HV6 = '<repo>/cad/snoopy_1to40_printed/shop_next/hull_v6_parts/'
def relieve(part, hulls, c=0.35, dirs='xyz'):
    """cut the real v6 hull pieces, shifted +-c in y and z, so the glued insert keeps >= ~0.3 mm to every hull feature"""
    for h in hulls:
        ds = [(0, 0, 0), (0, c, 0), (0, -c, 0), (c, 0, 0), (-c, 0, 0)] + ([(0, 0, c), (0, 0, -c)] if 'z' in dirs else [])
        for d in ds:
            part = part.cut(h.translate(V(*d)))
    return part

def prism_floor(part, z0, z1):
    """make the plate z0..z1 of a relieved part prismatic (no undercuts -> no bridges): keep only the xy region present at BOTH faces"""
    def ext(zf, sgn):
        sl = part.intersect(bx(-2000, 2000, -500, 500, zf - 0.05, zf + 0.05))
        fs = [f for f in sl.Faces() if abs(f.normalAt().z) > 0.99 and abs(f.Center().z - (zf - 0.05 * sgn)) < 0.02]
        out = None
        for f in fs:
            f2 = f.translate(V(0, 0, -f.Center().z + (z0 if sgn > 0 else z1)))
            e = cq.Solid.extrudeLinear(f2, V(0, 0, (z1 - z0) * sgn))
            out = e if out is None else out.fuse(e)
        return out
    plate = ext(z0 + 0.05, 1).intersect(ext(z1 - 0.05, -1))
    rest = part.intersect(bx(-2000, 2000, -500, 500, z1, z1 + 500))
    return plate.fuse(rest) if rest.Volume() > 1e-6 else plate

if what == 'petg':
    ZF = 22.0; ZT = ZF + 2.0
    H1B = cq.Shape.importBrep(HV6 + 'H1b_edf_camera.brep'); H2_ = cq.Shape.importBrep(HV6 + 'H2_battery_avionics_bay.brep')
    void_h2 = B.hloft_any(244.0, 440.0, 1.3)            # 0.1 mm glue gap to the 1.2 mm skin
    # ---------------- tray / avionics deck
    X0, X1 = 246.0, 436.0
    tray = bx(X0, X1, -27, 27, ZF, ZT).intersect(void_h2)
    for s in (1, -1):
        tray = tray.fuse(bx(322.0, X1, s * 23.3 - 1.2, s * 23.3 + 1.2, ZF, ZF + 18))          # shoe guides (v6.4: shoe outer +-21.6 -> 0.5)
    cage = bx(289.5, 313.0, -11.4, 11.4, ZF, ZT + 10.5).cut(bx(291.0, 314.0, -9.9, 9.9, ZT, ZT + 12))
    cage = cage.cut(bx(289.0, 292.0, -6.0, 6.0, ZT + 1.5, ZT + 8.5))                          # lead window (female XT60 leads fwd)
    tray = tray.fuse(cage)
    tray = tray.cut(bx(330.0, X1 - 6, -6, 6, ZF - 1, ZT + 1))                                   # drain notch
    for s in (1, -1):
        tray = tray.cut(bx(330.0, X1 - 6, *sorted((s * 9.0, s * 18.0)), ZF - 1, ZT + 1))          # lightening windows under the shoe
    for dx in (-10, 10):
        for dy in (-10, 10):
            tray = tray.cut(cyl((266 + dx, dy, ZF - 1), (266 + dx, dy, ZT + 1), 1.6))          # M3 20x20 stack
    for xx in (252.0, 280.0):
        for s in (1, -1):
            tray = tray.cut(bx(xx, xx + 3, s * 22.5 - 1, s * 22.5 + 1, ZF - 1, ZT + 1))        # zip-tie notches
    tray = prism_floor(relieve(tray, [H1B, H2_], dirs='xy'), ZF, ZT)
    save('PETG_tray_xt60_v6', largest_solid(tray), 'PETG', [0, 0, 1],
         'glued (CA) on the H2 floor lands; stack M3 20x20 at x=266 (moved fwd 17 mm to clear the cage); XT60 female cage x 289.5-313, '
         'open top + open aft: drop the female plug in, CA; shoe holder slides 3.5+ mm into it to blind-mate')
    # ---------------- shoe
    sh_ = bx(0, 88, -21.6, 21.6, 0, 1.6)      # v6.4: pack 78 x 39 x 19 (CNHL Ver.2.0 130C): inner 40.0
    for s in (1, -1):
        sh_ = sh_.fuse(bx(0, 88, *sorted((s * 20.0, s * 21.6)), 0, 14))
    sh_ = sh_.fuse(bx(-14, 2, -9.6, 9.6, 0, 10.5)).cut(bx(-12.5, 0.5, -8.1, 8.1, -1, 12))      # XT60 male holder
    # bail: 45-deg gable (prints without a 37 mm bridge), underside >= 31.5 over the full pack width, posts on the walls
    gab = [(-21.6, 0), (-20.0, 0), (-20.0, 22.5), (0.0, 42.5), (20.0, 22.5), (20.0, 0), (21.6, 0), (21.6, 24.0), (0.0, 45.6), (-21.6, 24.0)]   # underside >= 22.5 (pack top 20.6 + 1.9)
    sh_ = sh_.fuse(cq.Solid.extrudeLinear(cq.Face.makeFromWires(B.wire3([(40.0, y, z) for y, z in gab])), V(4, 0, 0)))
    sh_ = sh_.fuse(bx(41, 43, -6, 6, 42.4, 50.0).cut(cyl((40, 0, 47.0), (44, 0, 47.0), 2.5)))   # pull ring
    sh_ = sh_.fuse(bx(82, 88, 16.5, 20.0, 0, 14))                                                 # key
    sh_ = sh_.translate(V(321.5, 0, ZT))
    save('PETG_battery_shoe_v6', sh_, 'PETG', [0, 0, 1],
         'v6.4 inside 80 x 40.0 (pack 78 x 39 x 19 + slack), 45-deg gable bail (underside >= 22.5 above the shoe floor, +1.9), XT60 male holder (16.2 x 8 plug), lead <= 40 mm')
    # ---------------- GPS cross-shelf
    gps = relieve(bx(412.0, 436.0, -60, 60, 103.0, 105.0).intersect(B.hloft_any(408.0, 440.0, 1.3)), [H2_], dirs='xy')
    gps = gps.cut(bx(418.0, 430.0, -4, 4, 102, 106))           # cable pass
    gps = prism_floor(gps, 103.0, 105.0)
    save('PETG_gps_shelf_v6', largest_solid(gps), 'PETG', [1, 0, 0],
         'glued across H2 under the deck (CA); M10Q sits on it with 3M foam tape; prints on its fwd edge (x up)')
    # ---------------- camera cradle (RunCam Thumb 52 x 19 x 13, lens fwd)
    xa, xb = 190.0, 248.0
    zd = min(G.deck_z(x) for x in np.linspace(xa, xb, 30))
    zseat = max(G.deck_z(x) for x in np.linspace(xa, xb, 30)) + 1.6
    outer = B.hloft_any(150.0, 260.0, 0.0)
    cr = bx(xa, xb, -11.5, 11.5, zd - 4.0, zseat + 7.0).cut(outer.translate(V(0, 0, 0.1)))
    cr = cr.cut(bx(xa + 2.0, xb - 2.0, -9.8, 9.8, zseat, zseat + 20))                          # camera channel (19.6 wide)
    cr = cr.cut(bx(xa - 1, xa + 2.5, -7, 7, zseat - 0.2, zseat + 20))                           # lens window (fwd)
    cr = relieve(cr, [H1B, H2_], 0.3)
    for xs in (xa + 14.0, xb - 14.0):
        cr = cr.cut(bx(xs - 1.5, xs + 1.5, -12.5, 12.5, zseat - 1.0, zseat + 0.4))             # strap notches (velcro 3 mm)
    save('PETG_camera_cradle_thumb_v6', largest_solid(cr), 'PETG', [0, 0, 1],
         f'bonded on the deck across the H1b/H2 joint (x {xa:.0f}-{xb:.0f}), underside = deck surface +0.1; camera seat z {zseat:.2f}, '
         'velcro strap through 2 notches; lens window fwd')
    META['_camera'] = dict(seat_z=zseat, x0=xa + 2.0, x1=xb - 2.0)
    json.dump(META, open(JP, 'w'), indent=1)
    # ---------------- std-ins
    cam = bx(-26, 26, -9.5, 9.5, 0, 13).fuse(cylx(-28, -26, 6.5, z=6.5))
    save('STDIN_runcam_thumb', cam, None, None, 'RunCam Thumb (orig.): 52 x 19 x 13 mm, 9.8 g (runcam.com); lens fwd at -x; bottom z=0, centered')
    disc = cylx(-3, 3, 88.9).fuse(cylx(-8, 8, 7))
    save('STDIN_apc_7x5E_disc', disc, None, None, 'APC 7x5E swept disc r 88.9, 6 mm thick + hub (stock CR2805 combo props, T/W option)')
    print('V6 PETG DONE')

elif what == 'tail':
    R6 = os.path.join(HI, 'regen_v6')
    ld = lambda nm: cq.Shape.importBrep(os.path.join(R6, nm + '.brep'))
    Fn = G.FIN; z0 = Fn['z_root']; ZS = B.Z_FIN_SPLIT
    fo = B.fin_loft(z0, ZS, 'main')
    SERVO = {}
    fair = {}
    def pocket(part, zz, side, tag):
        xlz, cz = B.fin_x(zz); xc = xlz + 0.42 * cz
        # local skin max on the open side under the tab footprint
        win = fo.intersect(bx(xc - 16.5, xc + 16.5, *sorted((0, side * 40)), zz - 6.1, zz + 6.1))
        bb = win.BoundingBox(); ymax = bb.ymax if side > 0 else -bb.ymin
        y_led = ymax - 1.6                            # tab ledge (|y|)
        y_cb = y_led - 15.5                           # case bottom (|y|), tabs at case z 15.5-17.1
        # wall block: 45-deg V underside (root-down print: no flat roof over the fin cavity)
        sg = -1.0 if tag == 'elevator' else 1.0      # upper fin prints bulkhead-down (upside down): mirror the V / gable so they point at the print 'up'
        bpts = [(xc - 18.5, zz + sg * 14.0), (xc + 18.5, zz + sg * 14.0), (xc + 18.5, zz - sg * 8.0), (xc, zz - sg * 26.5), (xc - 18.5, zz - sg * 8.0)]
        blk = cq.Solid.extrudeLinear(cq.Face.makeFromWires(B.wire3([(x, -12.0, z) for x, z in bpts])), V(0, 24, 0)).intersect(fo)
        part = part.fuse(blk)
        ya, yb = sorted((side * (y_cb - 0.3), side * 40))
        ppts = [(xc - 12.25, zz - sg * 6.05), (xc + 12.25, zz - sg * 6.05), (xc + 12.25, zz + sg * 6.05), (xc, zz + sg * 18.3), (xc - 12.25, zz + sg * 6.05)]
        part = part.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(B.wire3([(x, ya, z) for x, z in ppts])), V(0, yb - ya, 0)))   # 24.5 x 12.1 pocket, 45-deg gable top
        ya, yb = sorted((side * y_led, side * 40))
        part = part.cut(bx(xc - 16.5, xc + 16.5, ya, yb, zz - 6.1, zz + 6.1))                  # 33 x 12.2 tab ledge recess
        for dx in (-13.9, 13.9):
            part = part.cut(cyl((xc + dx, side * (y_led + 1), zz), (xc + dx, side * (y_led - 8), zz), 0.8))   # M2 pilots 1.6 x 8
        part = part.cut(bx(xc + 12.0, xc + 20.0, *sorted((side * (y_cb + 2.0), side * (y_cb + 6.0))), zz - 1.75, zz + 1.75))   # lead exit into the fin
        # opposite-side wall check
        opp = fo.intersect(bx(xc - 12, xc + 12, *sorted((0, -side * 40)), zz - 6, zz + 6)).BoundingBox()
        y_opp = (-opp.ymin) if side > 0 else opp.ymax
        SERVO[tag] = dict(xc=xc, zz=zz, side=side, y_skin=ymax, y_ledge=y_led, y_case_bottom=side * y_cb,
                          spline_x=xc - 5.75, case_top_y=side * (y_cb + 20.5), horn_top_y=side * (y_cb + 25.6),
                          pocket_floor_wall=y_opp + (y_cb - 0.3))
        # fairing: 1.0 wall, open base conforming to the fin skin, gable ridge along x, 45 deg roofs, aft rod notch
        # fairing: flat-top cap printed TOP-DOWN (no bridges); covers the servo, the gabled skin opening (to zz+18.3)
        # and the horn sweep (+-7.5 in z at +-30 deg); 1.0 walls, 2 mm 45-deg corner chamfers; base conforms to the fin skin
        yt = y_cb + 25.6 + 1.5 + 1.0
        x0f, x1f = xc - 18.5, xc + 18.5
        z0f, z1f = (zz - 10.0, zz + 20.0) if sg > 0 else (zz - 20.0, zz + 10.0)
        def capbox(d):
            pts = [(x0f + d + 2, z0f + d), (x1f - d - 2, z0f + d), (x1f - d, z0f + d + 2), (x1f - d, z1f - d - 2), (x1f - d - 2, z1f - d),
                   (x0f + d + 2, z1f - d), (x0f + d, z1f - d - 2), (x0f + d, z0f + d + 2)]
            ytop = yt - d
            return cq.Solid.extrudeLinear(cq.Face.makeFromWires(B.wire3([(x, 0.0, z) for x, z in pts])), V(0, side * ytop, 0))
        fr = capbox(0.0).cut(capbox(1.0)).cut(fo)
        fr = fr.cut(bx(x1f - 2, x1f + 1, *sorted((side * (ymax - 3.0), side * (y_cb + 27.2))), zz - 8.0, zz + 8.0))   # rod exit notch (aft wall), open to the base: no bridge when printed top-down
        fair[tag] = largest_solid(fr)
        return part, SERVO[tag]

    lo = ld('T0_fin_lower'); up = ld('T0_fin_upper')
    lo, sr = pocket(lo, z0 + 22.0, 1, 'rudder')
    up, se = pocket(up, ZS - 22.0, -1, 'elevator')
    # shim mount: fin top aft of P4 lowered by a ramp, 2.0 mm at the P3 screw
    xl, c = B.fin_x(ZS); xf, xr = xl + 0.22 * c, xl + 0.55 * c; arm = xr - xf; slope = 2.0 / arm
    f = cq.Face.makeFromWires(B.wire3([(xf, -60, ZS), (xf + 400, -60, ZS - 400 * slope), (xf + 400, -60, ZS + 50), (xf, -60, ZS + 50)]))
    wedge = cq.Solid.extrudeLinear(f, V(0, 120, 0))
    up = up.cut(wedge).cut(bx(800, 1400, -60, 60, ZS, ZS + 20))   # also trims the regen ribs that poke 2 mm above the split into T0b
    boss = cq.Solid.makeCylinder(4.0, 12.0, V(xr, 0, ZS - 2.0 - 12.0), V(0, 0, 1)).intersect(fo)
    up = up.fuse(boss).cut(cq.Solid.makeCylinder(2.0, 6.5, V(xr, 0, ZS - 2.0 - 6.0), V(0, 0, 1)))     # M3 heat-set insert 4.0 x 6
    up = up.cut(cq.Solid.makeCylinder(5.6, 10.0, V(xr, 0, ZS - 2.0), V(0, 0, 1)))                         # 11.2 spot-face for the washer stack
    save('T0_fin_lower_v6', largest_solid(lo), 'LWPLA', [0, 0, 1], 'v6: rudder servo pocket 24.5, tab ledge, 2 x M2 pilot; sockets 3.4/4.4')
    save('T0_fin_upper_v6', largest_solid(up), 'LWPLA', [0, 0, 1],
         f'v6: elevator servo pocket 24.5, tab ledge, M2 pilots; top ramped aft of P4 ({slope*1000:.1f}/1000, 2.0 mm at the P3 screw, '
         f'{slope*(xl + c - xf):.2f} mm at TE); P3 -> 8 mm boss with M3 heat-set insert (4.0 x 6), top z {ZS-2:.1f}')
    for tag, fr in fair.items():
        save(f'FAIRING_{tag}_servo_v6', fr, 'LWPLA', [0, (-1 if SERVO[tag]['side'] > 0 else 1), 0],
             'servo cap fairing, 1.0 wall, prints TOP-DOWN, open base conforms to the fin skin (glue), aft pushrod notch +-8 mm for the horn sweep')
    # T0b: P3 socket -> M3 clearance + 6 mm access from the top, P4 socket slotted +-0.4 in x (pivot)
    t0b = ld('T0b_stub_pylon')
    stub_o = t0b.BoundingBox()
    t0b = t0b.fuse(cq.Solid.makeCylinder(4.5, 6.0, V(xr, 0, ZS), V(0, 0, 1)).intersect(B.fin_loft(ZS, Fn['z_top'], 'main')))
    t0b = t0b.cut(cq.Solid.makeCylinder(1.7, 10.0, V(xr, 0, ZS - 1), V(0, 0, 1)))
    t0b = t0b.cut(cq.Solid.makeCylinder(3.0, 200.0, V(xr, 0, ZS + 6.0), V(0, 0, 1)))
    L4 = B.PINS['P4']['L'] / 2 + 0.5; r4 = B.sockd('P4') / 2
    t0b = t0b.cut(cq.Solid.makeCylinder(r4, L4, V(xf - 0.4, 0, ZS - 0.5), V(0, 0, 1))).cut(
        cq.Solid.makeCylinder(r4, L4, V(xf + 0.4, 0, ZS - 0.5), V(0, 0, 1))).cut(bx(xf - 0.4, xf + 0.4, -r4, r4, ZS - 0.5, ZS + L4 - 0.5))
    save('T0b_stub_pylon_v6', largest_solid(t0b), 'LWPLA', [0, 0, 1],
         'v6: tail incidence -2.5 deg built in; P4 = pivot (socket slotted +-0.4 in x), P3 -> M3 x 25 screw down through a 6 mm access hole '
         'into the fin insert, 0.5 mm PETG washers between (nominal 4 = 2.0 mm, 0..8 = +/-1.46 deg); needs tree support under the stub')
    # nacelle: CR2805 firewall on the regen_v6 nacelle
    N = G.NAC; za = N['axis_z']
    nac = ld('T0c_nacelle')
    nac = nac.cut(cylx(N['x0'] - 1, N['x0'] + 4, 15.0, z=za))
    for k in range(4):
        a = math.radians(45 + 90 * k); yy, zz = 18.5 * math.cos(a), za + 18.5 * math.sin(a)
        b_ = cylx(N['x0'] + 3, N['x0'] + 9, 2.6, y=yy, z=zz).intersect(cylx(N['x0'], N['x0'] + 10, N['r'] - 0.5, z=za))
        nac = nac.fuse(b_).cut(cylx(N['x0'] - 1, N['x0'] + 10, 0.8, y=yy, z=zz)).cut(cylx(N['x0'] - 1, N['x0'] + 4, 1.1, y=yy, z=zz))
    save('T0c_nacelle_cr2805_v6', largest_solid(nac), 'LWPLA', [1, 0, 0],
         'v6: regen_v6 nacelle (sockets 3.4/4.4) + CR2805 firewall: bore 30, 4 x M2 on BC 37 at 45 deg, 4 bosses 5.2 x 6 (pilot 1.6)')
    META['_fin_servos'] = SERVO
    META['_tailkit_v6'] = dict(x_pivot=xf, x_screw=xr, arm=arm, slope=slope, z_top_at_screw=ZS - 2.0)
    json.dump(META, open(JP, 'w'), indent=1)
    print('V6 TAIL DONE')

if what == 'horns':
    SEMI = '<repo>/cad/snoopy_1to40_printed/exports_semi/step/snoopy_1to40_printed_semi_'
    for side, s in (('L', 1), ('R', -1)):
        h = cq.importers.importStep(SEMI + f'PETG_horn_flap_{side}.step').val()
        bb = h.BoundingBox()
        yin = bb.ymin if s > 0 else bb.ymax           # inboard face
        trim = bx(-1e4, 1e4, *sorted((yin, yin + s * 1.0)), -1e3, 1e3)
        h = h.cut(trim).translate(V(0, -s * 5.125, 0))
        save(f'PETG_horn_flap_{side}_v6', largest_solid(h), 'PETG', [0, 1, 0],
             'v6 flap torque horn: 5.0 thick (was 6), sits 5.1 mm further inboard on the brass sleeve (y 17.0-22.0) to clear the H4a '
             'floor (0.7) and the fwd stub bulkhead (0.4); cut the brass sleeve 5 mm longer inboard; M3 grub as before')
    print('V6 HORNS DONE')
