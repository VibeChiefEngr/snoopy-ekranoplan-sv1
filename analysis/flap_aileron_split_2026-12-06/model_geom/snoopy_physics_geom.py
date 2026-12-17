#!/usr/bin/env python3
"""Snoopy v6.6 6-DoF physics backend for ArduPilot SITL (JSON interface, UDP 9002, lockstep).
*** GEOMETRY-DERIVED VARIANT (snoopy_physics_geom.py) ***  copy of model/snoopy_physics.py (original untouched).
Differences: the lumped stability/control/damping block is replaced by derivatives computed from the v6.6 CAD geometry
(analysis/flap_aileron_split_2026-12-06: VLM + image-method ground effect + DATCOM/Munk corrections, tagged in data/geom_derivs.json),
scheduled with h/c; GE roll spring from the VLM (fixed water plane, banked wing); flap deflection (--flap-deg) and the flap/aileron
split (--split) are modelled; DA_MAX default 25 deg (Dyad prompt) instead of 20.  --legacy restores the original lumped numbers.
The OpenFOAM CL/CD/Cm(alpha, h/c) tables are kept unchanged (VLM cross-check: CL_a within 6-17 %, Cm_a within 1-12 %).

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
ap.add_argument('--split', default=None, help='flap/aileron split S274|S310|S337|S370|S400|FLAPERON (control derivatives from the geometry)')
ap.add_argument('--flap-deg', type=float, default=0.0, help='static flap deflection, deg (TE down); the original has no flaps')
ap.add_argument('--da-max', type=float, default=25.0, help='aileron surface travel for +-1 command, deg (original 20)')
ap.add_argument('--servo', default='model', help="actuator: model (ES08MA II + linkage + hinge load, 50 Hz ZOH, 5 ms) | lag (original 40 ms first-order lag)")
ap.add_argument('--ch', default='thin', help="hinge-moment Ch source for the servo torque limit: thin (Glauert thin-airfoil, conservative) | dyad (-0.2/-0.55)")
ap.add_argument('--legacy', action='store_true', help='use the original lumped derivatives and DA_MAX 20 (regression check)')
ap.add_argument('--cn-da', default='etkin', help="Cn_da source: etkin (DEFAULT: 2*K*CL*Cl_da, K=-0.075 adverse; VLM has no profile drag so it under-predicts adverse yaw) | vlm (lattice, small proverse) | legacy")
A = ap.parse_args()
# ---- PIPELINE CONTRACT (optional): SNOOPY_PARAMS = path of pipeline/work/params.json (CAD roll-up).  When set, mass / inertia / CG / geometry / split come from it
#      instead of the v6.6 constants below, so CAD or CG changes reach the sim.  Unset = behaviour unchanged (constants).
PJ = json.load(open(os.environ['SNOOPY_PARAMS'])) if os.environ.get('SNOOPY_PARAMS') else None
if A.split is None: A.split = (PJ.get('split', {}).get('name') if PJ else None) or 'S274'
rng = np.random.default_rng(A.seed)
g = 9.81; rho = 1.225
# ---------------- mass / geometry (v6.6) ----------------
m = 1.7758
I = np.array([[0.0633, 0, -0.0289], [0, 0.1842, 0], [-0.0289, 0, 0.2199]])     # Dyad v5 [DERIVED], FRD (Ixz sign: +0.0289 product -> -Ixz in tensor)
Iinv = np.linalg.inv(I)
S = 0.24896; MAC = 0.24305; b = 1.0395
ZCG = 0.0805                                  # CG above wing flat bottom
NAC_Z = 0.3113
Z_THR = NAC_Z - ZCG                          # contra thrust line above CG (nacelle axis z 311 mm) [CAD]
# contact points (body FRD rel. CG): float bottoms (fore/aft, outer edge), hull keel, wing tips
PTS = {'float_R_aft': (-0.138, 0.534, 0.1023), 'float_R_fwd': (0.151, 0.534, 0.095), 'float_L_aft': (-0.138, -0.534, 0.1023),
       'float_L_fwd': (0.151, -0.534, 0.095), 'keel_cg': (0.0, 0.0, 0.0966), 'keel_aft': (-0.35, 0.0, 0.085)}
P_TOF = np.array([-0.010, 0.060, ZCG])        # ToF, flush in starboard wing-stub skin [CAD x, y EST]
P_WAND = np.array([-0.115, -0.544, ZCG - 0.018])  # wand pivot on port float rear [CAD]
WAND_MAX = 0.20
DXC = 0.0; RT = 1.0; RF = 1.0                 # CG-shift terms (pipeline): Cm += CL*DXC; tail / fin arm ratios vs the CG the VLM control derivatives were derived at
if PJ:
    _g = PJ['geometry']; m = PJ['mass_kg']; _Ii = PJ['inertia']
    I = np.array([[_Ii['Ixx'], 0, -_Ii['Ixz']], [0, _Ii['Iyy'], 0], [-_Ii['Ixz'], 0, _Ii['Izz']]]); Iinv = np.linalg.inv(I)
    S, MAC, b = _g['wing']['S_m2'], _g['wing']['MAC_m'], _g['wing']['span_m']; _ZCG0 = ZCG; ZCG = PJ['cg']['z_m']; NAC_Z = _g['nacelle_axis_z_m']; Z_THR = NAC_Z - ZCG
    _xref = _g['wing']['x_mac_le_m'] + 0.45 * MAC; _xcg = PJ['cg']['x_m']; DXC = (_xcg - _xref) / MAC; _DXM = _xcg - _xref; _DZM = ZCG - _ZCG0
    PTS = {k_: (v_[0] - _DXM, v_[1], v_[2] + _DZM) for k_, v_ in PTS.items()}
    P_TOF = P_TOF - np.array([_DXM, 0.0, 0.0]); P_WAND = P_WAND - np.array([_DXM, 0.0, _DZM * 0.0])
    _xc0 = json.load(open(f'{HERE}/data/geom_derivs.json'))['consts']['XCG']          # CG the control/damping derivatives were derived at
    RT = (_g['tail']['x_ac_m'] - _xcg) / (_g['tail']['x_ac_m'] - _xc0); RF = (_g['fin']['x_ac_m'] - _xcg) / (_g['fin']['x_ac_m'] - _xc0)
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
# ---- legacy lumped block (original, kept for --legacy) ----
L_ = dict(CL_de=0.62, Cm_de=-1.76, Cl_da=0.20, Cn_da=-0.012, Cn_dr=0.062, CY_dr=-0.08, Cl_dr=0.004, Cm_q=-20.0, Cl_p=-0.45, Cn_r=-0.12, Cl_r=0.10,
          Cn_p=-0.03, CY_b=-0.61, Cn_b=0.124, Cl_b=-0.05)
# ---- geometry-derived derivatives (CAD -> VLM, see data/geom_derivs.json; tags in analysis/.../report.md) ----
GD = json.load(open(f'{HERE}/data/geom_derivs.json'))
_hcg = [0.2, 0.3, 0.35, 0.5, 1.0, 2.5]                        # 2.5 = free air [ASSUMED beyond h/c 1.0 the VLM free-air value]
_keys = ['0.2', '0.3', '0.35', '0.5', '1.0', 'free']
_names = [k for k, v in GD['table']['0.35']['D'].items()]
GT = {n: np.array([GD['table'][k]['D'].get(n, 0.0) for k in _keys]) for n in _names}
CLV = GT['CL_trim_vlm'][2]                                       # VLM CL the roll spring/Cn_p were derived at (weight at 12.5 m/s)
SPL = GD['splits'][A.split]
SPLK = {'0.3': SPL['0.3'], '0.35': SPL['0.35'], 'free': SPL['free']}
def gd(name, hc):
    """linear interpolation over h/c of a geometry-derived derivative"""
    return float(np.interp(hc, _hcg, GT[name]))
def roll_ge(hw, roll, CL, ylev=0.22 * b):
    """Nonlinear GE roll/yaw moment: integral of the VLM linear spring k(h/c) over bank, with the height of the lower wing strip falling as the wing banks
    (h_low = h_w - ylev*sin(phi'), ylev = 0.22 b [EST, as the original sim]).  At small bank = the VLM spring at h_w (exact); at large bank the low wing nears the water and the restoring moment grows."""
    ph = max(-0.4, min(0.4, math.sin(roll))); n = 8; sgn = 1.0 if ph >= 0 else -1.0; a = abs(ph); sl = sc = 0.0
    for i in range(n):
        x = (i + 0.5) / n * a                                   # midpoint rule over |sin(phi)|
        hc = max((hw - ylev * x) / MAC, 0.2); sl += gd('roll_spring', hc); sc += gd('roll_spring_dCn', hc)
    return sgn * CL / CLV * sl * a / n, sgn * CL / CLV * sc * a / n
def gsplit(name, hc):
    """per-split control derivative: tabulated at h/c 0.30, 0.35 and free (2.5); below 0.30 scaled with the S274 GE trend"""
    ref = np.array([0.3, 0.35, 2.5]); v = np.array([SPLK['0.3'][name], SPLK['0.35'][name], SPLK['free'][name]])
    if hc >= 0.3: return float(np.interp(hc, ref, v))
    g3 = gd(name, 0.3) if name in GT else 0.0
    return float(v[0] * gd(name, hc) / g3) if abs(g3) > 1e-9 else float(v[0])
FLAP_AREA = {'S274': 47.53, 'S310': 61.29, 'S337': 71.54, 'S370': 84.06, 'S400': 95.44, 'FLAPERON': 140.89}   # cm2 per side [CAD, analysis make_params]
DFLAP = math.radians(A.flap_deg)
CL_de, Cm_de = L_['CL_de'], L_['Cm_de']                        # placeholders (overridden in derivs unless --legacy)
Cl_da, Cn_da = L_['Cl_da'], L_['Cn_da']
Cn_dr, CY_dr, Cl_dr = L_['Cn_dr'], L_['CY_dr'], L_['Cl_dr']
Cm_q, Cl_p, Cn_r, Cl_r, Cn_p = L_['Cm_q'], L_['Cl_p'], L_['Cn_r'], L_['Cl_r'], L_['Cn_p']
CY_b, Cn_b, Cl_b = L_['CY_b'], L_['Cn_b'], L_['Cl_b']
DE_MAX, DA_MAX, DR_MAX = math.radians(25), math.radians(20 if A.legacy else A.da_max), math.radians(25)
# ---- servo / linkage model (servo_model.py, constants frozen from the CAD in servo_consts.json) ----
USE_SERVO = (A.servo == 'model') and not A.legacy
if USE_SERVO:
    sys.path.insert(0, HERE)
    import servo_model as SM
    if PJ:                                   # pipeline: surface areas follow the CAD roll-up / split (hinge load), and a Dyad actuator model supersedes the interim servo constants
        for _k in ('aileron', 'flap'):
            _s = PJ['geometry'][_k]; SM.SURF[_k].update(span=_s['span_m'], chord=_s['chord_m'], area=_s['area_m2'], y=(_s['y_in_m'], _s['y_out_m']))
        SM.SURF['elevator']['area'] = 0.3 * PJ['geometry']['tail']['S_m2']; SM.SURF['rudder']['area'] = 0.3 * PJ['geometry']['fin']['S_m2']
        SM.set_linkage(PJ.get('linkage'))      # servo arm / horn arm per channel (v6.7: elevator 7.5 mm, flap 8 mm)
    if os.environ.get('SNOOPY_ACT') and os.path.exists(os.environ['SNOOPY_ACT']):
        _a = json.load(open(os.environ['SNOOPY_ACT']))
        if _a.get('source') == 'dyad':
            _t = _a['servo_tf']; SM.KP = 1.0 / _t['tau_s']; SM.LATENCY = _t['delay_s']; SM.DEADBAND_DEG = _t.get('deadband_deg', SM.DEADBAND_DEG) / SM.R_LINK
            _sp0 = SM.servo_spec; _w = _a['actuators']['servo']
            def _sp(vs=5.0, _sp0=_sp0, _w=_w):
                d = _sp0(vs); d.update(w_nl=60.0 / _w['no_load_speed_s_per_60deg'], stall_Nm=_w['stall_torque_kgfcm'] * 0.0980665); return d
            SM.servo_spec = _sp
    SERVO = {'ail': SM.Channel('aileron', da_full=A.da_max, ch=A.ch), 'ele': SM.Channel('elevator', de_full=25.0, ch=A.ch), 'rud': SM.Channel('rudder', dr_full=25.0, ch=A.ch)}
    SERVO_LOG = {'ail_th': 0.0}
def geom_D(hcg, CLtrim=0.7):
    """control / damping / stability derivatives at h/c = hcg (geometry-derived, split-specific), CG-shift corrected.  Single implementation used by the sim AND by the pipeline's FAST/MEDIUM `derivatives` stage."""
    if A.legacy:
        D = dict(L_); D.update(CL_df=0.0, Cm_df=0.0, CD_df=0.0, CY_p=0.0, CY_r=0.0)
        return D, None
    D = {n: gd(n, hcg) for n in ('CL_de', 'Cm_de', 'Cm_q', 'Cl_p', 'Cn_r', 'Cl_r', 'Cn_p', 'CY_b', 'Cn_b', 'Cl_b', 'CY_dr', 'Cn_dr', 'Cl_dr', 'CY_p', 'CY_r')}
    for n in ('Cl_da', 'Cn_da', 'CL_df', 'Cm_df', 'CD_df'): D[n] = gsplit(n, hcg)
    kspr = (gd('roll_spring', hcg) / CLV, gd('roll_spring_dCn', hcg) / CLV)
    if A.cn_da == 'etkin': D['Cn_da'] = 2 * (-0.075) * CLtrim * D['Cl_da']
    elif A.cn_da == 'legacy': D['Cn_da'] = L_['Cn_da']
    D['Cn_b_vlm'] = D['Cn_b']; D['CY_b_vlm'] = D['CY_b']; D['Cl_b_vlm'] = D['Cl_b']
    lat = (PJ or {}).get('laterals_cfd') or {}          # OpenFOAM sideslip of record (pipeline/inputs/laterals_cfd.json via params.json); VLM stays in *_vlm
    for k in ('Cn_b', 'CY_b', 'Cl_b'):
        if k in lat and isinstance(lat[k], (int, float)): D[k] = float(lat[k])
    wi = ((PJ or {}).get('overrides') or {}).get('aero_what_if') or {}   # LABELLED what-if (overrides.json): may replace any derivative, including CY_b / Cl_b / Cn_b
    for k, v in wi.items():
        if k in D and isinstance(v, (int, float)): D[k] = float(v)
    D['Cm_de'] *= RT; D['Cm_q'] *= RT * RT; D['Cn_dr'] *= RF; D['Cn_r'] *= RF * RF          # tail / fin arm vs the CG of the CAD derivation (pipeline CG patch; 1.0 at the as-built CG)
    return D, kspr
# thrust: data/thrust_vs_airspeed.csv.  Legacy table (no thrust_meta.json): Julia 6x4 contra table x1.23 for 7x5, EDFs off in flight.
# Propulsion C3x (2026-12-07): data/thrust_meta.json {"contra_scale": 1.0, ...} = real-N table (single tail motor + APC prop, ESC-limited) and an optional 7th column
# Q_contra = single-prop reaction torque [N m] applied as a body-x (roll) moment, sign from SNOOPY_PROP_SPIN (+1 = airframe rolls right wing down with throttle; -1 = left) [MODEL; direction set by motor wiring, unverified]
_META = json.load(open(f'{HERE}/data/thrust_meta.json')) if os.path.exists(f'{HERE}/data/thrust_meta.json') else {}
CONTRA_SCALE = float(_META.get('contra_scale', 1.23)); PROP_SPIN = float(os.environ.get('SNOOPY_PROP_SPIN', _META.get('prop_spin', 1.0))); REACTION_ON = os.environ.get('SNOOPY_NO_REACTION_TORQUE', '') == ''
TT = np.loadtxt(f'{HERE}/data/thrust_vs_airspeed.csv', delimiter=',', skiprows=1)
Vt = np.unique(TT[:, 0]); Th = np.unique(TT[:, 1])
TC = np.zeros((len(Th), len(Vt))); TQ = np.zeros((len(Th), len(Vt)))
for r_ in TT: TC[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[2] * CONTRA_SCALE
if TT.shape[1] > 6:
    for r_ in TT: TQ[np.searchsorted(Th, r_[1]), np.searchsorted(Vt, r_[0])] = r_[6]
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
def torque_reaction(V, thr):
    """single-prop reaction torque [N m] on the airframe about body x (0 for the legacy contra table, which cancels)"""
    if not REACTION_ON or thr <= 0.02 or not TQ.any(): return 0.0
    rows = [np.interp(V, Vt, TQ[i]) for i in range(len(Th))]
    if thr < Th[0]: return rows[0] * (thr / Th[0]) ** 2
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
# ---- discrete 1-cosine gust (pipeline gust_sweep): SNOOPY_GUST="axis,amp_mps,t0_rel_s,H_m" ; axis w = vertical (+ up), y = lateral (+ east); gradient length H [m] -> 2H long at Vref 12.5 m/s
_G = os.environ.get('SNOOPY_GUST', '').split(',') if os.environ.get('SNOOPY_GUST') else None
def wind_now():
    if not _G or t_rel is None: return np.zeros(3)
    ax, amp, t0, H = _G[0], float(_G[1]), float(_G[2]), float(_G[3]); s = 12.5 * (t_rel - t0)
    if not (0.0 <= s <= 2 * H): return np.zeros(3)
    g = 0.5 * amp * (1 - math.cos(math.pi * s / H))
    return np.array([0.0, 0.0, -g]) if ax == 'w' else np.array([0.0, g, 0.0])      # NED wind velocity
def water_D(n, e, tt):
    return D_WATER - (A.chop * math.sin(2 * math.pi * (n / 1.5 + 0.3 * e)) if A.chop > 0 else 0.0)
# ---------------- scenario (RC) ----------------
# ch7: 1000 = off (native mode + bank limiter), 1500 = GE height hold (script), 2000 = trigger pop-up turn
# first 2 s after release in plain FBWA (switch low), then GE hold, then pop-up triggers
SCEN = {'hold': [(0, 1000), (2, 1500)], 'turns2': [(0, 1000), (2, 1500), (8, 2000), (10, 1500), (34, 2000), (36, 1500)],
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
    Rm = q2R(q); vb = Rm.T @ (vel - wind_now()); u, v_, ww = vb; V = max(np.linalg.norm(vb), 0.1)
    al = math.atan2(ww, u) if V > 1 else 0.0; be = math.asin(max(-1, min(1, v_ / V))) if V > 1 else 0.0
    hw = water_D(pos[0], pos[1], t) - pos[2] - ZCG; hc = hw / MAC
    c = coeffs(hc); qd = 0.5 * rho * V * V
    da, de, dr = srv[0] * DA_MAX, -srv[1] * DE_MAX, srv[3] * DR_MAX
    hcg = min(max(hc, 0.2), 2.5)
    D, kspr = geom_D(hcg, last.get('CL', 0.7))
    CLlin = c[0] + c[1] * al; CLf = FREE[0] + FREE[1] * al
    if al > A_STALL: CL = (c[0] + c[1] * A_STALL) - 2.5 * (al - A_STALL); CDx = 1.2 * (al - A_STALL)
    else: CL = CLlin; CDx = 0.0
    CL += D['CL_de'] * de
    if DFLAP != 0.0 and not A.legacy:        # static flap: effectiveness falls with deflection (eta(d)/eta0 = 1 - 0.5 d/45 deg) [ASSUMED, DATCOM trend]
        fe = DFLAP * (1 - 0.5 * abs(DFLAP) / math.radians(45))
        CL += D['CL_df'] * fe
    CD = c[4] + c[5] * CL * CL + 0.15 * max(0.0, CLf - 0.65) ** 2 + CDx + 0.3 * be * be
    if DFLAP != 0.0 and not A.legacy: CD += 0.15 * DFLAP ** 2 * FLAP_AREA[A.split] / FLAP_AREA['S274']   # profile+interference drag [ASSUMED Dyad 0.15 d^2 x area]
    p, qq, r = w; ph = 0.5 * b / V; qh = 0.5 * MAC / V
    # roll moment from differential ground effect (lower wing sees more lift) [EST]
    roll, pitch, _ = q2euler(q)
    yL, yR = -0.22 * b, 0.22 * b
    hL = hw - math.sin(roll) * yL; hR = hw - math.sin(roll) * yR
    kL, kR = kge(max(hL, 0.02) / MAC), kge(max(hR, 0.02) / MAC)
    Cl_ge = CL * 0.21 * (kL - kR) / (0.5 * (kL + kR))
    Cn_ge = 0.0
    if not A.legacy:                           # VLM static roll spring (banked wing over a fixed water plane), per unit CL per rad
        Cl_ge, Cn_ge = roll_ge(hw, roll, CL)
    Cm = c[2] + c[3] * al + CL * DXC + D['Cm_de'] * de + D['Cm_q'] * qq * qh + (D['Cm_df'] * DFLAP * (1 - 0.5 * abs(DFLAP) / math.radians(45)) if DFLAP != 0.0 and not A.legacy else 0.0)
    Cl = D['Cl_b'] * be + D['Cl_p'] * p * ph + D['Cl_r'] * r * ph + D['Cl_da'] * da + D['Cl_dr'] * dr + Cl_ge
    if A.rudfail: dr = 0.0
    Cn = D['Cn_b'] * be + D['Cn_r'] * r * ph + D['Cn_p'] * p * ph + D['Cn_da'] * da + D['Cn_dr'] * dr + Cn_ge
    CY = D['CY_b'] * be + D['CY_dr'] * dr + D['CY_p'] * p * ph + D['CY_r'] * r * ph
    ca, sa = math.cos(al), math.sin(al)
    Fb = qd * S * np.array([-CD * ca + CL * sa, CY, -CD * sa - CL * ca])
    T = thrust(V, thr); TL, TR = thrust_edf(V, edf_f[0]), thrust_edf(V, edf_f[1]); Fb += np.array([T + TL + TR, 0, 0])
    # port fan at y = -EDF_Y: Mz = -y*T -> more port thrust yaws the nose to starboard
    Mb = qd * S * np.array([b * Cl, MAC * Cm, b * Cn]) + np.array([PROP_SPIN * torque_reaction(V, thr), -Z_THR * T + EDF_DZ * (TL + TR), EDF_Y * (TL - TR)])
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
        if USE_SERVO:
            qn = 0.5 * rho * last.get('V', 12.5) ** 2; aln = math.degrees(last.get('al', 0.1))
            srv[0] = SM.ail_eff(SERVO['ail'].step(cmd[0], h, qn, aln)) / A.da_max          # aileron: effective (L-R)/2 deflection / full-throw
            srv[1] = -SERVO['ele'].surf(SERVO['ele'].step(-cmd[1], h, qn, aln)) / 25.0     # de = -srv[1]*DE_MAX (TE-down +)
            srv[3] = SERVO['rud'].surf(SERVO['rud'].step(cmd[3], h, qn, aln * 0.0)) / 25.0
            srv[2] = 0
        else:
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
