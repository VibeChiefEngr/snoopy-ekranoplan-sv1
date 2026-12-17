"""v6.5 iteration 2: H2 keelson (2 mm top, 8 mm base fillets), H4a floor/outer-wall corner fillets, W1L/W1R key-pocket jacket + aft skin to 60 mm."""
import os, sys
__file__ = os.path.abspath('v65/make_v65_fixes.py'); A = sys.argv[1:]; sys.argv = ['x', 'NONE']
exec(open('v65/make_v65_fixes.py').read())
if 'H2' in A:
    H = imp(f'{HULL}/H2_battery_avionics_bay.step'); v0 = H.Volume()
    segs = sec_segments(H, 1, 0.0, 80); P = np.vstack([s for s in segs if s[:, 2].max() < 5])
    xs = np.arange(252.5, 455.51, 10.15); wires = []
    for x in xs:
        m = np.abs(P[:, 0] - x) < 1.2; z0 = P[m, 2].max(); t = 0.69   # inner V slope (34.7 deg)
        prof = [(-4.0, z0 + t * 4.0 - 0.35), (-1.0, z0 + 4.0), (1.0, z0 + 4.0), (4.0, z0 + t * 4.0 - 0.35), (0.0, z0 - 0.35)]
        wires.append(cq.Wire.makePolygon([V(x, y, z) for y, z in prof], close=True))
    ks = cq.Solid.makeLoft(wires, True)
    S = H.fuse(ks)
    save('H2_battery_avionics_bay_v65', S, 'LWPLA', 0.62, f'v6.5: keelson x 252.5-455.5: 2 mm wide x 4 mm tall keel stringer with 45-ish fillets to an 8 mm base (iteration 2; the plain 2x4 stringer gave SF 1.97); dV {(S.Volume()-v0)/1000:+.2f} cm3', [1, 0, 0], 'shop_next/hull_v6_parts/H2_battery_avionics_bay.step')
if 'H4a' in A:
    H = imp(f'{OUT}/H4a_servo_bay_v65.step'); v0 = H.Volume(); FL = 3.5
    for sg in (1, -1):
        yw = sg * 48.4; d = -sg
        pts = [(yw - d * 0.3, 0.9), (yw + d * FL, 0.9), (yw - d * 0.3, 0.9 + FL + 0.3)]
        f = cq.Workplane('YZ', origin=(690.5, 0, 0)).polyline(pts).close().extrude(728.0 - 690.5).val()
        H = H.fuse(f)
    note = json.load(open(JP))['H4a_servo_bay_v65']['note'].split('; dV')[0]
    save('H4a_servo_bay_v65', H, 'LWPLA', 0.62, note + f' + iteration 2: {FL:g} mm fillet in each stub floor/outer-wall corner, x 690.5-728; dV {(H.Volume()-v0)/1000 + 0.69:+.2f} cm3 total', [1, 0, 0], 'shop_next/hull_v6_parts/H4a_servo_bay.step')
if 'W1' in A:
    os.environ['W1_L'] = '60'
    for side, sg in (('L', 1), ('R', -1)):
        W = imp(f'{HI}/regen_v6/W1{side}_wing_inboard.step'); v0 = W.Volume()
        shells = W.Shells(); vols = [abs(cq.Solid.makeSolid(s).Volume()) for s in shells]; io = int(np.argmax(vols))
        voids = []
        for i, s in enumerate(shells):
            if i == io: continue
            v = cq.Solid.makeSolid(s)
            if v.Volume() < 0: v = cq.Solid(v.wrapped.Reversed())
            voids.append(v)
        LA, TS = 60.0, 1.2
        def band(ya, yb, a):
            pts = [(a + 0.07362 * ya - LA, ya), (a + 0.07362 * yb - LA, yb), (a + 0.07362 * yb + 30, yb), (a + 0.07362 * ya + 30, ya)]
            if sg < 0: pts = [(x, -y) for x, y in pts]
            return prism_xy(Polygon(pts).buffer(0), -0.5, TS)
        B = band(49.0, 148.5, 746.0).fuse(band(148.5, 277.0, 746.0 - 37.95))
        y0, y1 = (49.0, 78.5) if sg > 0 else (-78.5, -49.0)
        J = box(630.5, 655.7, y0, y1, 6.8, 22.8)      # 4 mm solid jacket around the wing-key pocket (key box 634.5-651.7, 49.4-72.5, 10.8-18.8)
        add = [v.intersect(B) for v in voids] + [v.intersect(J) for v in voids]
        add = [a for a in add if a.Volume() > 1e-3]
        S = W.fuse(*add)
        save(f'W1{side}_wing_inboard_v65', S, 'LWPLA', 0.62, f'v6.5: bottom skin 1.2 mm (was 0.8) over the aft 60 mm + cells filled solid within 4 mm around the wing-key pocket (iteration 2); all added inside closed cells only; dV {(S.Volume()-v0)/1000:+.2f} cm3', [0, 1, 0], f'regen_v6/W1{side}_wing_inboard.step')
