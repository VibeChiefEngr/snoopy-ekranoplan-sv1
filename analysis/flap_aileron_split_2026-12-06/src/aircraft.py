"""Build the Snoopy v6.6 VLM model from CAD geometry (outputs/cad_geometry.json) and compute derivatives."""
import json, math, os, numpy as np
from vlm import Lattice, RHO
HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(f'{HERE}/../outputs/cad_geometry.json'))
mm = 1e-3
S = 0.24896; MACm = 0.24305; Bm = 1.0395
XCG = G['X_CG_mm'] * mm; ZCG = 0.0805          # CG: x from OF CofR (CAD), z = sim ZCG above wing bottom
SEMI = G['SEMI'] * mm; CR = G['CR'] * mm; CT = G['CT'] * mm; XW = G['X_WLE'] * mm; TAN = G['TAN_LE']; TE = G['TE_CHORD'] * mm
Y_F0 = G['FLAP_Y'][0] * mm; Z_WING = 0.012       # mean-plane height above wing bottom [ASSUMED ~Clark-Y mean line]
def cw(y): return CR + (CT - CR) * abs(y) / SEMI
def to_frd(X, Y, Z): return np.array([-(X - XCG), -Y, -(Z - ZCG)])

def build(y_b=0.27375, nsp=36, nm=5, nf=2, nT=14, with_floats=True, parts=('wing', 'tail', 'fin')):
    L = Lattice()
    # ---- wing (+ flap / aileron rows) ----
    ys = np.unique(np.round(np.r_[np.linspace(0, SEMI, nsp + 1), Y_F0, y_b], 6))
    ys = np.r_[-ys[::-1][:-1], ys]                       # port -> starboard in CAD Y(+port); FRD y = -Y
    # use FRD ordering: y_frd from -SEMI (port) to +SEMI (starboard)
    yf = np.sort(np.r_[-ys, ys]); yf = np.unique(np.round(yf, 6))
    le = np.array([to_frd(XW + TAN * abs(y), -y, Z_WING) for y in yf])   # CAD Y = -y_frd
    ch = np.array([cw(y) for y in yf])
    def rows_w(j):
        ym = 0.5 * abs(yf[j] + yf[j + 1]); c = 0.5 * (cw(yf[j]) + cw(yf[j + 1])); fh = 1 - TE / c
        if Y_F0 - 1e-9 <= ym <= SEMI:
            return np.r_[np.linspace(0, fh, nm + 1), np.linspace(fh, 1, nf + 1)[1:]]
        return np.linspace(0, 1, nm + nf + 1)
    def tag_w(j, k):
        ym = 0.5 * (yf[j] + yf[j + 1])
        if k >= nm and abs(ym) >= Y_F0 - 1e-9:
            if abs(ym) < y_b - 1e-9: return 'flap', np.array([0, 1.0, 0])
            return ('ail_R' if ym > 0 else 'ail_L'), np.array([0, 1.0, 0])
        return 'none', np.array([0, 1.0, 0])
    if 'wing' in parts: L.add_surface('wing', le, ch, rows_w, None, tag_w)
    # ---- tail ----
    T = G['TAIL']; tb = T['b'] * mm; tcr = T['cr'] * mm; tct = T['ct'] * mm; txl = T['x_le'] * mm; tz = T['z'] * mm
    ty = np.unique(np.round(np.r_[np.linspace(0, tb / 2, nT + 1)], 6)); tyf = np.sort(np.r_[-ty, ty]); tyf = np.unique(np.round(tyf, 6))
    tle = np.array([to_frd(txl + abs(y), -y, tz) for y in tyf])
    tch = np.array([tcr + (tct - tcr) * abs(y) / (tb / 2) for y in tyf])
    rows_t = lambda j: np.r_[np.linspace(0, 0.7, 5), np.linspace(0.7, 1, 3)[1:]]
    tag_t = lambda j, k: ('elev', np.array([0, 1.0, 0])) if k >= 4 else ('none', np.array([0, 1.0, 0]))
    if 'tail' in parts: L.add_surface('tail', tle, tch, rows_t, None, tag_t)
    # ---- fin (vertical, plane y=0). top ends 3 mm below tailplane to avoid collocation ----
    F = G['FIN']; zr = F['z_root'] * mm; zt = F['z_top'] * mm - 0.003; xr = F['x_le_root'] * mm; xt = F['x_le_top'] * mm
    cr_, ct_ = F['c_root'] * mm, F['c_top'] * mm; nz = 8
    zz = np.linspace(zr, zt, nz + 1); frac = (zz - zr) / (F['z_top'] * mm - zr)
    fle = np.array([to_frd(xr + (xt - xr) * f, 0.0, z) for f, z in zip(frac, zz)])
    fch = cr_ + (ct_ - cr_) * frac
    rows_f = lambda j: np.r_[np.linspace(0, 0.7, 5), np.linspace(0.7, 1, 3)[1:]]
    tag_f = lambda j, k: ('rud', np.array([0, 0, 1.0])) if k >= 4 else ('none', np.array([0, 0, 1.0]))
    if 'fin' in parts: L.add_surface('fin', fle, fch, rows_f, None, tag_f, normal_sign=+1.0, kind='v')
    # ---- floats (vertical end-plates at tips) ----
    if with_floats and 'float' in parts:
        Fl = G['FLT']; fx = Fl['x0'] * mm; fc = (Fl['x1'] - Fl['x0']) * mm; zb, zt2 = Fl['zb'] * mm, Fl['zt'] * mm; yfl = SEMI - 0.5 * Fl['w'] * mm
        for sgn in (+1, -1):
            zz2 = np.linspace(zb, zt2, 5)
            fl_le = np.array([to_frd(fx, -sgn * yfl, z) for z in zz2])
            L.add_surface('float', fl_le, np.full(5, fc), lambda j: np.linspace(0, 1, 4), None, lambda j, k: ('none', np.array([0, 0, 1.0])), normal_sign=+1.0, kind='v')
    return L.finish()

def ge_plane(hc, alpha, phi=0.0):
    """water plane (N, d). hc = wing-bottom clearance / MAC (None -> free air)."""
    if hc is None: return None
    h = hc * MACm
    N = np.array([-math.sin(alpha), math.sin(phi) * math.cos(alpha), math.cos(phi) * math.cos(alpha)])
    return N, (ZCG + h) * math.cos(phi) * 1.0

W_N = 1.7758 * 9.81
class Model:
    def __init__(self, y_b=0.27375, hc=None, V=12.5, alpha0=math.radians(3.5), CLt=None, **kw):
        """CLt: lift coefficient to trim the lattice to (default: weight at V).  alpha0 is iterated so that VLM CL = CLt"""
        self.V = V; self.hc = hc; self.L = build(y_b, **kw)
        self.q = 0.5 * RHO * V * V; self.cg = np.zeros(3); self.y_b = y_b
        self.CLt = (W_N / (0.5 * RHO * V * V * S)) if CLt is None else CLt
        self.a0 = alpha0 if CLt == 0 else None
        a = alpha0
        if CLt != 0:
            for _ in range(4):
                self.a0 = a; self.L.influence(ge_plane(hc, a)); cl = self.coef(alpha=a)[0][0]
                cl2 = self.coef(alpha=a + 0.02)[0][0]; a = a + (self.CLt - cl) / ((cl2 - cl) / 0.02)
        self.a0 = a; self.L.influence(ge_plane(hc, a))
    def coef(self, alpha=None, beta=0.0, p=0, qr=0, r=0, defl=None, comps=None, dU=None):
        a = self.a0 if alpha is None else alpha
        Vb = self.V * np.array([math.cos(a) * math.cos(beta), math.sin(beta), math.sin(a) * math.cos(beta)])
        w = np.array([p, qr, r]) * 2 * self.V / np.array([Bm, MACm, Bm])      # hat -> rad/s
        F, Mo, per, G = self.L.solve(Vb, w, defl, self.cg, dU=dU)
        def c(F, Mo):
            Lh = np.array([math.sin(a), 0, -math.cos(a)]); Dh = -Vb / np.linalg.norm(Vb)
            return np.array([F @ Lh, -F @ Dh * -1 if False else F @ Dh, F[1], Mo[0], Mo[1], Mo[2]]) / np.array([self.q * S, self.q * S, self.q * S, self.q * S * Bm, self.q * S * MACm, self.q * S * Bm])
        tot = c(F, Mo)
        # CD sign: drag along -Vhat is force component opposite to V direction: D = -F.(Vb/|Vb|)
        tot[1] = -(F @ (Vb / np.linalg.norm(Vb))) / (self.q * S)
        return tot, {k: c(*v) for k, v in per.items()}   # [CL, CD, CY, Cl, Cm, Cn]
    def d(self, name, h, **kw):
        """central difference of coef wrt named variable"""
        kp, km = dict(kw), dict(kw)
        if name in ('alpha', 'beta', 'p', 'qr', 'r'):
            base = self.a0 if name == 'alpha' else 0.0
            kp[name] = base + h; km[name] = base - h
            return (self.coef(**kp)[0] - self.coef(**km)[0]) / (2 * h)
        raise KeyError

def control(m, tags, h_deg=2.0):
    """d coef / d delta (per rad) with the listed tags deflected by a signed amount {tag: sign}"""
    dp = {t: +h_deg * s for t, s in tags.items()}; dm = {t: -h_deg * s for t, s in tags.items()}
    return (m.coef(defl=dp)[0] - m.coef(defl=dm)[0]) / (2 * math.radians(h_deg))

NAMES = ['CL', 'CD', 'CY', 'Cl', 'Cm', 'Cn']
def derivatives(m, with_roll_spring=True):
    out = {}
    h = math.radians(1.0)
    dA = m.d('alpha', h); out['CL_a'], out['Cm_a'] = dA[0], dA[4]; out['CD_a'] = dA[1]
    dB = m.d('beta', h); out['CY_b'], out['Cl_b'], out['Cn_b'] = dB[2], dB[3], dB[5]
    dP = m.d('p', 0.02); out['Cl_p'], out['Cn_p'], out['CY_p'] = dP[3], dP[5], dP[2]
    dQ = m.d('qr', 0.02); out['Cm_q'], out['CL_q'] = dQ[4], dQ[0]
    dR = m.d('r', 0.02); out['Cn_r'], out['Cl_r'], out['CY_r'] = dR[5], dR[3], dR[2]
    ce = control(m, {'elev': 1}); out['CL_de'], out['Cm_de'], out['CD_de'] = ce[0], ce[4], ce[1]
    ca = control(m, {'ail_R': -1, 'ail_L': +1})   # da>0 : roll right = right TE up
    out['Cl_da'], out['Cn_da'], out['CY_da'] = ca[3], ca[5], ca[2]
    cf = control(m, {'flap': 1})
    out['CL_df'], out['Cm_df'], out['CD_df'] = cf[0], cf[4], cf[1]
    cr = control(m, {'rud': 1})
    out['CY_dr'], out['Cn_dr'], out['Cl_dr'] = cr[2], cr[5], cr[3]
    out['CL0'] = m.coef()[0][0]
    return out

def roll_spring(hc, V=12.5, y_b=0.27375, dphi=1.5, m=None):
    """static rolling-moment coefficient per rad of bank at the trimmed CL (weight at V), water plane fixed in the inertial frame"""
    m = m or Model(hc=hc, y_b=y_b, V=V); a0 = m.a0; res = []
    for sg in (+1, -1):
        m.L.influence(ge_plane(hc, a0, sg * math.radians(dphi))); res.append(m.coef(alpha=a0)[0])
    m.L.influence(ge_plane(hc, a0))
    return (res[0] - res[1]) / (2 * math.radians(dphi))     # [dCL, dCD, dCY, dCl, dCm, dCn]/dphi

def gust_roll(m, w=1.0, side=+1):
    """rolling-moment coeff (Cl) and CL, Cm change for a vertical up-gust w [m/s] over ONE half wing (side=+1 starboard); wing panels only"""
    dU = np.zeros((m.L.M, 3))
    sel = (m.L.comp == 'wing') & (np.sign(m.L.CP[:, 1]) == side)
    dU[sel, 2] = -w          # up-draft: relative air has -z (up) component... air moving up => U_z = -w (z down)
    c0 = m.coef()[0]; c1 = m.coef(dU=dU)[0]
    return (c1 - c0)
