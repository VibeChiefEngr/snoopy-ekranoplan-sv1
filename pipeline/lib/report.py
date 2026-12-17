#!/usr/bin/env python3
"""Gate evaluation + per-tier report.  usage: report.py gates <tier>   (exit 1 on FAIL unless SNOOPY_OVERRIDE=1)
                                          report.py build <tier> <run_dir>   (writes report_<tier>.md/.pdf, gates_<tier>.json, metrics.json, outbox note, index row)"""
import os, sys, json, glob, time, math
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
TIERS = ['fast', 'medium', 'heavy']
STAGES = {'fast': ['params', 'derivatives', 'actuators', 'servo_gate', 'trim_stab', 'deriv_sanity', 'clearance', 'openfoam', 'dyad_block'],
          'medium': ['linmodes', 'quickturn', 'julia_takeoff', 'dyad_xcheck', 'controls_tuning'],
          'heavy': ['sitl_turns', 'gust_sweep', 'renders', 'cad_rebuild']}
KEY = [  # (metric, label, fmt, unit)   shown in the diff table of every report
    ('mass_kg', 'All-up mass', '{:.4f}', 'kg'), ('cg_x_mm', 'CG x', '{:.1f}', 'mm'), ('cg_pct_mac', 'CG', '{:.1f}', '% MAC'), ('ballast_g', 'Nose ballast', '{:.1f}', 'g'), ('Iyy', 'Iyy', '{:.4f}', 'kg m2'),
    ('static_margin_85mm', 'Static margin @85 mm', '{:.3f}', 'MAC'), ('np_pct_mac_85mm', 'Neutral point @85 mm', '{:.1f}', '% MAC'), ('trim_de_deg_85mm', 'Trim elevator @85 mm', '{:.2f}', 'deg'),
    ('trim_alpha_deg_85mm', 'Trim alpha @85 mm', '{:.2f}', 'deg'), ('aileron_authority_ratio', 'Aileron authority', '{:.2f}', 'x'), ('float_gap_level_85mm_mm', 'Float gap level 85 mm', '{:.1f}', 'mm'),
    ('worst_sp_zeta', 'Short-period zeta (worst)', '{:.3f}', ''), ('worst_dutch_zeta', 'Dutch-roll zeta (worst)', '{:.3f}', ''), ('to_Vlift_max_mps', 'Liftoff speed (worst case)', '{:.2f}', 'm/s'),
    ('to_dist_max_m', 'Takeoff run (worst case)', '{:.1f}', 'm'), ('qt_tsc4_width_m', 'Quick 20 deg turn width', '{:.1f}', 'm'), ('qt_min_gap_mm', 'Quick-turn min float gap', '{:.1f}', 'mm'),
    ('servo_bw_hz', 'Servo bandwidth', '{:.2f}', 'Hz'), ('servo_torque_margin_min', 'Servo torque margin (interim hinge model)', '{:.2f}', 'x'), ('servo_SF_min_13', 'Servo torque SF min @13 m/s (gate >= 3)', '{:.2f}', 'x'), ('servo_SF_min_16', 'Servo torque SF min @16 m/s (gate >= 3)', '{:.2f}', 'x'), ('servo_SF_elevator_13', 'Elevator servo SF @13 m/s', '{:.2f}', 'x'), ('tune_pm_min_deg', 'Loop phase margin (min, all h/c)', '{:.1f}', 'deg'), ('tune_gm_min_db', 'Loop gain margin (min)', '{:.1f}', 'dB'),
    ('tune_bw_ratio_outer_max', 'Outer-loop bw / servo bw', '{:.2f}', ''), ('tune_height_settle_s', 'Height-hold settle (15 mm step)', '{:.1f}', 's'),
    ('sitl_tsc4_width_m', 'SITL 20 deg turn width', '{:.1f}', 'm'), ('sitl_tsc5_width_m', 'SITL 45 deg pop-up width', '{:.1f}', 'm'), ('sitl_min_float_gap_mm', 'SITL min float gap', '{:.1f}', 'mm')]

def all_metrics(tiers):
    M, meta, notes, status = {}, {}, [], {}
    for t in tiers:
        for s in STAGES[t]:
            d = jload(os.path.join(WORK, s + '.json'))
            if not d: continue
            status[s] = d.get('status'); mt = jload(os.path.join(WORK, s + '.meta.json'), {}); meta[s] = mt
            M.update(d.get('metrics', {}))
            for n in d.get('notes', []): notes.append((s, n))
    return M, meta, notes, status

def check(g, v):
    if v is None: return None
    op, ref = g['op'], g['value']
    try:
        if op == '>=': return v >= ref
        if op == '<=': return v <= ref
        if op == '==': return v == ref
        if op == '!=': return v != ref
        if op == 'abs<=': return abs(v) <= ref
        if op == 'between': return ref[0] <= v <= ref[1]
    except TypeError: return None
def evaluate(tier, M):
    G = [g for g in jload(os.path.join(PIPE, 'gates.json'))['gates'] if g['tier'] == tier]; rows = []
    for g in G:
        v = M.get(g['metric']); ok = check(g, v)
        res = 'n/a' if ok is None else ('PASS' if ok else ('FAIL' if g['severity'] == 'fail' else 'WARN'))
        if res == 'FAIL' and g.get('known_open'): res = 'OPEN'      # known open design issue: reported in red, does not block the next tier (never loosened)
        rows.append(dict(g, actual=v, result=res))
    nf = sum(r['result'] == 'FAIL' for r in rows); nw = sum(r['result'] == 'WARN' for r in rows); nn = sum(r['result'] == 'n/a' for r in rows)
    return rows, nf, nw, nn
def tier_status(tier, rows, nf, nw, nn, status):
    if any(status.get(s) == 'deferred' for s in STAGES[tier]): return 'DEFERRED'
    if any(status.get(s) == 'error' for s in STAGES[tier]): return 'ERROR'
    if nf: return 'FAIL'
    if any(r['result'] == 'OPEN' for r in rows): return 'PASS (known open: ' + ', '.join(r['id'] for r in rows if r['result'] == 'OPEN') + ')'
    if nn and tier != 'fast' and all(r['result'] == 'n/a' for r in rows): return 'NOT RUN'
    return 'PASS (with warnings)' if nw or nn else 'PASS'

def cmd_gates(tier):
    tiers = TIERS[:TIERS.index(tier) + 1]; M, meta, notes, status = all_metrics([tier])
    # only this tier's stage metrics are needed for its gates, but fast metrics are included so cross-tier refs resolve
    M2, *_ = all_metrics(tiers); rows, nf, nw, nn = evaluate(tier, M2); st = tier_status(tier, rows, nf, nw, nn, status)
    jdump(dict(tier=tier, status=st, fails=nf, warns=nw, rows=rows), os.path.join(WORK, f'gate_{tier}.json'))
    for r in rows:
        if r['result'] in ('FAIL', 'WARN', 'OPEN'): print(f"  {r['result']}: {r['id']}: {r['metric']}={r['actual']}  ({r['desc']})")
    print(f'gate {tier}: {st} ({nf} fail, {nw} warn, {nn} not evaluated)')
    if nf and os.environ.get('SNOOPY_OVERRIDE') != '1': sys.exit(1)
    if nf: print('  !! OVERRIDE: failing gates ignored (SNOOPY_OVERRIDE=1)')

def fmtv(v, f):
    if v is None: return 'n/a'
    if isinstance(v, bool): return str(v)
    try: return f.format(v)
    except Exception: return str(v)
def delta(a, b, f):
    if a is None or b is None or isinstance(a, bool) or isinstance(b, bool): return ''
    try: d = a - b
    except TypeError: return ''
    return '' if abs(d) < 1e-9 else ('{:+.4g}'.format(d))

def cmd_build(tier, run_dir):
    os.makedirs(run_dir, exist_ok=True); tiers = TIERS[:TIERS.index(tier) + 1]
    M, meta, notes, status = all_metrics(tiers); rows, nf, nw, nn = evaluate(tier, M); st = tier_status(tier, rows, nf, nw, nn, status)
    latest = jload(os.path.join(STATE, 'latest_metrics.json'), {}); base = jload(os.path.join(PIPE, 'baselines', 'v6.6', 'metrics.json'), {})
    rid = os.path.basename(run_dir); ran, cached, skipped, deferred = [], [], [], []
    for s in STAGES[tier]:
        d = jload(os.path.join(WORK, s + '.json'));
        if d is None: continue
        mt = meta.get(s, {})
        (deferred if d.get('status') == 'deferred' else skipped if d.get('status') == 'skipped' else (ran if mt.get('run_id') == run_id() or mt.get('run_id') == rid else cached)).append(s)
    L = [f'# Snoopy pipeline report - {tier.upper()} tier', '', f'**Run `{rid}`**  git `{git_sha()}`  - status: **{st}**  ({nf} gate fail, {nw} warn, {nn} not evaluated)', '',
         f"Stages rerun this run: {', '.join(ran) or 'none (all inputs unchanged)'}  |  reused (inputs unchanged): {', '.join(cached) or 'none'}" + (f"  |  skipped/advisory: {', '.join(skipped)}" if skipped else '') + (f"  |  **DEFERRED: {', '.join(deferred)}**" if deferred else ''), '']
    if os.environ.get('SNOOPY_OVERRIDE') == '1': L += ['> **MANUAL OVERRIDE active**: earlier-tier failures were bypassed for this run.', '']
    L += ['## Gates', '', '| result | gate | metric | value | limit | meaning |', '|---|---|---|---|---|---|']
    order = {'FAIL': 0, 'OPEN': 1, 'WARN': 2, 'n/a': 3, 'PASS': 4}
    for r in sorted(rows, key=lambda r: order[r['result']]):
        lim = f"{r['op']} {r['value']}"; L.append(f"| {r['result']} | {r['id']} | {r['metric']} | {fmtv(r['actual'], '{:.4g}')} | {lim} | {r['desc']}{(' - KNOWN OPEN: ' + r['known_open']) if r['result'] == 'OPEN' else ''} |")
    L += ['', '## Key results: now vs previous run vs v6.6 baseline', '', '| metric | now | previous | change | baseline v6.6 |', '|---|---|---|---|---|']
    for k, lab, f, u in KEY:
        if k not in M and k not in latest: continue
        v = M.get(k); pv = (latest.get(k) or {}).get('value'); bv = base.get(k)
        if v is None and pv is None: continue
        L.append(f"| {lab} ({u}) | {fmtv(v, f)} | {fmtv(pv, f)} | {delta(v, pv, f)} | {fmtv(bv, f)} |".replace('()', ''))
    chg = [(k, M[k], latest[k]['value']) for k in M if k in latest and isinstance(M[k], (int, float)) and not isinstance(M[k], bool) and isinstance(latest[k]['value'], (int, float)) and abs(M[k] - latest[k]['value']) > 1e-9 * max(1, abs(M[k])) and abs(M[k] - latest[k]['value']) > 1e-6]
    L += ['', f'## All metrics that changed vs previous run ({len(chg)})', ''] + ([f'- `{k}`: {b:.5g} -> {a:.5g}' for k, a, b in sorted(chg)[:60]] if chg else ['- none (identical to previous run)'])
    L += extra_sections(tier, run_dir, M)
    if notes:
        L += ['', '## Notes / warnings from stages', ''] + [f'- **{s}**: {n}' for s, n in notes if s in STAGES[tier] or tier == 'fast' and s in STAGES['fast']]
    L += ['', '## Trust level', '', f"- aero backend: `{M.get('aero_backend', '?')}` " + ('(stub = lumped estimates for control/damping; flaps NOT modelled; swap in snoopy_physics_geom.py when ready)' if M.get('aero_backend') == 'stub' else ''),
          '- quick turns are a reduced-order regression proxy, not 6-DOF; SITL (heavy) is the authority for turn numbers.']
    md = '\n'.join(L) + '\n'; open(os.path.join(run_dir, f'report_{tier}.md'), 'w').write(md)
    jdump(dict(tier=tier, status=st, run=rid, git=git_sha(), rows=rows, ran=ran, cached=cached, deferred=deferred), os.path.join(run_dir, f'gates_{tier}.json'))
    mj = jload(os.path.join(run_dir, 'metrics.json'), {}); mj.update(M); mj['_tiers'] = dict(mj.get('_tiers', {}), **{tier: st}); jdump(mj, os.path.join(run_dir, 'metrics.json'))
    page_pdf(tier, run_dir, rid, st, rows, M, latest, base); figures(tier, run_dir, M)
    # short outbox note (what the parent agent relays to the owner as each tier finishes)
    opens = [r for r in rows if r['result'] == 'OPEN']; fails = [r for r in rows if r['result'] == 'FAIL']; warns = [r for r in rows if r['result'] == 'WARN']
    ob = [f'Snoopy CI {tier.upper()} tier: {st}  (run {rid})']
    ob += [f"  KNOWN-OPEN {r['id']}: {r['metric']}={fmtv(r['actual'], '{:.4g}')} (limit {r['op']} {r['value']}) - {r['known_open']}" for r in opens] + [f"  FAIL {r['id']}: {r['metric']}={fmtv(r['actual'], '{:.4g}')} (limit {r['op']} {r['value']})" for r in fails[:5]] + [f"  warn {r['id']}: {r['metric']}={fmtv(r['actual'], '{:.4g}')}" for r in warns[:4]]
    Mt = all_metrics([tier])[0]
    kk = [(lab, fmtv(M.get(k), f), delta(M.get(k), (latest.get(k) or {}).get('value'), f)) for k, lab, f, u in KEY if k in Mt][:8]
    ob += ['  ' + ' | '.join(f'{a} {b}' + (f' ({c})' if c else '') for a, b, c in kk[:8]), f'  report: {os.path.relpath(os.path.join(run_dir, f"report_{tier}.md"), ROOT)}']
    os.makedirs(os.path.join(PIPE, 'outbox'), exist_ok=True); open(os.path.join(PIPE, 'outbox', f'{rid}_{tier}.txt'), 'w').write('\n'.join(ob) + '\n')
    print('\n'.join(ob))
    # state: latest metric values (only after a COMPLETE evaluation, so a deferred/failed tier doesn't overwrite)
    if st not in ('DEFERRED', 'ERROR'):
        for k, v in M.items(): latest[k] = dict(value=v, run=rid)
        jdump(latest, os.path.join(STATE, 'latest_metrics.json'))
    update_index(rid, tier, st, M, nf, nw)

def extra_sections(tier, run_dir, M):
    import shutil; out = []
    a = jload(os.path.join(WORK, 'actuators.json'))
    if a and tier in ('fast', 'medium', 'heavy'):
        sv = a['servo_tf']; out += ['', f"## Actuator / propulsion model - source: **{a['source'].upper()}**" + ('  (INTERIM: replace with the Dyad snoopy_actuators.dyad / snoopy_propulsion.dyad results)' if a['source'] != 'dyad' else ''), '',
              f"Servo: lag {sv['tau_s'] * 1e3:.0f} ms (-3 dB {M.get('servo_bw_hz')} Hz), PWM/frame delay {sv['delay_s'] * 1e3:.0f} ms, rate limit {sv['rate_dps']:.0f} deg/s, stall torque {sv['stall_Nm']:.3f} N m.  Motor/prop lag {M.get('contra_lag_s')} s.", '',
              '| surface | hinge moment at full travel / servo (N m) | torque available (N m) | margin |', '|---|---|---|---|']
        out += [f"| {k} | {h['H_Nm_per_servo']:.4f} | {h['avail_Nm']:.4f} | {h['margin']:.2f} |" for k, h in a['hinge'].items()]
        if os.path.exists(os.path.join(WORK, 'actuators.json')): shutil.copy(os.path.join(WORK, 'actuators.json'), os.path.join(run_dir, 'actuators.json'))
    ct = jload(os.path.join(WORK, 'controls_tuning.json'))
    if ct and ct.get('status') == 'ok' and tier in ('medium', 'heavy'):
        T = ct['tuned']; L_ = T['loops']; B = T['baseline_loops']
        out += ['', f"## Julia controls tuning (85 mm GE cruise, servo/motor lags included; actuator model: **{T['actuator_source']}**)", '',
                '| loop | PM deg (tuned / baseline) | GM dB (tuned / baseline) | crossover rad/s | closed-loop bw / actuator bw | worst PM over h/c 0.2-0.5 |', '|---|---|---|---|---|---|']
        f = lambda v: 'n/a' if v is None else f'{v:.1f}'
        for k, l in L_.items():
            b = B.get(k, {}); out.append(f"| {k} | {f(l['pm_deg'])} / {f(b.get('pm_deg'))} | {f(l['gm_db'])} / {f(b.get('gm_db'))} | {f(l['wc_rad_s'])} | {f(l['bw_over_actuator_bw'])} | {f(l['pm_min_all_hc_deg'])} |")
        out += ['', 'Step tests (linear plant + servo rate limit / travel / 50 Hz sampling), design plant:', '', '| test | tuned | baseline gains |', '|---|---|---|']
        d = T['design_case']; tt, bb = T['timedomain']['tuned_' + d], T['timedomain']['baseline_' + d]
        out += [f"| 3 deg bank step: settle 5 % (s) | {fmtv(tt['roll_step']['settle5_s'], '{:.2f}')} | {fmtv(bb['roll_step']['settle5_s'], '{:.2f}')}{'' if bb['roll_step']['stable'] else ' (does not reach target)'} |",
                f"| 15 mm height step: overshoot % / settle 10 % (s) | {tt['height15mm']['overshoot_pct']:.1f} / {tt['height15mm']['settle10_s']:.1f} | {bb['height15mm']['overshoot_pct']:.1f} / {bb['height15mm']['settle10_s']:.1f} |"]
        gl = T['lua_gains']; ap_ = T['ardupilot_params']
        out += ['', '**Suggested ArduPilot params**: ' + ', '.join(f'{k} {v:.4g}' for k, v in ap_.items()), '', '**Suggested Lua (SGT_) gains**: ' + ', '.join(f'{k} {v:.4g}' for k, v in gl.items()),
                '', '(artifacts: tuned.parm, tuned_sets.txt, loops_bode.csv in this run folder; heavy SITL flies these gains when this stage passes)']
        for fn in ('tuned.parm', 'tuned_sets.txt', 'loops_bode.csv'):
            if os.path.exists(os.path.join(WORK, fn)): shutil.copy(os.path.join(WORK, fn), os.path.join(run_dir, fn))
        try: loops_figure(run_dir)
        except Exception as e: out.append(f'(loop figure failed: {e})')
        out += ['', '![loops](fig_loops.png)']
    return out

def loops_figure(run_dir):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, csv, collections
    rows = list(csv.DictReader(open(os.path.join(WORK, 'loops_bode.csv')))); D = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows: D[r['loop']][r['variant']].append((float(r['w_rad_s']), float(r['mag_db']), float(r['phase_deg'])))
    names = list(D); fig, ax = plt.subplots(2, len(names), figsize=(3.1 * len(names), 5.2), sharex=True)
    for j, n in enumerate(names):
        for var, col in (('tuned', 'C0'), ('baseline', 'C3')):
            if var in D[n]:
                w, m, ph = zip(*D[n][var]); ax[0, j].semilogx(w, m, color=col, label=var); ax[1, j].semilogx(w, ph, color=col)
        ax[0, j].axhline(0, color='k', lw=.6); ax[0, j].set_ylim(-40, 40); ax[1, j].axhline(-180, color='k', lw=.6); ax[1, j].set_ylim(-360, 90); ax[0, j].set_title(n, fontsize=9); ax[1, j].set_xlabel('rad/s'); ax[0, j].grid(alpha=.3); ax[1, j].grid(alpha=.3)
    ax[0, 0].set_ylabel('|L| dB'); ax[1, 0].set_ylabel('phase deg'); ax[0, 0].legend(fontsize=7); fig.tight_layout(); fig.savefig(os.path.join(run_dir, 'fig_loops.png'), dpi=100); plt.close(fig)

def update_index(rid, tier, st, M, nf, nw):
    p = os.path.join(PIPE, 'runs', 'index.md'); os.makedirs(os.path.dirname(p), exist_ok=True)
    hdr = '# Snoopy pipeline run history\n\n| run | tier | status | fails | warns | mass kg | CG %MAC | SM@85 | Vlift max | quick 20deg width | min float gap (SITL / quick) | report |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n'
    rows = open(p).read().split('\n') if os.path.exists(p) else hdr.split('\n')
    rows = [r for r in rows if not (r.startswith(f'| `{rid}` | {tier} |'))]     # a resumed run replaces its own row
    f = lambda k, fm='{:.3g}': fmtv(M.get(k), fm)
    line = f"| `{rid}` | {tier} | {st} | {nf} | {nw} | {f('mass_kg', '{:.4f}')} | {f('cg_pct_mac', '{:.1f}')} | {f('static_margin_85mm', '{:.3f}')} | {f('to_Vlift_max_mps', '{:.2f}')} | {f('qt_tsc4_width_m', '{:.1f}')} | {f('sitl_min_float_gap_mm', '{:.1f}')} / {f('qt_min_gap_mm', '{:.1f}')} | [{rid}/report_{tier}.md]({rid}/report_{tier}.md) |"
    body = [r for r in rows if r.strip() and not r.startswith('#') and r.startswith('|')][2:] if False else [r for r in rows if r.startswith('| `')]
    open(p, 'w').write(hdr + '\n'.join(body + [line]) + '\n')

def figures(tier, run_dir, M):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    D = jload(os.path.join(WORK, 'derivatives.json')); P_ = jload(os.path.join(WORK, 'params.json'))
    if tier == 'fast' and D and P_:
        sys.path.insert(0, os.path.dirname(__file__)); from fast import trim_point
        ks = sorted(D['tables'], key=float); MAC = P_['geometry']['wing']['MAC_m']; hc = [float(k) for k in ks]
        sm = [-D['tables'][k]['Cma'] / D['tables'][k]['CLa'] for k in ks]; de = [trim_point(D, P_, 12.5, k)['de_deg'] for k in ks]; al = [trim_point(D, P_, 12.5, k)['alpha_deg'] for k in ks]
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.6)); ax[0].plot(hc, sm, 'o-'); ax[0].axhline(0.08, color='r', ls='--', lw=1); ax[0].set_xlabel('h/c'); ax[0].set_ylabel('static margin (MAC)'); ax[0].set_title(f"static margin, CG {P_['cg']['pct_mac']:.1f} % MAC"); ax[0].grid(alpha=.3)
        ax[1].plot(hc, de, 's-', label='elevator (deg, +TE down)'); ax[1].plot(hc, al, 'o-', label='alpha (deg)'); ax[1].set_xlabel('h/c'); ax[1].set_title('trim @ 12.5 m/s'); ax[1].legend(); ax[1].grid(alpha=.3)
        fig.tight_layout(); fig.savefig(os.path.join(run_dir, 'fig_stability_trim.png'), dpi=110); plt.close(fig)
    if tier in ('medium', 'heavy'):
        q = jload(os.path.join(WORK, 'quickturn.json')); s_ = jload(os.path.join(WORK, 'sitl_turns.json'))
        if q:
            sc = q['scenarios']; names = list(sc); import numpy as np; x = np.arange(len(names)); fig, ax = plt.subplots(figsize=(9, 3.8))
            ax.bar(x - 0.27, [sc[n]['width_m'] for n in names], 0.27, label='quick model'); ax.bar(x, [sc[n].get('sitl_ref_width_m', 0) for n in names], 0.27, label='SITL ref 2026-12-06')
            if s_ and s_.get('per_run'): ax.bar(x + 0.27, [s_['per_run'].get(n, {}).get('width_m', 0) for n in names], 0.27, label='SITL this run')
            ax.set_xticks(x); ax.set_xticklabels([n.split('_')[0] for n in names]); ax.set_ylabel('180 deg turn width (m)'); ax.set_yscale('log'); ax.legend(); ax.grid(alpha=.3); fig.tight_layout(); fig.savefig(os.path.join(run_dir, 'fig_turn_widths.png'), dpi=110); plt.close(fig)

def page_pdf(tier, run_dir, rid, st, rows, M, latest, base):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.backends.backend_pdf import PdfPages
    fig = plt.figure(figsize=(8.27, 11.69)); fig.suptitle(f'Snoopy CI - {tier.upper()} tier - {st}', fontsize=15, fontweight='bold', y=0.985)
    fig.text(0.05, 0.955, f'run {rid}   git {git_sha()}', fontsize=9, color='#555')
    ax = fig.add_axes([0.04, 0.50, 0.92, 0.44]); ax.axis('off')
    bad = [r for r in rows if r['result'] in ('FAIL', 'OPEN', 'WARN')] + [r for r in rows if r['result'] == 'PASS']
    cells = [[r['result'], r['id'], r['metric'][:30], fmtv(r['actual'], '{:.4g}'), f"{r['op']} {r['value']}"] for r in bad[:26]]
    if cells:
        tb = ax.table(cellText=cells, colLabels=['result', 'gate', 'metric', 'value', 'limit'], loc='upper center', cellLoc='left', colWidths=[0.08, 0.2, 0.32, 0.12, 0.2]); tb.auto_set_font_size(False); tb.set_fontsize(7.2); tb.scale(1, 1.15)
        for i, r in enumerate(bad[:26], 1):
            col = {'FAIL': '#f4b6b6', 'OPEN': '#f7c9a0', 'WARN': '#fde7a8', 'PASS': '#d4edda'}.get(r['result'], 'white'); tb[i, 0].set_facecolor(col)
    ax2 = fig.add_axes([0.04, 0.05, 0.92, 0.40]); ax2.axis('off')
    kc = [[lab, fmtv(M.get(k), f), fmtv((latest.get(k) or {}).get('value'), f), delta(M.get(k), (latest.get(k) or {}).get('value'), f), fmtv(base.get(k), f)] for k, lab, f, u in KEY if k in M]
    if kc:
        tb = ax2.table(cellText=kc, colLabels=['metric', 'now', 'previous', 'change', 'baseline v6.6'], loc='upper center', cellLoc='left', colWidths=[0.38, 0.14, 0.14, 0.14, 0.18]); tb.auto_set_font_size(False); tb.set_fontsize(7.5); tb.scale(1, 1.2)
    with PdfPages(os.path.join(run_dir, f'report_{tier}.pdf')) as pdf: pdf.savefig(fig)
    fig.savefig(os.path.join(run_dir, f'summary_{tier}.png'), dpi=110); plt.close(fig)

if __name__ == '__main__':
    {'gates': lambda: cmd_gates(sys.argv[2]), 'build': lambda: cmd_build(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
