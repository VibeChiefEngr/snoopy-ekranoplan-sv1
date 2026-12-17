"""Wing/flap/aileron strip-theory library for the Snoopy v6.6 (1:40 'semi' wing) flap/aileron split study.
Every constant carries a tag: [CAD] measured from CAD/code, [DER] derived here, [SIM] value used in the SITL/Julia model,
[ASSUMED] engineering assumption (swept in sens.py).  Metric units.  No CAD file is read or changed."""
import math, csv, numpy as np
tz = np.trapezoid
# ---- planform [CAD geom40.py, semi wing] ----
SEMI = 0.51975; CR = 0.290; CT = 0.189; TE = 0.03795; Y_ROOT = 0.1485
TAN_LE = math.tan(math.radians(15.0)); X_WLE = 0.304
B = 2 * SEMI
c = lambda y: CR + (CT - CR) * np.abs(y) / SEMI
def I(y1, y2, n=1, N=4001):
    yy = np.linspace(y1, y2, N); return tz(c(yy) * yy ** n, yy)
S = 2 * tz(c(np.linspace(0, SEMI, 4001)), np.linspace(0, SEMI, 4001))          # 0.24896 m2  [CAD]
MAC = (2 / 3) * (CR + CT - CR * CT / (CR + CT))                                # 0.2430 m
Y_MAC = B / 6 * (CR + 2 * CT) / (CR + CT)
XLE_MAC = X_WLE + TAN_LE * Y_MAC
XAC = XLE_MAC + 0.25 * MAC                                                     # wing a.c. ~ quarter MAC
xqc = lambda y: X_WLE + TAN_LE * abs(y) + 0.25 * c(y)
AR = B ** 2 / S
# ---- masses (CAD semi print table, LW-PLA) [CAD] ----
M_FLAP_PER_M = 5.9 / 0.12412       # g per m span of flap surface (CFL_flap 5.9 g, 124.1 mm)
M_AIL_PER_M = 8.9 / 0.2452         # g per m of aileron surface (CAL_aileron 8.9 g, 245.2 mm)
M_TUBE_PER_M = 8.5                 # g/m carbon 4/3 flap torque tube (BOM)
M_ROD_PER_M = 24.7                 # g/m steel 2 mm aileron rod (BOM)
# ---- thin-airfoil flap theory ----
def tau(E):
    th = math.acos(2 * E - 1); return 1 - (th - math.sin(th)) / math.pi
def cm_delta(E):
    """thin-airfoil pitching moment about c/4 per rad of TE-down flap (negative = nose down): Glauert
       cm = -(1/2) sin(th)(1-cos th)... evaluated numerically for plain flap of chord ratio E."""
    xh = 1 - E; n = 4000
    th = (np.arange(n) + .5) * np.pi / n; x = .5 * (1 - np.cos(th)); dx = .5 * np.sin(th) * np.pi / n
    slope = np.where(x > xh, -1.0, 0.0)
    A0 = -np.sum(slope) / n; N = 200
    An = [2 / n * np.sum(slope * np.cos(k * th)) for k in range(1, N + 1)]
    cp = 4 * A0 * (1 + np.cos(th)) / np.sin(th)
    for k, a in enumerate(An, 1): cp += 4 * a * np.sin(k * th)
    return -np.sum(cp * (x - .25) * dx), np.sum(cp * dx)       # cm_c/4 per rad (sign: lift-up positive moment=nose-up), cl_delta
def hinge_coeffs(E, n=4000):
    xh = 1 - E; th = (np.arange(n) + .5) * np.pi / n; x = .5 * (1 - np.cos(th)); dx = .5 * np.sin(th) * np.pi / n
    def dcp(alpha, delta):
        slope = np.where(x > xh, -delta, 0.0); A0 = alpha - np.sum(slope) / n; N = 200
        An = [2 / n * np.sum(slope * np.cos(k * th)) for k in range(1, N + 1)]
        cp = 4 * A0 * (1 + np.cos(th)) / np.sin(th)
        for k, a in enumerate(An, 1): cp += 4 * a * np.sin(k * th)
        return cp
    def ch(alpha, delta):
        cp = dcp(alpha, delta); m = x > xh
        return -np.sum(cp[m] * (x[m] - xh) * dx[m]) / E ** 2
    return ch(1.0, 0.0), ch(0.0, 1.0)
# ---- 3-D lift slope of the wing alone from the OpenFOAM tables [CAD/CFD, of_cases.csv, columns Cl_wing] ----
OF = '<repo>/flight_sw/turn_scenarios_2026-12-06/model/data/of_cases.csv'
_R = {r['case']: r for r in csv.DictReader(open(OF))}
def _slope(c1, c2, col='Cl_wing'):
    return (float(_R[c2][col]) - float(_R[c1][col])) / (math.radians(4.0) - math.radians(1.5))
CLA_WING = {'free': _slope('free_a15', 'free_a40'), 0.2: _slope('h020_a15', 'h020_a40'), 0.3: _slope('h030_a15', 'h030_a40'), 0.5: _slope('h050_a15', 'h050_a40')}
def cla_wing(hc):
    if hc is None: return CLA_WING['free']
    pts = [(0.2, CLA_WING[0.2]), (0.3, CLA_WING[0.3]), (0.5, CLA_WING[0.5]), (2.0, CLA_WING['free'])]
    return float(np.interp(hc, [p[0] for p in pts], [p[1] for p in pts]))
# ---- model constants ----
ETA0 = 0.80                     # [ASSUMED] viscous/gap flap effectiveness at small delta (calibrates strip theory to the SITL Cl_da 0.20)
def eta_delta(d_deg, eta0=None):    # [ASSUMED] lift-effectiveness roll-off with deflection (DATCOM-like shape, not a cited number)
    e0 = ETA0 if eta0 is None else eta0
    return e0 * (1 - 0.5 * (abs(d_deg) / 45.0))
def seg_integrals(y1, y2, N=801):
    yy = np.linspace(y1, y2, N); cc = c(yy); E = TE / cc
    t = np.array([tau(e) for e in E]); cmd = np.array([cm_delta(e)[0] for e in E[::100]])
    cmd = np.interp(yy, yy[::100], cmd) if len(yy[::100]) > 1 else cmd
    return yy, cc, E, t, cmd
def surface(y1, y2, hc=None, eta0=None):
    """per-side strip integrals for a TE surface spanning y1..y2 (thin-airfoil tau(E(y)), 3-D slope from OF)."""
    yy, cc, E, t, cmd = seg_integrals(y1, y2)
    a = cla_wing(hc)
    d = dict(span=y2 - y1, area=tz(np.full_like(yy, TE), yy), Sf_over_S=2 * tz(cc, yy) / S, E_mean=float(E.mean()),
             tau_mean=float(tz(t * cc, yy) / tz(cc, yy)))
    e0 = ETA0 if eta0 is None else eta0
    d['Cl_da'] = 2 * a * e0 * tz(t * cc * yy, yy) / (S * B)              # per rad, equal & opposite deflection  [strip theory]
    d['dCL_drad'] = 2 * a * e0 * tz(t * cc, yy) / S                         # collective flap, per rad (small delta)
    d['dCm_drad'] = -(2 * a * e0 / (S * MAC)) * tz(t * cc * (xqc(yy) - XAC), yy) + 2 * 1.0 * e0 * (a / (2 * math.pi)) * tz(cmd * cc ** 2, yy) / (S * MAC)
    d['Cl_p_part'] = -4 * a * tz(cc * yy ** 2, yy) / (S * B ** 2) * 0       # placeholder (full-wing Cl_p below)
    return d
def Clp_wing(hc=None):
    a = cla_wing(hc); return -4 * a * I(0, SEMI, 2) / (S * B ** 2)
if __name__ == '__main__':
    print('S', S, 'MAC', MAC, 'AR', AR, 'XAC', XAC, 'CLa wing', CLA_WING)
    for yb in (0.27375, 0.31, 0.337, 0.37, 0.40):
        a = surface(yb, SEMI); f = surface(Y_ROOT, yb)
        print(yb, 'Cl_da %.3f' % a['Cl_da'], 'dCL/deg %.4f' % (f['dCL_drad'] * math.pi / 180), 'dCm/deg %.4f' % (f['dCm_drad'] * math.pi / 180), 'E', f['E_mean'], a['E_mean'])
    print('Clp free', Clp_wing(), 'GE .35', Clp_wing(0.35))

_tau_cache = {}
def cl_da_fast(y1, y2=SEMI, hc=None, eta0=None, N=401):
    """Cl_da only (no pitching-moment integrals) - fast path for scans."""
    yy = np.linspace(y1, y2, N); cc = c(yy); E = TE / cc
    t = np.array([_tau_cache.setdefault(round(float(e), 4), tau(float(e))) for e in E])
    e0 = ETA0 if eta0 is None else eta0
    return 2 * cla_wing(hc) * e0 * tz(t * cc * yy, yy) / (S * B)
