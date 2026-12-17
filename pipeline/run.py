#!/usr/bin/env python3
"""Snoopy CI orchestrator.   python pipeline/run.py <fast|medium|heavy|all> [--override] [--dry-run] [--force] [--no-commit]
                              python pipeline/run.py status | plan | stamp-cad | stamp-openfoam | baseline | watch-once
Creates runs/<timestamp>_<gitsha>/, runs the doit graph for the tier, then writes the tier report(s) + outbox note + runs/index.md row."""
import os, sys, subprocess, time, json, shutil, hashlib, glob
PIPE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(PIPE); sys.path.insert(0, os.path.join(PIPE, 'lib'))
from pcommon import *
import pcommon
TIERS = ['fast', 'medium', 'heavy']
def doit(*args, env=None):
    e = dict(os.environ, **(env or {})); return subprocess.run([sys.executable, '-m', 'doit', *args], cwd=PIPE, env=e)
def run_dirname():
    sha = git_sha(); return time.strftime('%Y%m%d-%H%M%S') + '_' + sha.replace('+', '-')
def make_run(tier_list, override=False, env_extra=None):
    rid = os.environ.get('SNOOPY_RESUME_RUN') or run_dirname(); rd = os.path.join(PIPE, 'runs', rid); os.makedirs(rd, exist_ok=True)
    env = dict(SNOOPY_RUN_ID=rid, SNOOPY_OVERRIDE='1' if override else '0', **(env_extra or {}))
    jdump(dict(run=rid, git=git_sha(), started=time.strftime('%Y-%m-%d %H:%M:%S'), tiers=tier_list, override=override), os.path.join(rd, 'run.json'))
    shutil.copy(os.path.join(PIPE, 'inputs', 'overrides.json'), os.path.join(rd, 'overrides.json'))
    return rid, rd, env
def main():
    a = sys.argv[1:]; cmd = a[0] if a else 'fast'; override = '--override' in a
    if cmd in ('fast', 'medium', 'heavy', 'all'):
        tiers = TIERS if cmd == 'all' else [cmd]; top = 'heavy' if cmd == 'all' else cmd
        if '--dry-run' in a: return plan(top)
        if '--force' in a: doit('forget')
        try:                                                  # refresh the read-only mirror of the Dyad outputs on the mini (best effort; never blocks)
            import dyad_sync; print('dyad sync:', dyad_sync.sync()); dyad_sync.convert()
        except Exception as e: print('dyad sync skipped:', e)
        rid, rd, env = make_run(tiers, override)
        os.environ.update(env); pcommon.os.environ.update(env)
        rc = doit(top, env=env).returncode
        # report every tier that was part of the target (each tier posts its own short report)
        import report
        for t in TIERS[:TIERS.index(top) + 1]:
            if t != 'fast' and not any(os.path.exists(os.path.join(WORK, s + '.json')) for s in report.STAGES[t]): continue
            report.cmd_build(t, rd)
        for f_ in ('tuned.parm', 'tuned_sets.txt', 'tuned_dyad.parm', 'tuned_dyad_sets.txt', 'tuned_dyad_gains.json', 'derivatives.json', 'params.json', 'controls_tuning.json', 'actuators.json'):       # stable hand-off: pipeline/runs/latest/tuned.parm (+ the inputs that produced it)
            if os.path.exists(os.path.join(WORK, f_)): shutil.copy(os.path.join(WORK, f_), os.path.join(rd, f_))
        subprocess.run(['ln', '-sfn', rd, os.path.join(PIPE, 'runs', 'latest')])
        mj = jload(os.path.join(rd, 'metrics.json'), {}); st = mj.get('_tiers', {})
        if rc != 0:                       # a stage crashed: its stale output was deleted before it ran, so name it; never report PASS on missing data
            for t in TIERS[:TIERS.index(top) + 1]:
                if t == 'heavy' or t not in st: continue
                miss = [s_ for s_ in report.STAGES[t] if not os.path.exists(os.path.join(WORK, s_ + '.json')) and s_ not in ('openfoam', 'dyad_block')]
                if miss: st[t] = 'ERROR (stage failed: ' + ', '.join(miss) + ')'
            mj['_tiers'] = st; jdump(mj, os.path.join(rd, 'metrics.json'))
        print('tier status:', st)
        sys.exit(0 if all(not v.startswith(('FAIL', 'ERROR')) for v in st.values()) else 1)
    elif cmd == 'plan': plan(a[1] if len(a) > 1 else 'heavy')
    elif cmd == 'status': subprocess.run([sys.executable, '-m', 'doit', 'list', '--all', '--status'], cwd=PIPE)
    elif cmd == 'stamp-cad':
        st = dict(note='sha256[:16] of CAD sources at the time the item-level mass CSV was exported', mass_csv=CFG['paths']['mass_csv'], sources={p: sha256(P(p)) for p in CFG['paths']['cad_sources'] if os.path.exists(P(p))})
        jdump(st, P(CFG['paths']['cad_export_stamp'])); print('CAD export stamp updated')
    elif cmd == 'stamp-openfoam':
        h = need('params')['geometry']['aero_geometry_hash']; jdump(dict(aero_geometry_hash=h, note='aero geometry hash when the OpenFOAM tables were produced'), os.path.join(PIPE, 'inputs', 'openfoam_geometry_stamp.json')); print('openfoam stamp ->', h)
    elif cmd == 'baseline':
        d = jload(os.path.join(PIPE, 'runs', 'latest', 'metrics.json')); os.makedirs(os.path.join(PIPE, 'baselines', 'v6.6'), exist_ok=True)
        d.pop('_tiers', None); jdump(d, os.path.join(PIPE, 'baselines', 'v6.6', 'metrics.json')); print('baseline metrics frozen from runs/latest')
    else: print(__doc__)
def plan(top):
    """dry run: which stages WOULD rerun (inputs changed or upstream rerun), nothing is executed"""
    sys.path.insert(0, PIPE); import dodo
    out = subprocess.run([sys.executable, '-m', 'doit', 'list', '--all', '--status'], cwd=PIPE, capture_output=True, text=True).stdout
    stat = {}
    for l in out.splitlines():
        p = l.split()
        if len(p) >= 2 and p[0] in ('R', 'U', 'I'): stat[p[1]] = p[0]
    g = {n[5:]: getattr(dodo, n)() for n in dir(dodo) if n.startswith('task_')}
    need = set(); stack = [top]
    while stack:
        t = stack.pop()
        if t in need: continue
        need.add(t); stack += g[t].get('task_dep', [])
    order = []; seen = set()
    def visit(t):
        if t in seen: return
        seen.add(t)
        for d in g[t].get('task_dep', []): visit(d)
        order.append(t)
    visit(top); will = set(); lines = []
    for t in order:
        if t not in need: continue
        deps = [os.path.basename(f)[:-5] for f in g[t].get('file_dep', []) if os.path.dirname(f) == WORK and f.endswith('.json')]
        gate = t.startswith('gate_'); grp = not g[t].get('actions')
        why = 'inputs changed' if stat.get(t) == 'R' else ('upstream ' + ','.join(d for d in deps if d in will) if any(d in will for d in deps) else '')
        if gate: run = True; why = 'always evaluated'
        elif grp: run = False
        else: run = bool(why)
        if run and not gate: will.add(t)
        where = (g[t].get('doc', '')[1:].split(']')[0].split('/')[-1] if g[t].get('doc', '').startswith('[') else '')
        if not grp: lines.append(f"  {'RUN ' if run else 'skip'}  {t:<14} {('(' + where + ') ') if where else ''}{'<- ' + why if why else '(up to date)'}")
    print(f'DRY RUN for target `{top}` (nothing executed):'); print('\n'.join(lines)); print(f'{len(will)} stage(s) would run')
if __name__ == '__main__': main()
