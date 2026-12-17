"""Old (stub) vs new (geometry-derived) aero backend: numbers table + figure from frozen runs in baselines/.
   python lib/compare_backends.py   ->  baselines/comparison_2026-12-06/{comparison.md, comparison.png, comparison.json}"""
import json, os, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
PIPE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(PIPE, 'baselines'); OUT = os.path.join(B, 'comparison_2026-12-06'); os.makedirs(OUT, exist_ok=True)
CASES = [('stub_2026-12-06', 'stub (old)'), ('geom_S274', 'geom S274 (VLM Cn_b)'), ('geom_S337', 'geom S337 (VLM Cn_b)'), ('geom_S274_cnb0p05', 'geom S274, Cn_b 0.05 what-if'), ('geom_S337_cnb0p05', 'geom S337, Cn_b 0.05 what-if')]
def J(c, f):
    p = os.path.join(B, c, f); return json.load(open(p)) if os.path.exists(p) else None
rows = {}
for c, lab in CASES:
    d = J(c, 'derivatives.json'); l = J(c, 'linmodes.json'); t = J(c, 'controls_tuning.json'); a = J(c, 'actuators.json')
    if not d: continue
    r = dict(label=lab, **{k: d['ctrl'].get(k) for k in ('CL_de', 'Cm_de', 'Cl_da', 'Cn_da', 'Cn_dr')}, **{k: d['damp'].get(k) for k in ('Cm_q', 'Cl_p', 'Cn_r')}, **{k: d['stab'].get(k) for k in ('Cn_b', 'Cl_b', 'CY_b')})
    r['Cn_b_vlm'] = d['stab'].get('Cn_b_vlm', d['stab'].get('Cn_b')); r['Cm_a_free'] = d['free']['Cma']
    if l:
        for hc in ('hc0p2', 'hc0p3', 'hc0p5'):
            for k in ('sp_zeta', 'sp_wn', 'height_mode_zeta', 'height_mode_wn', 'dutch_zeta', 'dutch_wn', 'max_re_long'): r[f'{k}_{hc}'] = l['metrics'].get(f'{k}_{hc}')
    if t:
        m = t['metrics']
        for k in ('tune_ok', 'tune_pm_min_deg', 'tune_gm_min_db', 'tune_bw_ratio_rate_max', 'tune_hp_zeta_min', 'tune_hp_zeta_v10', 'tune_hp_zeta_min_baseline', 'tune_height_settle_s', 'tune_roll_settle_s', 'tune_actuator_source'): r[k] = m.get(k)
        for k, v in m.items():
            if k.startswith('gain_'): r[k] = v
    rows[c] = r
json.dump(rows, open(os.path.join(OUT, 'comparison.json'), 'w'), indent=1)
def f(v, n=3): return '-' if v is None else (str(v) if isinstance(v, (bool, str)) else (f'{v:.{n}g}'))
keys = [('CL_de', 'CL_de'), ('Cm_de', 'Cm_de'), ('Cl_da', 'Cl_da'), ('Cn_da', 'Cn_da'), ('Cn_dr', 'Cn_dr'), ('Cm_q', 'Cm_q'), ('Cl_p', 'Cl_p'), ('Cn_r', 'Cn_r'), ('Cn_b', 'Cn_b used'), ('Cn_b_vlm', 'Cn_b VLM raw'), ('Cl_b', 'Cl_b'), ('CY_b', 'CY_b'),
        ('sp_zeta_hc0p3', 'short-period zeta h/c 0.3'), ('sp_wn_hc0p3', 'short-period wn h/c 0.3 [rad/s]'), ('height_mode_zeta_hc0p2', 'height-pitch zeta h/c 0.2'), ('height_mode_wn_hc0p2', 'height-pitch wn h/c 0.2'), ('height_mode_zeta_hc0p3', 'height-pitch zeta h/c 0.3'), ('height_mode_wn_hc0p3', 'height-pitch wn h/c 0.3'),
        ('dutch_zeta_hc0p3', 'Dutch-roll zeta h/c 0.3'), ('dutch_wn_hc0p3', 'Dutch-roll wn h/c 0.3'), ('tune_ok', 'tuning ok'), ('tune_pm_min_deg', 'min PM [deg]'), ('tune_gm_min_db', 'min GM [dB]'), ('tune_hp_zeta_min', 'closed-loop height-pitch zeta (12.5 m/s)'), ('tune_hp_zeta_min_baseline', ' ... baseline SITL gains'), ('tune_hp_zeta_v10', 'closed-loop zeta @ Dyad point 10 m/s h/c 0.2'),
        ('gain_RLL_RATE_P', 'RLL_RATE_P'), ('gain_RLL_RATE_FF', 'RLL_RATE_FF'), ('gain_SGT_K_PHI', 'SGT_K_PHI'), ('gain_PTCH_RATE_P', 'PTCH_RATE_P'), ('gain_PTCH_RATE_FF', 'PTCH_RATE_FF'), ('gain_SGT_K_TH', 'SGT_K_TH'), ('gain_SGT_K_H', 'SGT_K_H'), ('gain_SGT_K_GAM_GE', 'SGT_K_GAM_GE'), ('gain_SGT_I_GAM', 'SGT_I_GAM')]
cs = [c for c in rows]; md = ['| quantity | ' + ' | '.join(rows[c]['label'] for c in cs) + ' |', '|---|' + '---|' * len(cs)]
for k, lab in keys: md.append(f'| {lab} | ' + ' | '.join(f(rows[c].get(k)) for c in cs) + ' |')
open(os.path.join(OUT, 'comparison.md'), 'w').write('# Stub vs geometry-derived aero backend (frozen runs in baselines/)\n\n' + '\n'.join(md) + '\n')
# ---- figure
fig, ax = plt.subplots(2, 3, figsize=(17, 9)); col = ['#888', '#c0392b', '#e67e22', '#2471a3', '#1abc9c']
dk = ['CL_de', 'Cm_de', 'Cl_da', 'Cn_da', 'Cn_dr', 'Cm_q', 'Cl_p', 'Cn_r']; x = np.arange(len(dk)); w = 0.8 / len(cs)
for i, c in enumerate(cs): ax[0, 0].bar(x + i * w, [rows[c].get(k) or 0 for k in dk], w, label=rows[c]['label'], color=col[i])
ax[0, 0].set_xticks(x + 0.4 - w / 2); ax[0, 0].set_xticklabels(dk, rotation=30); ax[0, 0].set_title('control + damping derivatives (per rad; Cm_q / Cl_p scaled in table)'); ax[0, 0].axhline(0, color='k', lw=.5); ax[0, 0].legend(fontsize=7)
ax[0, 0].set_ylim(-3, 1.5)
nb = [('Cn_b_vlm', 'Cn_b raw VLM'), ('Cn_b', 'Cn_b used'), ('Cl_b', 'Cl_b')]; x2 = np.arange(len(nb))
for i, c in enumerate(cs): ax[0, 1].bar(x2 + i * w, [rows[c].get(k) or 0 for k, _ in nb], w, color=col[i])
ax[0, 1].set_xticks(x2 + 0.4 - w / 2); ax[0, 1].set_xticklabels([n for _, n in nb]); ax[0, 1].axhline(0.02, color='r', ls='--', lw=1); ax[0, 1].set_title('lateral-directional stability (red: gate Cn_b >= 0.02)')
hcs = [('hc0p2', 0.2), ('hc0p3', 0.3), ('hc0p5', 0.5)]
for i, c in enumerate(cs):
    ax[0, 2].plot([h for _, h in hcs], [rows[c].get(f'height_mode_zeta_{k}') for k, _ in hcs], 'o-', color=col[i]); ax[1, 0].plot([h for _, h in hcs], [rows[c].get(f'height_mode_wn_{k}') for k, _ in hcs], 'o-', color=col[i])
ax[0, 2].axhline(0, color='k', lw=.5); ax[0, 2].set_title('open-loop height-pitch zeta vs h/c'); ax[0, 2].set_xlabel('h/c'); ax[1, 0].set_title('open-loop height-pitch wn [rad/s] vs h/c'); ax[1, 0].set_xlabel('h/c')
gk = ['gain_RLL_RATE_P', 'gain_RLL_RATE_FF', 'gain_SGT_K_PHI', 'gain_PTCH_RATE_P', 'gain_PTCH_RATE_FF', 'gain_SGT_K_TH', 'gain_SGT_K_H', 'gain_SGT_K_GAM_GE']; x3 = np.arange(len(gk))
for i, c in enumerate(cs): ax[1, 1].bar(x3 + i * w, [rows[c].get(k) or 0 for k in gk], w, color=col[i])
ax[1, 1].set_yscale('symlog', linthresh=0.1); ax[1, 1].set_xticks(x3 + 0.4 - w / 2); ax[1, 1].set_xticklabels([k.replace('gain_', '') for k in gk], rotation=35, fontsize=7); ax[1, 1].set_title('tuned gains (cases with tune_ok False are placeholders, not valid designs)')
ax[1, 2].axis('off'); txt = ['tuning ok / min PM / min GM / hp zeta (12.5 m/s) / zeta @10 m/s']
for c in cs: r = rows[c]; txt.append(f"{r['label']}: {r.get('tune_ok')} / {f(r.get('tune_pm_min_deg'))} / {f(r.get('tune_gm_min_db'))} / {f(r.get('tune_hp_zeta_min'))} / {f(r.get('tune_hp_zeta_v10'))}")
ax[1, 2].text(0, 1, '\n'.join(txt), va='top', fontsize=8, family='monospace', wrap=True)
fig.suptitle('Project Snoopy: stub aero (old) vs geometry-derived aero (new) - derivatives, modes, tuned gains'); fig.tight_layout(); fig.savefig(os.path.join(OUT, 'comparison.png'), dpi=130)
print('wrote', OUT)
