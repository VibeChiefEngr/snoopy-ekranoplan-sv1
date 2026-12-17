"""Project Snoopy Rev A (1:60) - geometry parameters.
The outer mold line is the Rev - (1:30) A-90 trace (Kaboldy 3-view, CC BY-SA 3.0) scaled by K = 30/SCALE (default 1:40 -> K = 0.75). Derived from snoopy_1to60/src/geom60.py (untouched).
Rev - sources are COPIED (read-only use) in revdash_copy/ (params2.py, common.py, geometry.py, gevlm.py).
Frame: X aft from bow tip, Y port (+), Z up; flat wing bottom Z = 0.  Units mm."""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'snoopy_1to60', 'src', 'revdash_copy'))
import params2 as P30          # noqa: E402  (Rev - 1:30 trace)
import common as C30           # noqa: E402
from shapely.geometry import Polygon, box as sbox

REV = 'Rev P (all-printed)'
SCALE = float(os.environ.get("SNOOPY_SCALE", "40")); K = 30.0 / SCALE
TAG = "snoopy_1to%d_printed" % int(SCALE)
BED = (220.0, 220.0, 250.0)                 # Ender-3 V3 SE
# ---------------- materials (A = assumption) ----------------
RHO_LW = 0.62e-3        # g/mm3, LW-PLA foamed (brief)
RHO_PLA = 1.24e-3       # g/mm3, standard PLA (joint/rail features charged at this, conservative)
RHO_PETG = 1.27e-3      # g/mm3, sleds
T = 1.0                 # skin (brief: 1.0 mm LW-PLA)
# ---------------- hull ----------------
X_STEP = P30.X_STEP * K             # 579.5
HULL_LEN = P30.HULL_LEN * K         # 767
def hull_params(x, aft=None):
    b, zk, zd, hc, r = P30.hull_params(x / K, aft)
    return b * K, zk * K, zd * K, hc * K, r * K
def sec_yz(x, inset=0.0, aft=None):
    """closed (y,z) polygon of the A-90 chined hull section at 1:60 (fixed point count, CCW)."""
    return [(y * K, z * K) for (y, z) in P30.sec_yz(x / K, inset / K, aft)]
def stations(x0, x1, aft, maxdx=20.0):
    tab = [s[0] * K for s in (P30.HULL_ST_AFT if aft else P30.HULL_ST)]
    xs = sorted(set([x0, x1] + [x for x in tab if x0 + 1 < x < x1 - 1]))
    out = [xs[0]]
    for a, b in zip(xs[:-1], xs[1:]):
        k = int(math.ceil((b - a) / maxdx))
        out += list(np.linspace(a, b, k + 1)[1:])
    return out
# ---------------- wing (Clark Y 14 % flat bottom, Rev - choice) ----------------
SPAN = C30.SPAN * K; SEMI = SPAN / 2; CR = C30.CR * K; CT = C30.CT * K
TAN_LE = C30.TAN_LE
X_WLE = P30.X_WLE * K                       # 304.0
def chord_at(y): return CR + (CT - CR) * abs(y) / SEMI
def xle_at(y): return X_WLE + TAN_LE * abs(y)
MAC = C30.D['mac'] * K; X_MAC_LE = X_WLE + C30.D['xle_mac'] * K
TE_CHORD = P30.TE_CHORD * K                 # 23 mm constant-chord flaps/ailerons
Y_W0 = 150.0 * K                            # centre section / outer panel joint (75)
FLAP_Y = (P30.FLAP_Y[0] * K, P30.FLAP_Y[1] * K); AIL_Y = (P30.AIL_Y[0] * K, P30.AIL_Y[1] * K)
X_SPAR = 0.28
AF_X, AF_YU, AF_YL = C30.AF_X, C30.AF_YU, C30.AF_YL
def af_poly(c, kind='clarky14'):
    if kind == 'clarky14':
        idx = np.unique(np.r_[np.arange(0, len(AF_X), 4), len(AF_X) - 1])
        x, yu, yl = AF_X[idx], AF_YU[idx], AF_YL[idx]
    else:
        x, yu, yl = C30.naca00(int(kind[-2:]) / 100.0, n=41)
    pts = [(xi * c, yi * c) for xi, yi in zip(x, yu)] + [(xi * c, yi * c) for xi, yi in zip(x[::-1][1:-1], yl[::-1][1:-1])]
    return Polygon(pts).buffer(0)
# ---------------- tail / fin (traced, Rev - likeness pass 2) ----------------
FIN = {k: (v * K if isinstance(v, (int, float)) and k not in ('x_hinge',) else v) for k, v in P30.FIN.items()}
TAIL = {k: (v * K if k in ('b', 'cr', 'ct', 'x_le', 'z') else v) for k, v in P30.TAIL.items()}
TAIL_INC = P30.TAIL_INC_DEG
TAIL_STUB_Y = 12.0                          # tail centre stub (part of T0) half-span
NAC = dict(axis_z=P30.NAC['axis_z'] * K, r=P30.NAC['r'] * K, x0=P30.NAC['x0'] * K, x1=P30.NAC['x1'] * K, cone=P30.NAC['cone'] * K)
PYLON = {k: (v * K if k != 't' else v) for k, v in P30.PYLON.items()}
# Himax CR2805-1430 contra: single HC2805 is 28 mm dia x 26 mm (Multiplex manual, verified); the contra unit
# length is NOT published -> envelope 28 x 52 mm ahead of the nacelle firewall (A).  APC 6x4E/6x4EP props (152.4 mm).
CONTRA = dict(d=28.0, L=52.0, x_fw=NAC['x0'], prop_d=6 * 25.4, prop_x=(NAC['x0'] - 52.0 - 6.0, NAC['x0'] - 52.0 + 8.0))
# ---------------- floats (Rev - shape, scaled) ----------------
FLT30 = dict(x0=639.0, x1=1024.0, xs=830.0, w=18.0, zb=-29.0, zt=32.0)   # copied from Rev - airframe2.py
FLT = {k: v * K for k, v in FLT30.items()}
FLOAT_W_SCALE = 1.0      # set by the hydrostatics check (Rev A)
# ---------------- bow EDF (Rev A finding: single central XFly 40 mm; see README) ----------------
EDF = dict(name='XFly Galaxy X4 40 mm 12-blade 1413-5000Kv', od=43.0, L=28.0, x_front=100.0, z=45.0,
           intake_x=(30.0, 95.0), intake_y=10.0, noz_x=170.0, noz_y=29.0, noz_z=46.0, noz_r=11.5)
# ---------------- modules (x stations) ----------------
X_J = dict(J1=190.0, J2=X_WLE, J3=X_WLE + CR, J4=588.0)       # 190 / 304 / 499.35 / 588
MODX = dict(M1=(0.0, X_J['J1']), M2=(X_J['J1'], X_J['J2']), M3=(X_J['J2'], X_J['J3']),
            M4=(X_J['J3'], X_J['J4']), M5=(X_J['J4'], HULL_LEN))
L_SP = 8.0              # spigot / collar length
T_C = 2.2               # collar wall (thickened locally for countersunk M2 heads + key groove)
CLR = 0.15              # spigot radial clearance
T_SP = 1.6              # spigot wall
Z_RAIL = (32.0, 60.0)   # dovetail rail waterlines (both buttlines)
RAIL = dict(w_root=2.0, w_tip=3.0, h=2.5)
Z_JSCREW = 25.0
M2_INS = dict(hole=3.2, depth=4.0, boss_r=2.7)     # M2 x 3 heat-set insert (A: hole 3.2 mm per typical M2 short insert)
M2_CLR, M2_CSK = 2.3, 4.4                           # clearance + 90 deg countersink dia (flush head)
HATCHES = dict(H2=dict(mod='M2', x=(205.0, 290.0)), H3=dict(mod='M3', x=(330.0, 470.0)))
HATCH_HALF_W = 23.8; HATCH_Z = 74.0; LEDGE_W = 2.0
def deck_z(x):
    return hull_params(x, x > X_STEP)[2]
# Rev A deviation D-NAC: nacelle radius 13.75 -> 15.5 mm (OD 31) to house the Himax CR2805 contra (28 mm can + 1 mm wall + clr)
NAC['r'] = max(NAC['r'], 15.5); NAC['cone'] = max(NAC['cone'], 15.5)   # CR2805 contra (28 mm can) must fit

# ---------------- SEMI-SCALE WING variant (t360u: slower, neighbourhood-test speeds) ----------------
# SNOOPY_WING=semi (default) | scale.  The bed decides the span/chord split: each wing panel prints root-down, and its
# footprint is set by (LE sweep x panel height + chord at the panel top), which must stay <= ~297 mm to fit 216 mm
# diagonally; panels must also stay <= ~246 mm tall.  Adding chord sweeps the TE back and breaks the W1 fit, so the area
# goes into span:  span x1.32 (1040 mm), root chord 293 -> 290, tip chord 190.5 -> 189  =>  S +31 %, aspect ratio 3.26 -> 4.34.
# LE sweep, airfoil, wing LE station, hull and fin unchanged.  T-tail span and chords x1.14 (tail volume ~1.1).
WING = os.environ.get('SNOOPY_WING', 'semi')
WING_SCALE = dict(SPAN=1.0, CT=1.0, CR=1.0, TE=1.0, TAIL=1.0)
if WING == 'semi':
    WING_SCALE = dict(SPAN=1.32, CR=290.0 / (C30.CR * 0.75), CT=189.0 / (C30.CT * 0.75), TE=1.10, TAIL=1.14)
    SPAN = C30.SPAN * K * WING_SCALE['SPAN']; SEMI = SPAN / 2; CR = C30.CR * K * WING_SCALE['CR']; CT = C30.CT * K * WING_SCALE['CT']
    MAC = (2.0 / 3.0) * (CR + CT - CR * CT / (CR + CT))
    X_MAC_LE = X_WLE + TAN_LE * (SPAN / 6.0) * (CR + 2 * CT) / (CR + CT)
    TE_CHORD = P30.TE_CHORD * K * WING_SCALE['TE']
    _yj = SEMI - 246.0                                   # W1/W2 joint = flap/aileron break (W2 <= 246 mm tall)
    FLAP_Y = (P30.FLAP_Y[0] * K * WING_SCALE['SPAN'], _yj); AIL_Y = (_yj, SEMI)
    for _k in ('b', 'cr', 'ct'): TAIL[_k] = P30.TAIL[_k] * K * WING_SCALE['TAIL']
    TAG = TAG + '_semi'
    # the tip airfoil must stay inside the float's flat inner face, which closes the open wing tip
    FLT['zt'] = max(FLT['zt'], 0.14 * CT + 2.5)
S_REF = SPAN * (CR + CT) / 2.0          # mm2, trapezoid through the hull (same convention as the scale study)
