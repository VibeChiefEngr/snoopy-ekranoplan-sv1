"""Project Snoopy Rev A HYBRID h3 (1:60) - FROZEN Rev A baseline.
0.8 mm upper hull/fin/lid walls (keel/joints/rails/bosses stay 1.0 mm; 1.0 mm hatch-coaming bands + lid ribs),
EPP 20 g/L, otherwise identical to h2 (quick-swap battery, no paint).
h2 stays untouched in exports_hybrid_h2/. Run: ../venv/bin/python src/build60h3.py.
Derived from build60h2.py. Derived from build60h.py (h1 stays untouched, exports_hybrid/).
New: 3S1000 pack on a drop-in SHOE, blind-mate XT90 in a floating cage on a fixed CRADLE, separate tool-free battery hatch (H3, 2 quarter-turn cams),
servo/electronics hatch H4, no paint.
Original docstring: Project Snoopy Rev A HYBRID (1:60): printed hull + EPP foam flying surfaces + in-hull servos.
Run: ../venv/bin/python src/build60h.py   (from cad/snoopy_1to60)
Reuses build60 geometry; replaces wing/float/tail flying surfaces with EPP foam reference bodies,
adds printed root fittings + linkage towers, M3 servo shelf (extended H3), vented lid, rod stuffing-tube bosses.
Writes exports_hybrid/{step,stl}, exports_hybrid/manifest.json, exports_hybrid/<TAG>_assembly.step"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import cadquery as cq
from cadquery import Vector as V
import geom60 as G
from cadlib import *
import build60 as B

G.TAG = 'snoopy_1to60_revA_hybrid_h3'
B.OUT = os.path.join(B.ROOT, 'exports_hybrid_h3'); B.OSTEP = os.path.join(B.OUT, 'step'); B.OSTL = os.path.join(B.OUT, 'stl')
os.makedirs(B.OSTEP, exist_ok=True); os.makedirs(B.OSTL, exist_ok=True)
PARTS, add, log = B.PARTS, B.add, B.log

# ---------------------------------------------------------------- hybrid parameters
HY = dict(
    y_hull=33.0,          # W0h printed stub ends here (hull half-beam 29.8 + 3.2 fillet)
    y_rf=35.0,            # root fitting (printed rib) y 33..35; foam starts at 35
    x_hinge=476.6,        # hinge line (nearly unswept TE): x = 476.6 .. 478.3
    z_rod=3.7,            # torque-rod axis height (mid-depth at hinge, ~7.4 mm thick)
    tower_x=(452.0, 486.0), tower_y=(29.4, 41.0), tower_z=50.0,
    z_exit=44.0,          # lateral pushrods / stuffing tubes through the hull side
    x_exit_ail=466.0, x_exit_flap=480.0,
    shelf_z=71.0, servo_x_ail=466.0, servo_x_flap=480.0,
    h3=(330.0, 488.0),
    spar_y=(6.0, 200.0),
    batt_sled_x0=365.2,   # nominal detent (rail x0 305.2 + 12 x 5); mass60h picks the CG detent
    batt_sled_x1_max=456.0,  # per-panel 6/4 carbon tube, plugs 27 mm into the W0h sleeve
)
HY.update(cradle_x0=350.2, h3=(344.0, 452.0), h4=(456.0, 489.0), cam_x=(369.8, 426.2), bail_dx=48.0)
G.HATCHES['H3']['x'] = HY['h3']
G.HATCHES['H4'] = dict(mod='M3', x=HY['h4'])
PK = dict(L=62.0, W=29.0, H=28.0)       # CNHL MiniStar 3S 1000 mAh (listing 28x29x62 mm, +-1-5 mm) - verify
XT = dict(L=10.6, W=21.2, H=16.0, depth=9.0)   # XT90 housing envelope (x,y,z when mated vertically) - verify against Amass drawing
ES08 = dict(L=23.0, W=11.5, H=24.0, flange=32.0)

def ys(s, a, b): return (min(s * a, s * b), max(s * a, s * b))

# ---------------------------------------------------------------- flying surfaces -> foam
def hybrid_wing():
    W0 = PARTS['W0_wing_centre_belly']; outer = PARTS['_W0_outer']['shape']
    yh = HY['y_hull']
    clip = bx(250, 560, -yh, yh, -60, 60)
    w0 = W0['shape'].intersect(clip)
    feats = [f.intersect(clip) for f in W0['feats']]
    # root sockets for the RF tongues (x at 62 % chord, 12 x 5 x 14 deep), sealed pocket walls
    for s in (1, -1):
        c = G.chord_at(yh); xt = G.xle_at(yh) + 0.62 * c
        wall = bx(xt - 8, xt + 8, *ys(s, yh - 17, yh), 0.4, 7.6).intersect(outer)
        feats.append(wall); w0 = w0.fuse(wall)
        w0 = w0.cut(bx(xt - 6.2, xt + 6.2, *ys(s, yh - 14.5, yh + 1), 1.0, 6.4))
        w0 = w0.cut(cyl((xt, s * (yh - 7), -20), (xt, s * (yh - 7), 20), G.M2_CLR / 2))   # retaining M2 nylon screw
    PARTS['_W0h_outer'] = dict(shape=outer.intersect(clip))
    add('W0h_wing_stub_belly', largest_solid(w0.clean()), 'W0', feats=feats, note='printed; wing centre stub + belly, root sockets')
    del PARTS['W0_wing_centre_belly']
    for k in [k for k in list(PARTS) if k.startswith(('W1_', 'W2_'))]:
        del PARTS[k]
    for s, nm in ((1, 'W1'), (-1, 'W2')):
        side = 'port' if s > 0 else 'stbd'
        ya, yb = s * HY['y_rf'], s * G.SEMI
        core = B.wing_loft([ya, yb], 'main').fuse(B.wing_loft([ya, s * (G.FLAP_Y[0])], 'aft'))
        # spar bore (Ø6.2) on the 28 % line + hinge-line rod channel (Ø3.6) through the fixed root strip
        zc = lambda y: 0.5 * 0.12 * G.chord_at(y) + 0.5
        p0 = (B.spar_line(ya), ya, zc(ya)); p1 = (B.spar_line(s * HY['spar_y'][1]), s * HY['spar_y'][1], zc(s * HY['spar_y'][1]))
        core = core.cut(cyl(p0, p1, 3.1))
        core = core.cut(bx(*[B.spar_line(s * 120) - 1.6, B.spar_line(s * 120) + 1.6], *ys(s, HY['y_rf'] - 1, 190), -0.5, 1.2))   # 1x3 carbon strip notch (bottom)
        h0 = (HY['x_hinge'], ya - s, HY['z_rod']); h1 = (G.xle_at(G.SEMI) + G.CT - G.TE_CHORD, yb + s, HY['z_rod'])
        core = core.cut(cyl(h0, h1, 1.8))
        core = core.cut(bx(HY['x_hinge'] - 12, HY['x_hinge'] + 2, *ys(s, HY['y_rf'] - 1, HY['y_rf'] + 6), 0.6, 7.0))   # horn notch
        add(f'{nm}_foam_wing_{side}', largest_solid(core.clean()), nm, material='EPP30', kind='foam', note='EPP 30 g/L hot-wire core, film covered')
        for cs, (y0, y1), bore in (('flap', G.FLAP_Y, 1.55), ('aileron', G.AIL_Y, 0.85)):
            co = B.wing_loft([s * (y0 + 0.4), s * (y1 - 0.4)], 'aft')
            co = co.cut(cyl(h0, h1, bore))
            add(f'{nm}_foam_{cs}_{side}', co.clean(), nm, material='EPP30', kind='foam', note='control surface, film-hinged')
        # reference rods (not printed)
        add(f'{nm}_ref_spar_tube_6x4_{side}', tube((B.spar_line(s * HY['spar_y'][0]), s * HY['spar_y'][0], zc(s * 6)), p1, 3.0, 2.0), nm, material='CFRP', kind='ref')
        add(f'{nm}_ref_flap_torque_tube_3x2_{side}', tube((HY['x_hinge'], s * (HY['y_rf'] + 1.5), HY['z_rod']), (HY['x_hinge'] + 0.6, s * (G.FLAP_Y[1] - 1), HY['z_rod']), 1.5, 1.0), nm, material='CFRP', kind='ref')
        add(f'{nm}_ref_aileron_torque_rod_1p5_{side}', cyl((HY['x_hinge'], s * (HY['y_hull'] + 0.5), HY['z_rod']), (HY['x_hinge'] + 1.5, s * (G.SEMI - 3), HY['z_rod']), 0.75), nm, material='steel', kind='ref')
        # printed root fitting: 2 mm root rib + tongue + linkage tower (free-flooding, no electronics)
        rib = B.wing_loft([s * HY['y_hull'], s * HY['y_rf']], 'full')
        c = G.chord_at(HY['y_hull']); xt = G.xle_at(HY['y_hull']) + 0.62 * c
        tongue = bx(xt - 6.0, xt + 6.0, *ys(s, HY['y_hull'] - 14, HY['y_hull']), 1.2, 6.2).cut(cyl((xt, s * (HY['y_hull'] - 7), -5), (xt, s * (HY['y_hull'] - 7), 10), G.M2_INS['hole'] / 2))
        x0t, x1t = HY['tower_x']; y0t, y1t = HY['tower_y']
        prof = [(x0t, 0), (x0t + 10, 5.8), (x1t - 6, 5.8), (x1t, 2.0), (x1t, 0)]
        tw = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, s * (y0t + y), 2.0) for x, y in prof])), V(0, 0, HY['tower_z'] - 2.0))
        tw = tw.cut(cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, s * (y0t + y), 2.0) for x, y in [(x0t + 4, 0.3), (x0t + 11, 4.8), (x1t - 7, 4.8), (x1t - 1.5, 1.6), (x1t - 1.5, 0.3)]])), V(0, 0, HY['tower_z'] - 3.5)))
        tw = tw.fuse(bx(x0t + 6, x1t - 2, *ys(s, y0t + 2, y1t - 1), 2.0, 3.0))        # tower foot flange (glued to foam/film)
        rin = B.wing_loft([s * (HY['y_hull'] - 1), s * (HY['y_rf'] + 1)], 'full', 3.0)
        cr_ = G.chord_at(HY['y_hull']); xl_ = G.xle_at(HY['y_hull'])
        for (fa, fb) in ((0.07, 0.21), (0.35, 0.56), (0.68, 0.80)):     # lightening windows (rib stays a 3 mm frame)
            rib = rib.cut(rin.intersect(bx(xl_ + fa * cr_, xl_ + fb * cr_, -300, 300, -20, 40)))
        rf = rib.fuse(tongue).fuse(tw)
        rf = rf.cut(cyl(p0, (p0[0], ya - s * 5, p0[2]), 3.1)).cut(cyl((p0[0], s * 20, p0[2]), (p0[0], s * 40, p0[2]), 3.1))
        rf = rf.cut(cyl((HY['x_hinge'], s * 30, HY['z_rod']), (HY['x_hinge'], s * 40, HY['z_rod']), 1.6))   # bushing bore (Ø3.2, grease)
        rf = rf.cut(bx(HY['x_hinge'] - 12, HY['x_hinge'] + 2, *ys(s, HY['y_hull'] - 0.5, HY['y_rf'] + 0.5), 0.8, 6.8))  # horn window
        add(f'{nm}_RF_root_fitting_tower_{side}', largest_solid(rf.clean()), nm, material='PETG', note='root rib + tongue + linkage tower')
        # lateral pushrods (ref) at the hull exits
        for xe in (HY['x_exit_ail'], HY['x_exit_flap']):
            add(f'{nm}_ref_pushrod_{int(xe)}_{side}', cyl((xe, s * 2.0, HY['z_exit']), (xe, s * 37.0, HY['z_exit']), 0.6), nm, material='steel', kind='ref')
            add(f'{nm}_ref_vrod_{int(xe)}_{side}', cyl((xe - 2, s * 37.0, 4.5), (xe - 2, s * 37.0, HY['z_exit'] - 2), 0.6), nm, material='steel', kind='ref')

def hybrid_floats():
    for s, nm, mod in ((1, 'F1_float_port', 'F1'), (-1, 'F2_float_stbd', 'F2')):
        o = PARTS['_' + nm + '_outer']['shape']
        side = 'port' if s > 0 else 'stbd'
        del PARTS[nm]
        add(f'{mod}_foam_float_{side}', o, mod, material='EPP30', kind='foam', note='solid EPP, glued + 2 x Ø2 carbon pins to the wing tip')

def hybrid_tail():
    Tl = G.TAIL
    for k in [k for k in list(PARTS) if k.startswith(('T1_', 'T2_')) or k == 'T0_rudder']:
        del PARTS[k]
    z0, z1 = G.FIN['z_root'], G.FIN['z_top']
    add('T0_foam_rudder', B.fin_loft(z0 + 0.5, z1 - 0.5, 'aft'), 'T0', material='EPP30', kind='foam', note='5 mm EPP sheet, bevelled')
    xj = Tl['x_le'] + 0.30 * Tl['cr']
    for s, nm in ((1, 'T1'), (-1, 'T2')):
        side = 'port' if s > 0 else 'stbd'
        ya, yb = s * (G.TAIL_STUB_Y + 0.2), s * Tl['b'] / 2
        P = B.tail_loft(ya, yb, 'main').cut(cyl((xj, ya - s, Tl['z']), (xj, ya + s * 60, Tl['z']), 1.6))
        add(f'{nm}_foam_tailplane_{side}', P.clean(), nm, material='EPP30', kind='foam', note='one piece (no bed limit) on Ø3 carbon joiner')
        add(f'{nm}_foam_elevator_{side}', B.tail_loft(ya + s * 0.4, yb - s * 0.4, 'aft'), nm, material='EPP30', kind='foam', note='control surface, film-hinged')
        add(f'{nm}_ref_joiner_3mm_{side}', cyl((xj, s * 1, Tl['z']), (xj, s * 70, Tl['z']), 1.5), nm, material='CFRP', kind='ref')

# ---------------------------------------------------------------- hull additions
def m3_extras(sh, outer, feats):
    inner = B.hloft_any(440, 498, G.T)
    hw = G.HATCH_HALF_W - G.LEDGE_W
    z = HY['shelf_z']
    shelf = bx(452, 491, -hw, hw, z, z + 1.6)
    for xs in (HY['servo_x_ail'], HY['servo_x_flap']):
        shelf = shelf.cut(bx(xs - ES08['W'] / 2 - 0.3, xs + ES08['W'] / 2 + 0.3, -ES08['L'] / 2 - 0.3, ES08['L'] / 2 + 0.3, z - 1, z + 3))
        for yy in (-14.0, 14.0):
            shelf = shelf.cut(cyl((xs, yy, z - 1), (xs, yy, z + 3), 0.8))      # M2 self-tapper pilot
    gus = [bx(452, 491, s * (hw - 1.6), s * hw, z - 8, z).intersect(inner) if s > 0 else bx(452, 491, -hw, -hw + 1.6, z - 8, z).intersect(inner) for s in (1, -1)]
    st = []
    for s in (1, -1):
        b = G.hull_params(470)[0]
        for xe in (HY['x_exit_ail'], HY['x_exit_flap']):
            boss = cyl((xe, s * (b - 9.0), HY['z_exit']), (xe, s * (b - 0.3), HY['z_exit']), 3.0).intersect(outer)
            st.append(boss)
    add_f = fuse_all([shelf.intersect(inner.fuse(bx(452, 491, -hw, hw, z, z + 1.6)))] + gus + st)
    feats.append(add_f); sh = sh.fuse(add_f)
    for s in (1, -1):
        b = G.hull_params(470)[0]
        for xe in (HY['x_exit_ail'], HY['x_exit_flap']):
            sh = sh.cut(cyl((xe, s * (b - 10), HY['z_exit']), (xe, s * (b + 1), HY['z_exit']), 1.55))   # Ø3.1 for 3/2 brass stuffing tube
    return sh, feats

def prism_yz(pts, xa, xb):
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(xa, y, z) for y, z in pts])), V(xb - xa, 0, 0))

def prism_xy(pts, za, zb):
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire3([(x, y, za) for x, y in pts])), V(0, 0, zb - za))

def hatch_tf(sh, outer, hx, name, feats):
    """H3 battery hatch: like B.hatch but SCREW-FREE (no insert pads); lid has 2 cam-shaft holes (quarter-turn cam bars lock under the ledge)."""
    x0, x1 = hx; hw = G.HATCH_HALF_W; zc = G.HATCH_Z
    cutbox = bx(x0, x1, -hw, hw, zc, 200)
    lid_raw = sh.intersect(cutbox); sh = sh.cut(cutbox)
    inner = B.hloft_any(x0 - 4, x1 + 4, G.T)
    frame = bx(x0 - 3, x1 + 3, -hw - 3, hw + 3, zc - 2.0, zc).cut(bx(x0 + G.LEDGE_W, x1 - G.LEDGE_W, -hw + G.LEDGE_W, hw - G.LEDGE_W, zc - 3, zc + 1))
    frame = frame.intersect(inner)
    feats.append(frame); sh = sh.fuse(frame)
    lid = lid_raw.cut(bx(x0 - 1, x1 + 1, -hw - 1, hw + 1, -50, zc + 0.01))
    lid = lid.intersect(bx(x0 + 0.25, x1 - 0.25, -hw + 0.25, hw - 0.25, zc, 200))
    for xc in HY['cam_x']:
        lid = lid.cut(cyl((xc, 0, zc - 1), (xc, 0, 200), 2.1))
    add(f'{name}_batt_hatch_lid', largest_solid(lid), 'hatch', note='tool-free: 2 quarter-turn cams, 1 mm closed-cell gasket tape on the ledge, no screws, no magnets')
    return sh

def battery_system():
    """CRADLE (fixed, on the M3 lower rails, detent 9) + drop-in SHOE (pack + XT90 plug, bail/pinch tab) + floating XT90 socket cage
    + 2 cam latches for the lid.  Blind-mate: the plug is lowered 9 mm into the socket as the shoe seats on the cradle plate (hard stop)."""
    x0 = HY['cradle_x0']; zr = G.Z_RAIL[0]; zp = zr + 3.6          # zp = cradle plate top (35.6)
    B.sled('BAT_cradle', x0, x0 + 100.0, zr, mod='M3')
    cr = PARTS['BAT_cradle']['shape']
    yw = B.wall_y(x0 + 50.0); yi = yw - G.RAIL['h'] - 2.2
    WI, TW, WS = 18.5, 1.4, 18.0       # guide-wall inner half-width, thickness, shoe half-width
    xc = x0 + 16.5                     # XT90 socket centre
    add_ = []
    # connector-zone plate patch (re-closes the lightening windows) + two stiffening webs under it
    add_.append(bx(x0 + 2, x0 + 32, -yi - 0.5, yi + 0.5, zp - 1.2, zp))
    for s in (1, -1):
        add_.append(bx(x0 + 3, x0 + 32, min(s * 13.5, s * 15.0), max(s * 13.5, s * 15.0), zr - 3.0, zp - 1.2))
    # guide walls with lead-in funnel + detent dimples
    for s in (1, -1):
        pts = [(s * WI, zp - 0.2), (s * (WI + TW), zp - 0.2), (s * (WI + TW + 2.6), zp + 12), (s * (WI + 2.6), zp + 12), (s * WI, zp + 8)]
        w = prism_yz(pts, x0 + 3, x0 + 32).fuse(prism_yz(pts, x0 + 78, x0 + 97))
        w = w.cut(sphere((x0 + 88.0, s * (WI + 0.1), zp + 0.6), 0.9))
        add_.append(w)
    # polarity key block (aft, y<0)
    add_.append(prism_xy([(x0 + 90.0, -WI), (x0 + 95.2, -WI), (x0 + 95.2, -13.3)], zp - 0.2, zp + 12))
    # floating XT90 socket cage: 1.0 mm float all round, floor at z 26.8, wire notch forward
    cx_o, cy_o = XT['L'] / 2 + 1.0 + 1.2, XT['W'] / 2 + 1.0 + 1.2
    cx_i, cy_i = XT['L'] / 2 + 1.0, XT['W'] / 2 + 1.0
    zf = HY.setdefault('cage_floor', 28.6)   # W0h stub top is z 27.3 -> 1.3 mm clear
    cage = bx(xc - cx_o, xc + cx_o, -cy_o, cy_o, zf, zp + 10.4)
    add_.append(cage)
    cr = fuse_all([cr] + add_)
    cr = cr.cut(bx(xc - cx_i, xc + cx_i, -cy_i, cy_i, zf + 1.2, zp + 20))                  # cage void (also through the plate)
    cr = cr.cut(bx(xc - cx_o - 0.5, xc - cx_i + 0.5, -4.0, 4.0, zf + 2.2, zf + 7.0))       # wire exit notch (forward)
    PARTS['BAT_cradle']['shape'] = largest_solid(cr.clean())
    PARTS['BAT_cradle']['note'] = 'FIXED on lower rails, detent 9; guide-wall segments (front + aft) with lead-in funnel, polarity key (aft right), floating XT90 socket cage, 2 detent dimples'
    PARTS['BAT_cradle']['kind'] = 'sled'
    zs = zf + 1.2 + 1.0                                          # socket sits 1 mm above cage floor
    sock = bx(xc - XT['L'] / 2, xc + XT['L'] / 2, -XT['W'] / 2, XT['W'] / 2, zs, zs + XT['H'])
    add('BAT_ref_XT90_socket', sock, 'M3', material='XT90-F', kind='ref', note=f'Amass XT90 (female) in the floating cage; mating face z={zs + XT["H"]:.1f}')
    zplug0 = zs + XT['H'] - XT['depth']                          # plug lower face when seated
    plug = bx(xc - XT['L'] / 2, xc + XT['L'] / 2, -XT['W'] / 2, XT['W'] / 2, zplug0, zplug0 + XT['H'])
    add('BAT_ref_XT90_plug', plug, 'M3', material='XT90-M', kind='ref', note='Amass XT90 (male) hung under the shoe tongue')
    ztd = zplug0 + XT['H']                                       # tongue deck bottom
    # ---- shoe (printed PETG 1.2 mm plate)
    sx1 = x0 + 94.4
    poly = [(x0 + 26.5, -WS), (x0 + 90.0 - 0.0, -WS), (sx1, -13.6), (sx1, WS), (x0 + 26.5, WS)]
    plate = prism_xy(poly, zp, zp + 1.2)
    for xx in (x0 + 45.0, x0 + 60.0, x0 + 75.0):
        plate = plate.cut(bx(xx - 5, xx + 5, -10, 10, zp - 1, zp + 3))
    for xs_ in (x0 + 40.0, x0 + 77.0):
        for s in (1, -1):
            plate = plate.cut(bx(xs_ - 4, xs_ + 4, min(s * 14.8, s * 16.6), max(s * 14.8, s * 16.6), zp - 1, zp + 3))      # strap notches
    parts = [plate]
    parts.append(bx(x0 + 93.2, sx1, -13.6, WS, zp + 1.2, zp + 11.0))                              # aft end wall
    parts.append(bx(x0 + 28.2, x0 + 30.2, -12.5, 12.5, zp, ztd + 1.2))                            # riser
    parts.append(bx(x0 + 4.0, x0 + 30.2, -12.5, 12.5, ztd, ztd + 1.2))                            # tongue (plug carrier)
    for (a, b) in ((x0 + 31.0, x0 + 35.0), (x0 + 84.0, x0 + 91.0)):                                  # side lips
        for s in (1, -1):
            parts.append(bx(a, b, min(s * 14.9, s * 16.1), max(s * 14.9, s * 16.1), zp + 1.2, zp + 9.0))
    bx_ = x0 + HY['bail_dx']
    zpk = zp + 1.2 + PK['H']                                                                     # pack top 64.8
    for s in (1, -1):
        parts.append(bx(bx_ - 2.0, bx_ + 2.0, min(s * 16.4, s * 18.0), max(s * 16.4, s * 18.0), zp + 1.2, zpk + 3.2))
    parts.append(bx(bx_ - 2.0, bx_ + 2.0, -18.0, 18.0, zpk + 0.6, zpk + 3.2))                      # crossbar over the pack
    parts.append(bx(bx_ - 1.5, bx_ + 1.5, -12.0, 12.0, zpk + 3.2, zpk + 13.2))                     # pinch tab (10 mm)
    parts.append(sphere((x0 + 88.0, WS - 0.1, zp + 0.6), 0.9)); parts.append(sphere((x0 + 88.0, -WS + 0.1, zp + 0.6), 0.9))   # detent bumps
    shoe = fuse_all(parts)
    shoe = shoe.cut(cyl((bx_, 0, zpk + 8), (bx_ + 0, 0, zpk + 8), 0.1)) if False else shoe
    add('BAT_shoe', largest_solid(shoe.clean()), 'M3', material='PETG', kind='sled',
        note='drop-in carrier for the pack: tongue carries the XT90 plug, pinch tab, 2 velcro strap notch pairs, keyed corner, detent bumps (needs supports under the tongue)')
    pack = bx(x0 + 31.0, x0 + 31.0 + PK['L'], -PK['W'] / 2, PK['W'] / 2, zp + 1.2, zpk)
    add('BAT_ref_pack_3S1000', pack, 'M3', material='LiPo', kind='ref', note='CNHL MiniStar 3S 1000 mAh 100C (28x29x62 mm listing envelope) - verify')
    # ---- cam latches (bar below the ledge, shaft through the lid, knob above the deck)
    zc = G.HATCH_Z
    for i, xcam in enumerate(HY['cam_x']):
        nm = ('front', 'rear')[i]
        bar = bx(xcam - 2.5, xcam + 2.5, -23.2, 23.2, zc - 2.0 - 1.9 - 0.4, zc - 2.0 - 0.4).cut(cyl((xcam, 0, zc - 6), (xcam, 0, zc), 1.8))
        zk = 82.2
        knob = cyl((xcam, 0, zk), (xcam, 0, zk + 3.2), 7.5).fuse(bx(xcam - 1.5, xcam + 1.5, -7.5, 7.5, zk + 3.2, zk + 4.6)) \
            .fuse(cyl((xcam, 0, zc - 2.4 - 1.9), (xcam, 0, zk + 0.1), 1.75))
        # bar locked = along y (engaged); pointer ridge also along y
        add(f'BAT_cam_bar_{nm}', bar, 'M3', material='PETG', kind='printed', note='glued to the knob shaft below the lid; engaged = along y (under the ledge), unlocked = along x')
        add(f'BAT_cam_knob_{nm}', knob, 'M3', material='PETG', kind='printed', note='quarter-turn knob, pointer ridge is parallel to the bar')
    # ---- interference audit (assembled)
    chk = {}
    def vol(a, b):
        try: return a.intersect(b).Volume()
        except Exception: return 0.0
    hull = PARTS['M3_hull_centre_battery_servo_bay']['shape'] if 'M3_hull_centre_battery_servo_bay' in PARTS else None
    SH, CR = PARTS['BAT_shoe']['shape'], PARTS['BAT_cradle']['shape']
    lid = PARTS['M3_H3_batt_hatch_lid']['shape']
    cams = [PARTS[f'BAT_cam_{k}_{n}']['shape'] for n in ('front', 'rear') for k in ('bar', 'knob')]
    chk['shoe_x_cradle'] = vol(SH, CR); chk['shoe_x_lid'] = vol(SH, lid)
    chk['plug_x_cradle'] = vol(plug, CR); chk['socket_x_cradle'] = vol(sock, CR); chk['plug_x_shoe'] = vol(plug, SH)
    chk['pack_x_shoe'] = vol(pack, SH); chk['pack_x_cradle'] = vol(pack, CR)
    chk['cams_x_shoe'] = sum(vol(c, SH) for c in cams); chk['cams_x_lid'] = vol(cams[0], lid) + vol(cams[2], lid)
    if hull is not None:
        chk['shoe_x_hull'] = vol(SH, hull); chk['cradle_x_hull'] = vol(CR, hull)
        chk['cradle_x_hull_note'] = 'rail dovetail blocks overlap the hull rails by design? (see cradle)'
    chk['socket_inside_cage_clear'] = (xc - cx_i, xc + cx_i, cy_i)
    for k_, v_ in list(PARTS.items()):
        if k_.startswith('W0') and v_.get('kind') != 'ref' and 'outer' not in k_:
            try:
                chk['cradle_x_' + k_] = vol(CR, v_['shape']); chk['cradle_dn1mm_x_' + k_] = vol(CR.translate(V(0, 0, -1.0)), v_['shape'])
            except Exception: pass
    HY['bat_audit'] = chk
    HY['bat'] = dict(zp=zp, zpk=zpk, zs=zs, zplug0=zplug0, ztd=ztd, xc=xc, pack_x=(x0 + 31.0, x0 + 31.0 + PK['L']), pack_cx=x0 + 31.0 + PK['L'] / 2, pack_cz=zp + 1.2 + PK['H'] / 2,
                     shoe_x=(x0 + 4.0, sx1), tab_top=zpk + 13.2, cage_floor=zf)
    log('battery_system audit', json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in chk.items()}))

def vent_lid():
    """vent notches at each lid's aft high point (H2: ESC/FC + BEC heat, H4: servo bay breathing) + drip baffle underneath."""
    for nm, (x0, x1) in (('M2_hatch_lid', G.HATCHES['H2']['x']), ('M3_H4_hatch_lid', G.HATCHES['H4']['x'])):
        lid = PARTS[nm]['shape']
        for k in range(3):
            yy = -6 + 6 * k
            lid = lid.cut(bx(x1 - 22, x1 - 8, yy - 0.75, yy + 0.75, 60, 120))
        baf = bx(x1 - 26, x1 - 4, -11, 11, G.HATCH_Z - 4.5, G.HATCH_Z - 3.5).fuse(bx(x1 - 26, x1 - 25, -11, 11, G.HATCH_Z - 4.5, G.HATCH_Z + 0.5)) \
            .fuse(bx(x1 - 26, x1 - 4, 10, 11, G.HATCH_Z - 4.5, G.HATCH_Z + 0.5)).fuse(bx(x1 - 26, x1 - 4, -11, -10, G.HATCH_Z - 4.5, G.HATCH_Z + 0.5))
        lid = lid.fuse(baf)
        PARTS[nm]['shape'] = largest_solid(lid.clean()); PARTS[nm]['note'] = 'gasketed (1 mm closed-cell tape), 3 vent notches + drip baffle'

# ---------------------------------------------------------------- h3 wall thinning (do not change G.T: joints/collars/rails still use 1.0)
T_UPPER = 0.8          # mm; two 0.4 mm LW-PLA perimeters
Z_THIN = 40.0          # keel/bottom below this stays 1.0 mm
BAND = 8.0             # 1.0 mm keep-out around hatch coamings and handling bands (mm)
HY['T_upper'] = T_UPPER; HY['z_thin'] = Z_THIN; HY['coaming_band_mm'] = BAND

def thin_upper_walls(sh, name, x0, x1, outer):
    """Remove the inner 0.2 mm of the 1.0 mm skin above z=40, except joint zones, hatch coamings, upper-rail roots, and local handling bands."""
    xa = x0 + (4.0 if name == 'M1' else (G.L_SP + 3.0))
    xb = x1 - (G.L_SP + 3.0 if name != 'M5' else 4.0)
    if xb <= xa + 8:
        return sh, 0.0
    inner_thin = B.hloft_any(xa, xb, T_UPPER)
    inner_full = B.hloft_any(xa, xb, G.T)
    skin = inner_thin.cut(inner_full)
    cutter = skin.intersect(bx(xa, xb, -80, 80, Z_THIN, 200))
    # hatch coaming stays 1.0 mm (frame around the opening, not the lid itself)
    for hn, h in G.HATCHES.items():
        if h.get('mod') != name:
            continue
        hx0, hx1 = h['x']; hw = G.HATCH_HALF_W; zc = G.HATCH_Z
        frame = bx(hx0 - BAND, hx1 + BAND, -hw - BAND, hw + BAND, zc - 8, 200)
        opening = bx(hx0, hx1, -hw, hw, zc - 8, 200)
        cutter = cutter.cut(frame.cut(opening))
    # upper-rail root (z 60) stays 1.0 so the dovetail isn't undercut
    cutter = cutter.cut(bx(xa, xb, -80, 80, 52.0, 68.0))
    # stuffing-tube bosses (M3, z 44) and side handling
    if name == 'M3':
        for xe in (HY['x_exit_ail'], HY['x_exit_flap']):
            cutter = cutter.cut(bx(xe - 8, xe + 8, -80, 80, 40, 52))
        # handling band at the wing-root / mid-M3 sides (you pick the boat up here)
        cutter = cutter.cut(bx(318, 330, -80, 80, 40, 200))
        cutter = cutter.cut(bx(450, 458, -80, 80, 40, 200))
    if name == 'M5':
        F = G.FIN; xl, c = B.fin_x(F['z_root'])
        cutter = cutter.cut(bx(xl - 8, xl + 0.8 * c + 8, -16, 16, 55, 200))
    v0 = sh.Volume()
    try:
        sh2 = sh.cut(cutter)
        if not sh2.Solids():
            log('thin_upper_walls empty', name); return sh, 0.0
        sh = sh2
    except Exception as e:
        log('thin_upper_walls failed', name, str(e)); return sh, 0.0
    try:
        sh = largest_solid(sh.clean())
    except Exception:
        pass
    dv = v0 - sh.Volume()
    log(f'thin_upper_walls {name}: removed {dv/1000:.2f} cm3')
    return sh, dv

def thin_fin():
    """Fin fairing walls 1.0 -> 0.8 mm; keep tongue, servo-pocket walls, pylon, nacelle, stub."""
    nm = 'T0_fin_nacelle_pylon'
    if nm not in PARTS:
        return
    F = G.FIN; z0, z1 = F['z_root'], F['z_top']
    fi08 = B.fin_loft(z0 + T_UPPER, z1 - T_UPPER, 'main', T_UPPER)
    fi10 = B.fin_loft(z0 + G.T, z1 - G.T, 'main', G.T)
    if fi08 is None or fi10 is None:
        log('thin_fin skipped (loft failed)'); return
    cutter = fi08.cut(fi10)
    # keep a 10 mm root band (tongue / M5 socket load path)
    cutter = cutter.cut(bx(0, 2000, -40, 40, z0 - 2, z0 + 10))
    # keep servo pocket zones
    for zz in (z0 + 14.0, z1 - 16.0):
        xlz, cz = B.fin_x(zz); xc = xlz + 0.45 * cz
        cutter = cutter.cut(bx(xc - 14, xc + 14, -20, 20, zz - 16, zz + 16))
    sh = PARTS[nm]['shape']; v0 = sh.Volume()
    try:
        sh2 = largest_solid(sh.cut(cutter).clean())
        PARTS[nm]['shape'] = sh2
        log(f'thin_fin: removed {(v0 - sh2.Volume())/1000:.2f} cm3')
        HY['thin_fin_cm3'] = (v0 - sh2.Volume()) / 1000
    except Exception as e:
        log('thin_fin failed', str(e))

def thin_lids():
    """Trim the inner 0.2 mm of each lid (keep a 3 mm 1.0 mm-thick perimeter band)."""
    for nm, (x0, x1) in (('M2_hatch_lid', G.HATCHES['H2']['x']),
                          ('M3_H3_batt_hatch_lid', G.HATCHES['H3']['x']),
                          ('M3_H4_hatch_lid', G.HATCHES['H4']['x'])):
        if nm not in PARTS: continue
        lid = PARTS[nm]['shape']; v0 = lid.Volume()
        hw = G.HATCH_HALF_W
        try:
            inner = B.hloft_any(x0 - 2, x1 + 2, T_UPPER)
            core = bx(x0 + 3.0, x1 - 3.0, -hw + 3.0, hw - 3.0, G.HATCH_Z - 1, 200)
            lid2 = lid.cut(inner.intersect(core))
            PARTS[nm]['shape'] = largest_solid(lid2.clean())
            log(f'thin_lids {nm}: removed {(v0 - PARTS[nm]["shape"].Volume())/1000:.2f} cm3')
        except Exception as e:
            log('thin_lids failed', nm, str(e))

def rib_lids():
    """0.8 mm lids get 1.2 x 1.6 mm underside ribs + 1.0 mm cam/screw pads so they don't oil-can under the gasket."""
    zc = G.HATCH_Z
    jobs = []
    if 'M2_hatch_lid' in PARTS:
        jobs.append(('M2_hatch_lid', G.HATCHES['H2']['x'], False))
    if 'M3_H3_batt_hatch_lid' in PARTS:
        jobs.append(('M3_H3_batt_hatch_lid', G.HATCHES['H3']['x'], True))
    if 'M3_H4_hatch_lid' in PARTS:
        jobs.append(('M3_H4_hatch_lid', G.HATCHES['H4']['x'], False))
    for nm, (x0, x1), cams in jobs:
        lid = PARTS[nm]['shape']
        ribs = []
        # two longitudinal ribs and one cross rib, under the lid (z just below the inner skin)
        for yy in (-8.0, 8.0):
            ribs.append(bx(x0 + 4, x1 - 4, yy - 0.6, yy + 0.6, zc - 1.6, zc + 0.2))
        xm = 0.5 * (x0 + x1)
        ribs.append(bx(xm - 0.6, xm + 0.6, -12, 12, zc - 1.6, zc + 0.2))
        if cams:
            for xc in HY['cam_x']:
                ribs.append(cyl((xc, 0, zc - 1.6), (xc, 0, zc + 0.2), 5.0))   # 1.0-ish pad around the shaft
        add_r = fuse_all(ribs).intersect(bx(x0 + 1, x1 - 1, -G.HATCH_HALF_W + 1, G.HATCH_HALF_W - 1, zc - 2.0, zc + 0.4))
        lid = lid.fuse(add_r)
        PARTS[nm]['shape'] = largest_solid(lid.clean())
        note = PARTS[nm].get('note') or ''
        PARTS[nm]['note'] = (note + '; h3: 0.8 mm skin + underside ribs, 1.0 mm coaming on the hull').strip('; ')


def main():
    B.build_wing(); B.build_floats(); B.build_tail()
    hybrid_wing(); hybrid_floats(); hybrid_tail()
    thin_fin()
    env = B.w0_envelope()
    for name, (x0, x1) in G.MODX.items():
        log('module', name)
        sh, outer, feats = B.hull_module(name, x0, x1)
        if name in ('M2', 'M3', 'M4'):
            sh = B.add_rails(sh, outer, x0 + G.T + 0.2, x1 - (G.L_SP + 0.2), feats)
        if name in ('M3', 'M4'):
            sh = sh.cut(env); feats = [f.cut(env) for f in feats]
        if name == 'M3':
            for (x, y) in ((322.0, 21.0), (322.0, -21.0), (470.0, 21.0), (470.0, -21.0)):
                yy = 1 if y > 0 else -1; zt = 30.0 if x < 400 else 12.0
                boss = cyl((x, y, zt - 6), (x, y, zt + 8), 3.0).fuse(bx(x - 2.5, x + 2.5, min(y, yy * 29.5), max(y, yy * 29.5), zt - 6, zt + 8)).intersect(outer).cut(env)
                boss = boss.cut(cyl((x, y, zt - 10), (x, y, zt + 8 - 1.5), G.M2_INS['hole'] / 2))
                feats.append(boss); sh = sh.fuse(boss)
            sh, feats = m3_extras(sh, outer, feats)
        if name == 'M1':
            sh, f2 = B.edf_install(sh, outer); feats += f2
        if name == 'M2':
            inner = B.hloft_any(x0 + G.T, x0 + 40, G.T)
            shelf = bx(x0 + G.T, x0 + 34, -22, 22, 62.0, 63.6).intersect(inner)
            cupw = bx(x0 + 3, x0 + 25, -21, -5, 63.6, 70.0).cut(bx(x0 + 4.2, x0 + 23.8, -19.8, -6.2, 63.6, 71.0))
            gus = [bx(x0 + G.T, x0 + 34, s_ * 20.5 - 0.8, s_ * 20.5 + 0.8, 50.0, 63.6).intersect(inner) for s_ in (1, -1)]
            sh_ = fuse_all([shelf, cupw] + gus); feats.append(sh_); sh = sh.fuse(sh_)
        for hn, h in G.HATCHES.items():
            if h['mod'] == name:
                if hn == 'H3': sh = hatch_tf(sh, outer, h['x'], 'M3_H3', feats)
                elif hn == 'H4': sh = B.hatch(sh, outer, h['x'], 'M3_H4', feats)
                else: sh = B.hatch(sh, outer, h['x'], name, feats)
        sh = B.bulkhead_windows(sh, x0, name)
        if name == 'M5':
            F = G.FIN; xl, c = B.fin_x(F['z_root']); tp = B.fin_sec(c, 'main', 1.0 - 0.2)
            sock_v = loft([section_wire_xy(tp, xl, 0, F['z_root'] - 8.3), section_wire_xy(tp, xl, 0, F['z_root'] + 3)], ruled=True)
            sock_w = bx(xl - 2, xl + 0.7 * c + 2, -9.5, 9.5, F['z_root'] - 10.0, F['z_root'] + 1).intersect(outer)
            feats.append(sock_w); sh = sh.fuse(sock_w).cut(sock_v)
            for xx in (xl + 0.25 * c, xl + 0.55 * c):
                b = G.hull_params(xx, True)[0]
                for s in (1, -1):
                    t = cyl((xx, s * (b + 1), 77.0), (xx, s * 5.0, 77.0), 2.4).intersect(outer); feats.append(t); sh = sh.fuse(t).cut(sock_v)
                sh = sh.cut(cyl((xx, b + 2, 77.0), (xx, -b - 2, 77.0), G.M2_CLR / 2))
            sh = sh.cut(cyl((xl + 0.3 * c, 0, 60), (xl + 0.3 * c, 0, F['z_root'] - 7), 3.0))
        sh, _dv = thin_upper_walls(sh, name, x0, x1, outer)
        PARTS['_' + name + '_outer'] = dict(shape=outer)
        add(f'{name}_hull_' + dict(M1='bow_edf_swingnose', M2='fwd_esc_power_bay', M3='centre_battery_servo_bay', M4='aft_step', M5='tailcone_fin_socket')[name],
            largest_solid(sh.clean()), name, feats=feats)
    vent_lid()
    thin_lids()
    rib_lids()
    # sleds: battery unchanged; ESC/FC unchanged; upper avionics shortened (servos hang aft of 452); PAB/5 A BEC sled on the lower rails
    # hybrid layout (CG): battery moves aft to the M3 lower rails under the extended H3; ESC/FC + PAB/BEC move to M2 (short EDF leads);
    # no upper M3 sled (GPS on the lid underside); walk/run pockets (O4 TX, Meshtastic) on the M4 aft sled
    B.sled('SLED_esc_fc_M2', 196.0, 256.0, G.Z_RAIL[0], posts=[(226 + dx, dy) for dx in (-15.25, 15.25) for dy in (-15.25, 15.25)], mod='M2')
    B.sled('SLED_pab_bec_M2', 259.0, 295.0, G.Z_RAIL[0], mod='M2')
    battery_system()
    B.sled('SLED_aft_M4', 504.0, 576.0, G.Z_RAIL[1], mod='M4', cups=[(526.0, 35.0, 35.0, 6.0), (561.0, 18.0, 16.0, 6.0)])
    json.dump(HY, open(os.path.join(B.OUT, 'hybrid_params.json'), 'w'), indent=1)
    B.export()

if __name__ == '__main__':
    main()
