"""postprocess.py - reduce results/sweep.json + book_figs.json to tables and plots."""
import json, sys, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, '<repo>/reference/book/code')
import rozh_ge
from geometry import a90_dims
from drag_buildup import buildup

D = a90_dims(); LAM = D['AR']; MAC = D['mac']
rows = json.load(open('results/sweep.json'))
CX0_WING = 0.012                     # wing alone, Re ~3e5 (see README)
CX0_FULL = round(buildup()[2], 3)    # complete model build-up
G, RHO = 9.81, 1.225


def lam_of(cfg):
    return float(cfg[4:]) if cfg.startswith('rect') else LAM


def polar(cfg, h=None, free=False):
    P = [r for r in rows if r['cfg'] == cfg and r['kind'] == 'polar' and r['free'] == free
         and (free or abs(r['h'] - h) < 1e-9)]
    return sorted(P, key=lambda r: r['theta'])


def fit_k(P, key='CDi'):
    CL = np.array([p['CL'] for p in P]); CD = np.array([p[key] for p in P])
    return np.sum(CD * CL ** 2) / np.sum(CL ** 4)


def hs(cfg):
    return sorted({r['h'] for r in rows if r['cfg'] == cfg and not r['free']})


def table(cfg):
    lam = lam_of(cfg)
    Pf = polar(cfg, free=True)
    kf = fit_k(Pf) if Pf else None
    out = []
    for h in hs(cfg):
        P = polar(cfg, h)
        k, knf = fit_k(P), fit_k(P, 'CD_nf')
        p4 = [p for p in P if p['theta'] == 4.0][0]
        dd = [r for r in rows if r['cfg'] == cfg and r['kind'] == 'deriv' and not r['free'] and abs(r['h'] - h) < 1e-9]
        d4 = [r for r in dd if r['theta'] == 4.0]
        d6 = [r for r in dd if r['theta'] == 6.0]
        o = dict(cfg=cfg, h=h, h_mm=h * (MAC if not cfg.startswith('rect') else np.nan) * 1000,
                 CL_a4=p4['CL'], CDi_a4=p4['CDi'],
                 CLalpha=(P[-1]['CL'] - P[0]['CL']) / np.radians(P[-1]['theta'] - P[0]['theta']),
                 mu=1 / (np.pi * lam * k), mu_nf=1 / (np.pi * lam * knf),
                 mu_a4=p4['CL'] ** 2 / (np.pi * lam * p4['CDi']),
                 CDi_ratio=(k / kf) if kf else np.nan,
                 CL_endplate_a4=p4.get('CL_endplate', 0.0))
        for cx0, tag in ((CX0_WING, 'wing'), (CX0_FULL, 'full')):
            o['Kmax_' + tag] = 0.5 / np.sqrt(k * cx0)
            o['Kmax_nf_' + tag] = 0.5 / np.sqrt(knf * cx0)
            o['CLopt_' + tag] = np.sqrt(cx0 / k)
        # practical cruise CL (the unconstrained CL_opt is > 1, beyond a low-Re model wing)
        for clp in (0.6, 0.8):
            o['K%02d_full' % int(clp * 10)] = clp / (CX0_FULL + k * clp ** 2)
            o['K%02d_wing' % int(clp * 10)] = clp / (CX0_WING + k * clp ** 2)
        if d4:
            o['X_cg_trim_a4'] = -d4[0]['Cm'] / d4[0]['CL']   # CG (aft of MAC LE) that trims at theta=4
            for key in ('CL_th', 'CL_h', 'Cm_th', 'Cm_h', 'X_th', 'X_h', 'SSM'):
                o[key] = d4[0][key]
        if d6:
            o['SSM_a6'] = d6[0]['SSM']; o['CL_a6'] = d6[0]['CL']
        out.append(o)
    free = None
    if Pf:
        df = [r for r in rows if r['cfg'] == cfg and r['kind'] == 'deriv' and r['free']]
        p4 = [p for p in Pf if p['theta'] == 4.0][0]
        free = dict(cfg=cfg, h=np.inf, CL_a4=p4['CL'], mu=1 / (np.pi * lam * kf), CDi_ratio=1.0,
                    CLalpha=(Pf[-1]['CL'] - Pf[0]['CL']) / np.radians(Pf[-1]['theta'] - Pf[0]['theta']),
                    Kmax_wing=0.5 / np.sqrt(kf * CX0_WING), Kmax_full=0.5 / np.sqrt(kf * CX0_FULL),
                    CLopt_wing=np.sqrt(CX0_WING / kf), CLopt_full=np.sqrt(CX0_FULL / kf),
                    X_th=df[0]['X_th'] if df else np.nan)
    return out, free


CFGS = sorted({r['cfg'] for r in rows})
T = {c: table(c) for c in CFGS}
# ---------- write CSV ----------
keys = ['cfg', 'h', 'h_mm', 'CL_a4', 'CDi_a4', 'CLalpha', 'mu', 'mu_nf', 'mu_a4', 'CDi_ratio',
        'Kmax_wing', 'Kmax_nf_wing', 'CLopt_wing', 'Kmax_full', 'Kmax_nf_full', 'CLopt_full',
        'K06_full', 'K08_full', 'K06_wing', 'K08_wing', 'X_cg_trim_a4', 'CL_th', 'CL_h', 'Cm_th', 'Cm_h', 'X_th', 'X_h', 'SSM', 'SSM_a6', 'CL_a6', 'CL_endplate_a4']
with open('results/summary_table.csv', 'w') as f:
    f.write(','.join(keys) + '\n')
    for c in CFGS:
        tab, free = T[c]
        for o in tab + ([free] if free else []):
            f.write(','.join('' if o.get(k) is None else (f'{o[k]:.5g}' if not isinstance(o[k], str) else o[k]) for k in keys) + '\n')

hh = np.geomspace(0.02, 1.0, 200)
sty = {'W': ('tab:blue', '-'), 'W+EP0.05': ('tab:purple', '-'), 'W+EP0.025': ('tab:orange', '-'),
       'W+EP0.015': ('tab:red', '-'), 'W+T': ('tab:blue', '--'), 'W+EP0.025+T': ('tab:orange', '--'),
       'W+EP0.015+T': ('tab:red', '--'), 'rect1.00': ('k', ':'), 'rect3.26': ('0.4', ':')}
lab = {'W': 'A-90 wing, no endplates', 'W+EP0.05': 'A-90 wing + endplates gap 0.05c',
       'W+EP0.025': 'A-90 wing + endplates gap 0.025c', 'W+EP0.015': 'A-90 wing + endplates gap 0.015c',
       'W+T': 'A-90 wing + T-tail', 'W+EP0.025+T': 'wing + EP 0.025c + T-tail',
       'W+EP0.015+T': 'wing + EP 0.015c + T-tail', 'rect1.00': 'rect. wing AR 1 (VLM)',
       'rect3.26': 'rect. wing AR 3.26 (VLM)'}


def col(c, k):
    tab, free = T[c]
    if 'EP' in c:   # fixed-gap endplate grows to (h - gap) deep; beyond h~0.3 that is not the A-90 float
        tab = [o for o in tab if o['h'] <= 0.3 + 1e-9]
    return np.array([o['h'] for o in tab]), np.array([o.get(k, np.nan) for o in tab])


def secax(ax):
    s = ax.secondary_xaxis('top', functions=(lambda x: x * MAC * 1000, lambda x: x / (MAC * 1000)))
    s.set_xlabel('trailing-edge clearance on the 1:30 model [mm] (MAC = %.0f mm)' % (MAC * 1000))


# ---------- plot 1: mu vs h ----------
fig, ax = plt.subplots(1, 2, figsize=(14, 5.8))
for c in ['rect1.00', 'rect3.26', 'W', 'W+EP0.05', 'W+EP0.025', 'W+EP0.015']:
    h, mu = col(c, 'mu'); _, mun = col(c, 'mu_nf')
    cc, ls = sty[c]
    ax[0].plot(h, mu, color=cc, ls=ls, marker='o', ms=3, label=lab[c])
    if c in ('W', 'W+EP0.015'):
        ax[0].fill_between(h, np.minimum(mu, mun), np.maximum(mu, mun), color=cc, alpha=0.12)
    h, r = col(c, 'CDi_ratio')
    if c.startswith('W') or c.startswith('rect'):
        ax[1].plot(h, r, color=cc, ls=ls, marker='o', ms=3, label=lab[c])
for lam, cc in ((1.0, 'k'), (LAM, '0.4')):
    ax[0].plot(hh, [rozh_ge.mu(x, lam) for x in hh], color=cc, ls='-.', lw=1.5,
               label=f'rozh_ge.mu (eq 9.30), lambda={lam:.2f}')
# book-implied mu (from Fig 9.4/9.5 peak K and Cy_opt: mu = 2 K Cy_opt / (pi lambda))
bk = [(0.07, 35.5, 0.37, 0.8), (0.075, 26.5, 0.30, 0.8), (0.08, 21.5, 0.27, 0.8), (0.09, 15, 0.20, 0.8)]
ax[0].plot([b[0] for b in bk], [2 * b[1] * b[2] / (np.pi * b[3]) for b in bk], 'k*', ms=10,
           label='book Fig 9.4 implied (AR 0.8, endplate depth 0.06)')
ax[0].set_xscale('log'); ax[0].set_yscale('log'); ax[0].set_ylim(0.3, 40)
ax[0].set_xlabel('h = TE clearance / MAC'); ax[0].set_ylabel('mu = CL^2 / (pi lambda CDi)')
ax[0].set_title('Induced-drag factor mu(h), Trefftz-plane drag (shading: near-field drag, no-endplate wings)', fontsize=10)
ax[0].grid(alpha=0.3, which='both'); ax[0].legend(fontsize=7.5); secax(ax[0])
ax[1].set_xscale('log'); ax[1].set_xlabel('h = TE clearance / MAC')
ax[1].set_ylabel('CDi / CDi(free air) at equal CL'); ax[1].grid(alpha=0.3, which='both')
ax[1].set_title('Induced drag relative to free air', fontsize=10); ax[1].legend(fontsize=7.5); secax(ax[1])
plt.tight_layout(); plt.savefig('plots/1_mu_vs_h.png', dpi=130); plt.close()

# ---------- plot 2: L/D vs h ----------
fig, ax = plt.subplots(1, 2, figsize=(14, 5.8))
for i, (tag, cx0) in enumerate((('wing', CX0_WING), ('full', CX0_FULL))):
    cfgs = ['W', 'W+EP0.05', 'W+EP0.025', 'W+EP0.015'] + (['W+T', 'W+EP0.025+T', 'W+EP0.015+T'] if tag == 'full' else [])
    for c in cfgs:
        h, K = col(c, 'K06_' + tag); _, K8 = col(c, 'K08_' + tag); _, Km = col(c, 'Kmax_' + tag)
        cc, ls = sty[c]
        ax[i].plot(h, K, color=cc, ls=ls, marker='o', ms=3, label=lab[c] + ' (CL 0.6)')
        ax[i].fill_between(h, np.minimum(K, K8), np.maximum(K, K8), color=cc, alpha=0.10)
        if tag == 'wing' and c in ('W', 'W+EP0.015'):
            ax[i].plot(h, Km, color=cc, ls=':', lw=1, label=lab[c] + ' K_max (CL_opt > 1!)')
        tab, free = T[c]
        if free:
            ax[i].axhline(0.6 / (cx0 + 0.36 / (np.pi * LAM * free['mu'])), color=cc, ls=ls, lw=0.8, alpha=0.6)
    ax[i].plot(hh, [rozh_ge.LD(0.6, cx0, x, LAM) for x in hh], 'k-.', lw=1.2, label='rozh_ge.LD at CL 0.6 (eq 9.30/9.31), lambda=3.26')
    ax[i].set_xscale('log'); ax[i].set_ylim(0, 50 if tag == 'wing' else 20)
    ax[i].set_xlabel('h = TE clearance / MAC'); ax[i].set_ylabel('L/D at cruise CL 0.6 (band: CL 0.6-0.8)')
    ax[i].set_title(('Wing alone, C_x0 = %.3f' if tag == 'wing' else 'Complete model, C_x0 = %.3f (build-up)') % cx0
                    + '\nthin horizontal lines = same config in free air', fontsize=10)
    ax[i].grid(alpha=0.3, which='both'); ax[i].legend(fontsize=7.5); secax(ax[i])
plt.tight_layout(); plt.savefig('plots/2_LD_vs_h.png', dpi=130); plt.close()

# ---------- plot 3: aero centres ----------
fig, ax = plt.subplots(1, 3, figsize=(17, 7.2))
for c in ['W', 'W+EP0.025', 'W+T', 'W+EP0.025+T', 'W+EP0.015+T']:
    cc, ls = sty[c]
    h, xt = col(c, 'X_th'); _, xh = col(c, 'X_h'); _, ssm = col(c, 'SSM'); _, clh = col(c, 'CL_h')
    ax[0].plot(h, xt, color=cc, ls=ls, marker='^', ms=4, label=lab[c] + ': X_theta')
    ax[0].plot(h, xh, color=cc, ls=ls, marker='v', ms=4, alpha=0.6, label=lab[c] + ': X_h')
    ax[1].plot(h, ssm, color=cc, ls=ls, marker='o', ms=3, label=lab[c] + ' (theta=4)')
    _, s6 = col(c, 'SSM_a6')
    if np.isfinite(s6).any():
        ax[1].plot(h, s6, color=cc, ls=':', marker='x', ms=4, label=lab[c] + ' (theta=6)')
    ax[2].plot(h, clh, color=cc, ls=ls, marker='o', ms=3, label=lab[c])
ax[0].invert_yaxis(); ax[0].set_ylabel('position aft of wing-MAC LE [MAC]  (up = forward)')
ax[0].set_title('Centre of pitch X_theta (^) and centre of height X_h (v)', fontsize=10)
ax[1].axhline(0, color='k'); ax[1].set_ylabel('Irodov SSM = x_h - x_theta = X_theta - X_h [MAC]')
ax[1].set_title('Static stability margin (>0 stable, needs CL_h < 0), TE reference', fontsize=10)
ax[2].axhline(0, color='k'); ax[2].set_ylabel('dCL/dh  (CL^h, per unit h/MAC)')
ax[2].set_title('Height derivative: negative = lift rises as craft sinks', fontsize=10)
for a in ax:
    a.set_xscale('log'); a.set_xlabel('h = TE clearance / MAC'); a.grid(alpha=0.3, which='both'); secax(a)
    a.legend(fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2)
fig.suptitle('Endplate configs shown to h = 0.3 only (fixed gap => endplate depth grows with h)', fontsize=9, y=0.995)
plt.tight_layout(); plt.savefig('plots/3_aero_centres_vs_h.png', dpi=130); plt.close()

# ---------- plot 4: endplate gap ----------
bf = json.load(open('results/book_figs.json'))
fig, ax = plt.subplots(1, 3, figsize=(17, 5.6))
book95 = {0.015: (31, 41.5), 0.025: (23, 30.5), 0.035: (19, 25)}
cx0_book = 0.0047     # implied by Fig 9.5 solid curves: Cx0 = Cy_opt/(2K)
cl = np.linspace(0.01, 0.8, 200)
gaps = [0.015, 0.025, 0.035, None]
cmap = {0.015: 'tab:red', 0.025: 'tab:orange', 0.035: 'tab:purple', None: 'tab:blue'}
vlm95 = {}
for g in gaps:
    P = sorted([r for r in bf if r['cfg'] == 'fig9.5' and r.get('ep_gap') == g], key=lambda r: r['theta'])
    k = fit_k(P); mu = 1 / (np.pi * 1.0 * k); vlm95[g] = mu
    K = cl / (cx0_book + k * cl ** 2)
    ax[0].plot(cl, K, color=cmap[g], label=f'VLM gap {g if g else "none (no endplates)"}: mu={mu:.2f}, Kmax={K.max():.1f}')
    if g in book95:
        ax[0].axhline(book95[g][0], color=cmap[g], ls='--', lw=1)
        ax[0].axhline(book95[g][1], color=cmap[g], ls=':', lw=1)
ax[0].set_title('Book Fig 9.5 case: rect. AR 1, h = 0.10, C_x0 = 0.0047 (book-implied)\n'
                'dashed = book solid-line peak, dotted = book dashed-line peak (with contraction)', fontsize=9)
ax[0].set_xlabel('C_y'); ax[0].set_ylabel('K = L/D'); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3); ax[0].set_ylim(0, 45)
# fig 9.4
b94 = {0.07: 35.5, 0.075: 26.5, 0.08: 21.5, 0.09: 15}
v94 = {}
for h in (0.07, 0.075, 0.08, 0.09):
    P = sorted([r for r in bf if r['cfg'] == 'fig9.4' and abs(r['h'] - h) < 1e-9], key=lambda r: r['theta'])
    k = fit_k(P); v94[h] = (1 / (np.pi * 0.8 * k), 0.5 / np.sqrt(k * 0.0052))
hb = list(b94)
ax[1].plot(hb, [b94[x] for x in hb], 'k*-', ms=10, label='book Fig 9.4 peak K')
ax[1].plot(hb, [v94[x][1] for x in hb], 'o-', color='tab:green', label='VLM, C_x0 = 0.0052 (book-implied at h=0.07)')
ax[1].set_xlabel('h'); ax[1].set_ylabel('K_max'); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=8)
ax[1].set_title('Book Fig 9.4 case: rect. AR 0.8, endplate depth 0.06 below TE\n(read as gap = h - 0.06)', fontsize=9)
# A-90 gap effect at our scale
for c in ['W', 'W+EP0.05', 'W+EP0.025', 'W+EP0.015']:
    h, K = col(c, 'K06_full'); cc, ls = sty[c]
    ax[2].plot(h, K, color=cc, ls=ls, marker='o', ms=3, label=lab[c])
ax[2].set_xscale('log'); ax[2].set_xlabel('h = TE clearance / MAC'); ax[2].set_ylabel('L/D at CL 0.6, complete model')
ax[2].set_title('A-90 1:30: endplate (float) gap effect, C_x0 = %.3f' % CX0_FULL, fontsize=9)
ax[2].grid(alpha=0.3, which='both'); ax[2].legend(fontsize=7.5); secax(ax[2])
plt.tight_layout(); plt.savefig('plots/4_endplate_gap.png', dpi=130); plt.close()

json.dump(dict(CX0_WING=CX0_WING, CX0_FULL=CX0_FULL, vlm_fig95_mu={str(k): v for k, v in vlm95.items()},
               vlm_fig94={str(k): v for k, v in v94.items()}, MAC=MAC, LAM=LAM),
          open('results/book_compare.json', 'w'), indent=1)
print('written')
