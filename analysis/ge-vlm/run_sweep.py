"""run_sweep.py - full ground-effect sweep for the 1:30 A-90 Orlyonok model.
Writes results/*.json. Run:  python3 run_sweep.py  (about 20-30 min on 4 cores)."""
import json, time, sys, os
import numpy as np
from multiprocessing import Pool
from analysis import run_case, derivatives

H = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.10, 0.125, 0.15, 0.20, 0.30, 0.50, 0.75, 1.00]
ALPHAS = [2.0, 4.0, 6.0, 8.0]
FREE = 50.0   # "free air" flag value for h (ground off)

A90 = {
    'W':            dict(config='a90'),
    'W+EP0.015':    dict(config='a90', ep_gap=0.015),
    'W+EP0.025':    dict(config='a90', ep_gap=0.025),
    'W+EP0.05':     dict(config='a90', ep_gap=0.05),
    'W+T':          dict(config='a90', tail=True),
    'W+EP0.025+T':  dict(config='a90', ep_gap=0.025, tail=True),
    'W+EP0.015+T':  dict(config='a90', ep_gap=0.015, tail=True),
}


def mesh(h):
    return dict(nx=24, ny=28) if h < 0.2 else dict(nx=16, ny=28)


def task(args):
    name, kw, h = args
    t0 = time.time()
    ground = h < FREE
    m = mesh(h) if ground else dict(nx=16, ny=28)
    rows = []
    for a in ALPHAS:
        r = run_case(h if ground else 5.0, a, ground=ground, **kw, **m)
        r.update(cfg=name, kind='polar', free=not ground)
        rows.append(r)
    if ground:
        for a in ([4.0, 6.0] if kw.get('tail') else [4.0]):
            d = derivatives(h, a, **kw, **m)
            d.update(cfg=name, kind='deriv', free=False)
            rows.append(d)
    else:
        # free-air alpha derivative only (no h dependence)
        p = run_case(5.0, 4.25, ground=False, **kw, **m); n = run_case(5.0, 3.75, ground=False, **kw, **m)
        CLth = (p['CL'] - n['CL']) / np.radians(0.5); Cmth = (p['Cm'] - n['Cm']) / np.radians(0.5)
        rows.append(dict(cfg=name, kind='deriv', free=True, h=np.inf, theta=4.0,
                         CL_th=CLth, Cm_th=Cmth, X_th=-Cmth / CLth))
    print(f'{name:12s} h={h:<6} {time.time()-t0:6.1f}s', flush=True)
    return [{k: (float(v) if isinstance(v, (np.floating, float, int)) and not isinstance(v, bool) else v)
             for k, v in r.items()} for r in rows]


def book_tasks():
    """Rectangular wings for direct comparison with the book."""
    T = []
    # eq 9.30 check: rectangular, no endplates, lambda = 1 and 3.2576
    for lam in (1.0, 3.2576):
        for h in H:
            T.append(('rect%.2f' % lam, dict(config='rect', rect=(lam, 1.0)), h))
        T.append(('rect%.2f' % lam, dict(config='rect', rect=(lam, 1.0)), FREE))
    return T


def book_fig_tasks(args):
    """Fig 9.5 (lambda=1, h=0.1, gaps) and Fig 9.4 (lambda=0.8, endplate depth 0.06)."""
    kind, kw, h = args
    rows = []
    for a in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0):
        r = run_case(h, a, ground=True, nx=24, ny=20, nz=8, **kw)
        r.update(cfg=kind, kind='polar', free=False, h=h,
                 ep_gap=kw.get('ep_gap'), ep_depth=kw.get('ep_depth'))
        rows.append({k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in r.items()})
    print(kind, h, kw.get('ep_gap'), kw.get('ep_depth'), flush=True)
    return rows


if __name__ == '__main__':
    os.makedirs('results', exist_ok=True)
    nproc = int(os.environ.get('NPROC', 4))
    tasks = []
    for name, kw in A90.items():
        for h in H:
            if 'ep_gap' in kw and h < kw['ep_gap'] + 0.005:
                continue
            tasks.append((name, kw, h))
        if 'ep_gap' not in kw:
            tasks.append((name, kw, FREE))
    tasks += book_tasks()
    fig = []
    for g in (0.015, 0.025, 0.035, None):
        kw = dict(config='rect', rect=(1.0, 1.0)); 
        if g is not None: kw['ep_gap'] = g
        fig.append(('fig9.5', kw, 0.10))
    for h in (0.07, 0.075, 0.08, 0.09):
        fig.append(('fig9.4', dict(config='rect', rect=(0.8, 1.0), ep_depth=0.06), h))
    t0 = time.time()
    with Pool(nproc) as p:
        res = p.map(task, tasks, chunksize=1)
        resf = p.map(book_fig_tasks, fig, chunksize=1)
    rows = [r for rr in res for r in rr]
    json.dump(rows, open('results/sweep.json', 'w'))
    json.dump([r for rr in resf for r in rr], open('results/book_figs.json', 'w'))
    print('done', len(rows), f'{time.time()-t0:.0f}s')
