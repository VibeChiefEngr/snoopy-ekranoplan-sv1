#!/usr/bin/env python3
"""Read-only mirror of the Dyad model outputs on the mini (the compute node) into analysis/dyad_ingest_*/outputs/, plus conversion of the propulsion step response to the pipeline contract.
  python lib/dyad_sync.py            -> scp (read-only, best effort, 20 s timeouts) the files listed in pipeline.json 'dyad', then convert
  python lib/dyad_sync.py convert    -> only convert (no network)
Nothing is ever written on the mini.  Failure to reach the mini is NOT an error (the last mirror is used).  SNOOPY_NO_REMOTE=1 skips the network.
Contract produced for lib/actuators.py:
  outputs/s1_electrical/propulsion_step.csv      (t_s,thrust_frac)  contra, worst SOC (largest 63 % time)       -> propulsion.contra_lag_s
  outputs/s1_electrical/propulsion_step_edf.csv  (t_s,thrust_frac)  EDF,    worst SOC                          -> propulsion.edf_lag_s
  outputs/s1_electrical/propulsion_dyad.json     63 % times, rise times, -3 dB BW and phase lag at 1/2/5/10 Hz per unit/SOC (from c_step_response_summary.csv, c_chirp_summary.csv)
The servo contract (outputs/sA_airframe_servos/{actuators_for_pipeline.json,servo_bode.csv,propulsion_step.csv}) is mirrored as-is when it appears."""
import os, sys, csv, json, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *

def local_dir(): return P(CFG['paths']['dyad_ingest_dir'])

def sync():
    if os.environ.get('SNOOPY_NO_REMOTE') == '1': return 'skipped (SNOOPY_NO_REMOTE=1)'
    d = CFG['dyad']; ssh = ['ssh', '-F', CFG['hosts']['ssh_config'], '-o', 'ConnectTimeout=10', '-o', 'BatchMode=yes']; got = []; root = d['remote_root']
    for sub in d['sync_dirs']:
        dst = os.path.join(local_dir(), 'outputs', sub)
        if sub in d['sync_files']: files = d['sync_files'][sub]
        else:                                                             # servo contract dir: list it, mirror everything small
            try:
                ls = subprocess.run(ssh + [d['host'], f"ls -1 '{root}/{sub}' 2>/dev/null"], capture_output=True, text=True, timeout=20).stdout.split()
            except Exception: ls = []
            files = [f for f in ls if f.endswith(('.json', '.csv', '.md'))]
        if not files: continue
        os.makedirs(dst, exist_ok=True)
        for f in files:
            try:
                r = subprocess.run(['scp', '-F', CFG['hosts']['ssh_config'], '-o', 'ConnectTimeout=10', '-o', 'BatchMode=yes', f"{d['host']}:{root}/{sub}/{f}", os.path.join(dst, f)], capture_output=True, timeout=30)
                if r.returncode == 0: got.append(f'{sub}/{f}')
            except Exception: pass
    return f'{len(got)} files mirrored'

def _series(path, unit, soc):
    t, T, th = [], [], []
    for r in csv.DictReader(open(path)):
        if r['unit'] == unit and abs(float(r['SOC']) - soc) < 1e-6: t.append(float(r['t_s'])); T.append(float(r['T_N'])); th.append(float(r['throttle']))
    return t, T, th

def convert():
    od = os.path.join(local_dir(), 'outputs', 's1_electrical'); ts = os.path.join(od, 'c_step_response_timeseries.csv'); sm = os.path.join(od, 'c_step_response_summary.csv')
    if not (os.path.exists(ts) and os.path.exists(sm)): return None
    S = list(csv.DictReader(open(sm))); info = {'step_response': S}
    ch = os.path.join(od, 'c_chirp_summary.csv')
    if os.path.exists(ch): info['chirp'] = list(csv.DictReader(open(ch)))
    for unit, fn in (('contra', 'propulsion_step.csv'), ('edf', 'propulsion_step_edf.csv')):
        worst = max((r for r in S if r['unit'] == unit), key=lambda r: float(r['time_constant_63_s']))       # slowest SOC = conservative lag
        t, T, th = _series(ts, unit, float(worst['SOC'])); j0 = next(i for i in range(1, len(th)) if th[i] != th[0]) - 1          # last sample before the throttle command steps
        t0 = t[j0]; T0, T1 = T[j0], T[-1]
        with open(os.path.join(od, fn), 'w') as fh:
            fh.write('t_s,thrust_frac\n')
            for a, b in zip(t, T):
                if a >= t0: fh.write(f'{a - t0:.4f},{(b - T0) / (T1 - T0):.5f}\n')
        info[f'{unit}_worst_soc'] = float(worst['SOC']); info[f'{unit}_tau63_s'] = float(worst['time_constant_63_s'])
    jdump(info, os.path.join(od, 'propulsion_dyad.json')); return info

if __name__ == '__main__':
    if not (len(sys.argv) > 1 and sys.argv[1] == 'convert'): print('dyad sync:', sync())
    i = convert(); print('propulsion:', None if i is None else {k: v for k, v in i.items() if k.endswith(('tau63_s', 'soc'))})
