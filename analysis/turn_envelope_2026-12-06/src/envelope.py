"""Snoopy v6.6 height + turn envelope. numpy/matplotlib only. Metric units.
Height h = wing flat-bottom height above water at the CG/MAC-1/4 station (OpenFOAM/VLM convention)."""
import os, json, csv, math
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
A = '<repo>/analysis'
g, rho = 9.81, 1.225
# ---------------- geometry / mass (v6.6 CAD + reports) ----------------
GP = json.load(open(f'{A}/openfoam_3d_2026-12-06/geom/geom_params.json'))
S = GP['S_REF'] * 1e-6; MAC = GP['MAC'] * 1e-3; SEMI = GP['SEMI'] * 1e-3; b = 2 * SEMI
m = 1.7758; W = m * g                     # 7x5, 45% MAC (CHANGELOG_v66)
ZCG = 0.0805                              # CG above wing flat bottom (Dyad v5 prompt)
FLT_ZB = -0.02175; FLT_W = 0.0135        # float bottom below wing bottom; float width (CAD params)
Y_TIP = SEMI + 0.0003 + FLT_W             # outer float bottom edge
X_FLT_AFT = 0.768 - 0.6301                # float aft end behind CG
MARGIN = 0.030                            # wave/chop + height-hold error allowance (calm pond)
THETA = math.radians(4.0)                 # pitch attitude allowance (float aft end drops)
def tip_clear(h, phi, theta=THETA):       # lowest float point above water
    return h + ZCG - Y_TIP * np.sin(phi) + (FLT_ZB - ZCG) * np.cos(phi) - X_FLT_AFT * np.sin(theta)
def h_req(phi, margin=MARGIN): return margin - ZCG + Y_TIP * np.sin(phi) - (FLT_ZB - ZCG) * np.cos(phi) + X_FLT_AFT * np.sin(THETA)
def phi_allow(h, margin=MARGIN):
    ph = np.radians(np.linspace(0, 89, 8901)); ok = tip_clear(h, ph) >= margin
    return 0.0 if not ok[0] else ph[np.argmin(ok) - 1] if not ok.all() else ph[-1]
# ---------------- aero (OpenFOAM 3D RANS, all components) ----------------
R = {r['case']: r for r in csv.DictReader(open(f'{A}/openfoam_3d_2026-12-06/data/of_cases.csv'))}
f = lambda c, k: float(R[c][k])
CLa_free = (f('free_a40', 'Cl_all') - f('free_a15', 'Cl_all')) / math.radians(2.5)
CL0f = f('free_a15', 'Cl_all') - CLa_free * math.radians(1.5)
def polar(c1, c2):
    k = (f(c2, 'Cd_all') - f(c1, 'Cd_all')) / (f(c2, 'Cl_all') ** 2 - f(c1, 'Cl_all') ** 2)
    return f(c1, 'Cd_all') - k * f(c1, 'Cl_all') ** 2, k
P = {0.2: polar('h020_a15', 'h020_a40'), 0.3: polar('h030_a15', 'h030_a40'), 0.5: polar('h050_a15', 'h050_a40'), 99: polar('free_a15', 'free_a40')}
KL = {hc: f(f'h0{int(hc*100):02d}_a15', 'Cl_all') / f('free_a15', 'Cl_all') for hc in (0.2, 0.3, 0.5)}
# beyond h/c 0.5: ASSUMED decay of the gain (hyperbolic fit of the 3 RANS points, faded to 0 by ~h/c 4)
HC = np.array([0.2, 0.3, 0.5, 1.0, 2.0, 4.0, 8.0])
dK = lambda hc: 0.1249 / (hc + 0.112)
KLt = np.array([KL[0.2], KL[0.3], KL[0.5], 1 + dK(1) * 0.85, 1 + dK(2) * 0.5, 1 + dK(4) * 0.15, 1.0])
sig = np.array([P[h][1] / P[99][1] for h in (0.2, 0.3, 0.5)] + [0.78, 0.92, 0.98, 1.0])   # induced-drag factor, >0.5 ASSUMED
cd0 = np.array([P[h][0] for h in (0.2, 0.3, 0.5)] + [P[99][0]] * 4)
def gi(arr, h): return np.interp(np.log(np.clip(h / MAC, 0.2, 8.0)), np.log(HC), arr)
Kge = lambda h: gi(KLt, h)
def CD(CLf, h):                            # CLf = free-air CL at the same alpha; CL_actual = Kge*CLf
    CL = Kge(h) * CLf; k = P[99][1] * gi(sig, h)
    return gi(cd0, h) + k * CL ** 2 + 0.15 * max(0.0, CLf - 0.65) ** 2    # extra: separation creep above RANS range (ASSUMED)
CLMAX = 1.2; CLMAX_LO = 1.0                # Dyad v5 [ASSUMED] free-air wing CLmax flaps up; 1.0 = low-Re sensitivity
# ---------------- thrust (Julia takeoff tables, 6x4 contra x1.23 for 7x5, EDF) ----------------
TT = np.array([[float(x) for x in r] for r in list(csv.reader(open(f'{A}/takeoff_planar_2026-12-05/outputs/thrust_vs_airspeed.csv')))[1:]])
Vs_ = np.unique(TT[:, 0]); Th_ = np.unique(TT[:, 1])
def tab(col):
    M = np.zeros((len(Th_), len(Vs_)))
    for r in TT: M[np.searchsorted(Th_, r[1]), np.searchsorted(Vs_, r[0])] = r[col]
    return M
TC, TE = tab(2) * 1.23, tab(4)
def thrust(V, thr, edf=False):
    thr = float(np.clip(thr, 0.25, 1.0))
    col = lambda M: np.interp(thr, Th_, [np.interp(V, Vs_, M[i]) for i in range(len(Th_))])
    return col(TC) + (col(TE) if edf else 0.0)
# ---------------- level-flight numbers ----------------
def level(V, h):
    q = 0.5 * rho * V * V; CL = W / (q * S); CLf = CL / Kge(h); return CL, CLf, q * S * CD(CLf, h)
def aoa(CLf): return math.degrees((CLf - CL0f) / CLa_free)
out = {}
hcr = 0.3 * MAC; Vcr = 12.0
for name, h in (('GE_hc0.2', 0.2 * MAC), ('GE_hc0.3', hcr), ('GE_hc0.5', 0.5 * MAC), ('free', 50.0)):
    CL, CLf, D = level(Vcr, h); out[f'level12_{name}'] = dict(h_mm=round(h*1e3,1) if h < 10 else None, CL=round(CL,3), alpha_deg=round(aoa(CLf),2), D_N=round(D,3), LD=round(W/D,1))
Vs_free = math.sqrt(2 * W / (rho * S * CLMAX)); Vs_free_lo = math.sqrt(2 * W / (rho * S * CLMAX_LO))
Vs_ge = math.sqrt(2 * W / (rho * S * CLMAX * Kge(hcr)))
out['stall'] = dict(Vs_free_CL1_2=round(Vs_free, 2), Vs_free_CL1_0=round(Vs_free_lo, 2), Vs_GE_hc0_3_CL1_2=round(Vs_ge, 2))
# climb performance free air
Vg = np.linspace(9, 22, 131); roc = {}
for lab, edf in (('contra', False), ('contra+EDF', True)):
    r_ = []
    for V in Vg:
        CL, CLf, D = level(V, 50.0); r_.append((thrust(V, 1.0, edf) - D) * V / W if CLf < CLMAX else np.nan)
    roc[lab] = np.array(r_)
iv = np.nanargmax(roc['contra']); out['climb_free'] = dict(best_ROC_contra=round(float(roc['contra'][iv]), 2), at_V=round(float(Vg[iv]), 1),
    best_ROC_all=round(float(np.nanmax(roc['contra+EDF'])), 2),
    Vmax_level_contra=round(float(Vg[np.where(roc['contra'] > 0)[0][-1]]), 1) if (roc['contra'] <= 0).any() else '>22',
    climb_angle_12ms_deg=round(math.degrees(math.asin((thrust(12, 1) - level(12, 50)[2]) / W)), 1))
# pitch trim caveat (Cm about 45% MAC, elevator effectiveness from tail volume)
SM = json.load(open('<repo>/cad/snoopy_1to40_printed/reports/snoopy_1to40_printed_semi_stability.json'))
Cm_de = -SM['V_H'] * SM['a_t'] * 0.50 * 0.9          # tau 0.5 for a 30% chord elevator, eta 0.9 [ASSUMED]
dCm_fixed_alpha = f('free_a40', 'Cm_all') - f('h030_a40', 'Cm_all')
def cm_at(c1, c2, CL): s = (f(c2, 'Cm_all') - f(c1, 'Cm_all')) / (f(c2, 'Cl_all') - f(c1, 'Cl_all')); return f(c1, 'Cm_all') + s * (CL - f(c1, 'Cl_all')), s
CLt = level(12, hcr)[0]; cmf, sf = cm_at('free_a15', 'free_a40', CLt); cmg, sg = cm_at('h030_a15', 'h030_a40', CLt)
out['pitch'] = dict(Cm_de_per_rad=round(Cm_de, 2), dCm_leaving_GE_fixed_alpha=round(dCm_fixed_alpha, 3),
    elev_deg_fixed_alpha=round(math.degrees(-dCm_fixed_alpha / Cm_de), 1), dCm_leaving_GE_same_CL=round(cmf - cmg, 3),
    elev_deg_same_CL=round(math.degrees(-(cmf - cmg) / Cm_de), 2), static_margin_free=round(-sf, 2), static_margin_GE03=round(-sg, 2),
    elev_deg_per_g_at_14ms=round(math.degrees(-sf * (W / (0.5 * rho * 14 ** 2 * S)) / -Cm_de), 1))
# ---------------- turn table ----------------
rows = []
def vmin_turn(phi, clmax): n = 1 / math.cos(phi); return 1.2 * math.sqrt(2 * W * n / (rho * S * clmax))
# (a) in ground effect, cruise
for hc in (0.2, 0.3, 0.5):
    h = hc * MAC
    for lab, mg in (('margin 30 mm', MARGIN), ('touch (0 mm)', 0.0)):
        ph = phi_allow(h, mg); R_ = Vcr ** 2 / (g * math.tan(ph)) if ph > 1e-3 else float('inf')
        rows.append(dict(kind=f'GE flat h/c {hc} ({lab})', bank_deg=round(math.degrees(ph), 1), h_req_mm=round(h * 1e3), V=Vcr, n=round(1 / math.cos(ph), 3),
                         R_m=round(R_, 0), d180_m=round(2 * R_, 0), t90_s=round(math.pi / 2 * R_ / Vcr, 1), t180_s=round(math.pi * R_ / Vcr, 1)))
# skid (rudder-only) estimate
CYS = 2.5 * SM['Sv_dm2'] / 100 * 0.9 + 0.3 * 0.12 + 1.5 * 2 * 0.289 * 0.05      # fin + hull side + float end plates [ASSUMED] m^2/rad
for bdeg in (5, 8):
    ay = 0.5 * rho * Vcr ** 2 * CYS * math.radians(bdeg) / m; R_ = Vcr ** 2 / ay
    rows.append(dict(kind=f'GE skid, sideslip {bdeg} deg (crude)', bank_deg=0, h_req_mm=round(hcr * 1e3), V=Vcr, n=1.0, R_m=round(R_), d180_m=round(2 * R_, 0), t90_s=round(math.pi / 2 * R_ / Vcr, 1), t180_s=round(math.pi * R_ / Vcr, 1)))
# (b) pop-up turns
for bd in (15, 30, 45, 60):
    ph = math.radians(bd); n = 1 / math.cos(ph)
    for V in sorted({14.0, round(max(14.0, vmin_turn(ph, CLMAX)), 1)}):
        R_ = V ** 2 / (g * math.tan(ph)); CL = n * W / (0.5 * rho * V * V * S); hq = h_req(ph)
        CLf = CL / Kge(hq); D = 0.5 * rho * V * V * S * CD(CLf, hq)
        rows.append(dict(kind=f'pop-up bank {bd}', bank_deg=bd, h_req_mm=round(hq * 1e3), V=V, n=round(n, 2), R_m=round(R_, 1), d180_m=round(2 * R_, 1),
                         t90_s=round(math.pi / 2 * R_ / V, 1), t180_s=round(math.pi * R_ / V, 1), CL=round(CL, 2), CL_over_CLmax1_2=round(CL / CLMAX, 2),
                         CL_over_CLmax1_0=round(CL / CLMAX_LO, 2), T_req_N=round(D, 2), T_avail_contra_N=round(thrust(V, 1.0), 2),
                         climb_energy_J=round(W * (hq - hcr), 1), dV_if_unpowered=round(V - math.sqrt(max(V * V - 2 * g * (hq - hcr), 0)), 2)))
with open(f'{ROOT}/data/turn_table.csv', 'w', newline='') as fh:
    keys = list(dict.fromkeys(k for r in rows for k in r)); w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
# ---------------- seagull time-domain sim (3-DOF point mass, coordinated, no wind) ----------------
def seagull(phi_t=45, h_turn=0.80, V_turn=14.0, dt=0.005, Tend=14.0):
    x = y = 0.0; h = hcr; V = Vcr; gam = 0.0; psi = 0.0; phi = 0.0; ph = 0; thr = 0.6; ie = 0.0; log = []
    ptarget = math.radians(phi_t); t = 0.0; psi_end = None
    while t < Tend:
        if ph == 0 and t >= 1.0: ph = 1                     # pull-up + accelerate
        if ph == 1 and h >= h_req(ptarget) - 0.05: ph = 2  # bank allowed by the clearance rule is near target
        lead = abs(math.degrees(phi)) / 90.0 * math.degrees(g * math.tan(abs(phi)) / V) * 0.5
        if ph == 2 and math.degrees(psi) >= 180 - lead: ph = 3; psi_end = t
        if ph == 3 and abs(phi) < math.radians(1) : ph = 4  # descend back to GE
        href = {0: hcr, 1: h_turn, 2: h_turn, 3: h_turn, 4: hcr}[ph]
        Vref = Vcr if ph in (0, 4) else V_turn
        pcmd = min(ptarget, phi_allow(h)) if ph == 2 else 0.0
        if ph in (1,) : pcmd = min(ptarget, phi_allow(h)) * 0.0
        phi += np.clip(pcmd - phi, -math.radians(90) * dt, math.radians(90) * dt)
        pcl = min(phi, phi_allow(h))                       # safety clamp (FC rule)
        phi = pcl
        hdot = float(np.clip(1.0 * (href - h), -0.7, 1.2)); gcmd = math.asin(hdot / V)
        nz = min((math.cos(gam) + V / g * 3.0 * (gcmd - gam)) / math.cos(phi), 1.0 / math.cos(phi) + 0.3)
        q = 0.5 * rho * V * V; CL = nz * W / (q * S); CLf = CL / Kge(h)
        CLf = min(CLf, 0.85 * CLMAX); CL = CLf * Kge(h); L = q * S * CL
        D = q * S * CD(CLf, h)
        e = Vref - V; ie += e * dt
        thr = 1.0 if ph in (1, 2) and V < Vref + 0.3 else float(np.clip(0.55 + 0.25 * e + 0.08 * ie, 0.25, 1.0))
        T = thrust(V, thr)
        log.append((t, x, y, h, V, math.degrees(gam), math.degrees(psi), math.degrees(phi), CL, CLf / CLMAX, thr, ph, tip_clear(h, phi), L / W))
        dV = (T - D) / m - g * math.sin(gam); dg = (L * math.cos(phi) - W * math.cos(gam)) / (m * V); dpsi = L * math.sin(phi) / (m * V * math.cos(gam))
        V += dV * dt; gam += dg * dt; psi += dpsi * dt
        x += V * math.cos(gam) * math.cos(psi) * dt; y += V * math.cos(gam) * math.sin(psi) * dt; h += V * math.sin(gam) * dt; t += dt
        if ph == 4 and abs(h - hcr) < 0.005 and abs(gam) < 0.01 and t > (psi_end or 0) + 2.5: Tend = min(Tend, t + 1.0)
    return np.array(log)
sims = {k: seagull(k, hT) for k, hT in ((30, 0.55), (45, 0.80), (60, 0.95))}
for k, L_ in sims.items():
    i180 = np.argmax(L_[:, 6] >= 179.0); back = np.where((L_[:, 11] == 4) & (np.abs(L_[:, 3] - hcr) < 0.01))[0]
    out[f'seagull_{k}'] = dict(peak_h_m=round(float(L_[:, 3].max()), 2), min_V=round(float(L_[:, 4].min()), 2), max_V=round(float(L_[:, 4].max()), 2),
        peak_bank=round(float(L_[:, 7].max()), 1), peak_n=round(float(L_[:, 13].max()), 2), max_CLalpha_over_CLmax=round(float(L_[:, 9].max()), 2),
        min_tip_clear_mm=round(float(L_[:, 12].min()) * 1e3, 0), lateral_offset_m=round(float(L_[:, 2].max()), 1),
        forward_reach_m=round(float(L_[:, 1].max()), 1), t_rollout_start_s=round(float(L_[np.argmax(L_[:, 11] == 3), 0] - 1.0), 1), heading_final=round(float(L_[-1, 6]), 1), min_h_after_mm=round(float(L_[L_[:, 11] == 4, 3].min()) * 1e3),
        t_back_in_GE_s=round(float(L_[back[0], 0] - 1.0), 1) if len(back) else None)
json.dump(out, open(f'{ROOT}/data/summary.json', 'w'), indent=1)
np.savetxt(f'{ROOT}/data/seagull45.csv', sims[45], delimiter=',', header='t,x,y,h,V,gamma_deg,psi_deg,phi_deg,CL,CL_over_CLmax,thr,phase,tip_clear_m,n', comments='')
print(json.dumps(out, indent=1))
for r in rows: print(r)
# ---------------- figures ----------------
plt.style.use('dark_background'); BG = '#0d1117'; C = ['#58a6ff', '#f0883e', '#3fb950', '#f778ba', '#d2a8ff', '#e3b341']
plt.rcParams.update({'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'font.size': 12, 'axes.grid': True, 'grid.alpha': 0.25})
# Fig 1: height envelope
fig, ax = plt.subplots(1, 3, figsize=(18, 6.2))
hh = np.geomspace(0.04, 3.0, 300)
a = ax[0]; a.semilogx(hh * 1e3, [Kge(x) for x in hh], color=C[0], lw=3, label='lift ratio vs free air (α 1.5°)')
LD = [W / level(Vcr, x)[2] for x in hh]; a2 = a.twinx(); a2.semilogx(hh * 1e3, LD, color=C[1], lw=3, label='L/D at 12 m/s'); a2.set_ylabel('L/D at 12 m/s', color=C[1]); a2.grid(False)
for hc in (0.2, 0.3, 0.5): a.plot(hc * MAC * 1e3, KL[hc], 'o', color='w', ms=9, zorder=5)
a.axvspan(0.2 * MAC * 1e3, 0.5 * MAC * 1e3, color=C[2], alpha=0.18); a.text(0.2 * MAC * 1e3 * 1.05, 1.02, 'height-hold\nband 49–122 mm\n(h/c 0.2–0.5)', color=C[2], fontsize=11)
h1, l1 = a.get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels(); a.legend(h1 + h2, l1 + l2, fontsize=10, loc='upper right'); a.set_xlabel('wing-bottom height above water (mm)'); a.set_ylabel('lift / free-air lift', color=C[0]); a.set_ylim(0.98, 1.45)
a.set_title('Ground-effect band (dots = 3D RANS)'); a.set_xlim(40, 3000)
a = ax[1]
for (lab, r_), c in zip(roc.items(), (C[0], C[3])): a.plot(Vg, r_, color=c, lw=3, label=f'full throttle, {lab}')
a.axvline(Vs_free, color=C[5], ls='--'); a.text(Vs_free + 0.1, 0.3, f'stall {Vs_free:.1f} m/s\n(CLmax 1.2)', color=C[5], fontsize=10)
a.set_xlabel('airspeed (m/s)'); a.set_ylabel('rate of climb out of GE (m/s)'); a.set_title('Climb out of ground effect (free-air drag)'); a.legend(fontsize=10, loc='lower center'); a.set_ylim(0, None)
a = ax[2]; bands = [(0.049, 0.122, C[2], 'GE cruise, height hold\n(wand + ToF)'), (0.30, 1.0, C[0], 'pop-up turns\n(ToF valid ≤ 1 m)'), (1.0, 30, C[4], 'free flight\n(baro; GE gone)'), (30, 122, '#6e7681', 'up to US rec. limit\n400 ft = 122 m (VLOS)')]
for lo, hi, c, t_ in bands: a.axhspan(lo, hi, color=c, alpha=0.35); a.text(0.05, math.sqrt(lo * hi), t_, va='center', fontsize=11)
a.set_yscale('log'); a.set_ylim(0.03, 200); a.set_xlim(0, 1); a.set_xticks([]); a.set_ylabel('height above water (m)'); a.set_title('Operating heights')
fig.suptitle('Snoopy v6.6 (1.78 kg, 7x5 contra): how high it can go', fontsize=17, fontweight='bold'); fig.tight_layout(); fig.savefig(f'{ROOT}/figures/fig1_height_envelope.png', dpi=110); plt.close(fig)
# Fig 2: bank vs height + radius
fig, ax = plt.subplots(1, 2, figsize=(16, 6.4))
a = ax[0]; hx = np.linspace(0.03, 1.0, 400)
for mg, c, lab in ((0.0, C[3], 'float touches water'), (MARGIN, C[0], f'{MARGIN*1e3:.0f} mm margin (chop + height error)')):
    a.plot(hx * 1e3, [math.degrees(phi_allow(x, mg)) for x in hx], color=c, lw=3, label=lab)
a.axvspan(0.2 * MAC * 1e3, 0.5 * MAC * 1e3, color=C[2], alpha=0.18); a.text(55, 50, 'GE cruise\nband', color=C[2])
for bd in (30, 45, 60): a.plot(h_req(math.radians(bd)) * 1e3, bd, 'o', color='w', ms=9); a.annotate(f'{bd}° needs {h_req(math.radians(bd))*1e3:.0f} mm', (h_req(math.radians(bd)) * 1e3, bd), xytext=(10, -14), textcoords='offset points', fontsize=11)
a.set_xlabel('wing-bottom height above water (mm)'); a.set_ylabel('max bank (deg)'); a.set_title('Bank allowed vs height (tip float, 4° pitch)'); a.legend(loc='lower right', fontsize=10); a.set_ylim(0, 75)
a = ax[1]; bb = np.linspace(1, 65, 300)
for V, c in ((12, C[2]), (14, C[0]), (16, C[1])):
    a.semilogy(bb, V ** 2 / (g * np.tan(np.radians(bb))), color=c, lw=3, label=f'{V} m/s')
    ok = np.array([vmin_turn(math.radians(x), CLMAX) <= V for x in bb]); a.semilogy(bb[~ok], (V ** 2 / (g * np.tan(np.radians(bb))))[~ok], color='#6e7681', lw=5)
for hc, c, yt in ((0.3, C[2], 1500), (0.5, C[5], 400)):
    p_ = math.degrees(phi_allow(hc * MAC)); a.axvline(p_, color=c, ls=':', lw=2); a.text(p_ + 0.7, yt, f'max bank in GE at h/c {hc}: {p_:.1f}°', color=c, fontsize=10)
a.plot([], [], color='#6e7681', lw=5, label='grey = under 1.2 × stall speed (CLmax 1.2)')
a.set_xlabel('bank (deg)'); a.set_ylabel('turn radius (m)'); a.set_title('Coordinated turn radius R = V²/(g tan φ)'); a.set_ylim(5, 2000); a.legend(fontsize=10)
fig.suptitle('Why it has to pop up to turn: tip floats sit 22 mm below the wing, 0.53 m out', fontsize=16, fontweight='bold'); fig.tight_layout(); fig.savefig(f'{ROOT}/figures/fig2_bank_vs_height_radius.png', dpi=110); plt.close(fig)
# Fig 3: seagull sim
L_ = sims[45]; fig = plt.figure(figsize=(17, 9)); gs = GridSpec(3, 2, width_ratios=[1.15, 1], figure=fig)
a = fig.add_subplot(gs[0:2, 0]); 
for k, c in ((30, C[2]), (45, C[0]), (60, C[1])):
    S_ = sims[k]; a.plot(S_[:, 1], S_[:, 2], color=c, lw=3 if k == 45 else 2, label=f'{k}° bank, pop-up to {S_[:,3].max():.2f} m')
a.set_aspect('equal'); a.set_xlabel('x (m)'); a.set_ylabel('y (m)'); a.set_title('Top view: 180° seagull turn'); a.legend(fontsize=10, loc='lower right')
a = fig.add_subplot(gs[2, 0]); s_ = np.concatenate([[0], np.cumsum(np.hypot(np.diff(L_[:, 1]), np.diff(L_[:, 2])))])
a.fill_between(s_, 0, L_[:, 3], color=C[0], alpha=0.3); a.plot(s_, L_[:, 3], color=C[0], lw=2.5, label='wing height (45° case)'); a.plot(s_, L_[:, 12], color=C[3], lw=2, label='lowest float point')
a.axhline(0, color='#1f6feb', lw=4); a.set_xlabel('distance flown (m)'); a.set_ylabel('height (m)'); a.set_title('Side view (unrolled along the path)'); a.legend(fontsize=10)
t = L_[:, 0]
for i, (col, lab, c) in enumerate(((3, 'height (m)', C[0]), (7, 'bank (deg)', C[1]), (4, 'airspeed (m/s)', C[2]))):
    a = fig.add_subplot(gs[i, 1]); a.plot(t, L_[:, col], color=c, lw=2.5); a.set_ylabel(lab)
    if col == 4: a.axhline(Vs_free * 1.2, color=C[5], ls='--'); a.text(0.2, Vs_free * 1.2 + 0.1, '1.2 × free-air stall', color=C[5], fontsize=10); a.set_xlabel('time (s)')
    if col == 7: a2 = a.twinx(); a2.plot(t, L_[:, 9], color=C[4], lw=1.5); a2.set_ylabel('α-margin: CL_free / CLmax', color=C[4]); a2.grid(False); a2.set_ylim(0, 1)
    if col == 3: a.axhline(hcr, color=C[2], ls=':'); a.text(0.2, hcr + 0.03, 'GE cruise 73 mm', color=C[2], fontsize=10)
fig.suptitle('Seagull turn simulation: climb, 45° coordinated turn, glide back into ground effect', fontsize=16, fontweight='bold'); fig.tight_layout(); fig.savefig(f'{ROOT}/figures/fig3_seagull_sim.png', dpi=110); plt.close(fig)
