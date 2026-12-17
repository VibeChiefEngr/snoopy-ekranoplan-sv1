"""Rev 2.1 stability / aero-centre / allowable-CG analysis from results_rev2/sweep_rev2.json (VLM, ground effect).
x in fractions of the wing MAC aft of the MAC LE (MAC 327.2 mm, MAC LE at x = 673.4 mm from the bow)."""
import json, numpy as np, os, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(f'{HERE}/results_rev2/sweep_rev2.json'))
MAC, XLE = 327.2, 673.4
SP = json.load(open(f'{HERE}/../../shared_params.json'))
X_CG = float(sys.argv[1]) if len(sys.argv) > 1 else None     # CG x (mm from bow)
M_G = float(sys.argv[2]) if len(sys.argv) > 2 else 3161.0
U, RHO, S = 15.0, 1.225, 0.33844
CLreq = M_G / 1000 * 9.81 / (0.5 * RHO * U * U * S)
TAU, IT0, ELE_MAX = 0.5, -2.0, 15.0
CX0, DZ_THR = 0.043, 0.415 - 0.114      # parasite drag incl. wand 0.2 N; nacelle axis above the CG [m]
USE_THRUST_MOMENT = int(os.environ.get('THRUST_MOMENT', '1'))
out = dict(CL_req=CLreq, mass_g=M_G)

def der(cfg, h, th=4.0):
    return next(r for r in D if r['kind'] == 'deriv' and r['cfg'] == cfg and abs(r['h'] - h) < 1e-9 and r['theta'] == th and not r['free'])
hs = sorted({r['h'] for r in D if r['kind'] == 'deriv' and not r['free']})
tab = []
for cfg in ('W+T', 'W+EP0.025+T'):
    for h in hs:
        a, b = der(cfg, h, 4.0), der(cfg, h, 6.0)
        tab.append(dict(cfg=cfg, h=h, X_th4=a['X_th'], X_h4=a['X_h'], SSM4=a['SSM'], X_th6=b['X_th'], X_h6=b['X_h'], SSM6=b['SSM']))
out['derivs'] = tab
free = [r for r in D if r['kind'] == 'deriv' and r['free']]
out['free_air_X_th'] = [dict(cfg=r['cfg'], X_th=r['X_th']) for r in free]
# neutral point = centre of pitch X_theta (stick-fixed, constant h); worst case over h 0.04-0.3, theta 4-6, both configs
sel = [t for t in tab if 0.04 <= t['h'] <= 0.3]
sel_op = [t for t in tab if 0.10 <= t['h'] <= 0.20]
xth_min = min(min(t['X_th4'], t['X_th6']) for t in sel); xh_max = max(max(t['X_h4'], t['X_h6']) for t in sel)
ssm_min = min(min(t['SSM4'], t['SSM6']) for t in sel)
RES = 0.10
xh_op = (min(min(t['X_h4'], t['X_h6']) for t in sel_op), max(max(t['X_h4'], t['X_h6']) for t in sel_op))
out.update(X_h_op_range=xh_op, X_theta_op_range=(min(min(t['X_th4'], t['X_th6']) for t in sel_op), max(max(t['X_th4'], t['X_th6']) for t in sel_op)), X_theta_min=xth_min, X_h_max=xh_max, SSM_min=ssm_min, reserve=RES)
# trim: fit CL, Cm linear in (theta, i_t) at each h (W+T polars with tail-incidence cases), cfg W+T only for incidence
def fit(h):
    P = [r for r in D if r['kind'] == 'polar' and r['cfg'] == 'W+T' and abs(r['h'] - h) < 1e-9]
    A = np.array([[1, r['theta'], r['tail_inc'], r['theta'] ** 2] for r in P]); cl = np.array([r['CL'] for r in P]); cm = np.array([r['Cm'] for r in P])
    return np.linalg.lstsq(A, cl, rcond=None)[0], np.linalg.lstsq(A, cm, rcond=None)[0], len(P)
def trim(h, xcg):
    (c0, c1, c2, c3), (m0, m1, m2, m3), _ = fit(h)
    # unknowns th, it with CL = CLreq and Cm + CLreq*xcg = 0 (fixed CL -> use CL eq to eliminate it)
    th = 4.0; it = -2.0
    pol = next(r for r in D if r['kind'] == 'polar' and r['cfg'] == 'W+T' and abs(r['h'] - h) < 1e-9 and r['theta'] == 6.0 and r['tail_inc'] == -2.0)
    cd = CX0 + pol['CDi']; dcm_th = -cd * DZ_THR / MAC * 1000 * USE_THRUST_MOMENT     # thrust = drag, line above the CG -> nose-down
    for _ in range(40):
        f1 = c0 + c1 * th + c2 * it + c3 * th ** 2 - CLreq
        f2 = (m0 + m1 * th + m2 * it + m3 * th ** 2) + CLreq * xcg + dcm_th
        J = np.array([[c1 + 2 * c3 * th, c2], [m1 + 2 * m3 * th, m2]])
        d = np.linalg.solve(J, [-f1, -f2]); th += d[0]; it += d[1]
    return th, it
rows = []
for h in (0.10, 0.15, 0.20):
    for xc in np.arange(0.30, 0.95, 0.05):
        th, it = trim(h, xc)
        rows.append(dict(h=h, x_cg_mac=round(float(xc), 2), x_cg_mm=round(XLE + xc * MAC, 1), theta=round(th, 2), tail_inc=round(it, 2),
                         d_elev_equiv=round(it - IT0, 2), d_elev_surface=round((it - IT0) / TAU, 1)))
out['trim_table'] = rows
# CG limits: forward = max(X_h, trim authority keeping 50 % elevator spare); aft = X_theta_min - reserve
def cg_for_it(h, it_target):
    lo, hi = 0.0, 1.2
    for _ in range(60):
        mid = (lo + hi) / 2
        if trim(h, mid)[1] < it_target: lo = mid
        else: hi = mid
    return mid
spare = 0.5 * ELE_MAX * TAU
cg_fwd_auth = cg_for_it(0.15, IT0 - spare); cg_aft_auth = cg_for_it(0.15, IT0 + spare)
cg_neutral = cg_for_it(0.15, IT0)
out.update(cg_neutral_elev_mac=cg_neutral, cg_fwd_trim_authority_mac=cg_fwd_auth, cg_aft_trim_authority_mac=cg_aft_auth,
           it_for_full_authority=[IT0 - ELE_MAX * TAU, IT0 + ELE_MAX * TAU])
fwd = cg_fwd_auth; aft = min(xth_min - RES, cg_aft_auth)   # X_h is not a limit (Irodov needs x_cg < x_theta and x_h < x_theta)
out.update(allow_fwd_mac=fwd, allow_aft_mac=aft, allow_fwd_mm=XLE + fwd * MAC, allow_aft_mm=XLE + aft * MAC)
if X_CG:
    xc = (X_CG - XLE) / MAC; th, it = trim(0.15, xc)
    out['cg'] = dict(x_mm=X_CG, mac=xc, margin_to_Xtheta_min=xth_min - xc, margin_to_Xh_op_max=xc - xh_op[1], theta=th, tail_inc=it,
                     d_elev_equiv=it - IT0, d_elev_surface=(it - IT0) / TAU, in_range=bool(fwd <= xc <= aft), d_elev_surface_with_tail_at_m4=(it + 4.0) / TAU)
    for h in (0.10, 0.15, 0.20):
        t2 = trim(h, xc); out['cg'][f'trim_h{h}'] = dict(theta=t2[0], tail_inc=t2[1])
json.dump(out, open(f'{HERE}/results_rev2/stability_rev2.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ('derivs', 'trim_table')}, indent=1))
# ---- plots
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for cfg, ls in (('W+T', '-'), ('W+EP0.025+T', '--')):
    T = [t for t in tab if t['cfg'] == cfg]
    ax[0].plot([t['h'] for t in T], [t['X_th4'] for t in T], 'r' + ls, label=f'X_θ (centre of pitch) {cfg}')
    ax[0].plot([t['h'] for t in T], [t['X_h4'] for t in T], 'b' + ls, label=f'X_h (centre of height) {cfg}')
    ax[0].plot([t['h'] for t in T], [t['SSM4'] for t in T], 'g' + ls, label=f'SSM = X_θ−X_h {cfg}')
ax[0].set_xscale('log'); ax[0].set_xlabel('h/MAC (lowest-TE clearance)'); ax[0].set_ylabel('fraction of MAC aft of MAC LE'); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7)
ax[0].set_title('Rev 2 tail (b 0.876, z 362): aero centres, α=4°')
for h, c in ((0.10, 'C0'), (0.15, 'C1'), (0.20, 'C2')):
    R = [r for r in rows if r['h'] == h]
    ax[1].plot([r['x_cg_mac'] for r in R], [r['d_elev_surface'] for r in R], c, label=f'h={h}')
ax[1].axhspan(-ELE_MAX, ELE_MAX, color='k', alpha=.05)
ax[1].axvspan(fwd, aft, color='g', alpha=.15, label='allowable CG')
if X_CG: ax[1].axvline((X_CG - XLE) / MAC, color='m', label='design CG')
ax[1].axvline(xth_min, color='r', ls=':', label='X_θ (min over h, cfg)'); ax[1].axvspan(*xh_op, color='b', alpha=.08, label='X_h (h 0.1-0.2)')
ax[1].set_xlabel('CG, fraction of MAC aft of MAC LE'); ax[1].set_ylabel('elevator for trim, deg surface (tau 0.5; + = TE down)'); ax[1].set_ylim(-25, 25)
ax[1].set_title(f'Elevator needed to trim at CL={CLreq:.2f} (15 m/s, {M_G:.0f} g)'); ax[1].grid(alpha=.3); ax[1].legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{HERE}/plots_rev2/stability_rev2.png', dpi=140)
