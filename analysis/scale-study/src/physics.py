"""Project Snoopy scale study - propulsion, aero, water and hydrostatic models (plain Python/NumPy).
Same physics as analysis/propulsion-sizing/src/lib.jl (APC PER3 tables, Kv/R/I0 motor, momentum-theory contra,
datasheet-anchored EDF), ported so the sweep runs in one script. Validated against the 1:30 Julia results in study.py."""
import os, re, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
RHO = 1.225; NU = 1.5e-5; G = 9.80665; RHO_W = 1000.0   # air 15 C, fresh water

# ------------------------------------------------------------------ APC PER3 tables (all rpm blocks)
_PROPS = {}
def load_prop(code):
    if code in _PROPS: return _PROPS[code]
    txt = open(os.path.join(DATA, f'PER3_{code}.dat')).read().splitlines()
    blocks = {}; rpm = None
    for l in txt:
        m = re.search(r'PROP RPM =\s+(\d+)', l)
        if m: rpm = int(m.group(1)); blocks[rpm] = []; continue
        if rpm is None: continue
        v = l.split()
        if len(v) >= 6:
            try: f = [float(x) for x in v[:5]]
            except ValueError: continue
            if f[3] > 0: blocks[rpm].append((f[1], f[3], f[4]))   # J, Ct, Cp
    rpms = np.array(sorted(k for k in blocks if len(blocks[k]) > 3))
    tab = {r: np.array(blocks[r]) for r in rpms}
    _PROPS[code] = (rpms, tab); return _PROPS[code]

def prop_coeffs(code, J, rpm):
    rpms, tab = load_prop(code)
    rpm = np.clip(rpm, rpms[0], rpms[-1]); i = np.searchsorted(rpms, rpm)
    i = min(max(i, 1), len(rpms) - 1); r0, r1 = rpms[i - 1], rpms[i]; w = (rpm - r0) / (r1 - r0)
    def at(r):
        t = tab[r]
        if J > t[-1, 0]: return 0.0, t[-1, 2]
        return np.interp(J, t[:, 0], t[:, 1]), np.interp(J, t[:, 0], t[:, 2])
    a, b = at(r0), at(r1)
    return (1 - w) * a[0] + w * b[0], (1 - w) * a[1] + w * b[1]

def prop_TQ(code, D, omega, V):
    n = max(omega / (2 * np.pi), 1e-3); J = V / (n * D); Ct, Cp = prop_coeffs(code, J, n * 60)
    T = Ct * RHO * n**2 * D**4; P = Cp * RHO * n**3 * D**5
    return T, P / omega

ETA_ESC = 0.95; DMAX = 0.97   # (B) same as the 1:30 study
def rotor_ss(m, d, Vb, V, Rw):
    Kv = m['Kv'] * 2 * np.pi / 60; R = m['R'] + Rw; Vm = d * Vb; D = m['D_in'] * 0.0254
    f = lambda w: (Vm - w / Kv) / R - m['I0'] - prop_TQ(m['prop'], D, w, V)[1] * Kv
    lo, hi = 1.0, Vm * Kv
    for _ in range(70):
        w = 0.5 * (lo + hi)
        if f(w) > 0: lo = w
        else: hi = w
    w = 0.5 * (lo + hi); T, Q = prop_TQ(m['prop'], D, w, V); I = (Vm - w / Kv) / R
    Pm = Vm * I; Pb = Pm / ETA_ESC
    return dict(T=T, I=I, Pb=Pb, rpm=w * 60 / 2 / np.pi, Pshaft=Q * w)

def contra_ss(m, d, Vb, V, Rw, K=1.0):
    f = rotor_ss(m, d, Vb, V, Rw); A = np.pi * (m['D_in'] * 0.0254)**2 / 4
    vi = (-V + np.sqrt(V**2 + 2 * max(f['T'], 0) / (RHO * A))) / 2
    r = rotor_ss(m, d, Vb, V + K * vi, Rw)
    return dict(T=f['T'] + r['T'], I=f['I'] + r['I'], Imax_rotor=max(f['I'], r['I']), Pb=f['Pb'] + r['Pb'],
                Pshaft=f['Pshaft'] + r['Pshaft'], rpm=f['rpm'])

def contra_full(m, Vb, V, Rw):
    """Full throttle, duty reduced until no rotor exceeds the motor's datasheet burst current (as the 1:30 study)."""
    d = DMAX; s = contra_ss(m, d, Vb, V, Rw)
    if s['Imax_rotor'] <= m['Imax']: s['duty'] = d; return s
    lo, hi = 0.05, DMAX
    for _ in range(40):
        d = 0.5 * (lo + hi); s = contra_ss(m, d, Vb, V, Rw)
        if s['Imax_rotor'] > m['Imax']: hi = d
        else: lo = d
    s = contra_ss(m, lo, Vb, V, Rw); s['duty'] = lo; return s

def contra_for_thrust(m, Treq, Vb, V, Rw):
    lo, hi = 0.02, DMAX
    for _ in range(45):
        d = 0.5 * (lo + hi)
        if contra_ss(m, d, Vb, V, Rw)['T'] < Treq: lo = d
        else: hi = d
    s = contra_ss(m, hi, Vb, V, Rw); s['duty'] = hi; return s

def edf_state(e, Vb, V):
    """Datasheet point scaled T ~ Vb^2, I ~ Vb^2 (fixed fan); ram drag via T = T0 (1 - V/Vj). (A) beyond the datasheet."""
    k = (Vb / e['V_ref'])**2; T0 = e['T_ref_g'] * G / 1000 * k; I = e['I_ref'] * k
    A = np.pi * (e['duct_mm'] / 1000)**2 / 4; Vj = np.sqrt(T0 / (RHO * A))
    return dict(T=T0 * max(0.0, 1 - V / Vj), T0=T0, I=I, Pb=Vb * I, Vj=Vj)

# ------------------------------------------------------------------ aero (calibrated to the 1:30 GE-VLM results)
CLMAX30 = dict(free=1.05, ge=1.15, ge_flap=1.40)   # (B) assumptions of the 1:30 study
CX0_30 = 0.040; RE30 = 15.0 * 0.3272 / NU           # (B) walk C_x0 at 15 m/s
K_GE = 0.0206; K_FREE = 0.0495                      # (B-derived) CDi = k CL^2 fitted to the 1:30 GE-VLM drag (2.35 N GE / 3.03 N free @ 15 m/s)
def clmax(kind, Re): return CLMAX30[kind] * (Re / RE30)**0.10      # (A) mild low-Re loss
def cx0(Re): return CX0_30 * (Re / RE30)**-0.20                     # (A) skin-friction-like Re scaling

# ------------------------------------------------------------------ water (ESTIMATES, same as the 1:30 study)
HUMP_RW = 0.20                                    # (B, A) hump resistance / weight
def hump_speed(scale): return 3.0 * np.sqrt(30.0 / scale)   # (A) Froude-scaled from 3 m/s at 1:30
def water_res(V, Weff, Vh): return max(Weff, 0) * HUMP_RW * (V / Vh) * np.exp(1 - V / Vh)

# ------------------------------------------------------------------ hydrostatics (1:30 CAD table scaled)
_H = np.loadtxt(os.path.join(DATA, 'hull_hydro_1to30.csv'), delimiter=',', skiprows=1)
def disp_volume(zw_mm, scale, S_m2):
    """Displaced volume [m^3] at waterline z (model mm, z=0 = flat wing bottom). Hull+belly pans+floats from the CAD
    sections; for z>0 the sealed wing adds S * z * 0.85 (A: flat bottom, LE/TE taper)."""
    f = 30.0 / scale; z30 = zw_mm / f
    Vh = np.interp(z30, _H[:, 0], _H[:, 1]) * 1e-6 * f**3
    Vw = S_m2 * max(zw_mm, 0) / 1000 * 0.85
    return Vh + Vw
def waterline(mass_kg, scale, S_m2):
    lo, hi = -30.0 * 30 / scale, 40.0
    for _ in range(60):
        z = 0.5 * (lo + hi)
        if disp_volume(z, scale, S_m2) * RHO_W < mass_kg: lo = z
        else: hi = z
    return 0.5 * (lo + hi)
def hull_total_volume(scale): return _H[-1, 1] * 1e-6 * (30.0 / scale)**3
