"""Parametric stand-ins ('vendor_<part>_ENVELOPE') for purchased parts with no downloadable STEP. Local frames noted per builder."""
import math, numpy as np, cadquery as cq
V = cq.Vector
IN = 25.4
def cyl(p0, p1, r, ri=0.0):
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0
    s = cq.Solid.makeCylinder(r, float(np.linalg.norm(d)), V(*p0), V(*d))
    if ri > 0: s = s.cut(cq.Solid.makeCylinder(ri, float(np.linalg.norm(d)), V(*p0), V(*d)))
    return s
def box(x0, x1, y0, y1, z0, z1): return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
def hexprism(af, z0, z1, ri=0.0):
    s = cq.Workplane('XY').workplane(offset=z0).polygon(6, af / math.cos(math.radians(30))).extrude(z1 - z0).val()
    return s.cut(cyl((0, 0, z0 - 1), (0, 0, z1 + 1), ri)) if ri else s

# ---- fasteners (McMaster 91292A112 / A114 ISO 4762 socket head, 94180A331 heat-set insert) ----
def m3_socket_screw(L):
    """head underside at z=0, shank to z=-L, head to z=+3.0 (ISO 4762 M3: dk 5.5, k 3.0, s 2.5)"""
    head = cyl((0, 0, 0), (0, 0, 3.0), 2.75).cut(hexprism(2.5, 1.5, 3.1))
    return head.fuse(cyl((0, 0, -L), (0, 0, 0.01), 1.5))
def m3_insert(L=4.6, od=4.0):
    """brass tapered heat-set insert as installed: top face at z=0, extends to z=-L, bore 3.0 (thread major)"""
    return cyl((0, 0, -L), (0, 0, 0), od / 2, 1.5)
def oring_ring(poly_xy, z_top, w=2.4, h=1.5):
    """as-installed (compressed) O-ring cord ring along a shapely polygon exterior; rect section w x h flush with the flange top"""
    from shapely.geometry import Polygon
    outer = poly_xy.buffer(w / 2, join_style=1); inner = poly_xy.buffer(-w / 2, join_style=1)
    ring = outer.difference(inner)
    def ex(p):
        pts = [cq.Vector(x, y, z_top - h) for x, y in list(p.exterior.coords)[:-1]]
        return cq.Workplane('XY').polyline([(x, y) for x, y in list(p.exterior.coords)[:-1]]).close().extrude(h).translate((0, 0, z_top - h)).val()
    geoms = [ring] if ring.geom_type == 'Polygon' else list(ring.geoms)
    out = None
    for g in geoms:
        s = ex(g)
        for hole in g.interiors:
            hp = Polygon(hole)
            s = s.cut(ex(hp))
        out = s if out is None else out.fuse(s)
    return out

# ---- glands (Lapp SKINTOP SL, datasheet: PG9 S1109 SW19 thread 8 total C 36; PG7 S1107 SW15 thread 8 total ~32) ----
GL = {'PG9': dict(thread_d=15.2, sw=19.0, tl=8.0, total=36.0, nut_t=4.0, dome_d=21.0, cable=8.0),
      'PG7': dict(thread_d=12.5, sw=15.0, tl=8.0, total=32.0, nut_t=3.5, dome_d=17.0, cable=6.5)}
def gland(typ):
    """axis +Z; z=0 = outer wall face; thread/body seats z in [-tl,0]... local: body (hex+dome) z 0..total-tl on the + side, thread z -tl..0, locknut z -tl..-tl+nut_t (inside)"""
    g = GL[typ]; hex_h = 6.0
    thread = cyl((0, 0, -g['tl']), (0, 0, 0), g['thread_d'] / 2, g['cable'] / 2)
    hexb = hexprism(g['sw'], 0, hex_h, g['cable'] / 2)
    dome = cyl((0, 0, hex_h), (0, 0, g['total'] - g['tl'] - 1.0), g['dome_d'] / 2, g['cable'] / 2)
    cap = cyl((0, 0, g['total'] - g['tl'] - 1.0), (0, 0, g['total'] - g['tl']), g['cable'] / 2 + 2.2, g['cable'] / 2)
    nut = hexprism(g['sw'], -g['tl'] - g['nut_t'] + 1.6, -g['tl'] + 1.6 + 0.0, g['thread_d'] / 2)   # locknut sits on the inner face (wall 1.6)
    return thread.fuse(hexb).fuse(dome).fuse(cap), nut
def barb():
    """pitot/static barb: axis +Z, z=0 outer face; 5.0 mm nipple through wall + 8 mm hose barb outside"""
    return cyl((0, 0, -3.0), (0, 0, 9.0), 2.5, 1.2)

# ---- propulsion ----
def himax_cr2816():
    """axis +X (front = -X side, shafts toward -X). origin = rear face of the can on the axis. Can dia 27.8 x 65 (Himax listing: 27.8 dia, 65 mm); two coaxial shafts"""
    can = cyl((-65, 0, 0), (0, 0, 0), 13.9)
    outer = cyl((-65 - 12.0, 0, 0), (-64, 0, 0), 4.0)           # outer (rear-prop) shaft tube
    inner = cyl((-65 - 37.0, 0, 0), (-64, 0, 0), 2.0)           # inner (front-prop) shaft
    return can.fuse(outer).fuse(inner)
def prop_apc(d_in=8.0, pitch_in=6.0, hub_d=18.0, hub_t=8.0, phase_deg=0.0, bore=2.0):
    """2-blade APC-style prop, axis X, hub centred x=0; blades radial in Y/Z plane, flat plates with tapered chord and pitch twist"""
    R = d_in * IN / 2; hub = cyl((-hub_t / 2, 0, 0), (hub_t / 2, 0, 0), hub_d / 2, bore)
    blades = None
    for k in (0, 1):
        # blade along +Z: planform trapezoid-ellipse in (chord=Y, span=Z); pitch tilt about Z by atan(P/(2*pi*0.75R))
        sec = [(r, c) for r, c in ((hub_d / 2 - 1, 11.0), (0.30 * R, 17.0), (0.60 * R, 16.5), (0.85 * R, 12.0), (R - 1.5, 5.0))]
        pts_le = [(c / 2, r) for r, c in sec]; pts_te = [(-c / 2, r) for r, c in sec][::-1]
        wp = cq.Workplane('YZ').polyline(pts_le + pts_te).close().extrude(1.6).translate((-0.8, 0, 0)).val()
        tilt = math.degrees(math.atan2(pitch_in * IN, 2 * math.pi * 0.75 * R))
        wp = wp.rotate(V(0, 0, 0), V(0, 0, 1), 90 - tilt)  # chord direction twisted so the blade face is inclined ~tilt to the disc plane (envelope accuracy)
        wp = wp.rotate(V(0, 0, 0), V(1, 0, 0), 180 * k + phase_deg)
        blades = wp if blades is None else blades.fuse(wp)
    return hub.fuse(blades)
def sweep_disc(d_in=8.0, t=4.0):
    """clearance proxy: swept disc of the prop, axis X, centred x=0"""
    return cyl((-t / 2, 0, 0), (t / 2, 0, 0), d_in * IN / 2)
def spinner():
    return cq.Solid.makeCone(14.0, 2.0, 30.0, V(0, 0, 0), V(-1, 0, 0))   # base at x=0 (r14), tip at x=-30
def spinner_slotted():
    cone = spinner(); cut = None
    for z0, z1 in ((4.0, 32.0), (-32.0, -4.0)):
        b = box(-12.0, 2.5, -13.0, 13.0, z0, z1); cut = b if cut is None else cut.fuse(b)
    return cone.cut(cut)
def edf_xfly50(L=75.0):
    """XFly Galaxy X5 50 mm 12-blade EDF + 2627 outrunner: axis +X, x=0 = intake lip. channel OD 52.5 ID 49 x 38.6; stator hub + motor 26.5 x 27 behind; exhaust tube OD 52.5 to total L"""
    channel = cyl((0, 0, 0), (38.6, 0, 0), 26.25, 24.5)
    fan = cyl((6, 0, 0), (14, 0, 0), 24.5, 6.0)                        # 12-blade rotor disc
    hub = cyl((0, 0, 0), (38.6, 0, 0), 12.0)                           # centre body
    motor = cyl((14, 0, 0), (L - 4, 0, 0), 13.25)                      # 2627 can
    spokes = cyl((30, 0, 0), (34, 0, 0), 24.8, 10.0)                   # stator vanes ring
    tube = cyl((38.6, 0, 0), (L, 0, 0), 26.25, 24.5)
    return channel.fuse(fan).fuse(hub).fuse(motor).fuse(spokes).fuse(tube)
def lipo_pack(L=138.0, W=43.0, H=33.0, r=3.0):
    """CNHL 4S 3300 (per CAD BATT 138 x 43 x 33), long axis X; origin = pack centre; XT60 + 60 mm of 12 AWG lead out the +X end are separate"""
    return cq.Workplane('XY').box(L, W, H).edges('|X').fillet(r).edges('|Y or |Z').fillet(1.0).val()
def xt60_pair(stub=30.0): 
    """XT60 mated pair: 16 x 8 x 15.6 (body 15.6 L x 8.0 W x 10.0 H housing + pigtail stub); axis X"""
    return box(0, 15.6, -4.0, 4.0, -5.0, 5.0).fuse(cyl((15.6, 0, 0), (15.6 + stub, 0, 0), 2.3))
def hookloop_strap_loop(path_yz, width=25.4, t=1.6):
    """polyline strap (y,z) extruded along X by width; origin centre x=0"""
    shp = None
    for (y0, z0), (y1, z1) in zip(path_yz[:-1], path_yz[1:]):
        b = box(-width / 2, width / 2, min(y0, y1) - t / 2, max(y0, y1) + t / 2, min(z0, z1) - t / 2, max(z0, z1) + t / 2)
        shp = b if shp is None else shp.fuse(b)
    return shp.clean()
def wheel_foam(d_in, w):
    """Du-Bro style lightweight foam wheel, axis Y, centred; hub bore 3.2"""
    R = d_in * IN / 2
    tire = cyl((0, -w / 2, 0), (0, w / 2, 0), R, R * 0.72)
    hub = cyl((0, -w / 2, 0), (0, w / 2, 0), R * 0.72, 1.6).cut(cyl((0, -w, 0), (0, w, 0), R * 0.55, 1.6)).fuse(cyl((0, -w / 2, 0), (0, w / 2, 0), 4.0, 1.6))
    web = cyl((0, -w * 0.15, 0), (0, w * 0.15, 0), R * 0.72, 1.6)
    return tire.fuse(web)
def collar(d=3.175, od=6.5, t=3.0): return cyl((0, -t / 2, 0), (0, t / 2, 0), od / 2, d / 2)

# ---- avionics envelopes ----
def mb7040_500():
    """MaxBotix MB7040-500 (1 in NPS housing, dia 38.2? -> datasheet body dia 22 + NPS thread nut). Modeled: housing dia 22.1 x 33.1 long + hex nut AF 38?.. kept to dia 38.2 per datasheet total; axis +Z sensing face at z=0 pointing -Z"""
    return cyl((0, 0, 0), (0, 0, 33.1), 19.1, 0.0).cut(cyl((0, 0, -1), (0, 0, 4), 14.0))
def holybro_sik_100mw():
    """28 x 53 x 10.7 (docs.holybro.com / Holybro store), antenna not modeled; X long"""
    return box(-26.5, 26.5, -14, 14, -5.35, 5.35)
def rp1_ver2():
    """RadioMaster RP1 Ver.2: 13 x 11 x 3 mm (+ 65 mm U.FL antenna not modeled)"""
    return box(-6.5, 6.5, -5.5, 5.5, -1.5, 1.5)
def matek_aspd4525():
    """Matek ASPD-4525 board 20 x 20 x 1.6 + sensor body 12 x 8 x 5 + two 3.4 mm dia barbs (13 mm long) on the +X edge; origin = board centre, board bottom z=0"""
    b = box(-10, 10, -10, 10, 0, 1.6).fuse(box(-6, 6, -4, 4, 1.6, 6.6))
    for yy in (-4.0, 4.0): b = b.fuse(cyl((6, yy, 4.2), (13, yy, 4.2), 1.7))
    return b
def pitot_tube(L=70.0):
    """Matek pitot: dia 4 body tube along +X, tip toward -X; origin = tip; static ports ignored"""
    return cyl((0, 0, 0), (L, 0, 0), 2.0, 1.0).fuse(cyl((L, 0, 0), (L + 12, 0, 0), 3.2, 1.5))
def runcam_thumb2():
    """RunCam Thumb 2 body (listing: 26 x 27.5 x 55); lens along -X; X=55 long, Y=26 wide, Z=27.5 high"""
    return box(-27.5, 27.5, -13, 13, -13.75, 13.75).cut(box(-27.6, -22, -6, 6, -6, 6)).fuse(cyl((-27.5, 0, 0), (-31, 0, 0), 6.0))
def dji_o4_lite():
    """DJI O4 Air Unit Lite: board 30 x 30 x 6 (+ camera 13.4 x 12.4 x 16.5 on short flex)"""
    return box(-15, 15, -15, 15, 0, 6)
def dji_o4_cam():
    return box(-6.7, 6.7, -6.2, 6.2, 0, 16.5)
def holybro_dlvr():
    """Holybro DroneCAN DLVR airspeed sensor: board ~ 30 x 20 x 10 (approx, product page)"""
    return box(-15, 15, -10, 10, 0, 10)
