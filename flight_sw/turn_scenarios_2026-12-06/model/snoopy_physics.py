#!/usr/bin/env python3
"""Snoopy v6.6 6-DoF physics backend for ArduPilot SITL (JSON interface, UDP 9002, lockstep).

Frames: earth NED, body FRD. Height h_w = wing flat-bottom height above the water at the CG station.
Aero: 3D OpenFOAM RANS tables (CL, CD, Cm about 45 % MAC vs h/c and alpha, elevator 0, tail i -2.5 deg).
Everything not in those tables is an estimate and is marked [EST] (see README).
Launch: the water takeoff is NOT modelled. The craft sits on a virtual rail at cruise height (73 mm) and,
once armed with throttle > 50 %, is pushed along the rail (thrust - drag + 14 m/s^2 boost) to 12.5 m/s,
then released in ground effect. Water: flat plane; any float/hull point below it is a STRIKE (logged) and
gets a spring-damper + friction so the run continues.
Scenario RC (sent to SITL as 16 x uint16 on UDP 5501; 4.5 JSON has no rc field): ch3 throttle stick, ch7 = Scripting1 switch, ch8 mode.
"""
import os, sys, json, math, socket, struct, time, csv, argparse
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--log', default='physics_log.csv'); ap.add_argument('--scenario', default='turns2')
ap.add_argument('--tend', type=float, default=75.0, help='seconds after release'); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--rudfail', action='store_true', help='rudder stuck at 0 (EDF-only yaw test)')
ap.add_argument('--chop', type=float, default=0.0, help='water chop amplitude m (sinusoid)')
A = ap.parse_args()
rng = np.random.default_rng(A.seed)
g = 9.81; rho = 1.225
# ---------------- mass / geometry (v6.6) ----------------
m = 1.7758
I = np.array([[0.0633, 0, -0.0289], [0, 0.1842, 0], [-0.0289, 0, 0.2199]])     # Dyad v5 [DERIVED], FRD (Ixz sign: +0.0289 product -> -Ixz in tensor)
Iinv = np.linalg.inv(I)
S = 0.24896; MAC = 0.24305; b = 1.0395
ZCG = 0.0805                                  # CG above wing flat bottom
Z_THR = 0.3113 - ZCG                          # contra thrust line above CG (nacelle axis z 311 mm) [CAD]
# contact points (body FRD rel. CG): float bottoms (fore/aft, outer edge), hull keel, wing tips
PTS = {'float_R_aft': (-0.138, 0.534, 0.1023), 'float_R_fwd': (0.151, 0.534, 0.095), 'float_L_aft': (-0.138, -0.534, 0.1023),
       'float_L_fwd': (0.151, -0.534, 0.095), 'keel_cg': (0.0, 0.0, 0.0966), 'keel_aft': (-0.35, 0.0, 0.085)}
P_TOF = np.array([-0.010, 0.060, ZCG])        # ToF, flush in starboard wing-stub skin [CAD x, y EST]
P_WAND = np.array([-0.115, -0.544, ZCG - 0.018])  # wand pivot on port float rear [CAD]
WAND_MAX = 0.20
# ---------------- aero tables ----------------
R = {r['case']: r for r in csv.DictReader(open(f'{HERE}/data/of_cases.csv'))}
fv = lambda c, k: float(R[c][k])
def lin(c1, c2):     # CL, Cm linear in alpha; CD polar in CL
    a1, a2 = math.radians(1.5), math.radians(4.0)
    sCL = (fv(c2, 'Cl_all') - fv(c1, 'Cl_all')) / (a2 - a1); sCm = (fv(c2, 'Cm_all') - fv(c1, 'Cm_all')) / (a2 - a1)
    k = (fv(c2, 'Cd_all') - fv(c1, 'Cd_all')) / (fv(c2, 'Cl_all') ** 2 - fv(c1, 'Cl_all') ** 2)
    return np.array([fv(c1, 'Cl_all') - sCL * a1, sCL, fv(c1, 'Cm_all') - sCm * a1, sCm, fv(c1, 'Cd_all') - k * fv(c1, 'Cl_all') ** 2, k])
TAB = {0.2: lin('h020_a15', 'h020_a40'), 0.3: lin('h030_a15', 'h030_a40'), 0.5: lin('h050_a15', 'h050_a40')}
FREE = lin('free_a15', 'free_a40')
KL05 = fv('h050_a15', 'Cl_all') / fv('free_a15', 'Cl_all') - 1
HC = np.array([0.5, 1.0, 2.0, 4.0, 8.0]); GAIN = np.array([KL05, 0.1249 / 1.112 * 0.85, 0.1249 / 2.112 * 0.5, 0.1249 / 4.112 * 0.15, 0.0]) / KL05
def coeffs(hc):
    """[CL0, CLa, Cm0, Cma, CD0, k] at height h/c. <0.2 clamped [EST]; >0.5 decays to free air [EST]."""
    hc = max(hc, 0.2)
    if hc <= 0.3: w = (hc - 0.2) / 0.1; return TAB[0.2] * (1 - w) + TAB[0.3] * w
    if hc <= 0.5: w = (hc - 0.3) / 0.2; return TAB[0.3] * (1 - w) + TAB[0.5] * w
    gfr = np.interp(math.log(min(hc, 8.0)), np.log(HC), GAIN)
    return FREE + (TAB[0.5] - FREE) * gfr
def kge(hc): c = coeffs(hc); return (c[0] + c[1] * math.radians(3)) / (FREE[0] + FREE[1] * math.radians(3))
CLMAX = 1.2                                   # free-air, flaps up [ASSUMED, Dyad v5]
A_STALL = (CLMAX - FREE[0]) / FREE[1]         # ~11.3 deg
# control and damping derivatives [EST from tail volume V_H 1.127, a_t 3.47, V_V 0.055; tau 0.5, eta 0.9]
CL_de, Cm_de = 0.62, -1.76                    # per rad, de + = trailing edge down
Cl_da, Cn_da = 0.20, -0.012                   # da + = roll right
Cn_dr, CY_dr, Cl_dr = 0.062, -0.08, 0.004     # dr + = yaw right
Cm_q, Cl_p, Cn_r, Cl_r, Cn_p = -20.0, -0.45, -0.12, 0.10, -0.03
CY_b, Cn_b, Cl_b = -0.61, 0.124, -0.05
DE_MAX, DA_MAX, DR_MAX = math.radians(25), math.radians(20), math.radians(25)
# thrust: Julia tables, 6x4 contra x1.23 for 7x5, EDFs off in flight
TT = np.loadtxt(f'{HERE}/data/thrust_vs_airspeed.csv', delimiter=',', skiprows=1)
Vt = np.unique(TT[:, 0]); Th = np.unique(TT[:, 1])
TC = np.zeros((len(Th), len(Vt)))
for r_ in TT: TC[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[2] * 1.23
TE = np.zeros((len(Th), len(Vt)))
for r_ in TT: TE[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[4]
# bow EDFs (v6.4 CAD EDF_L/R: AEO 30 mm, fan axis x 141-199 mm, y +-19 mm, z 75 mm -> 5.5 mm below the CG).
# T_edf column treated as PER FAN (~200 gf static, 16 A: matches one AEO 30 mm) [ASSUMED]. Exhaust assumed coaxial
# with the fan (v6.4 has no vectoring outlets), so the yaw arm is the fan's lateral offset, 19 mm.
EDF_Y, EDF_DZ = 0.019, 0.0805 - 0.075
def thrust_edf(V, thr):
    if thr <= 0.02: return 0.0
    rows = [np.interp(V, Vt, TE[i]) for i in range(len(Th))]
    if thr < Th[0]: return max(0.0, rows[0] * (thr / Th[0]) ** 2)
    return float(np.interp(thr, Th, rows))
edf_f = np.zeros(2)                              # EDF L (port), R (starboard) spool state 0..1
def thrust(V, thr):
    if thr <= 0.02: return 0.0
    rows = [np.interp(V, Vt, TC[i]) for i in range(len(Th))]
    if thr < Th[0]: return max(0.0, rows[0] * (thr / Th[0]) ** 2)
    return float(np.interp(thr, Th, rows))
# ---------------- helpers ----------------
def q2R(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def euler2q(r, p, y):
    cr, sr, cp, sp, cy, sy = math.cos(r / 2), math.sin(r / 2), math.cos(p / 2), math.sin(p / 2), math.cos(y / 2), math.sin(y / 2)
    return np.array([cr * cp * cy + sr * sp * sy, sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy])
def q2euler(q):
    w, x, y, z = q
    return (math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)), math.asin(max(-1, min(1, 2 * (w * y - z * x)))), math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
# ---------------- state ----------------
H0 = 0.073                                     # cruise wing-bottom height (h/c 0.3)
THETA0 = math.radians(3.5)                     # rail pitch ~ GE trim attitude
D_WATER = H0 + ZCG                             # water plane D (NED) with home at the CG start point
pos = np.zeros(3); vel = np.zeros(3); q = euler2q(0, THETA0, 0); w = np.zeros(3)
srv = np.zeros(4); thr_f = 0.0
phase = 'HOLD'; t = 0.0; t_rel = None; strikes = {}
def water_D(n, e, tt):
    return D_WATER - (A.chop * math.sin(2 * math.pi * (n / 1.5 + 0.3 * e)) if A.chop > 0 else 0.0)
# ---------------- scenario (RC) ----------------
# ch7: 1000 = off (native mode + bank limiter), 1500 = GE height hold (script), 2000 = trigger pop-up turn
# first 2 s after release in plain FBWA (switch low), then GE hold, then pop-up triggers
SCEN = {'turns2': [(0, 1000), (2, 1500), (8, 2000), (10, 1500), (34, 2000), (36, 1500)],
        'turn1': [(0, 1000), (2, 1500), (8, 2000), (10, 1500)],
        'skid': [(0, 1000), (2, 1500), (8, 2000), (10, 1500)],
        'abort': [(0, 1000), (2, 1500), (8, 2000), (10, 1500)]}[A.scenario]
def rc_now():
    ch = [1500] * 12; ch[2] = 1000; ch[7] = 1000 + 0   # ch8 mode switch pos 1 -> FLTMODE1
    ch[6] = 1000
    if t > 12.0: ch[2] = 2000                       # throttle stick up (launch once armed)
    if t_rel is not None: ch[2] = 1520              # after release: throttle stick near GE cruise trim (FBWA)
    if t_rel is not None:
        for tt, v in SCEN: 
            if t_rel >= tt: ch[6] = v
    return ch
# ---------------- forces ----------------
last = {}
def derivs(pos, vel, q, w, srv, thr):
    Rm = q2R(q); vb = Rm.T @ vel; u, v_, ww = vb; V = max(np.linalg.norm(vb), 0.1)
    al = math.atan2(ww, u) if V > 1 else 0.0; be = math.asin(max(-1, min(1, v_ / V))) if V > 1 else 0.0
    hw = water_D(pos[0], pos[1], t) - pos[2] - ZCG; hc = hw / MAC
    c = coeffs(hc); qd = 0.5 * rho * V * V
    da, de, dr = srv[0] * DA_MAX, -srv[1] * DE_MAX, srv[3] * DR_MAX
    CLlin = c[0] + c[1] * al; CLf = FREE[0] + FREE[1] * al
    if al > A_STALL: CL = (c[0] + c[1] * A_STALL) - 2.5 * (al - A_STALL); CDx = 1.2 * (al - A_STALL)
    else: CL = CLlin; CDx = 0.0
    CL += CL_de * de
    CD = c[4] + c[5] * CL * CL + 0.15 * max(0.0, CLf - 0.65) ** 2 + CDx + 0.3 * be * be
    p, qq, r = w; ph = 0.5 * b / V; qh = 0.5 * MAC / V
    # roll moment from differential ground effect (lower wing sees more lift) [EST]
    roll, pitch, _ = q2euler(q)
    yL, yR = -0.22 * b, 0.22 * b
    hL = hw - math.sin(roll) * yL; hR = hw - math.sin(roll) * yR
    kL, kR = kge(max(hL, 0.02) / MAC), kge(max(hR, 0.02) / MAC)
    Cl_ge = CL * 0.21 * (kL - kR) / (0.5 * (kL + kR))
    Cm = c[2] + c[3] * al + Cm_de * de + Cm_q * qq * qh
    Cl = Cl_b * be + Cl_p * p * ph + Cl_r * r * ph + Cl_da * da + Cl_dr * dr + Cl_ge
    if A.rudfail: dr = 0.0
    Cn = Cn_b * be + Cn_r * r * ph + Cn_p * p * ph + Cn_da * da + Cn_dr * dr
    CY = CY_b * be + CY_dr * dr
    ca, sa = math.cos(al), math.sin(al)
    Fb = qd * S * np.array([-CD * ca + CL * sa, CY, -CD * sa - CL * ca])
    T = thrust(V, thr); TL, TR = thrust_edf(V, edf_f[0]), thrust_edf(V, edf_f[1]); Fb += np.array([T + TL + TR, 0, 0])
    # port fan at y = -EDF_Y: Mz = -y*T -> more port thrust yaws the nose to starboard
    Mb = qd * S * np.array([b * Cl, MAC * Cm, b * Cn]) + np.array([0, -Z_THR * T + EDF_DZ * (TL + TR), EDF_Y * (TL - TR)])
    # water contact
    contact = []
    for nm, pb in PTS.items():
        pe = pos + Rm @ np.array(pb); depth = pe[2] - water_D(pe[0], pe[1], t)
        if depth > 0:
            ve = vel + Rm @ np.cross(w, np.array(pb)); N = 4000 * depth + 60 * max(ve[2], 0)
            fe = np.array([-0.6 * N * ve[0] / max(math.hypot(ve[0], ve[1]), 0.1), -0.6 * N * ve[1] / max(math.hypot(ve[0], ve[1]), 0.1), -N])
            fb = Rm.T @ fe; Fb += fb; Mb += np.cross(np.array(pb), fb); contact.append(nm)
    acc = Rm @ (Fb / m) + np.array([0, 0, g])
    wd = Iinv @ (Mb - np.cross(w, I @ w))
    last.update(V=V, al=al, be=be, hw=hw, CL=CL, CLf=CLf, CD=CD, T=T, Fb=Fb, n=-Fb[2] / (m * g) if False else (qd * S * CL) / (m * g), contact=contact)
    return acc, wd, Fb
def clearance(pos, q):
    Rm = q2R(q); out = {}
    for nm, pb in PTS.items():
        pe = pos + Rm @ np.array(pb); out[nm] = water_D(pe[0], pe[1], t) - pe[2]
    return out
def ranges(pos, q):
    Rm = q2R(q); down = Rm[2, 2]
    ps = pos + Rm @ P_TOF; hs = water_D(ps[0], ps[1], t) - ps[2]
    tof = hs / max(down, 0.2) + rng.normal(0, 0.003)
    pw = pos + Rm @ P_WAND; hwd = water_D(pw[0], pw[1], t) - pw[2]
    wand = hwd + rng.normal(0, 0.004) if hwd < WAND_MAX else 9.0
    return max(tof, 0.0), max(wand, 0.0)
# ---------------- main loop ----------------
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(('0.0.0.0', 9002)); sock.settimeout(60)
rc_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
logf = open(A.log, 'w', newline=''); LW = csv.writer(logf)
LW.writerow(['t', 't_rel', 'phase', 'N', 'E', 'D', 'h_w', 'clr_min', 'clr_floatL', 'clr_floatR', 'roll', 'pitch', 'yaw', 'V', 'alpha', 'beta', 'CL', 'CLf_over_CLmax', 'n',
             'thr', 'T', 'ail', 'elev', 'rud', 'ch7', 'tof', 'wand', 'contact', 'edfL', 'edfR', 'r_dps'])
frame_last = -1; nlog = 0; t_wall0 = time.time()
print('physics: waiting for SITL on UDP 9002', flush=True)
while True:
    try: data, addr = sock.recvfrom(256)
    except socket.timeout: print('timeout, exit'); break
    if len(data) < 40: continue
    magic, frate, fcount = struct.unpack('<HHI', data[:8])
    if magic != 18458: continue
    pwm = struct.unpack('<16H', data[8:40])
    if fcount < frame_last: print('SITL restarted'); 
    if fcount == frame_last: continue
    frame_last = fcount
    dt = 1.0 / max(frate, 50)
    cmd = np.array([(pwm[0] - 1500) / 400, (pwm[1] - 1500) / 400, (pwm[2] - 1000) / 1000, (pwm[3] - 1500) / 400])
    cmd = np.clip(cmd, [-1, -1, 0, -1], [1, 1, 1, 1])
    edf_cmd = np.clip((np.array([pwm[8], pwm[9]], dtype=float) - 1000) / 1000, 0, 1)   # SERVO9/10 = scripting 94/95
    nsub = max(1, int(round(dt / 0.001))); h = dt / nsub
    for _ in range(nsub):
        srv += (np.r_[cmd[0], cmd[1], 0, cmd[3]] - srv) * min(1, h / 0.04); srv[2] = 0
        thr_f += (cmd[2] - thr_f) * min(1, h / 0.12)
        edf_f += (edf_cmd - edf_f) * min(1, h / 0.15)
        if phase == 'HOLD':
            acc_b = q2R(q).T @ np.array([0, 0, -g])
            if thr_f > 0.5 and t > 5: phase = 'RAIL'; print(f'launch at t={t:.1f}', flush=True)
            fb = q2R(q).T @ np.array([0, 0, -g]) * m; acc = np.zeros(3)
        elif phase == 'RAIL':
            acc, wd, Fb = derivs(pos, vel, q, np.zeros(3), np.zeros(4), thr_f)
            ax = (last['T'] - 0.5 * rho * vel[0] ** 2 * S * last['CD']) / m + 14.0
            acc = np.array([ax, 0, 0]); vel = vel + acc * h; pos = pos + vel * h
            fb = q2R(q).T @ (acc - np.array([0, 0, g])) * m
            if vel[0] >= 12.5: phase = 'FREE'; t_rel = 0.0; print(f'release at t={t:.1f}', flush=True)
        else:
            acc, wd, Fb = derivs(pos, vel, q, w, srv, thr_f); fb = Fb
            vel = vel + acc * h; pos = pos + vel * h; w = w + wd * h
            Om = np.array([[0, -w[0], -w[1], -w[2]], [w[0], 0, w[2], -w[1]], [w[1], -w[2], 0, w[0]], [w[2], w[1], -w[0], 0]])
            q = q + 0.5 * Om @ q * h; q /= np.linalg.norm(q)
            t_rel += h
            for cpt in last['contact']: strikes[cpt] = strikes.get(cpt, 0) + 1
        t += h
    Rm = q2R(q); roll, pitch, yaw = q2euler(q)
    accel_body = (fb / m) if phase != 'FREE' else (Rm.T @ (acc - np.array([0, 0, g])))
    tof, wand = ranges(pos, q)
    V = np.linalg.norm(vel)
    ch = rc_now()
    pkt = {'timestamp': t, 'imu': {'gyro': list(map(float, w)), 'accel_body': list(map(float, accel_body))},
           'position': list(map(float, pos)), 'quaternion': list(map(float, q)), 'velocity': list(map(float, vel)),
           'rng_1': float(tof), 'rng_2': float(wand), 'airspeed': float(V), 'rc': {f'rc_{i+1}': ch[i] for i in range(12)}}
    sock.sendto(('\n' + json.dumps(pkt, separators=(',', ':')) + '\n').encode(), addr)
    # RC input: 4.5 JSON has no 'rc' field, so feed the SITL RC-in UDP port (16 x uint16 PWM) as well
    rc_sock.sendto(struct.pack('<16H', *(list(ch) + [1500] * 4)), ('127.0.0.1', 5501))
    nlog += 1
    if nlog % max(1, int(round(frate / 50))) == 0:
        cl = clearance(pos, q); clL = min(cl['float_L_aft'], cl['float_L_fwd']); clR = min(cl['float_R_aft'], cl['float_R_fwd'])
        if phase == 'FREE': derivs(pos, vel, q, w, srv, thr_f)
        LW.writerow([f'{t:.3f}', f'{t_rel:.3f}' if t_rel is not None else '', phase, f'{pos[0]:.3f}', f'{pos[1]:.3f}', f'{pos[2]:.4f}', f"{(water_D(pos[0],pos[1],t)-pos[2]-ZCG):.4f}",
                     f'{min(cl.values()):.4f}', f'{clL:.4f}', f'{clR:.4f}', f'{math.degrees(roll):.2f}', f'{math.degrees(pitch):.2f}', f'{math.degrees(yaw):.2f}',
                     f'{V:.3f}', f"{math.degrees(last.get('al',0)):.2f}", f"{math.degrees(last.get('be',0)):.2f}", f"{last.get('CL',0):.3f}", f"{last.get('CLf',0)/CLMAX:.3f}",
                     f"{last.get('n',1):.3f}", f'{thr_f:.3f}', f"{last.get('T',0):.2f}", f'{srv[0]:.3f}', f'{srv[1]:.3f}', f'{srv[3]:.3f}', ch[6], f'{tof:.3f}', f'{wand:.3f}',
                     '|'.join(last.get('contact', [])) if phase == 'FREE' else '', f'{edf_f[0]:.3f}', f'{edf_f[1]:.3f}', f'{math.degrees(w[2]):.2f}'])
    if t_rel is not None and t_rel > A.tend: print('scenario end', flush=True); break
logf.close()
print('strikes', strikes, 'wall', round(time.time() - t_wall0, 1), flush=True)
