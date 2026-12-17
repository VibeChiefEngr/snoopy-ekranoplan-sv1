"""run_rev2.py - GE VLM sweep for the REV 2 tail (see geometry_rev2.py). Writes results_rev2/sweep_rev2.json.
   python3 run_rev2.py   (NPROC env, default 7)"""
import json, time, os, sys
import numpy as np
from multiprocessing import Pool
import geometry_rev2            # must precede analysis
from analysis import run_case, derivatives

H = [0.04, 0.06, 0.08, 0.10, 0.125, 0.15, 0.20, 0.30, 0.50, 1.00]
FREE = 50.0
ALPHAS = [2.0, 4.0, 6.0, 8.0]
CFG = {'W+T': dict(config='a90', tail=True, nyt=20),
       'W+EP0.025+T': dict(config='a90', ep_gap=0.025, tail=True, nyt=20)}
INC = [-8.0, -5.0, -2.0, 1.0]

def mesh(h): return dict(nx=24, ny=28) if h < 0.2 else dict(nx=16, ny=28)
clean = lambda r: {k: (float(v) if isinstance(v, (np.floating, float, int)) and not isinstance(v, bool) else v) for k, v in r.items()}

def task(a):
    kind, name, kw, h, inc = a; t0 = time.time(); rows = []
    ground = h < FREE; m = mesh(h) if ground else dict(nx=16, ny=28)
    kk = dict(kw, **m)
    if inc is not None: kk['tail_inc'] = inc
    for al in ALPHAS:
        r = run_case(h if ground else 5.0, al, ground=ground, **kk)
        r.update(cfg=name, kind='polar', free=not ground, tail_inc=inc if inc is not None else -2.0); rows.append(r)
    if kind == 'sweep' and ground:
        for al in (4.0, 6.0):
            d = derivatives(h, al, **kk); d.update(cfg=name, kind='deriv', free=False); rows.append(d)
    if kind == 'sweep' and not ground:
        p = run_case(5.0, 4.25, ground=False, **kk); n = run_case(5.0, 3.75, ground=False, **kk)
        CLth = (p['CL'] - n['CL']) / np.radians(0.5); Cmth = (p['Cm'] - n['Cm']) / np.radians(0.5)
        rows.append(dict(cfg=name, kind='deriv', free=True, h=np.inf, theta=4.0, CL_th=CLth, Cm_th=Cmth, X_th=-Cmth / CLth))
    print(f'{kind} {name:12s} h={h:<6} inc={inc} {time.time()-t0:6.1f}s', flush=True)
    return [clean(r) for r in rows]

if __name__ == '__main__':
    os.makedirs('results_rev2', exist_ok=True)
    tasks = []
    for n, kw in CFG.items():
        for h in H:
            if 'ep_gap' in kw and h < kw['ep_gap'] + 0.005: continue
            tasks.append(('sweep', n, kw, h, None))
        tasks.append(('sweep', n, kw, FREE, None))
    for h in (0.10, 0.15, 0.20):
        for i in INC:
            if i != -2.0: tasks.append(('inc', 'W+T', CFG['W+T'], h, i))
    t0 = time.time()
    with Pool(int(os.environ.get('NPROC', 7))) as p:
        res = p.map(task, tasks, chunksize=1)
    rows = [r for rr in res for r in rr]
    json.dump(rows, open('results_rev2/sweep_rev2.json', 'w'))
    print('done', len(rows), f'{time.time()-t0:.0f}s')
