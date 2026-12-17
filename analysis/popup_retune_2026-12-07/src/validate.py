"""Wide MC check of chosen candidates on fresh seeds (not used in the sweep). usage: validate.py cands.json OUT.json [NPROC]"""
import sys, os, json, statistics as S
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plant, opt
def one(a):
    tag, G, mode, sd, qfix = a
    if mode == 'hold':
        o, _ = plant.run(sd, disp=True, mode='hold', gains='it7', GC=G, T_END=35, vbias=opt.vb(sd), qfix=qfix)
        h = [x[1] * 1000 for x in o['hold'] if x[0] > 15]; g = [x[2] * 1000 for x in o['hold'] if x[0] > 15]
        return dict(tag=tag, mode=mode, seed=sd, div=o.get('diverged', 0), sd=S.pstdev(h) if h else None, mean=S.mean(h) if h else None, gap=min(g) if g else None)
    o, _ = plant.run(sd, disp=True, mode=mode, gains='it7', GC=G, vbias=opt.vb(sd), qfix=qfix)
    return dict(tag=tag, mode=mode, seed=sd, div=o.get('diverged', 0), gap=o['min_gap'] * 1000, strikes=o['strikes'], peak=o['peak_h'] * 1000, minV=o['minV'])
if __name__ == '__main__':
    C = json.load(open(sys.argv[1])); npr = int(sys.argv[3]) if len(sys.argv) > 3 else 7
    jobs = []
    for tag, c in C.items():
        G, qf = c['G'], c.get('qfix', False)
        jobs += [(tag, G, 'turn', int(os.environ.get('SEED0',5000)) + i, qf) for i in range(int(os.environ.get('NTURN',100)))] + [(tag, G, 'hop', int(os.environ.get('SEED0',5000)) + 1000 + i, qf) for i in range(int(os.environ.get('NHOP',40)))] + [(tag, G, 'hold', int(os.environ.get('SEED0',5000)) + 2000 + i, qf) for i in range(int(os.environ.get('NHOLD',30)))]
    with mp.get_context('fork').Pool(npr) as p: rows = p.map(one, jobs, chunksize=4)
    summ = {}
    for tag in C:
        r = [x for x in rows if x['tag'] == tag]; s = {}
        for mode in ('turn', 'hop'):
            q = [x for x in r if x['mode'] == mode]; g = sorted(x['gap'] for x in q)
            s[mode] = dict(n=len(q), touch_frac=sum(x['strikes'] > 0 for x in q) / len(q), div=sum(x['div'] for x in q), gap_p5=g[len(g) // 20], gap_med=g[len(g) // 2], peak_med=sorted(x['peak'] for x in q)[len(q) // 2])
        q = [x for x in r if x['mode'] == 'hold' and not x['div'] and x['sd'] is not None]
        NH = int(os.environ.get('NHOLD',30)); s['hold'] = dict(n=NH, div=NH - len(q), sd_med=S.median([x['sd'] for x in q]) if q else None, mean_med=S.median([x['mean'] for x in q]) if q else None,
                         touch_frac=sum(x['gap'] < 0 for x in q) / NH + (NH - len(q)) / NH, gap_p5=sorted(x['gap'] for x in q)[len(q) // 20] if q else None, sd_p95=sorted(x['sd'] for x in q)[int(len(q) * .95)] if q else None)
        summ[tag] = s; print(tag, json.dumps(s), flush=True)
    json.dump(dict(summary=summ, cands=C), open(sys.argv[2], 'w'), indent=1)
