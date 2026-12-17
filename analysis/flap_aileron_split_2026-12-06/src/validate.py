"""Validation: trim at 85 mm and linear modes (short period, Dutch roll, roll, spiral) with the OLD lumped vs NEW geometry-derived derivative set.
Same inertia (Dyad v5), same OpenFOAM CL/Cm tables, 12.5 m/s, h = 85 mm (h/c = 0.35), body-axis small-perturbation, ground-effect roll spring included."""
import json, math, numpy as np, sys, csv
sys.argv = ['x']
M = 'FLAP_DIR'
H = '<repo>/analysis/flap_aileron_split_2026-12-06'
src = open('<repo>/flight_sw/turn_scenarios_2026-12-06/model/snoopy_physics.py').read(); src = src[:src.index('# ---------------- state')]
g = {'__file__': '<repo>/flight_sw/turn_scenarios_2026-12-06/model/snoopy_physics.py', '__name__': 'phys'}; exec(compile(src, 'p', 'exec'), g)
coeffs, kge = g['coeffs'], g['kge']
m, S, MAC, b, rho = g['m'], g['S'], g['MAC'], g['b'], g['rho']; Ixx, Iyy, Izz, Ixz = 0.0633, 0.1842, 0.2199, 0.0289
V = 12.5; hc = 0.35; q = 0.5 * rho * V * V; W = m * 9.81; CL0 = W / (q * S)
GD = json.load(open(f'{H}/outputs/geom_derivs.json'))
def interp(name, hcv=hc):
    ks = ['0.2', '0.3', '0.35', '0.5', '1.0', 'free']; hg = [0.2, 0.3, 0.35, 0.5, 1.0, 2.5]
    return float(np.interp(hcv, hg, [GD['table'][k]['D'].get(name, 0.0) for k in ks]))
OLD = dict(CL_de=0.62, Cm_de=-1.76, Cl_da=0.20, Cn_da=-0.012, Cn_dr=0.062, CY_dr=-0.08, Cl_dr=0.004, Cm_q=-20.0, Cl_p=-0.45, Cn_r=-0.12, Cl_r=0.10, Cn_p=-0.03, CY_b=-0.61, Cn_b=0.124, Cl_b=-0.05, CY_p=0, CY_r=0)
NEW = {k: interp(k) for k in OLD}
for k in ('Cl_da', 'Cn_da'): NEW[k] = GD['splits']['S274']['0.35'][k]
# roll spring dCl/dphi at CL0
def spring_old(h_w=hc * MAC):
    e = 1e-3; f = lambda phi: CL0 * 0.21 * (lambda hl, hr: (kge(max(hl, .02) / MAC) - kge(max(hr, .02) / MAC)) / (0.5 * (kge(max(hl, .02) / MAC) + kge(max(hr, .02) / MAC))))(h_w + math.sin(phi) * 0.22 * b, h_w - math.sin(phi) * 0.22 * b)
    return (f(e) - f(-e)) / (2 * e)
SPR = {'old': (spring_old(), 0.0), 'new': (interp('roll_spring') * CL0 / GD['table']['0.35']['D']['CL_trim_vlm'], interp('roll_spring_dCn') * CL0 / GD['table']['0.35']['D']['CL_trim_vlm'])}
# trim (alpha, elevator): CL0 = c0 + c1 a + CL_de de ; 0 = c2 + c3 a + Cm_de de   (OF tables at h/c)
c = coeffs(hc)
def trim(D):
    A = np.array([[c[1], D['CL_de']], [c[3], D['Cm_de']]]); a, de = np.linalg.solve(A, [CL0 - c[0], -c[2]]); return a, de
def longi(D):
    a0, de0 = trim(D)
    CLa, Cma = c[1], c[3]; ph = MAC / (2 * V)
    # states alpha, q   (V const)
    A = np.array([[-q * S * CLa / (m * V), 1.0], [q * S * MAC * Cma / Iyy, q * S * MAC * D['Cm_q'] * ph / Iyy]])
    ev = np.linalg.eigvals(A); wn = math.sqrt(abs(np.linalg.det(A))); z = -np.trace(A) / (2 * wn)
    Bv = np.array([-q * S * D['CL_de'] / (m * V), q * S * MAC * D['Cm_de'] / Iyy])
    # static margin from table slope: Cma/CLa (about CG)
    return dict(alpha_trim_deg=math.degrees(a0), elev_trim_deg=math.degrees(-de0) * -1 if False else math.degrees(de0), wn_sp=wn, zeta_sp=z, SM=-Cma / CLa, q_per_elev_dps_per_deg=(math.degrees(Bv[1]) / math.degrees(1)))
def lat(D, spring):
    a0 = math.radians(5.0); ph = b / (2 * V)
    Ks, Kn = spring
    # states beta, p, r, phi
    Yb, Yp, Yr = q * S * D['CY_b'] / (m * V), q * S * D['CY_p'] * ph / (m * V), q * S * D['CY_r'] * ph / (m * V)
    L = np.array([D['Cl_b'], D['Cl_p'] * ph, D['Cl_r'] * ph, Ks]) * q * S * b
    N = np.array([D['Cn_b'], D['Cn_p'] * ph, D['Cn_r'] * ph, Kn]) * q * S * b
    Imat = np.array([[Ixx, -Ixz], [-Ixz, Izz]]); Ii = np.linalg.inv(Imat)
    A = np.zeros((4, 4))
    A[0] = [Yb, Yp + math.sin(a0), Yr - math.cos(a0), 9.81 / V]
    pr = Ii @ np.vstack([L, N])      # rows p-dot, r-dot ; columns beta p r phi
    A[1] = pr[0]; A[2] = pr[1]; A[3] = [0, 1, math.tan(a0), 0]
    ev = np.linalg.eigvals(A)
    out = {'eig': ev}
    cx = [e for e in ev if abs(e.imag) > 1e-6]
    if cx:
        e = max(cx, key=lambda z: z.imag); out['wn_dr'] = abs(e); out['zeta_dr'] = -e.real / abs(e); out['dr_real'] = e.real
    re = sorted([e.real for e in ev if abs(e.imag) <= 1e-6])
    out['real_roots'] = re
    return out
rows = []
for nm, D in (('old', OLD), ('new', NEW)):
    L_ = longi(D); La = lat(D, SPR[nm]); rows.append((nm, L_, La))
    print(nm, {k: round(v, 3) for k, v in L_.items()})
    print('   lateral eig:', np.round(La['eig'], 3), ' DR wn %.2f z %.2f' % (La.get('wn_dr', float('nan')), La.get('zeta_dr', float('nan'))), 'spring', np.round(SPR[nm], 4))
json.dump({nm: dict(long=L_, lat={k: (v.tolist() if hasattr(v, 'tolist') else v) if k != 'eig' else [[e.real, e.imag] for e in v] for k, v in La.items()}) for nm, L_, La in rows}, open(f'{H}/outputs/validation_modes.json', 'w'), indent=1, default=float)
print('CL0 %.3f  c(hc)=' % CL0, np.round(c, 3))
print('--- Cn_beta sweep (new set, spring on), 12.5 m/s, 85 mm ---')
sw = {}
for cn in (-0.052, -0.0067, 0.026, 0.060, 0.124):
    D = dict(NEW); D['Cn_b'] = cn; La = lat(D, SPR['new']); ev = La['eig']
    w_ps = q * S * b * cn / Izz
    print('Cn_b %+.3f  eig %s  max Re %+.2f 1/s  weathercock w^2 = %+.2f' % (cn, np.round(ev, 2), max(e.real for e in ev), w_ps))
    sw[str(cn)] = dict(eig=[[e.real, e.imag] for e in ev], w2=w_ps)
json.dump(sw, open(f'{H}/outputs/validation_cnb_sweep.json', 'w'), indent=1)
# yaw-rate response to rudder (static): steady sideslip per rudder
for nm, D in (('old', OLD), ('new', NEW)):
    # steady turn-free: beta_ss = -Cn_dr/Cn_b * dr (spring/roll neglected)
    print(nm, 'rudder -> beta_ss per deg dr: %.3f deg (Cn_dr/Cn_b), sideforce %.4f/rad' % (-math.degrees(D['Cn_dr'] / D['Cn_b'] * math.radians(1)), D['CY_dr']))
