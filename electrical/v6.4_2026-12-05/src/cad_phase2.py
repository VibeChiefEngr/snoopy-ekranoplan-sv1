"""Phase 2: rough extra parts (clash-checked), electrical sub-assembly STEP with harness tubes."""
import sys, os, json, math, importlib.util
import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
sys.path.insert(0, os.path.dirname(__file__))
from harness_routes import ROUTES, COL
H = '<repo>/cad/snoopy_1to40_printed/hardware_integration'
OUT = os.path.abspath(os.path.dirname(__file__) + '/../cad')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
items = A.load_placements(H + '/placements_v6_render.csv', H)
ELEC = {'BATT_3S1300': ('1', 'Battery 3S 1300', '#2e8b57'), 'ARK_PAB_12S': ('3', 'ARK 12S PAB', '#1f4e9a'), 'ARK_ESC_4IN1': ('4', 'ARK 4IN1 ESC', '#333333'),
        'ARK_FPV_FC': ('5', 'ARK FPV FC', '#0b6e2e'), 'BEC_5V_D24V50F5': ('6', 'Pololu 5V BEC', '#c9b000'), 'RX_RP1': ('7', 'RP1 ELRS RX', '#a01818'),
        'ARK_SAM_GPS_MINI': ('8', 'SAM GPS MINI', '#d07a00'), 'CAM_runcam_thumb': ('9', 'RunCam Thumb', '#444444'), 'EDF_L': ('10', 'EDF-L', '#b03a2e'),
        'EDF_R': ('11', 'EDF-R', '#b03a2e'), 'CONTRA_CR2805': ('12', 'CR2805 contra', '#b03a2e'), 'SERVO_aileron': ('13', 'Servo aileron', '#6c3483'),
        'SERVO_flap': ('14', 'Servo flap', '#6c3483'), 'SERVO_rudder': ('15', 'Servo rudder', '#6c3483'), 'SERVO_elevator': ('16', 'Servo elevator', '#6c3483'),
        'TOF_module': ('17', 'VL53L1X ToF', '#117a65'), 'WAND_as5600': ('18', 'AS5600 wand', '#117a65'), 'RESERVE_pitot_tube': ('22', 'pitot reserve', '#95a5a6')}
EXTRA = {'U7_splice_3v3': ('19', 'I2C splice + 3V3 LDO', '#117a65', 'box', (15, 10, 3), [(296, 26, 62), (296, -24, 64), (240, 0, 64)]),
         'C1_cap_470uF': ('20', '470 uF servo cap', '#6c3483', 'cyl', (4.0, 12.0), [(775, 18, 45), (780, 20, 40), (770, -38, 45)]),
         'J2_wingroot_JST_SH4': ('21', 'J2 wing-root JST-SH', '#117a65', 'box', (8, 6, 4), [(655, 40, 25), (655, 38, 28), (660, 36, 30)])}
def mk(kind, dims, p):
    if kind == 'box': return cq.Solid.makeBox(*dims, pnt=cq.Vector(p[0] - dims[0] / 2, p[1] - dims[1] / 2, p[2] - dims[2] / 2))
    r, L = dims; return cq.Solid.makeCylinder(r, L, pnt=cq.Vector(p[0] - L / 2, p[1], p[2]), dir=cq.Vector(1, 0, 0))
def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped); d.Perform(); return d.Value()
placed = {}; report = {}
for name, (num, lab, col, kind, dims, cands) in EXTRA.items():
    for p in cands:
        s = mk(kind, dims, p); bb = s.BoundingBox(); worst = (1e9, None)
        for it in items:
            b2 = it['shape'].BoundingBox()
            if b2.xmax < bb.xmin - 3 or b2.xmin > bb.xmax + 3 or b2.ymax < bb.ymin - 3 or b2.ymin > bb.ymax + 3 or b2.zmax < bb.zmin - 3 or b2.zmin > bb.zmax + 3:
                continue
            v = s.intersect(it['shape']).Volume() if True else 0
            dd = 0.0 if v > 0.01 else dist(s, it['shape'])
            if dd < worst[0]: worst = (dd, it['name'], v)
        ok = worst[0] >= 1.0
        print(name, p, 'min clearance', round(worst[0], 2), worst[1:], 'OK' if ok else 'try next', flush=True)
        if ok or p == cands[-1]:
            placed[name] = s; report[name] = dict(xyz=list(p), min_clearance_mm=round(worst[0], 2), nearest=worst[1], num=num, label=lab, color=col, kind=kind, dims=list(dims))
            break
json.dump(report, open(OUT + '/extra_parts.json', 'w'), indent=1)
for n, s in placed.items():
    cq.exporters.export(cq.Workplane().add(s), f'{OUT}/mesh/{n}.stl', tolerance=0.1)
# harness tubes
tubes = {}
for rid, (lab, ck, d, pts, dashed) in ROUTES.items():
    sols = []
    for a, b in zip(pts[:-1], pts[1:]):
        v = cq.Vector(*b) - cq.Vector(*a); L = v.Length
        if L < 0.1: continue
        sols.append(cq.Solid.makeCylinder(d / 2, L, pnt=cq.Vector(*a), dir=v.normalized()))
        sols.append(cq.Solid.makeSphere(d / 2, pnt=cq.Vector(*b), angleDegrees1=-90, angleDegrees2=90))
    tubes[rid] = cq.Compound.makeCompound(sols)
    L = sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))
    print(rid, 'route length', round(L), 'mm', flush=True)
    report.setdefault('_routes', {})[rid] = dict(label=lab, length_mm=round(L), points=pts, rail=ck, dashed=dashed)
json.dump(report, open(OUT + '/extra_parts.json', 'w'), indent=1)
asm = cq.Assembly(name='snoopy_electrical_v6.4')
for it in items:
    if it['name'] in ELEC:
        num, lab, col = ELEC[it['name']]
        asm.add(it['shape'], name=f'{num.zfill(2)}_{it["name"]}', color=cq.Color(col))
for n, s in placed.items():
    asm.add(s, name=f'{EXTRA[n][0].zfill(2)}_{n}', color=cq.Color(EXTRA[n][2]))
for rid, c in tubes.items():
    asm.add(c, name=f'harness_{rid}', color=cq.Color(COL[ROUTES[rid][1]]))
asm.save(OUT + '/snoopy_electrical_v6.4.step')
json.dump({k: v for k, v in ELEC.items()}, open(OUT + '/elec_parts.json', 'w'), indent=1)
print('STEP written', os.path.getsize(OUT + '/snoopy_electrical_v6.4.step'))
