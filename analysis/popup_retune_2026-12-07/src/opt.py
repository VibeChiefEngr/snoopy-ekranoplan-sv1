"""Large-signal banked pop-up retune: cost over turn (45 deg pop-up) + hop + hold (gusts/chop) + small-signal step.
usage: opt.py OUTDIR [NPROC] [qfix]   resumable: appends to OUTDIR/evals.jsonl"""
import sys, os, json, math, random, statistics as S, time
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plant
IT7 = dict(K_TH=3.0, K_H=1.5, K_GAM=4.0, K_GAM_GE=1.5, I_GAM=0.5, SINK=0.6, K_V=10.0, I_V=4.0,
           PTCH_RATE_FF=0.70, PTCH_RATE_P=0.20, PTCH_RATE_I=0.10, PTCH_RATE_D=0.003)
BOX = dict(K_TH=(1.5, 6.0), K_H=(0.5, 3.0), K_GAM=(1.0, 8.0), K_GAM_GE=(0.5, 4.0), I_GAM=(0.05, 2.0), SINK=(0.3, 1.0),
           K_V=(5.0, 25.0), I_V=(1.0, 15.0), PTCH_RATE_FF=(0.3, 1.2), PTCH_RATE_P=(0.05, 0.6), PTCH_RATE_I=(0.02, 0.8), PTCH_RATE_D=(0.0005, 0.006))
QFIX = os.environ.get('SNOOPY_QFIX') == '1'
def vb(seed): return -0.6 + random.Random(seed * 7919 + 1).uniform(-0.3, 0.3)
def zeta_from_os(os_):
    if os_ <= 1e-3: return 1.0
    l = math.log(os_); return -l / math.sqrt(math.pi ** 2 + l * l)
def evaluate(G, nturn=8, nhop=3, nhold=3, seed0=1000):
    m = dict(turn_gap=[], turn_strike=0, turn_div=0, hop_gap=[], hop_strike=0, hold_sd=[], hold_gap=[], hold_mean=[], settle=[])
    runs = [('turn', 0, False)] + [('turn', seed0 + i, True) for i in range(nturn)] + [('hop', seed0 + 500 + i, True) for i in range(nhop)]
    for mode, sd, disp in runs:
        o, _ = plant.run(sd, disp=disp, mode=mode, gains='it7', GC=G, vbias=vb(sd) if disp else -0.6, qfix=QFIX)
        g = o['min_gap'] * 1000
        if mode == 'turn':
            m['turn_gap'].append(g); m['turn_strike'] += o['strikes'] > 0; m['turn_div'] += o.get('diverged', 0)
            m['settle'].append(o['t_settle'] if o['t_settle'] is not None else 15.0)
        else: m['hop_gap'].append(g); m['hop_strike'] += o['strikes'] > 0
    for i in range(nhold):
        sd = seed0 + 800 + i
        o, _ = plant.run(sd, disp=True, mode='hold', gains='it7', GC=G, T_END=35, gust_scale=1.0, vbias=vb(sd), qfix=QFIX)
        h = [x[1] * 1000 for x in o['hold'] if x[0] > 15]; gp = [x[2] * 1000 for x in o['hold'] if x[0] > 15]
        if o.get('diverged') or not h: m['hold_sd'].append(99); m['hold_gap'].append(-20); m['hold_mean'].append(0); continue
        m['hold_sd'].append(S.pstdev(h)); m['hold_gap'].append(min(gp)); m['hold_mean'].append(S.mean(h))
    # small-signal: +15 mm step in hold, nominal, no disturbances
    o, _ = plant.run(0, disp=False, mode='step', gains='it7', GC=G, T_END=30, qfix=QFIX)
    tr = [(x[0], x[1]) for x in o['hold']]
    if o.get('diverged') or not tr: tr = [(t, 0.0) for t in range(31)]
    lc = [h for t, h in tr if 12.0 < t < 20.0]; m['lc_sd'] = S.pstdev(lc) * 1000 if lc else 99; m['nom_mean'] = S.mean(lc) * 1000 if lc else 0
    pre = S.mean([h for t, h in tr if 17.0 < t < 20.0]); fin = S.mean([h for t, h in tr if 26.0 < t])
    stepd = fin - pre; post = [h for t, h in tr if t >= 20.0]
    os_ = (max(post) - fin) / stepd if post and stepd > 0.005 else 1.0
    m['step_os'] = os_; m['zeta'] = zeta_from_os(os_); m['step_dh_mm'] = stepd * 1000
    # cost
    c = 0.0
    for g in m['turn_gap'] + m['hop_gap']: c += 2.0 * max(0.0, 30.0 - g) ** 1.0 + 0.05 * max(0.0, 80.0 - g)
    c += 150.0 * (m['turn_strike'] + m['hop_strike']) + 400.0 * m['turn_div']
    c += 3.0 * S.mean(m['hold_sd']) + 4.0 * sum(max(0.0, 25.0 - g) for g in m['hold_gap']) + 1.0 * sum(max(0.0, abs(x - 85) - 8) for x in m['hold_mean'])
    c += 60.0 * max(0.0, 0.45 - m['zeta']) + 15.0 * max(0.0, 0.004 - stepd) * 1000
    c += 0.5 * S.mean(m['settle']) + 3.0 * m['lc_sd']
    m['cost'] = c; m['n_runs'] = len(runs) + nhold + 1
    return m
def job(args):
    G, tag = args
    try: m = evaluate(G)
    except Exception as e: m = dict(cost=1e6, err=repr(e))
    return dict(tag=tag, G=G, **{k: v for k, v in m.items()})
def sample(rnd, center=None, scale=None):
    G = {}
    for k, (lo, hi) in BOX.items():
        if center is None: v = math.exp(rnd.uniform(math.log(lo), math.log(hi)))
        else: v = center[k] * math.exp(rnd.gauss(0, scale))
        G[k] = round(min(hi, max(lo, v)), 4)
    return G
if __name__ == '__main__':
    od = sys.argv[1]; npr = int(sys.argv[2]) if len(sys.argv) > 2 else 7; QFIX = os.environ.get('SNOOPY_QFIX') == '1'
    os.makedirs(od, exist_ok=True); fn = f'{od}/evals.jsonl'
    done = [json.loads(l) for l in open(fn)] if os.path.exists(fn) else []
    def log(rows):
        with open(fn, 'a') as f:
            for r in rows: f.write(json.dumps(r) + '\n')
        done.extend(rows)
    rnd = random.Random(42 + len(done))
    with mp.get_context('fork').Pool(npr) as pool:
        if not any(r['tag'] == 'it7' for r in done): log(pool.map(job, [(IT7, 'it7')]))
        # stage 1: global log-uniform + local around it7
        n1 = sum(r['tag'].startswith('s1') for r in done)
        while n1 < 560:
            batch = [(sample(rnd) if i % 2 else sample(rnd, IT7, 0.35), f's1_{n1 + i}') for i in range(56)]
            log(pool.map(job, batch)); n1 += 56
            best = min(done, key=lambda r: r['cost']); print(time.strftime('%H:%M:%S'), 's1', n1, 'best', round(best['cost'], 1), best['tag'], flush=True)
        # stage 2: (mu, lambda) refinement from top 8, shrinking scale
        for rd in range(8):
            if any(r['tag'].startswith(f's2r{rd}_') for r in done): continue
            top = sorted(done, key=lambda r: r['cost'])[:8]; sc = 0.25 * (0.8 ** rd)
            batch = [(sample(rnd, top[i % 8]['G'], sc), f's2r{rd}_{i}') for i in range(56)]
            log(pool.map(job, batch))
            best = min(done, key=lambda r: r['cost']); print(time.strftime('%H:%M:%S'), 's2', rd, 'best', round(best['cost'], 1), best['tag'], flush=True)
    top = sorted(done, key=lambda r: r['cost'])[:12]
    json.dump(top, open(f'{od}/top12.json', 'w'), indent=1); print('DONE', flush=True)
