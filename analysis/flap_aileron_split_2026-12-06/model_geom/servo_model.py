"""Servo / linkage / hinge-load model for the 4 Snoopy v6.6 control channels (EMAX ES08MA II).  Standalone + importable.
Tags: [CAD] CAD / Dyad v6.1 prompt (CAD kinematics), [DATASHEET] ES08MA II, [DER] derived here, [ASSUMED] engineering assumption.
Geometry (all [CAD], verified against geom40.py): see surfaces()."""
import math, json, os, numpy as np
RHO = 1.225
HERE = os.path.dirname(os.path.abspath(__file__))
# ---------------- servo [DATASHEET] ----------------
def servo_spec(vs=5.0):
    f = (vs - 4.8) / 1.2                                        # linear interpolation 4.8 -> 6.0 V; supply 5.0 V UBEC [CAD]
    t60 = 0.12 + f * (0.10 - 0.12); stall_kgcm = 1.6 + f * (2.0 - 1.6)
    return dict(t60=t60, w_nl=60.0 / t60, stall_Nm=stall_kgcm * 0.0980665, stall_kgcm=stall_kgcm)
SPEC_MIN = servo_spec(4.8)                                      # worst-case supply for the torque gate
DEADBAND_DEG = 0.2                                              # [ASSUMED]
F_CMD = 50.0; LATENCY = 0.005                                   # 50 Hz ZOH + 5 ms [ASSUMED]
KP = 25.0                                                       # 1/s, P position loop: 40 ms small-signal time constant [ASSUMED, analog servo]
# ---------------- aileron linkage lookup [CAD, Dyad v6.1 line 42]: servo deg -> (left, right) surface deg, TE-down +
AIL_T = np.array([[-40, 28.93, -33.23], [-30, 22.27, -24.77], [-20, 15.11, -16.23], [-10, 7.64, -7.92], [0, 0, 0],
                  [10, -7.71, 7.44], [20, -15.38, 14.37], [30, -22.92, 20.76], [40, -30.21, 26.60]])
def ail_surfaces(s):
    return np.interp(s, AIL_T[:, 0], AIL_T[:, 1]), np.interp(s, AIL_T[:, 0], AIL_T[:, 2])
def ail_eff(s):
    """effective antisymmetric deflection da = (dL - dR)/2 (> 0 = left TE down / right TE up = roll RIGHT), deg"""
    l, r = ail_surfaces(s); return 0.5 * (l - r)
# servo angle per unit command: full command (+-1) is calibrated so the mean surface throw = DA_FULL [ASSUMED endpoints; Dyad says +-25 deg surface]
def servo_for_da(da):
    ss = np.linspace(0, -45, 4501); e = np.array([abs(ail_eff(s)) for s in ss]); return float(np.interp(da, e, ss))
# linkage arms [m]: servo arm / control-horn arm per channel -> surface deg per servo deg.  Defaults = v6.6 (elevator/rudder 12/13 mm [ASSUMED/CAD], flap 13/13 1:1 [CAD]);
# the pipeline overrides them from params['linkage'] (set_linkage), e.g. v6.7: elevator servo arm 7.5 mm, flap servo arm 8 mm.
ARM_SERVO, ARM_HORN = 0.012, 0.013
LINK = {'elevator': (0.012, 0.013), 'rudder': (0.012, 0.013), 'flap': (0.013, 0.013)}
KIN = {'elevator': 'linear', 'rudder': 'linear', 'flap': 'linear'}   # 'linear' (surface = servo*arm/horn) | 'parallel_arm' (surface = asin(arm*sin(servo)/horn), arms parallel at neutral)
R_ELEV = R_RUD = ARM_SERVO / ARM_HORN; R_FLAP = 1.0
R_LINK = R_ELEV                          # back-compat alias (elevator)
def set_linkage(link):
    """link = {'elevator': {'arm_servo_m':..,'arm_horn_m':.., 'kinematics':'linear|parallel_arm'}, 'rudder': {...}, 'flap': {...}} (missing keys keep the defaults).
    The v6.7 inputs/linkage.json schema {'arm_mm':..,'horn_mm':..,'kinematics':..} is accepted too."""
    global R_ELEV, R_RUD, R_FLAP, R_LINK
    for k, v in (link or {}).items():
        if k in LINK and isinstance(v, dict):
            rs = float(v['arm_servo_m']) if 'arm_servo_m' in v else (float(v['arm_mm']) * 1e-3 if 'arm_mm' in v else LINK[k][0])
            rh = float(v['arm_horn_m']) if 'arm_horn_m' in v else (float(v['horn_mm']) * 1e-3 if 'horn_mm' in v else LINK[k][1])
            LINK[k] = (rs, rh); KIN[k] = v.get('kinematics', KIN[k])
    R_ELEV = LINK['elevator'][0] / LINK['elevator'][1]; R_RUD = LINK['rudder'][0] / LINK['rudder'][1]; R_FLAP = LINK['flap'][0] / LINK['flap'][1]; R_LINK = R_ELEV
def r_of(kind): return {'elevator': R_ELEV, 'rudder': R_RUD, 'flap': R_FLAP}.get(kind, 1.0)      # small-angle ratio
def surf_from_servo(kind, theta):
    rs, rh = LINK[kind]
    if KIN[kind] == 'parallel_arm': return math.degrees(math.asin(max(-1.0, min(1.0, rs * math.sin(math.radians(theta)) / rh))))
    return theta * rs / rh
def servo_from_surf(kind, delta):
    rs, rh = LINK[kind]
    if KIN[kind] == 'parallel_arm': return math.degrees(math.asin(max(-1.0, min(1.0, rh * math.sin(math.radians(delta)) / rs))))
    return delta * rh / rs
def ratio(kind, theta):
    """d(surface)/d(servo) at servo angle theta [deg]"""
    rs, rh = LINK[kind]
    if KIN[kind] == 'parallel_arm':
        d = math.radians(surf_from_servo(kind, theta)); return rs * math.cos(math.radians(theta)) / (rh * math.cos(d))
    return rs / rh
# ---------------- surfaces [CAD geom40.py semi-scale wing, tail, fin] ----------------
def surfaces():
    G = json.load(open(f'{HERE}/../outputs/cad_geometry.json')); mm = 1e-3
    TE = G['TE_CHORD'] * mm; y0, yb, ye = G['FLAP_Y'][0] * mm, G['FLAP_Y'][1] * mm, G['SEMI'] * mm
    T = G['TAIL']; F = G['FIN']
    S_t = T['b'] * mm * (T['cr'] + T['ct']) * mm / 2; S_f = F['h'] * mm * (F['c_root'] + F['c_top']) * mm / 2
    return dict(
        aileron=dict(span=ye - yb, chord=TE, area=TE * (ye - yb), n=2, y=(yb, ye), tag='[CAD] 2 x 0.246 m, c 0.03795 m'),
        flap=dict(span=yb - y0, chord=TE, area=TE * (yb - y0), n=2, y=(y0, yb), tag='[CAD] 2 x 0.12525 m, c 0.03795 m'),
        elevator=dict(span=T['b'] * mm, chord=0.3 * 0.5 * (T['cr'] + T['ct']) * mm, area=0.3 * S_t, n=1, E=0.3, tag='[CAD] 0.3 x S_t (%.5f m2), hinge x/c 0.70' % S_t),
        rudder=dict(span=F['h'] * mm, chord=0.3 * 0.5 * (F['c_root'] + F['c_top']) * mm, area=0.3 * S_f, n=1, E=0.3, tag='[CAD] 0.3 x S_fin (%.5f m2), hinge x/c 0.70' % S_f),
        S_t=S_t, S_fin=S_f)
_cj = os.path.join(HERE, 'servo_consts.json')
if os.path.exists(_cj):                        # self-contained mode (minis / model_geom): constants frozen from the CAD by make_servo_consts
    _C = json.load(open(_cj)); SURF = dict(_C['SURF']); SURF['S_t'] = _C['S_t']; SURF['S_fin'] = _C['S_fin']
else:
    _C = None; SURF = surfaces()
# ---------------- hinge moment ----------------
def _ch(E):
    from wing import hinge_coeffs
    return hinge_coeffs(E)
CH = {}                                     # (Ch_alpha, Ch_delta) per rad
def ch_coeffs(kind):
    """thin-airfoil (Glauert) 2-D values = conservative upper bound [DER]; DYAD = -0.2/-0.55 [ASSUMED]"""
    if kind not in CH and _C is not None: CH[kind] = tuple(_C['CH'][kind])
    if kind not in CH:
        E = SURF[kind].get('E', None) or (SURF[kind]['chord'] / 0.2)    # ail/flap: E ~ TE/c(y) mean over span, evaluated in wing.py
        if kind in ('aileron', 'flap'):
            import wing; yy = np.linspace(*SURF[kind]['y'], 41); E = float(np.mean(wing.TE / wing.c(yy)))
        CH[kind] = _ch(E)
    return CH[kind]
CH_DYAD = (-0.2, -0.55)
def hinge_moment(kind, q, delta_deg, alpha_deg, ch='thin'):
    """hinge moment [N m] of ONE surface (both elevator halves / one aileron / one flap)"""
    s = SURF[kind]; ca, cd = ch_coeffs(kind) if ch == 'thin' else CH_DYAD
    area = s['area']                      # aileron/flap: PER SIDE; elevator: both halves (one servo); rudder: whole
    return q * area * s['chord'] * (ca * math.radians(alpha_deg) + cd * math.radians(delta_deg))
# ---------------- channel: servo angle <-> surface, servo torque from hinge load ----------------
class Channel:
    def __init__(self, kind, da_full=25.0, de_full=25.0, dr_full=25.0, ch='thin', vs=5.0):
        self.kind = kind; self.ch = ch; self.spec = servo_spec(vs); self.vs = vs
        self.full_servo = {'aileron': abs(servo_for_da(da_full)), 'elevator': servo_from_surf('elevator', de_full), 'rudder': servo_from_surf('rudder', dr_full), 'flap': 40.0 / R_FLAP}[kind]      # flap: 40 deg surface (load case) / ratio
        self.theta = 0.0; self.buf = []; self.cmd_hold = 0.0; self.t_next = 0.0; self.t = 0.0
    def surf(self, theta):
        """surface deflection(s) [deg, TE-down +]; aileron returns (left, right)"""
        if self.kind == 'aileron': return ail_surfaces(theta)
        return surf_from_servo(self.kind, theta) if self.kind in LINK else theta
    def effective(self, theta):
        """effective control deflection used by the aero model, deg; sign: aileron + = roll right; elevator/rudder/flap as the surface"""
        if self.kind == 'aileron': return ail_eff(theta)
        return self.surf(theta)
    def target(self, u):
        """servo angle for a normalised command u in [-1,1] (aileron: u>0 roll right -> servo negative)"""
        if self.kind == 'aileron': return -u * self.full_servo
        return u * self.full_servo * (1.0 if self.kind != 'elevator' else 1.0)
    def load_torque(self, theta, q, alpha_deg):
        """servo-side torque [N m] resisting motion away from neutral (T = sum H_i d(delta_i)/d(theta))"""
        e = 0.05
        if self.kind == 'aileron':
            l0, r0 = ail_surfaces(theta - e); l1, r1 = ail_surfaces(theta + e); dl, dr = (l1 - l0) / (2 * e), (r1 - r0) / (2 * e)
            l, r = ail_surfaces(theta)
            Hl = hinge_moment('aileron', q, l, alpha_deg, self.ch); Hr = hinge_moment('aileron', q, r, alpha_deg, self.ch)
            return Hl * dl + Hr * dr        # work done by air on the linkage per servo deg (negative sign convention: restoring if Ch_d<0)
        if self.kind == 'flap':
            h = hinge_moment('flap', q, theta * R_FLAP, alpha_deg, self.ch); return 2 * h * R_FLAP
        d = self.surf(theta)
        h = hinge_moment(self.kind, q, d, alpha_deg, self.ch)   # elevator: area already = both halves (one servo, shared spine)
        return h * ratio(self.kind, theta)
    def step(self, u, dt, q=0.0, alpha_deg=5.0):
        """advance dt; u = commanded normalised position (continuous time, sampled at 50 Hz here). returns servo angle"""
        self.t += dt
        if self.t >= self.t_next:
            self.cmd_hold = u; self.t_next += 1.0 / F_CMD
            self.buf.append((self.t + LATENCY, self.cmd_hold))
        while self.buf and self.buf[0][0] <= self.t: self.eff_cmd = self.buf.pop(0)[1]
        tgt = self.target(getattr(self, 'eff_cmd', 0.0)); e = tgt - self.theta
        if abs(e) < 0.5 * DEADBAND_DEG: return self.theta
        w = max(-self.spec['w_nl'], min(self.spec['w_nl'], KP * e))
        T = self.load_torque(self.theta, q, alpha_deg) * math.copysign(1.0, self.theta if self.theta != 0 else 1.0)   # >0 when load resists |theta| growth if Ch_d<0 -> sign handled below
        # restoring load: hinge moment sign is opposite to deflection (Ch_d<0): T_load_on_servo opposes motion away from neutral
        T_res = abs(self.load_torque(self.theta, q, alpha_deg))
        away = (self.theta * w) > 0
        if away:
            avail = self.spec['w_nl'] * max(0.0, 1.0 - T_res / self.spec['stall_Nm'])
            w = math.copysign(min(abs(w), avail), w)
        self.theta += w * dt
        return self.theta
# ---------------- achievable deflection / rate ----------------
def achievable(kind, V, ch='thin', alpha_deg=6.0, vs=5.0, full=None):
    """largest servo-angle (-> surface) where load torque reaches stall, capped by the travel needed; and rate at 50 % / full load"""
    q = 0.5 * RHO * V * V; sp = servo_spec(vs); ch_ = Channel(kind, ch=ch, vs=vs)
    full_servo = ch_.full_servo if full is None else full
    ths = np.linspace(0, full_servo * 1.5, 1501); T = np.array([abs(ch_.load_torque(t if kind != 'aileron' else -t, q, alpha_deg)) for t in ths])
    over = np.where(T >= sp['stall_Nm'])[0]; th_max = ths[over[0]] if len(over) else ths[-1]
    th_use = min(th_max, full_servo)
    T_full = abs(ch_.load_torque(-th_use if kind == 'aileron' else th_use, q, alpha_deg))
    rate_servo = sp['w_nl'] * max(0.0, 1 - T_full / sp['stall_Nm'])
    if kind == 'aileron':
        eff = abs(ail_eff(-th_use)); rate_eff = rate_servo * abs(ail_eff(-th_use) - ail_eff(-max(th_use - 1.0, 0))) / 1.0 if th_use > 1 else rate_servo * 0.75
    elif kind == 'flap': eff = th_use * R_FLAP; rate_eff = rate_servo * R_FLAP
    else: eff = surf_from_servo(kind, th_use); rate_eff = rate_servo * ratio(kind, th_use)
    need = {'aileron': 25.0, 'elevator': 25.0, 'rudder': 25.0, 'flap': 30.0}[kind]
    return dict(kind=kind, V=V, ch=ch, torque_full_Nm=T_full, stall_Nm=sp['stall_Nm'], SF=sp['stall_Nm'] / max(T_full, 1e-9), servo_full_deg=full_servo, servo_reach_deg=th_use,
                surf_reach_deg=eff, surf_need_deg=need, rate_full_load_dps=rate_eff, rate_noload_dps=sp['w_nl'] * (r_of(kind) if kind in ('elevator', 'rudder', 'flap') else (0.78 if kind == 'aileron' else 1.0)))
if __name__ == '__main__':
    print('servo 5.0 V:', servo_spec(5.0), '4.8 V:', SPEC_MIN)
    for k in ('aileron', 'flap', 'elevator', 'rudder'): print(k, {a: (round(b, 5) if isinstance(b, float) else b) for a, b in SURF[k].items()})
    print('Ch thin-airfoil:', {k: tuple(round(x, 3) for x in ch_coeffs(k)) for k in ('aileron', 'flap', 'elevator', 'rudder')})
    print('servo travel for 25 deg mean aileron:', servo_for_da(25.0))
    for V in (13, 16):
        for k in ('aileron', 'flap', 'elevator', 'rudder'):
            for ch in ('thin', 'dyad'):
                a = achievable(k, V, ch); print(V, k, ch, 'SF %.1f' % a['SF'], 'T %.4f' % a['torque_full_Nm'], 'reach %.1f of %.0f deg' % (a['surf_reach_deg'], a['surf_need_deg']), 'rate %.0f dps (noload %.0f)' % (a['rate_full_load_dps'], a['rate_noload_dps']))
