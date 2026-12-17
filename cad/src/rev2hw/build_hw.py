"""Rev 2.1 hardware layer: place purchased parts (vendor STEP where downloadable, else parametric ENVELOPE) in the rev 2.1 assembly.
Stages (each cached): layout -> placements.json ; export STEP ; clash report.  Usage: build_hw.py layout|export|clash"""
import sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__))) if False else None
sys.path[:0] = ['src/rev2hw', 'src', 'src/rev2']
from hwlib import *
import envelopes as EN
import params2 as P, common as C
from shapely.geometry import Polygon, box as sbox, Point
from shapely import affinity

OUTD = os.path.join(CAD, 'cad_out_rev2')
ITEMS = []     # dict(name, cat, group, kind, key|builder, M(list), mass_g, proxy)
CAT = {}       # catalog rows
def cat(cid, part, pn, status, src, dims, mass_g, note=''):
    CAT[cid] = dict(id=cid, part=part, pn=pn, status=status, source=src, dims=dims, mass_g=mass_g, note=note, qty=0)
def vmesh(key): return pickle.load(open(os.path.join(CACHE, 'mesh_' + key + '.pkl'), 'rb'))
_envc = {}
def env(builder, *a):
    k = (builder.__name__, a)
    if k not in _envc:
        sh = builder(*a); bb = sh.BoundingBox()
        _envc[k] = dict(shape=sh, meshes=mesh_of(sh, 0.1, 0.35), bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
    return _envc[k]
def vend(key): return dict(key=key, **vmesh(key))
def ctr(d): b = d['bbox']; return np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
def add(name, cid, group, d, anchor, rots, pos, proxy=False, color=None):
    M = make_M(anchor, rots, pos)
    ITEMS.append(dict(name=name, cat=cid, group=group, d=d, M=M, proxy=proxy, color=color))
    if not proxy: CAT[cid]['qty'] += 1
    return ITEMS[-1]
def world_meshes(it): return [(xf(v, it['M']), f) for v, f in it['d']['meshes']]

# ---------- catalog (per part type) ----------
S_RAW = 'https://github.com'
cat('sv1250', 'Savox SV-1250MGP HV mini digital servo (SV-1250MG+ model file)', 'SV-1250MGP', 'vendor_STEP', 'https://savox-servo.com/en/product/SV-1250MGplus/ (STEP link -> dropbox SV-1250MGP.STEP)', 'bbox 48.4x33.9x15.0 incl. ears+spline', 29.6, 'flaps x2, elevators x2')
cat('sw0250', 'Savox SW-0250MGP waterproof micro servo', 'SW-0250MGP', 'vendor_STEP', 'https://savox-servo.com/en/product/SW-0250MGplus/ (STEP link -> dropbox SW-0250MGP.STEP)', 'bbox 40.0x40.2x14.0', 25.0, 'ailerons x2, bow outlets x2')
cat('x10', 'KST X10 Mini V8.0 HV digital servo', 'KST-0108 X10 Mini V8', 'vendor_STEP', 'https://www.kst-servo-shop.de/KST-X10MINI-V8.0-Softstart-HV-7.5kg.cmat8.4V/KST-0108 (KST_0108_X10Mini_DM_STEP.zip)', 'bbox 42.0x10.0x39.3', 23.0, 'rudder')
cat('fpv', 'ARK FPV flight controller', 'ARK FPV Rev 1.0', 'vendor_STEP', 'https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_FPV/model (ARK_FPV_Rev_1.0.step, LFS media URL)', '36.5x36.0x8.3', 7.5)
cat('pab', 'ARK 12S PAB power module', 'ARK 12S PAB Rev 3.0', 'vendor_STEP', 'https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_12S_PAB_Power_Module/model', '38.1x22.0x11.3', 11.5)
cat('esc', 'ARK 4IN1 ESC (solder variant, rev 3.1)', 'ARK 4IN1 ESC Rev 3.1', 'vendor_STEP', 'https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_4IN1_ESC/model (ARK_4_IN_1_ESC_Rev_3.1.step); docs: 43.0x40.5x7.6', '43.0x41.0x7.6', 14.5)
cat('cannode', 'ARK CANnode (DroneCAN -> 8 PWM)', 'ARK CANnode Rev 1', 'vendor_STEP', 'https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_CANnode/model', '30.0x30.0x10.3', 5.0)
cat('gps', 'ARK SAM GPS MINI', 'ARK SAM GPS MINI Rev 1.0', 'vendor_STEP', 'https://github.com/ARK-Electronics/ark-hardware/tree/main/ARK_SAM_GPS_MINI/model', '16.0x32.2x8.4', 8.0)
cat('ubec', 'Holybro UBEC 12A (3-14S)', 'Holybro UBEC 12A', 'vendor_STEP', 'https://docs.holybro.com/ubec (UBEC-full_asm.stp)', '82.2x16.3x46.4 incl. lead stubs', 47.8)
cat('vent', 'Amphenol LTW M12 plastic vent', 'VENT-PS1NBK-N8001', 'vendor_STEP', 'https://amphenolltw.com/product-info/Pressure-Relief-Vent/Vent-M12Plastic/VENT-PS1NBK-N8001.html (VENT-PS1XXX-XXXXX-STP.zip)', '16.0x17.1x16.0', 1.0)
cat('as5600', 'Adafruit AS5600 magnetic angle breakout #6357', 'Adafruit 6357', 'vendor_STEP', 'https://github.com/adafruit/Adafruit_CAD_Parts (6357 AS5600 Magnetic Sensor.step)', '25.4x17.8x4.5', 1.5)
cat('pi5', 'Raspberry Pi 5 4GB (Phase 3)', 'Pi 5', 'vendor_STEP', 'https://pip.raspberrypi.com/categories/892-raspberry-pi-5 (RP-010083 no-graphics STEP)', '88.5x57.6x19.0', 46.0)
cat('picam3', 'Raspberry Pi Camera Module 3 (Phase 3)', 'Pi Cam 3 std', 'vendor_STEP', 'https://datasheets.raspberrypi.com/camera/camera-module-3-step.zip', '23.9x25.0x10.2', 3.0)
cat('oak', 'Luxonis OAK-D Lite enclosure (Phase 3)', 'OAK-D Lite DM9095', 'vendor_STEP', 'https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK-D-Lite/DM9095_enclosure.stp', '91.0x28.0x17.5', 61.0)
# envelopes
cat('m3x8', 'M3x0.5 x 8 socket head cap screw 18-8 SS (lid, joints)', '91292A112', 'envelope', 'modeled from datasheet ISO 4762 (McMaster 91292A112; McMaster STEP not downloadable: JS app, no static CAD link) https://www.mcmaster.com/91292A112/', 'head d5.5 x 3.0, shank d3 x 8', 0.45)
cat('m3x12', 'M3x0.5 x 12 socket head cap screw 18-8 SS', '91292A114', 'envelope', 'modeled from datasheet ISO 4762 (McMaster 91292A114) https://www.mcmaster.com/91292A114/', 'head d5.5 x 3.0, shank d3 x 12', 0.65)
cat('insert', 'M3x0.5 brass heat-set insert (as installed)', '94180A331', 'envelope', 'modeled from catalog dims, McMaster 94180A331 https://www.mcmaster.com/94180A331/ (hole d4.0 x 4.6 per CAD)', 'OD 4.0 x L 4.6 (3.8 installed per BOM), bore 3.0', 0.12)
cat('oring', 'Buna-N 70A O-ring cord d2.0 (as-installed, compressed 2.4x1.5 section)', '9679K12', 'envelope', 'modeled; McMaster 9679K12 https://www.mcmaster.com/9679K12/', 'ring path 430 mm, section 2.4x1.5', 1.0)
cat('pg9', 'Lapp SKINTOP SL PG9 gland + locknut', 'S1109 (verify)', 'envelope', 'modeled from datasheet https://www.lapptannehill.com/media/datasheet/lapp/skintop/skintop-sl-slr.pdf (thread 8 mm, SW19, total length 36)', 'thread d15.2, hex AF19, dome d21 total 36', 6.0)
cat('pg7', 'Lapp SKINTOP SL PG7 gland + locknut', 'S1107', 'envelope', 'modeled from Lapp SKINTOP SL datasheet (PG7: thread d12.5, SW15, ~32 total; approx.)', 'thread d12.5, hex AF15, dome d17 total 32', 4.0)
cat('barb', 'hose barb nipple (pitot/static, bay front wall)', '(not in BOM)', 'envelope', 'modeled, d5.0 nipple 12 mm; hole d5.2 per CAD', 'd5.0x12', 0.5)
cat('himax', 'Himax CR2816-1100 coaxial contra-rotating motor', 'CR2816-1100', 'envelope', 'modeled from https://himaxmotors.com/products/himax-cr28161100-contra-rotating-motor-and-propeller-combo (27.8 dia x 65 mm)', 'can d27.8x65, shafts to x-37', 164.0)
cat('apc', 'APC 8x6E (front) + 8x6EP (rear) props, 2 blade', 'APC 8x6E / 8x6EP', 'envelope', 'modeled; APC offers no STEP https://www.apcprop.com/product/8x6e', 'd203.2, hub d18x8', 12.0)
cat('spinner', 'spinner cone (kept from rev 2.1 CAD, not in BOM)', '-', 'envelope', 'rev 2.1 CAD placeholder', 'base d28, 30 long', 7.0)
cat('edf', 'XFly Galaxy X5 50 mm 12-blade EDF + 2627-4600KV motor', 'Galaxy X5', 'envelope', 'modeled from https://www.rc-castle.com/index.php?product_id=9159&route=product%2Fproduct (52.5 OD, 38.6 fan unit) + CAD EDF len 75', 'd52.5 x 75', 75.0)
cat('lipo', 'CNHL 4S 3300 mAh LiPo (CAD BATT dims)', 'CNHL 3300 4S 40C', 'envelope', 'modeled from CAD BATT 138x43x33', '138x43x33', 369.0)
cat('bag', 'PE heat-seal bag 6x8 in (as-sealed shell 1.5 mm)', '4895T2', 'envelope', 'modeled from CAD BATT bag_t; McMaster 4895T2 https://www.mcmaster.com/4895T2/', 'shell 150x46x36', 4.0)
cat('strap', 'hook-and-loop strap 1 in', '(choose from hook-and-loop table)', 'envelope', 'modeled, 25.4 x 1.6', 'loop through cradle floor notches', 8.0)
cat('xt60', 'XT60 mated pair + 12 AWG pigtail', 'XT60', 'envelope', 'modeled Amass XT60 15.6x8x10', '15.6x8.0x10.0', 6.0)
cat('wheel2', 'foam wheel 2 in (main)', '200TL', 'envelope', 'modeled; McMaster-hobby foam wheel 2 in x 18 mm', 'd50.8 x 18', 8.0)
cat('wheel15', 'foam wheel 1.5 in (nose)', '150TL', 'envelope', 'modeled', 'd38.1 x 14', 5.0)
cat('collar', 'wheel collar 1/8 in', '138', 'envelope', 'modeled', 'd6.5 x 3.0', 0.6)
cat('axle', 'music wire axle d3.175', 'K&S 1/8 in', 'envelope', 'modeled', 'd3.175', 1.0)
cat('dowel', 'dowel pin 3 mm x 16', '91585A series', 'envelope', 'modeled', 'd3 x 8.5/16', 0.4)
cat('magnet', 'diametric NdFeB magnet 6x2.5', 'D42DIA', 'envelope', 'modeled (kept from CAD)', 'd6 x 2.5', 0.5)
cat('rp1', 'RadioMaster RP1 Ver.2 ELRS nano receiver', 'RP1 Ver.2', 'envelope', 'modeled from https://radiomasterrc.com/products/rp1-expresslrs-2-4ghz-nano-receiver (13x11x3, antenna not modeled)', '13x11x3', 2.2)
cat('sik', 'Holybro SiK Telemetry Radio V3 100 mW', 'SiK V3 100mW', 'envelope', 'modeled from https://docs.holybro.com/radio/sik-telemetry-radio-v3 (28x53x10.7, no antenna); PCBA STEP SIK-433.stp (33 MB) not downloaded', '53x28x10.7', 25.0)
cat('aspd', 'Matek ASPD-4525 airspeed board', 'ASPD-4525', 'envelope', 'modeled from manual (20x20 board, M2.5 15 mm pattern, 3.5 g) https://www.rotorama.com/assets/docs/d09ea51020378f7cb758ee05b67bea6e/47452-1/manual-aspd-4525-en.pdf', '20x20x6.6 + barbs', 3.5)
cat('pitot', 'Matek pitot tube', 'ASPD-4525 pitot', 'envelope', 'modeled, d4 x 70 + 12 hose end (approx.)', 'd4x82', 0.5)
cat('mb7040', 'MaxBotix MB7040-500 ultrasonic (1 in NPS housing)', 'MB7040-500', 'envelope', 'modeled from https://www.mouser.com/datasheet/2/830/I2CXL-MaxSonar-WR_Datasheet-1534901.pdf (38.2 dia x 33.1); MaxBotix only offers SolidWorks parts', 'd38.2x33.1', 35.0)
cat('runcam', 'RunCam Thumb 2 4K camera (Phase 2 tail / Phase 3 bow)', 'Thumb 2', 'envelope', 'modeled from listing dims 26x27.5x55 (GrabCAD model needs login) https://grabcad.com/library/runcam-thumb-2-2', '55x26x27.5', 27.0)
cat('o4', 'DJI O4 Air Unit Lite (board + camera)', 'O4 Air Unit Lite', 'envelope', 'modeled: board 30x30x6, camera 13.4x12.4x16.5 (iflight listing); STEP only on third-party sites', '30x30x6 + cam', 8.2)
cat('dlvr', 'Holybro DroneCAN airspeed (DLVR)', 'DLVR', 'envelope', 'approx 30x20x10 (no dims found)', '30x20x10', 38.3)

# =====================================================================================================
S = None
def get_S():
    global S
    if S is None: S = Struct()
    return S
def bbox_world(d, M):
    b = d['bbox']; c = np.array([[x, y, z] for x in b[0:2] for y in b[2:4] for z in b[4:6]]); w = xf(c, M); return w.min(0), w.max(0)
def cube(lo, hi): return m3d.Manifold.cube(tuple(np.asarray(hi) - np.asarray(lo))).translate(tuple(lo))
_CROP = {}
def cropped(k, lo, hi):
    key = (k, tuple(np.round(lo)), tuple(np.round(hi)))
    if key not in _CROP:
        sm = get_S().manifold(k); _CROP[key] = None if sm is None else (sm ^ cube(lo, hi))
    return _CROP[key]
_SEC = {}
def inside_hull(lo, hi, inset=1.2):
    from shapely.geometry import Polygon as _P, box as _b
    r = _b(lo[1], lo[2], hi[1], hi[2])
    for x in (lo[0], (lo[0] + hi[0]) / 2, hi[0]):
        k = round(float(x) / 2) * 2
        if k not in _SEC: _SEC[k] = _P(P.sec_yz(float(k), inset))
        if not _SEC[k].contains(r): return False
    return True
def free_place(name, cid, group, d, anchor, orients, xs, ys, zs, targets, margin=0.8, avoid=None, inside=False):
    """grid search of an OBB-proxy with margin against structure parts + already placed hw; first zero-clash cell (low z first)."""
    Sx = get_S(); best = None
    placed = [(bbox_world(it['d'], it['M']), it) for it in ITEMS if not it['proxy']]
    rlo = np.array([min(xs), min(ys), min(zs)]) - 120.0; rhi = np.array([max(xs), max(ys), max(zs)]) + 120.0
    if len(xs) > 1 and max(xs) - min(xs) < 400: rlo = np.array([min(xs), min(ys), min(zs) - 60]) - 90.0; rhi = np.array([max(xs), max(ys), max(zs) + 60]) + 90.0
    for z in zs:
        for rots in orients:
            for x in xs:
                for y in ys:
                    M = make_M(anchor, rots, (x, y, z)); lo, hi = bbox_world(d, M); lo = lo - margin; hi = hi + margin
                    if inside and not inside_hull(lo, hi): continue
                    box_m = cube(lo, hi); tot = 0.0
                    for k in targets:
                        a, b = Sx.bb[k]
                        if np.any(hi < a) or np.any(lo > b): continue
                        sm = cropped(k, rlo, rhi)
                        if sm is not None: tot += (box_m ^ sm).volume()
                    for (plo, phi), it in placed:
                        if np.any(hi < plo) or np.any(lo > phi): continue
                        tot += float(np.prod(np.minimum(hi, phi) - np.maximum(lo, plo)))
                    if avoid is not None:
                        for (alo, ahi) in avoid:
                            if not (np.any(hi < alo) or np.any(lo > ahi)): tot += float(np.prod(np.minimum(hi, ahi) - np.maximum(lo, alo)))
                    if best is None or tot < best[0]: best = (tot, rots, (x, y, z))
                    if tot <= 1e-6:
                        add(name, cid, group, d, anchor, rots, (x, y, z)); ITEMS[-1]['place_clash'] = 0.0
                        print(f'  placed {name} @ {np.round((x,y,z),1)} {rots}', flush=True); return ITEMS[-1]
    tot, rots, pos = best
    add(name, cid, group, d, anchor, rots, pos); ITEMS[-1]['place_clash'] = tot
    print(f'  !! {name} no clear cell; best residual {tot:.1f} mm3 @ {np.round(pos,1)} {rots}', flush=True); return ITEMS[-1]
ORI6 = [[], [('x', 90)], [('y', 90)], [('z', 90)], [('x', 90), ('z', 90)], [('y', 90), ('z', 90)]]
ORI_FLAT = [[], [('z', 90)], [('x', 180)], [('x', 180), ('z', 90)]]

def layout():
    Sx = get_S(); zf = P.SEAL['z_floor'] + P.SEAL['floor']          # 57.6 tub floor top
    hw = P.SEAL['half_w_open']; t = P.TUBS['bay_elec']; x0, x1 = t['x0'], t['x1']; land = P.SEAL['land']; wall = P.SEAL['wall']
    xo0, xo1 = x0 + land, x1 - land; zt = P.SEAL['z_top']; zlid = zt + P.SEAL['lid_t']
    sp = json.load(open(os.path.join(CACHE, 'servo_place.json')))
    SV, SW, KST = vend('savox_SV1250MGP'), vend('savox_SW0250MGP'), vend('kst_X10Mini')
    # ---- servos ----
    for nm, d, cid, grp in (('flap_L', SV, 'sv1250', 'servo'), ('flap_R', SV, 'sv1250', 'servo'), ('elev_L', SV, 'sv1250', 'servo'), ('elev_R', SV, 'sv1250', 'servo'),
                            ('ail_L', SW, 'sw0250', 'servo'), ('ail_R', SW, 'sw0250', 'servo'), ('noz_L', SW, 'sw0250', 'servo'), ('noz_R', SW, 'sw0250', 'servo'), ('rudder', KST, 'x10', 'servo')):
        r = sp[nm]; add('hw_servo_' + nm, cid, grp, d, ctr(d), [tuple(x) for x in r['rots']], r['pos'])
    # ---- fasteners: bay lid (17 screws + 17 inserts), tub ears, hull joints, gear ----
    scr8, scr12, ins = env(EN.m3_socket_screw, 8.0), env(EN.m3_socket_screw, 12.0), env(EN.m3_insert, 4.6, 4.0)
    opening = sbox(xo0, -hw, xo1, hw).buffer(-4.0, join_style=1).buffer(4.0, join_style=1)
    line = opening.buffer(P.SEAL['screw_off'], join_style=1).exterior; n = int(math.ceil(line.length / P.SEAL['pitch_max']))
    pts = [line.interpolate(i * line.length / n).coords[0] for i in range(n)]
    for i, (x, y) in enumerate(pts):
        add(f'hw_lidscrew_{i:02d}', 'm3x8', 'fastener', scr8, (0, 0, 0), [], (x, y, zlid))
        add(f'hw_lidinsert_{i:02d}', 'insert', 'fastener', ins, (0, 0, 0), [], (x, y, zt))
    EAR_Z = P.EAR_Z
    for xe in (x0 + 30, x1 - 30):
        for sy in (1, -1):
            add(f'hw_earscrew_{xe:.0f}_{sy}', 'm3x12', 'fastener', scr12, (0, 0, 0), [], (xe, sy * 51.5, EAR_Z + 5))
            add(f'hw_earinsert_{xe:.0f}_{sy}', 'insert', 'fastener', env(EN.m3_insert, 7.0, 4.0), (0, 0, 0), [], (xe, sy * 51.5, EAR_Z))
    # hull joints: M3x12 from the rear segment through the 3 mm ring into the 4.5 mm insert ring of the next segment (axis +X)
    import airframe2 as A2
    for xj in P.SEG_X[1:-1]:
        _, _, holes, keys = A2.joint_polys(xj)
        for k, (y, z) in enumerate(holes):
            add(f'hw_jscrew_{xj:.0f}_{k}', 'm3x12', 'fastener', scr12, (0, 0, 0), [('y', 90)], (xj - A2.FL_SCREW, y, z))
            add(f'hw_jinsert_{xj:.0f}_{k}', 'insert', 'fastener', env(EN.m3_insert, A2.FL_INS, 4.0), (0, 0, 0), [('y', 90)], (xj + A2.FL_INS, y, z))
    # ---- glands, barb, vent on the bay walls ----
    gl = {'PG9': env(EN.gland, 'PG9') if False else None}
    def gland_items(typ, nm, pos, rots, inside):
        body, nut = EN.gland(typ)
        cid = 'pg9' if typ == 'PG9' else 'pg7'
        shp = body.fuse(nut)
        if inside:
            # body inside the tub, locknut outside: flip about the wall plane (local z -> -z); keep thread through wall
            shp = shp.rotate(V(0, 0, 0), V(1, 0, 0), 180).translate(V(0, 0, -wall))
        bb = shp.BoundingBox()
        d = dict(shape=shp, meshes=mesh_of(shp, 0.1, 0.35), bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
        add(nm, cid, 'gland', d, (0, 0, 0), rots, pos)
    xw_f = xo0 - wall; xw_r = xo1 + wall
    gland_items('PG9', 'hw_gland_front_batt', (xw_f, 8.0, 85), [('y', -90)], False)
    gland_items('PG9', 'hw_gland_port_EDF-L', (857.5, hw + wall, 88), [('x', -90)], True)
    gland_items('PG7', 'hw_gland_port_servos', (907.5, hw + wall, 88), [('x', -90)], True)
    gland_items('PG9', 'hw_gland_stbd_EDF-R', (849.0, -hw - wall, 88), [('x', 90)], True)
    gland_items('PG7', 'hw_gland_stbd_servos', (950.0, -hw - wall, 88), [('x', 90)], True)
    gland_items('PG9', 'hw_gland_rear_contra', (xw_r, 18.0, 85), [('y', 90)], False)
    gland_items('PG7', 'hw_gland_rear_tail', (xw_r, -18.0, 85), [('y', 90)], False)
    vent = vend('amphenol_VENT_PS1NBK'); add('hw_vent_rear', 'vent', 'gland', vent, (0, 0, 0), [('y', 180)], (xw_r + 0.0, 0.0, 106))
    add('hw_barb_front', 'barb', 'gland', env(EN.barb), (0, 0, 0), [('y', -90)], (xw_f, 22.0, 105))
    # ---- O-ring cord in the lid groove ----
    ring_path = opening.buffer(P.SEAL['groove_off'], join_style=1)
    add('hw_oring_lid', 'oring', 'seal', env(EN.oring_ring, ring_path, zt), (0, 0, 0), [], (0, 0, 0))
    # ---- bay electronics ----
    FC, PAB, ESC = vend('ark_FPV'), vend('ark_12S_PAB'), vend('ark_4IN1_ESC')
    add('hw_esc', 'esc', 'avionics', ESC, ctr(ESC), [('x', -90)], (900.0, -34.9 + (ctr(ESC)[2] - ESC['bbox'][4]) , 86.0))
    UB = vend('holybro_UBEC12A')
    bay_t = ['bay_elec', 'lid_elec', 'esc_heatsink_plate', 'hull_seg4', 'hull_seg5', 'hatch2', 'batt_cradle']
    xs = np.arange(xo0 + 2, xo1, 2.0); ys = np.arange(-hw + 2, hw, 2.0)
    zfl = [zf + 0.5, zf + 4.0]
    PI = vend('rpi5')
    free_place('hw_pi5', 'pi5', 'phase3', PI, ctr(PI), ORI_FLAT, xs, ys, [109.0, 108.0, 106.0, 104.0], bay_t)
    ORI_UB = [[('x', 90)], [('x', 90), ('z', 90)], [], [('y', 90)], [('z', 90)]]
    for nm, cid, d, ori in (('hw_ubec', 'ubec', UB, ORI_UB), ('hw_sik', 'sik', env(EN.holybro_sik_100mw), ORI_FLAT), ('hw_fc', 'fpv', FC, ORI_FLAT), ('hw_pab', 'pab', PAB, ORI_FLAT), ('hw_aspd', 'aspd', env(EN.matek_aspd4525), ORI_FLAT), ('hw_rp1', 'rp1', env(EN.rp1_ver2), ORI_FLAT)):
        c = ctr(d); b = d['bbox']; zc0 = c[2] - b[4]
        zl = [zf + 2.0 + zc0 + 0.5, zf + 12.0 + zc0, zf + 24.0 + zc0, zf + 36.0 + zc0]
        if nm == 'hw_ubec': zl = [zf + 1.7 + h for h in (8.2, 12, 16, 23.2, 30, 38, 46)]       # centre heights for the flat / on-edge / upright UBEC orientations
        free_place(nm, cid, 'avionics', d, c, ori, xs, ys, zl, bay_t)
    GPS = vend('ark_SAM_GPS_MINI')
    free_place('hw_gps', 'gps', 'avionics', GPS, ctr(GPS), ORI_FLAT, np.arange(xo0 + 6, xo1, 2.0), np.arange(-30, 31, 2.0), [zlid + 4.2 + 4.0 + z for z in (0, 2, 4)], bay_t)
    # ---- battery pack in the cradle (x=520) ----
    B = P.BATT; zb = B['z_floor'] + 3.3                 # pack bottom: 1.6 floor + 1.5 bag + 0.2 gap
    pack = env(EN.lipo_pack, B['L'], B['W'], B['H'], 3.0)
    add('hw_lipo', 'lipo', 'battery', pack, (0, 0, 0), [], (B['x'], 0.0, zb + B['H'] / 2))
    bag = None
    def bag_shell():
        o = EN.box(-B['L'] / 2 - 6, B['L'] / 2 + 6, -B['W'] / 2 - B['bag_t'], B['W'] / 2 + B['bag_t'], -B['bag_t'], B['H'] + B['bag_t'])
        return o.cut(EN.box(-B['L'] / 2 - 6, B['L'] / 2 + 6, -B['W'] / 2, B['W'] / 2, 0, B['H']))
    add('hw_lipo_bag', 'bag', 'battery', env(bag_shell), (0, 0, 0), [], (B['x'], 0.0, zb))
    wcl = B['W'] / 2 + B['bag_t'] + 0.6; zbag_top = zb + B['H'] + B['bag_t']
    for k, xs_ in enumerate((B['x'] - 38.0, B['x'] + 38.0)):
        ys_ = wcl + 1.5                                   # notch mid-width y = wcl+0.2..wcl+2.8
        path = [(ys_, B['z_floor'] - 0.8), (ys_, zbag_top + 0.8), (-ys_, zbag_top + 0.8), (-ys_, B['z_floor'] - 0.8), (ys_, B['z_floor'] - 0.8)]
        add(f'hw_strap_{k}', 'strap', 'battery', env(EN.hookloop_strap_loop, tuple(path), 25.4, 1.6), (0, 0, 0), [], (xs_, 0, 0))
    add('hw_xt60', 'xt60', 'battery', env(EN.xt60_pair, 3.0), (0, 0, 0), [], (B['x'] + B['L'] / 2 + 1.0, 0.0, zb + 12.0))
    # ---- propulsion ----
    N = P.NAC; za = N['axis_z']; fw_x = N['x0'] + N['motor_len'] + 3.0
    add('hw_himax', 'himax', 'propulsion', env(EN.himax_cr2816), (0, 0, 0), [], (fw_x, 0, za))
    for k, xp in enumerate(N['prop_x']):
        add(f'hw_prop_{"front" if k == 0 else "rear"}', 'apc', 'propulsion', env(EN.prop_apc, 8.0, 6.0, 18.0, 8.0, 0.0 if k == 0 else 90.0, 2.0 if k == 0 else 4.0), (0, 0, 0), [], (xp, 0, za))
        add(f'proxy_swept_disc_{"front" if k == 0 else "rear"}', 'apc', 'proxy', env(EN.sweep_disc, 8.0, 4.0), (0, 0, 0), [], (xp, 0, za), proxy=True)
    add('hw_spinner', 'spinner', 'propulsion', env(EN.spinner_slotted), (0, 0, 0), [], (N['prop_x'][0] - 4.0, 0, za))   # spinner base on the front hub face
    for sy in (1, -1):
        add('hw_edf_' + ('L' if sy > 0 else 'R'), 'edf', 'propulsion', env(EN.edf_xfly50, P.EDF['len']), (0, 0, 0), [], (P.EDF['x_fan'], sy * P.EDF['y'], P.EDF['z']))
    # ---- wand sensor, magnet, hub pin ----
    W = P.WAND; AS = vend('adafruit_AS5600_6357')
    add('hw_as5600', 'as5600', 'wand', AS, ctr(AS), [('x', -90)], (W['x'], W['y'] - 3.8 - 0.9 - 0.2 - (AS['bbox'][5] - AS['bbox'][4]) / 2 + 0.0 + (ctr(AS)[2] - ctr(AS)[2]), W['z']))
    add('hw_wand_magnet', 'magnet', 'wand', env(EN.cyl, (0, 0, 0), (0, 2.5, 0), 3.0), (0, 0, 0), [], (W['x'], W['y'] - 3.0, W['z']))
    add('hw_wand_pin', 'dowel', 'wand', env(EN.cyl, (0, 0, 0), (0, 8.5, 0), 1.5), (0, 0, 0), [], (W['x'], W['y'] + 0.5, W['z']))
    # ---- gear ----
    G = P.GEAR; zg = P.ground_z(G['main_x']); R = G['main_d'] / 2; za_g = zg + R
    add('hw_gear_axle', 'axle', 'gear', env(EN.cyl, (0, -G['main_y'] - 12, 0), (0, G['main_y'] + 12, 0), 3.175 / 2), (0, 0, 0), [], (G['main_x'], 0, za_g))
    for sy in (1, -1):
        add('hw_wheel_main_' + ('L' if sy > 0 else 'R'), 'wheel2', 'gear', env(EN.wheel_foam, 2.0, G['main_w']), (0, 0, 0), [], (G['main_x'], sy * G['main_y'], za_g))
        for sc in (-1, 1):
            add(f'hw_collar_{"L" if sy > 0 else "R"}{sc}', 'collar', 'gear', env(EN.collar, 3.175, 6.5, 3.0), (0, 0, 0), [], (G['main_x'], sy * (G['main_y'] + sc * (G['main_w'] / 2 + 1.6)), za_g))
    xn = 303.0; zgn = P.ground_z(xn + G['nose_trail']); Rn = G['nose_d'] / 2; zan = zgn + Rn
    add('hw_wheel_nose', 'wheel15', 'gear', env(EN.wheel_foam, 1.5, G['nose_w']), (0, 0, 0), [], (xn + G['nose_trail'], 0, zan))
    add('hw_nose_axle', 'dowel', 'gear', env(EN.cyl, (0, -10.0, 0), (0, 10.0, 0), 1.5), (0, 0, 0), [], (xn + G['nose_trail'], 0, zan))
    # main-gear screws M3x12 (4) down through the yoke into the 4 inserts in seg7 keel pads ; nose mount 2
    for (xx, yy) in [(1176.0, 20.0), (1176.0, -20.0), (1210.0, 20.0), (1210.0, -20.0)]:
        b_, zk, zd, hc, r = P.hull_params(xx); zs = zk + abs(yy) * hc / b_
        add(f'hw_gearscrew_{xx:.0f}_{yy:.0f}', 'm3x12', 'fastener', scr12, (0, 0, 0), [('x', 180)], (xx, yy, zs + 4.6 - 12.0))
        add(f'hw_gearinsert_{xx:.0f}_{yy:.0f}', 'insert', 'fastener', env(EN.m3_insert, 8.6, 4.0), (0, 0, 0), [], (xx, yy, zs + 4.6))
    # ---- sensors / cameras ----
    # tail camera on top of the nacelle (looking forward over the fin), sonar under the tailplane aft of the hull
    rc = env(EN.runcam_thumb2); add('hw_cam_tail', 'runcam', 'camera', rc, (0, 0, 0), [], (1470.0, 0.0, za + N['r'] + 13.75 + 1.0))
    add('hw_sonar', 'mb7040', 'sensor', env(EN.mb7040_500), (0, 0, 0), [('x', 180)], (1580.0, 42.0, 362.0 - 6.0))
    CAN = vend('ark_CANnode')
    free_place('hw_cannode', 'cannode', 'avionics', CAN, ctr(CAN), ORI_FLAT, np.arange(1380, 1480, 4.0), np.arange(-8, 9, 4.0), [25.0 + ctr(CAN)[2] + k * 4 for k in range(0, 12)], ['hull_seg7', 'hull_seg8', 'fin_structure'], inside=True)
    # Phase 3 cameras: bow RunCam + Pi Cam in seg1/2 nose, OAK-D Lite and O4 above the LiPo cradle (seg3)
    add_p3 = []
    add('hw_pitot', 'pitot', 'sensor', env(EN.pitot_tube, 70.0), (0, 0, 0), [], (-55.0, 0.0, 94.0))
    free_place('hw_cam_bow', 'runcam', 'camera', rc, (0, 0, 0), [[], [('x', 90)]], np.arange(20, 172, 4.0), np.arange(-30, 31, 4.0), [78, 86, 94, 102, 110, 118, 126, 134, 142, 150], ['hull_seg1', 'hull_seg2', 'glazing_L', 'glazing_R', 'edf_bulkhead'], margin=0.5, inside=True)
    PC = vend('rpi_cam3'); free_place('hw_picam', 'picam3', 'camera', PC, ctr(PC), ORI6, np.arange(30, 120, 2.0), np.arange(-14, 15, 2.0), [80, 84, 88, 92, 96, 100, 104], ['hull_seg1', 'hull_seg2', 'glazing_L', 'glazing_R', 'edf_bulkhead'], inside=True)
    OK = vend('luxonis_OAKDLite_encl'); free_place('hw_oak', 'oak', 'camera', OK, ctr(OK), ORI_FLAT, np.arange(440, 560, 4.0), np.arange(-20, 21, 4.0), [60 + ctr(OK)[2] + 8 * k for k in range(0, 8)], ['hull_seg3', 'batt_cradle', 'hatch1', 'hull_seg4'], inside=True)
    o4 = env(EN.dji_o4_lite); free_place('hw_o4', 'o4', 'camera', o4, (0, 0, 0), ORI_FLAT, np.arange(440, 600, 4.0), np.arange(-30, 31, 4.0), [60 + 8 * k for k in range(0, 8)], ['hull_seg3', 'batt_cradle', 'hatch1', 'hull_seg4'], inside=True)
    o4c = env(EN.dji_o4_cam); free_place('hw_o4cam', 'o4', 'camera', o4c, (0, 0, 0), ORI6, np.arange(30, 120, 2.0), np.arange(-14, 15, 2.0), [80 + 4 * k for k in range(0, 8)], ['hull_seg1', 'hull_seg2', 'glazing_L', 'glazing_R', 'edf_bulkhead'], inside=True)
    dl = env(EN.holybro_dlvr); free_place('hw_dlvr', 'dlvr', 'sensor', dl, (0, 0, 0), ORI6, xs, ys, [zf + 2.0 + 5 * k for k in range(0, 13)], bay_t, margin=0.5)
    # pitot tube through the nose tip (lens-free: axis +X, tip forward at x=-55)
    save_layout()

def save_layout(path=None):
    """store placements; env shapes are saved once each (brep text + meshes) so the export/clash stages need no re-layout"""
    path = path or os.path.join(CACHE, 'layout.pkl')
    uniq = {}; rows = []
    for it in ITEMS:
        d = it['d']; uid = id(d)
        if uid not in uniq:
            if 'key' in d: uniq[uid] = dict(kind='vendor', key=d['key'])
            else:
                fn = os.path.join(CACHE, 'env_%d.brep' % len(uniq)); d['shape'].exportBrep(fn)
                uniq[uid] = dict(kind='env', brep=fn, meshes=d['meshes'], bbox=d['bbox'])
        rows.append(dict(name=it['name'], cat=it['cat'], group=it['group'], M=it['M'], proxy=it['proxy'], ref=list(uniq).index(uid), place_clash=it.get('place_clash')))
    pickle.dump(dict(items=rows, refs=list(uniq.values()), cat=CAT), open(path, 'wb'))
    print('saved layout', len(ITEMS), 'unique shapes', len(uniq))

if __name__ == '__main__' and sys.argv[1:2] == ['layout']:
    layout()
