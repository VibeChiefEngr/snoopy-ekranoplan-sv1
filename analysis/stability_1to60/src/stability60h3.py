"""Project Snoopy Rev A HYBRID (1:60) [copy of stability60.py with the hybrid mass roll-up] - longitudinal static stability, out of ground effect and in ground effect (Irodov).
Aero data: Rev - GE-VLM sweep (wing + A-90 tail, +/- float endplates), COPIED read-only to data/. The VLM is inviscid and
fully non-dimensional (h = lowest-TE clearance / MAC, x in MAC fractions), and the Rev A outer mould line is the Rev - OML
x 0.5 (same planform, same tail span/arm/height ratios), so the coefficients transfer exactly; only Re (167k vs 335k) differs.
Corrections added here (not in the VLM): hull + nacelle destabilising shift (Perkins & Hage / Munk), Rev A mass, CG height,
thrust line, cruise CL.  Mass/CG come from cad/snoopy_1to60/reports/*_mass_cg.json (CAD roll-up)."""
import json, os, sys, math
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
CAD = os.path.join(ROOT, '..', '..', 'cad', 'snoopy_1to60')
sys.path.insert(0, os.path.join(CAD, 'src'))
import geom60 as G
G.TAG = 'snoopy_1to60_revA_hybrid_h3'   # Rev A hybrid (printed hull + EPP foam surfaces); same OML -> same aero
D = json.load(open(os.path.join(ROOT, 'data', 'sweep_rev2_COPY_readonly.json')))
MC = json.load(open(os.path.join(CAD, 'reports', f'{G.TAG}_mass_cg.json')))
MAC, XLE = G.MAC, G.X_MAC_LE
RHO, g = 1.225, 9.81
S = 0.5 * (G.CR + G.CT) * G.SPAN / 1e6                     # m2
TAU, IT0, ELE_MAX = 0.5, -2.0, 15.0                        # elevator effectiveness, VLM baseline tail incidence, +/- deflection
CX0 = 0.050                                                # parasite CD at Re 1.7e5 (A: Rev - 0.043 at 3.4e5, +15 % low-Re)
V_CR = 15.3                                                # cruise m/s (scale study)
RES = 0.10                                                 # aft reserve to the centre of pitch (MAC) - same as Rev -
out = dict(source='Rev - GE-VLM sweep (copied) + Rev A corrections', MAC_mm=MAC, X_MAC_LE_mm=XLE, S_m2=S)

# ---------------- tail volume ----------------
Tl = G.TAIL; bt, crt, ctt = Tl['b'], Tl['cr'], Tl['ct']; St = 0.5 * (crt + ctt) * bt / 1e6
lam = ctt / crt; mact = 2 / 3 * crt * (1 + lam + lam * lam) / (1 + lam); ymact = bt / 6 * (1 + 2 * lam) / (1 + lam)
x_qc_t = Tl['x_le'] + math.tan(math.radians(Tl['sweep'])) * ymact + 0.25 * mact
x_qc_w = XLE + 0.25 * MAC
lt = (x_qc_t - x_qc_w) / 1000
VH = St * lt / (S * MAC / 1000)
Fn = G.FIN; Sv = 0.5 * (Fn['c_root'] + Fn['c_top']) * Fn['h'] / 1e6
lv = ((Fn['x_le_root'] + Fn['x_le_top']) / 2 + 0.25 * (Fn['c_root'] + Fn['c_top']) / 2 - x_qc_w) / 1000
VV = Sv * lv / (S * G.SPAN / 1000)
out['tail'] = dict(S_t_m2=St, mac_t_mm=mact, l_t_mm=lt * 1000, V_H=VH, z_t_over_MAC=Tl['z'] / MAC, S_t_over_S=St / S,
                   S_v_m2=Sv, l_v_mm=lv * 1000, V_V=VV,
                   note='A-90 tail is very large: V_H typical 0.35-0.6 for conventional models; ekranoplans need ~1+ for height stability')
# ---------------- classical free-air NP cross-check (wing+tail, then hull) ----------------
AR = (G.SPAN / 1000) ** 2 / S; L_half = math.atan(G.TAN_LE - 2 * (G.CR - G.CT) / 1000 / (G.SPAN / 1000) * 0.5 * 1000 / 1000)
def a_lift(A, Lhalf):           # DATCOM / Helmbold-Polhamus, per rad
    return 2 * math.pi * A / (2 + math.sqrt(4 + A * A * (1 + math.tan(Lhalf) ** 2)))
Lh_w = math.atan(G.TAN_LE - (G.CR - G.CT) / (G.SPAN / 2))
ARt = (bt / 1000) ** 2 / St; Lh_t = math.atan(math.tan(math.radians(Tl['sweep'])) - (crt - ctt) / (bt / 2))
aw, at = a_lift(AR, Lh_w), a_lift(ARt, Lh_t)
# downwash at a high T-tail: DATCOM-style  de/da = 4.44 [K_A K_lam K_h sqrt(cos L_qc)]^1.19
KA = 1 / AR - 1 / (1 + AR ** 1.7); taper = G.CT / G.CR; Kl = (10 - 3 * taper) / 7
hH = (Tl['z'] - 0.0) / G.SPAN; Kh = (1 - hH) / (2 * lt * 1000 / G.SPAN) ** (1 / 3)
Lqc = math.atan(G.TAN_LE - 0.25 * (G.CR - G.CT) / (G.SPAN / 2))
dEda = 4.44 * (KA * Kl * Kh * math.sqrt(math.cos(Lqc))) ** 1.19
eta = 0.95
xac_w = 0.25                                                                # MAC fraction (subsonic swept, A)
xnp_wt = (xac_w + eta * VH * (at / aw) * (1 - dEda) * (1 + 0)) / (1 + eta * (St / S) * (at / aw) * (1 - dEda))
# hull (Perkins & Hage): dCm/dCL = K_f w^2 L / (S c a_w[per deg]);  K_f from root-quarter-chord at ~36 % of hull length
wf, Lf = 2 * G.hull_params(400.0)[0] / 1000, G.HULL_LEN / 1000
xr = (G.X_WLE + 0.25 * G.CR) / G.HULL_LEN; Kf = 0.0045 + 0.012 * xr        # fit to the P&H chart (A, +/-30 %)
dx_hull = Kf * wf ** 2 * Lf / (S * MAC / 1000 * aw * math.pi / 180)
# tail nacelle on the pylon: small body well aft -> stabilising-neutral; ignored (A)
out['classical_free_air'] = dict(AR_w=AR, AR_t=ARt, a_w_per_rad=aw, a_t_per_rad=at, deps_dalpha=dEda, eta_t=eta,
                                 x_np_wing_tail_mac=xnp_wt, hull_shift_mac=-dx_hull, x_np_mac=xnp_wt - dx_hull, K_f=Kf)
# ---------------- VLM derivatives ----------------
def der(cfg, h, th):
    return next(r for r in D if r['kind'] == 'deriv' and r['cfg'] == cfg and abs(r['h'] - h) < 1e-9 and r['theta'] == th and not r['free'])
hs = sorted({r['h'] for r in D if r['kind'] == 'deriv' and not r['free']})
free = {r['cfg']: r['X_th'] for r in D if r['kind'] == 'deriv' and r['free']}
tab = []
for cfg in ('W+T', 'W+EP0.025+T'):
    for h in hs:
        try:
            a, b = der(cfg, h, 4.0), der(cfg, h, 6.0)
        except StopIteration:
            continue
        tab.append(dict(cfg=cfg, h=h, h_mm=h * MAC, X_th4=a['X_th'] - dx_hull, X_h4=a['X_h'], X_th6=b['X_th'] - dx_hull, X_h6=b['X_h']))
out['vlm_free_air_X_np_mac'] = {k: v - dx_hull for k, v in free.items()}
op = [t for t in tab if 0.10 <= t['h'] <= 0.20]          # operating band: TE clearance 16-33 mm (GE height 24.5 mm)
wide = [t for t in tab if 0.04 <= t['h'] <= 0.30]
X_th_min = min(min(t['X_th4'], t['X_th6']) for t in wide)
X_h_op = (min(min(t['X_h4'], t['X_h6']) for t in op), max(max(t['X_h4'], t['X_h6']) for t in op))
X_h_max = max(max(t['X_h4'], t['X_h6']) for t in wide)
SSM_min = min(min(t['X_th4'] - t['X_h4'], t['X_th6'] - t['X_h6']) for t in wide)
X_np_free = min(out['vlm_free_air_X_np_mac'].values())
out.update(X_theta_min_GE=X_th_min, X_h_op_range=X_h_op, X_h_max=X_h_max, SSM_min=SSM_min, X_np_free_min=X_np_free)
# ---------------- trim (fit CL, Cm(theta, i_t) per h; same method as Rev -) ----------------
def fit(h):
    P = [r for r in D if r['kind'] == 'polar' and r['cfg'] == 'W+T' and abs(r['h'] - h) < 1e-9]
    A = np.array([[1, r['theta'], r['tail_inc'], r['theta'] ** 2] for r in P])
    return np.linalg.lstsq(A, np.array([r['CL'] for r in P]), rcond=None)[0], np.linalg.lstsq(A, np.array([r['Cm'] for r in P]), rcond=None)[0]
def trim(h, xcg, CLreq, dz_thr_m):
    (c0, c1, c2, c3), (m0, m1, m2, m3) = fit(h)
    pol = next(r for r in D if r['kind'] == 'polar' and r['cfg'] == 'W+T' and abs(r['h'] - h) < 1e-9 and r['theta'] == 6.0 and r['tail_inc'] == -2.0)
    dcm = -(CX0 + pol['CDi']) * dz_thr_m / (MAC / 1000)
    xcg_eff = xcg + dx_hull          # hull moment: equivalent to the CG sitting dx further aft relative to the VLM centres
    th, it = 4.0, -2.0
    for _ in range(50):
        f1 = c0 + c1 * th + c2 * it + c3 * th ** 2 - CLreq
        f2 = m0 + m1 * th + m2 * it + m3 * th ** 2 + CLreq * xcg_eff + dcm
        J = np.array([[c1 + 2 * c3 * th, c2], [m1 + 2 * m3 * th, m2]]); d = np.linalg.solve(J, [-f1, -f2]); th += d[0]; it += d[1]
    return th, it
def cg_for_it(h, target, CLreq, dz):
    lo, hi = -0.2, 1.5
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if trim(h, mid, CLreq, dz)[1] < target: lo = mid
        else: hi = mid
    return mid
res = {}
for cfg in ('crawl', 'run'):
    C = MC['configs'][cfg]; m = C['mass_g'] / 1000; xcg = C['cg_mac']; zc = C['cg_mm'][2]
    dz = (G.NAC['axis_z'] - zc) / 1000
    r = dict(mass_g=C['mass_g'], x_cg_mm=C['cg_mm'][0], z_cg_mm=zc, x_cg_mac=xcg, thrust_line_above_cg_mm=dz * 1000)
    for V in (V_CR, 17.0):
        CL = m * g / (0.5 * RHO * V * V * S)
        th, it = trim(0.15, xcg, CL, dz)
        r[f'trim_V{V:g}'] = dict(CL=CL, theta_deg=th, tail_inc_deg=it, elevator_surface_deg=(it - G.TAIL_INC) / TAU,
                                 elev_ok=abs((it - G.TAIL_INC) / TAU) <= 0.5 * ELE_MAX)
    CL = m * g / (0.5 * RHO * V_CR ** 2 * S)
    spare = 0.5 * ELE_MAX * TAU          # keep 50 % elevator for control
    fwd = cg_for_it(0.15, G.TAIL_INC - spare, CL, dz); aft_trim = cg_for_it(0.15, G.TAIL_INC + spare, CL, dz)
    aft = min(X_th_min - RES, aft_trim, X_np_free - 0.10)
    r.update(SM_free_air=X_np_free - xcg, SM_free_air_classical=out['classical_free_air']['x_np_mac'] - xcg,
             margin_to_X_theta_GE=X_th_min - xcg, cg_minus_X_h_op=(xcg - X_h_op[0], xcg - X_h_op[1]),
             irodov_SSM_ok=bool(SSM_min > 0), cg_ahead_of_X_theta=bool(xcg < X_th_min),
             allow_fwd_mac=fwd, allow_aft_mac=aft, allow_fwd_mm=XLE + fwd * MAC, allow_aft_mm=XLE + aft * MAC,
             in_range=bool(fwd <= xcg <= aft))
    res[cfg] = r
out['configs'] = res
out['recommended_cg'] = dict(target_mac=(max(X_h_op[0], res['crawl']['allow_fwd_mac'] + 0.03), X_h_op[1]),
                             target_mm=(XLE + max(X_h_op[0], res['crawl']['allow_fwd_mac'] + 0.03) * MAC, XLE + X_h_op[1] * MAC),
                             rule='CG at or just behind the centre of height X_h (Irodov/Staufenbiel: minimum trim change with height), '
                                  'forward of X_theta by >= 0.10 MAC, inside elevator trim authority')
out['derivs'] = tab
# ---------------- performance, scaled from the scale-study 1:60 row (824.1 g, same airframe, same 3S1500, same propulsion) ----------------
import csv as _csv
row = next(r for r in _csv.DictReader(open(os.path.join(ROOT, '..', 'scale-study', 'results', 'scale_sweep.csv'))) if r['scale'] == '60')
m0 = float(row['mass_g']); perf = {}
CAP_RATIO = 1000.0 / 1500.0                      # h2: 3S 1000 mAh instead of 3S 1500 mAh (scale-study row)
IR_OLD, IR_NEW = 0.020, 0.030                    # pack internal resistance, ohm (A: 3S1500 100C vs 3S1000 100C class; verify by measurement)
VBL = float(row['bus_V_loaded'])
sag = lambda I: ((VBL - (IR_NEW - IR_OLD) * I) / VBL) ** 2      # EDF/prop thrust ~ V^2 (A) at the same throttle
f_base, f_full, f_tail = sag(float(row['PAR50_Ipk'])), sag(41.7), sag(float(row['tail_I_static']))
for cfg in ('crawl', 'run'):
    m_ = MC['configs'][cfg]['mass_g']; k = m_ / m0
    perf[cfg] = dict(mass_g=m_, wing_loading_g_dm2=m_ / (S * 100), Vs_free_ms=float(row['Vs_free']) * k ** 0.5, Vs_ge_ms=float(row['Vs_ge']) * k ** 0.5,
                     Vs_flap35_ms=float(row['Vs_flap']) * k ** 0.5, V_cruise_rec_ms=float(row['V_cruise']) * k ** 0.5,
                     T_static_N=float(row['T_static']) * f_full, TW_full=float(row['T_static']) * f_full / (m_ / 1000 * g), TW_tail_only=float(row['T_tail_static']) * f_tail / (m_ / 1000 * g),
                     TW_baseline_fan50=float(row['TW_base']) * f_base / k, P_cruise_W=float(row['P_cruise_W']) * k ** 1.5, endurance_min=float(row['endur_min']) / k ** 1.5 * CAP_RATIO,
                     hump_margin_tail_only=float(row['hump_tail_only']) * f_tail / k, target_band_g=(720, 800), target_wl_band_g_dm2=(85, 95),
                     thrust_sag_factors=dict(base=f_base, full=f_full, tail=f_tail))
out['performance'] = dict(source='scaled from analysis/scale-study/results/scale_sweep.csv 1:60 row: Vs ~ m^0.5, P ~ m^1.5, endurance ~ m^-1.5 x (1000/1500 capacity), T x (V_sag/V)^2 for the weaker 3S1000 (IR 30 vs 20 mOhm, A)', **perf)
json.dump(out, open(os.path.join(ROOT, 'results', 'stability_revA_hybrid_h3.json'), 'w'), indent=1, default=float)
P = lambda x: round(float(x), 3)
print(json.dumps({k: v for k, v in out.items() if k != 'derivs'}, indent=1, default=P))
# ---------------- plots ----------------
fig, ax = plt.subplots(1, 2, figsize=(14, 5.4))
for cfg, ls in (('W+T', '-'), ('W+EP0.025+T', '--')):
    T = [t for t in tab if t['cfg'] == cfg]; hmm = [t['h_mm'] for t in T]
    ax[0].plot(hmm, [XLE + t['X_th4'] * MAC for t in T], 'r' + ls, label=f'X_θ centre of pitch ({"floats as endplates" if "EP" in cfg else "wing+tail"})')
    ax[0].plot(hmm, [XLE + t['X_h4'] * MAC for t in T], 'b' + ls, label=f'X_h centre of height ({"floats" if "EP" in cfg else "wing+tail"})')
for k, c in (('crawl', 'k'),):
    ax[0].axhline(res[k]['x_cg_mm'], color=c, lw=2, label=f'CG crawl {res[k]["x_cg_mm"]:.1f} mm ({res[k]["x_cg_mac"] * 100:.1f} % MAC)')
ax[0].axhspan(res['crawl']['allow_fwd_mm'], res['crawl']['allow_aft_mm'], color='g', alpha=.12, label='allowable CG band')
ax[0].axhline(XLE + X_np_free * MAC, color='m', ls=':', label=f'free-air neutral point {XLE + X_np_free * MAC:.0f} mm')
ax[0].axvspan(0.10 * MAC, 0.20 * MAC, color='orange', alpha=.12, label='operating TE clearance')
ax[0].set_xscale('log'); ax[0].set_xlabel('lowest trailing-edge clearance h [mm]  (1 in = 25.4 mm)'); ax[0].set_ylabel('x from bow tip [mm]')
ax[0].invert_yaxis(); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7, loc='lower right')
ax[0].set_title('Project Snoopy Rev A (1:60): aero centres vs height, α = 4°')
xs = np.linspace(0.30, 0.80, 26); C = res['crawl']; CL = C['mass_g'] / 1000 * g / (0.5 * RHO * V_CR ** 2 * S)
for h, col in ((0.10, 'C0'), (0.15, 'C1'), (0.20, 'C2')):
    ax[1].plot(XLE + xs * MAC, [(trim(h, x, CL, C['thrust_line_above_cg_mm'] / 1000)[1] - G.TAIL_INC) / TAU for x in xs], col, label=f'h = {h * MAC:.0f} mm')
ax[1].axvline(C['x_cg_mm'], color='k', lw=2, label='design CG'); ax[1].axvspan(C['allow_fwd_mm'], C['allow_aft_mm'], color='g', alpha=.12)
ax[1].axhspan(-0.5 * ELE_MAX, 0.5 * ELE_MAX, color='grey', alpha=.1, label='50 % elevator reserve kept')
ax[1].set_xlabel('CG x from bow [mm]'); ax[1].set_ylabel('elevator to trim [deg surface] (+ TE down), tail set at −4°')
ax[1].set_title(f'Trim at {V_CR} m/s ({V_CR * 2.237:.0f} mph), CL {CL:.2f}'); ax[1].grid(alpha=.3); ax[1].legend(fontsize=7)
fig.suptitle('Project Snoopy Rev A hybrid - longitudinal static stability (VLM non-dimensional data from Rev -, hull correction added)')
fig.tight_layout(); fig.savefig(os.path.join(ROOT, 'plots', 'snoopy_1to60_revA_hybrid_h3_stability.png'), dpi=130)
print('plot written')
