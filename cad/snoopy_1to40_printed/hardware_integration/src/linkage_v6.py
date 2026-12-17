"""Side-mount servo linkage (v6): kinematics + rod/horn solids at servo angles for the clash check.
World frame = assembly.  Aileron servo on the -y web (shaft +y, rx=-90), flap servo on the +y web (shaft -y, rx=+90).
Servo angle t = world ry of the servo horn about its shaft (assemble.py convention R = Rz Ry Rx).
Torque horns (existing PETG): pivot a0 = (716.10, +-Y, 5.53) axis y, arm 13 aft, Z-bend hole at the arm end.
Writes v6_parts/link/*.step, linkage_v6.json, linkage_v6.csv (table)."""
import os, sys, json, math
import numpy as np
HI = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(HI, 'v6_parts', 'link'); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, '<repo>/cad/snoopy_1to40_printed/shop_next')
ZS = 55.0
A0X, A0Z, ARM = 716.1036, 5.5279, 13.0
Y_AIL, Y_FLAP = 49.625 - 39.5, 49.625 - 25.5 - 5.125   # torque-horn rod planes 10.125 / 19.0 (v6 flap horn 5.1 inboard: clears the H4a floor)
SERVOS = {
    'aileron': dict(spline_x=729.1, oy=-29.0, rx=-90, rz=0,   cdir=1,  r=10.0, mass=12.9),
    'flap':    dict(spline_x=716.0, oy=29.0,  rx=-90, rz=180, cdir=-1, r=13.0, mass=12.9),
}
def rot(ax, d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]
def Rm(rx, ry, rz=0): return rot('z', rz) @ rot('y', ry) @ rot('x', rx)
def servo_pos(k):          # world position of the local origin (case centre, bottom) with anchor 'origin'
    d = SERVOS[k]; return np.array([d['spline_x'] + d['cdir'] * 5.75, d['oy'], ZS])
def hole(k, arm_deg, t):   # local horn hole (-5.75 + r cos a, r sin a, 24.8) -> world, servo horn rotated by ry=t about the shaft
    d = SERVOS[k]; sp = np.array([-5.75, 0, 0])
    loc = np.array([-5.75 + d['r'] * math.cos(math.radians(arm_deg)), d['r'] * math.sin(math.radians(arm_deg)), 24.8])
    # rotate about the shaft: world rotation about y through the spline point
    Rw = Rm(d['rx'], t, d['rz'])
    spw = Rm(d['rx'], 0, d['rz']) @ sp + servo_pos(k)
    return Rw @ (loc - sp) + spw
def thole(y, phi):         # torque-horn hole at horn angle phi (deg, + = arm end up = surface TE up)
    return np.array([A0X + ARM * math.cos(math.radians(phi)), y, A0Z + ARM * math.sin(math.radians(phi))])
RODS = {   # rod: (servo, arm angle, torque-horn y)
    'PUSHROD_aileron_L': ('aileron', 0.0, +Y_AIL), 'PUSHROD_aileron_R': ('aileron', 180.0, -Y_AIL),
    'PUSHROD_flap_L': ('flap', 180.0, +Y_FLAP), 'PUSHROD_flap_R': ('flap', 180.0, -Y_FLAP)}   # flap servo rz=180: local -x arm points aft
L0 = {nm: float(np.linalg.norm(hole(s, a, 0) - thole(y, 0))) for nm, (s, a, y) in RODS.items()}
def solve_phi(nm, t):
    s, a, y = RODS[nm]; h = hole(s, a, t)
    f = lambda p: np.linalg.norm(h - thole(y, p)) - L0[nm]
    lo, hi = -80.0, 80.0
    best = None
    for p in np.linspace(lo, hi, 641):           # take the branch nearest phi=0
        v = f(p)
        if best is None or abs(v) < abs(best[1]): best = (p, v)
    a_, b_ = best[0] - 0.25, best[0] + 0.25
    for _ in range(60):
        m = 0.5 * (a_ + b_)
        if np.sign(f(a_)) == np.sign(f(m)): a_ = m
        else: b_ = m
    return 0.5 * (a_ + b_)
if __name__ == '__main__':
    rows = []
    for t in range(-40, 41, 5):
        r = dict(servo_deg=t)
        for nm in RODS: r[nm.replace('PUSHROD_', 'phi_')] = round(solve_phi(nm, t), 2)
        rows.append(r)
    import csv
    with open(os.path.join(HI, 'linkage_v6.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        if r['servo_deg'] % 10 == 0: print(r)
    info = dict(L0=L0, rods={nm: dict(top=hole(s, a, 0).tolist(), bottom=thole(y, 0).tolist()) for nm, (s, a, y) in RODS.items()},
                servo_pos={k: servo_pos(k).tolist() for k in SERVOS}, servos=SERVOS)
    # solids for the clash check at t = -30, 0, +30
    import cadquery as cq
    from cadquery import Vector as V
    def rod_solid(p, q, r=0.6):
        d = q - p; return cq.Solid.makeCylinder(r, float(np.linalg.norm(d)), V(*p), V(*(d / np.linalg.norm(d))))
    for t in (-30, 0, 30):
        for nm, (s, a, y) in RODS.items():
            p = hole(s, a, t); q = thole(y, solve_phi(nm, t))
            # trim 2.5 mm at each end (the Z-bends sit in the horn holes; the straight run is what can clash)
            u = (q - p) / np.linalg.norm(q - p)
            cq.exporters.export(cq.Workplane().add(rod_solid(p + 2.5 * u, q - 2.5 * u)), os.path.join(OUT, f'{nm}_t{t:+d}.step'))
        info[f't{t:+d}'] = {nm: solve_phi(nm, t) for nm in RODS}
    # servo-horn stand-ins (local servo frame, same as emax_* stand-ins): 2-arm r10 (arms to 12), 1-arm r15 (arm to 17)
    h2 = cq.Solid.makeCylinder(3.5, 1.6, V(-5.75, 0, 24.0)).fuse(cq.Solid.makeBox(24, 4, 1.6, V(-17.75, -2, 24.0)))
    h1 = cq.Solid.makeCylinder(3.5, 1.6, V(-5.75, 0, 24.0)).fuse(cq.Solid.makeBox(15, 4, 1.6, V(-5.75 - 15, -2, 24.0)))   # arm along local -x, hole r13
    cq.exporters.export(cq.Workplane().add(h2), os.path.join(OUT, 'horn_2arm_r10.step'))
    cq.exporters.export(cq.Workplane().add(h1), os.path.join(OUT, 'horn_1arm_r13.step'))
    json.dump(info, open(os.path.join(HI, 'linkage_v6.json'), 'w'), indent=1)
    print('LINKAGE DONE', {k: round(v, 2) for k, v in L0.items()})
