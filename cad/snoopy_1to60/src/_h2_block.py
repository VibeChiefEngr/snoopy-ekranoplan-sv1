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
