#!/usr/bin/env python3
"""Stage runners for the MEDIUM/HEAVY tiers that go through the minis, plus advisory stages.  usage: stages.py <stage>
Exit code 75 = DEFERRED (minis busy with renders / another job): the run is marked pending and the watcher retries later."""
import os, sys, re, csv, json, math, shutil, subprocess, tempfile, time
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import remote
HOSTS = [h for h in os.environ['SNOOPY_HEAVY_HOSTS'].split(',') if h] if os.environ.get('SNOOPY_HEAVY_HOSTS') else CFG['hosts']['heavy']     # SNOOPY_HEAVY_HOSTS=the compute node pins every heavy stage to one mini
WAIT = int(os.environ.get('SNOOPY_QUEUE_WAIT_S', '0'))     # 0 = defer immediately; >0 = poll the minis up to N seconds (watcher mode uses 0)

def deferred(stage, info):
    stage_out(stage, dict(remote=info), {}, status='deferred', notes=[f"DEFERRED: minis busy ({info.get('reason')}). The watcher retries automatically."]); print('DEFERRED', info); sys.exit(remote.DEFERRED)

def remote_stage(stage, payload, entry, timeout, kind='heavy', hosts=None):
    if os.environ.get('SNOOPY_NO_REMOTE') == '1': deferred(stage, dict(reason='remote execution disabled (SNOOPY_NO_REMOTE=1)'))
    fetch = os.path.join(WORK, 'remote', stage); shutil.rmtree(fetch, ignore_errors=True); os.makedirs(fetch)
    log = os.path.join(WORK, 'remote', stage + '.log')
    rc, info = remote.run_remote(stage, payload, entry, fetch, hosts or HOSTS, WAIT, timeout, log)
    if rc == remote.DEFERRED: deferred(stage, info)
    if rc != 0: stage_out(stage, dict(remote=info), {}, status='error', notes=[f'remote job rc={rc}: see work/remote/{stage}.log']); sys.exit(1)
    return fetch, info

# ------------------------------------------------------------------------------------------------ MEDIUM: Julia takeoff
def julia_takeoff():
    params = need('params'); pl = params['geometry']['wing']; tmp = tempfile.mkdtemp(prefix='jt_')
    shutil.copytree(os.path.join(PIPE, 'julia'), tmp + '/julia'); os.makedirs(tmp + '/src'); os.makedirs(tmp + '/outputs'); os.makedirs(tmp + '/out')
    shutil.copy(P(CFG['paths']['julia_takeoff_src']), tmp + '/src/takeoff_planar.jl')
    tbl = os.path.dirname(P(CFG['paths']['julia_takeoff_src'])) + '/../outputs'
    pr_ = CFG.get('propulsion') or {}; cs_ = 1.23
    for f, key in (('thrust_vs_airspeed.csv', 'thrust_table'), ('thrust_vs_airspeed_soc30.csv', 'thrust_table_soc30')):
        if pr_.get('thrust_table') and pr_.get(key): shutil.copy(P(pr_[key]), tmp + '/outputs/' + f); cs_ = float(pr_.get('contra_scale', 1.0))     # propulsion candidate tables (real N)
        else: shutil.copy(f'{tbl}/{f}', tmp + '/outputs/' + f)
    open(tmp + '/in.txt', 'w').write(f"m={params['mass_kg']:.5f}\nIyy={params['inertia']['Iyy']:.5f}\nx_cg_frac={params['cg']['pct_mac'] / 100:.5f}\nz_cg={params['cg']['z_m']:.5f}\nz_T={params['geometry']['nacelle_axis_z_m'] - params['cg']['z_m']:.5f}\ncontra_scale={cs_}\n")
    open(tmp + '/job.sh', 'w').write('#!/bin/bash\nset -e\nmkdir -p out\nJL=$(command -v julia || echo $HOME/snoopy/pipeline/tools/julia/bin/julia)\n$JL --startup-file=no julia/takeoff_pipeline.jl src/takeoff_planar.jl in.txt out/takeoff.csv\n')
    where = os.environ.get('SNOOPY_JULIA_ON', 'mini')
    if where == 'box':     # validation / emergency path only (config: SNOOPY_JULIA_ON=box); the normal path is the minis
        jl = os.environ.get('JULIA', 'julia'); subprocess.run(['nice', '-n', '10', jl, '--startup-file=no', 'julia/takeoff_pipeline.jl', 'src/takeoff_planar.jl', 'in.txt', 'out/takeoff.csv'], cwd=tmp, check=True)
        out = tmp + '/out'; info = dict(host='box')
    else:
        out, info = remote_stage('julia_takeoff', tmp, 'bash job.sh', 900, 'light')
    allrows = list(csv.DictReader(open(out + '/takeoff.csv'))); rows = allrows; m = {}
    for r in rows:
        k = r['case']; ok = r['lift_t_s'] not in ('NaN', '') and not math.isnan(float(r['lift_t_s']))
        m[f'to_{k}_lifted'] = ok
        if ok: m[f'to_{k}_Vlift_mps'] = round(float(r['V_lift_mps']), 2); m[f'to_{k}_dist_m'] = round(float(r['dist_m']), 1); m[f'to_{k}_t_s'] = round(float(r['lift_t_s']), 2)
        m[f'to_{k}_nose_in'] = r['nose_in'] == 'yes'
    rows = [r for r in rows if not r['case'].startswith('dyadspec')]       # the Dyad-spec comparison case is informational only (metrics to_dyadspec_*), not part of the pass/fail aggregates
    vl = [float(r['V_lift_mps']) for r in rows if r['lift_t_s'] != 'NaN']; ds = [float(r['dist_m']) for r in rows if r['lift_t_s'] != 'NaN']
    m['to_Vlift_max_mps'] = round(max(vl), 2) if vl else None; m['to_dist_max_m'] = round(max(ds), 1) if ds else None
    m['to_all_lift'] = all(m[f'to_{r["case"]}_lifted'] for r in rows); m['to_any_nose_in'] = any(r['nose_in'] == 'yes' for r in rows)
    stage_out('julia_takeoff', dict(host=info.get('host'), cases=allrows), m); print(m)


# ------------------------------------------------------------------------------------------------ MEDIUM: Julia controls tuning
def _fin(x, nd=3):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else (round(x, nd) if isinstance(x, float) else x)
def controls_tuning():
    """Linearise at the 85 mm GE cruise with the servo / motor model of record, tune roll / pitch / height / speed loops in Julia (ControlSystemsBase), emit ArduPilot + Lua gains."""
    import plant
    params = need('params'); D = need('derivatives'); act = need('actuators'); tmp = tempfile.mkdtemp(prefix='ct_')
    shutil.copytree(os.path.join(PIPE, 'julia'), tmp + '/julia', ignore=shutil.ignore_patterns('takeoff_pipeline.jl')); os.makedirs(tmp + '/out')
    plant.build(params, D, act, tmp + '/plant.toml')
    open(tmp + '/job.sh', 'w').write('#!/bin/bash\nset -e\nmkdir -p out\nexport JULIA_PKG_PRECOMPILE_AUTO=1\nJL=$(command -v julia || echo $HOME/snoopy/pipeline/tools/julia/bin/julia)\n'
        '$JL --startup-file=no --project=julia -e \'using Pkg; Pkg.instantiate()\' > out/pkg.log 2>&1   # first run on a mini downloads ControlSystemsBase into ~/.julia (user level)\n'
        '$JL --startup-file=no --project=julia julia/controls_tuning.jl plant.toml out\n')
    if os.environ.get('SNOOPY_JULIA_ON', 'mini') == 'box':       # validation path only
        jl = os.environ.get('JULIA', 'julia'); subprocess.run(['nice', '-n', '10', jl, '--startup-file=no', '--project=julia', 'julia/controls_tuning.jl', 'plant.toml', 'out'], cwd=tmp, check=True)
        out = tmp + '/out'; info = dict(host='box')
    else:
        out, info = remote_stage('controls_tuning', tmp, 'bash job.sh', 1800, 'light')
    T = json.load(open(out + '/tuned.json')); L = T['loops']; TD = T['timedomain']; des = T['design_case']
    for f in ('tuned.parm', 'tuned_sets.txt', 'loops_bode.csv'): shutil.copy(f'{out}/{f}', os.path.join(WORK, f))
    lm = (jload(os.path.join(WORK, 'linmodes.json'), {}) or {}).get('metrics', {}); spk = [k for k in lm if k.startswith('sp_wn_hc')]
    sp_wn = lm.get('sp_wn_hc0p3497') or (lm.get(spk[0]) if spk else None)
    m = {'tune_actuator_source': T['actuator_source'], 'tune_ok': bool(T['tuning_ok']), 'tune_timedomain_stable': bool(T['all_stable_timedomain'])}
    pm_all, gm_all = [], []
    for k, l in L.items():
        m[f'tune_{k}_pm_deg'] = _fin(l['pm_deg'], 1); m[f'tune_{k}_gm_db'] = _fin(l['gm_db'], 1); m[f'tune_{k}_bw_ratio'] = _fin(l['bw_over_actuator_bw'], 3)
        for v in (l['pm_deg'], l['pm_min_all_hc_deg']):
            if v is not None and math.isfinite(v): pm_all.append(v)
        for v in (l['gm_db'], l['gm_min_all_hc_db']):
            if v is not None and math.isfinite(v): gm_all.append(v)
    m['tune_pm_min_deg'] = _fin(min(pm_all), 1) if pm_all else None; m['tune_gm_min_db'] = _fin(min(gm_all), 1) if gm_all else None
    outer = [L[k]['bw_over_actuator_bw'] for k in ('roll_att', 'pitch_att', 'height', 'speed')]; inner = [L[k]['bw_over_actuator_bw'] for k in ('roll_rate', 'pitch_rate')]
    outer = [v for v in outer if v is not None and math.isfinite(v)]; inner = [v for v in inner if v is not None and math.isfinite(v)]
    m['tune_bw_ratio_outer_max'] = _fin(max(outer), 3) if outer else None; m['tune_bw_ratio_rate_max'] = _fin(max(inner), 3) if inner else None
    tun = [v for k, v in TD.items() if k.startswith('tuned_')]
    m['tune_rate_sat_frac_max'] = _fin(max(max(v['roll_step']['rate_sat_frac'], v['height15mm']['rate_sat_frac']) for v in tun), 4)
    m['tune_peak_deflection_max'] = _fin(max(max(v['roll_step']['peak_deflection_frac'], v['height15mm']['peak_deflection_frac']) for v in tun), 3)
    m['tune_rate_limit_usage_max'] = _fin(T['rate_limit_usage_max'], 3)
    m['tune_roll_settle_s'] = _fin(TD['tuned_' + des]['roll_step']['settle5_s'], 2); m['tune_roll_settle_s_baseline'] = _fin(TD['baseline_' + des]['roll_step']['settle5_s'], 2)
    m['tune_roll_baseline_tracks'] = bool(TD['baseline_' + des]['roll_step']['stable'])
    m['tune_height_settle_s'] = _fin(TD['tuned_' + des]['height15mm']['settle10_s'], 2); m['tune_height_settle_s_baseline'] = _fin(TD['baseline_' + des]['height15mm']['settle10_s'], 2)
    m['tune_height_overshoot_pct'] = _fin(TD['tuned_' + des]['height15mm']['overshoot_pct'], 1)
    if 'hp_zeta_min_tuned' in T:
        hz = T['hp_mode']; m['tune_hp_zeta_min'] = _fin(T['hp_zeta_min_tuned'], 3); m['tune_hp_zeta_min_baseline'] = _fin(T['hp_zeta_min_baseline'], 3); m['tune_hp_zeta_v10'] = _fin(T.get('hp_zeta_v10_tuned'), 3); m['tune_hp_zeta_v10_baseline'] = _fin(T.get('hp_zeta_v10_baseline'), 3); m['tune_hp_pass'] = T.get('hp_damping_pass')
        for nm_, v_ in hz.items(): m[f'tune_hp_wn_open_{nm_}'] = _fin(v_['wn_open_rad_s'], 2); m[f'tune_hp_zeta_open_{nm_}'] = _fin(v_['zeta_open'], 3); m[f'tune_hp_zeta_cl_{nm_}'] = _fin(v_['zeta_closed_tuned'], 3)
    m['servo_bw_over_sp_wn'] = _fin(T['servo_bw_rad_s'] / sp_wn, 2) if sp_wn else None
    for k, v in T['lua_gains'].items(): m['gain_' + k] = _fin(v, 4)
    for k, v in T['ardupilot_params'].items(): m['gain_' + k] = _fin(v, 4)
    stage_out('controls_tuning', dict(host=info.get('host'), tuned=T), m, notes=T['notes'] + ([f"INTERIM actuator model: tuned gains are valid for a {act['servo_tf']['tau_s'] * 1e3:.0f} ms servo lag / {act['servo_tf']['rate_dps']:.0f} deg/s only until the Dyad model of record is ingested"] if T['actuator_source'] != 'dyad' else []))
    print({k: v for k, v in m.items() if k.startswith('tune_')})

# ------------------------------------------------------------------------------------------------ HEAVY: SITL turns
def _sitl_setup():
    """payload tree (model/lua/run/params + gains) shared by sitl_turns and gust_sweep"""
    params = need('params'); D = need('derivatives'); act = jload(os.path.join(WORK, 'actuators.json')); tmp = tempfile.mkdtemp(prefix='sitl_'); sd = P(CFG['paths']['scenario_dir'])
    root = tmp + '/turn_scen'; os.makedirs(root)
    for d in ('model', 'lua', 'run', 'params'): shutil.copytree(f'{sd}/{d}', f'{root}/{d}', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    sys.path.insert(0, os.path.dirname(__file__)); import physpatch
    hp = CFG.get('heavy_physics', {}); phys_mode = hp.get('model', 'patched'); phys_note = ''
    if phys_mode == 'geom':        # geometry-derived physics: reads mass / CG / inertia / geometry / split from work/params.json (SNOOPY_PARAMS) and the servo model from model_geom (Dyad overrides via SNOOPY_ACT)
        gd = P(CFG['paths']['geom_model_dir']); shutil.copy(f'{gd}/snoopy_physics_geom.py', f'{root}/model/snoopy_physics.py')
        for f in ('servo_model.py', 'servo_consts.json'): shutil.copy(f'{gd}/{f}', f'{root}/model/{f}')
        shutil.copytree(f'{gd}/data', f'{root}/model/data', dirs_exist_ok=True)
        shutil.copy(os.path.join(WORK, 'params.json'), f'{root}/params_pipeline.json'); shutil.copy(os.path.join(WORK, 'actuators.json'), f'{root}/actuators_pipeline.json')
        geo_env = 'export SNOOPY_PARAMS=$PWD/params_pipeline.json SNOOPY_ACT=$PWD/actuators_pipeline.json\n'
        spl = params.get('split', {}).get('name', 'S274')
        phys_note = f"SITL physics = geometry-derived model, split {spl}, mass {params['mass_kg']:.4f} kg / CG {params['cg']['x_m'] * 1e3:.1f} mm / inertia read from params.json; servo = {'Dyad model' if (act or {}).get('source') == 'dyad' else 'ES08MA II servo model (interim)'}"
    else:
        geo_env = ''
        tpl = D.get('physics_template'); open(f'{root}/model/snoopy_physics.py', 'w').write(physpatch.patch(params, D, P(tpl) if tpl else None, act))
    os.makedirs(f'{root}/logs')
    tuned = ''; tsets = os.path.join(WORK, 'tuned_sets.txt'); ct = jload(os.path.join(WORK, 'controls_tuning.json'), {}); gsrc = 'baseline'; dj = {}
    gwant = (os.environ.get('SNOOPY_SITL_GAINS') or CFG.get('tuning', {}).get('sitl_source') or 'julia').lower()
    if gwant in ('dyad',):      # Dyad headless gains (SITL-test, not flight-cleared even when their own tuning_ok is false)
        dd = P(CFG['paths']['dyad_tuned_dir']); dj = jload(dd + '/tuned_gains.json', {})
        if dj.get('gains'):
            ex = dict(dj['gains']); ex.update({k: dj['notes'][k] for k in ('PTCH2SRV_TCONST', 'RLL2SRV_TCONST') if k in (dj.get('notes') or {})})
            tuned = ' '.join(f'{k}={v:g}' for k, v in ex.items()); gsrc = 'dyad'
    elif gwant.startswith('file:'):   # explicit candidate set, e.g. SNOOPY_SITL_GAINS=file:/abs/path/sets.txt (one line of K=V pairs, same format as gains_it7.txt)
        fp = (os.environ.get('SNOOPY_SITL_GAINS') or CFG.get('tuning', {}).get('sitl_source'))[5:]
        fp = fp if os.path.isabs(fp) else os.path.join(PIPE, fp)
        tuned = open(fp).read().strip(); gsrc = 'file:' + os.path.basename(fp)
    elif gwant in ('it7', 'baseline'):
        ip = os.path.join(PIPE, 'inputs', 'gains_it7.txt')
        tuned = open(ip).read().strip() if os.path.exists(ip) else 'RLL_RATE_FF=0.20 RLL_RATE_P=0.08 RLL_RATE_I=0.08 RLL_RATE_D=0.002 RLL2SRV_TCONST=0.4 PTCH_RATE_FF=0.70 PTCH_RATE_P=0.20 PTCH_RATE_I=0.10 PTCH_RATE_D=0.003 PTCH2SRV_TCONST=0.4 SGT_K_PHI=3 SGT_K_TH=3 SGT_K_H=1.5 SGT_K_GAM_GE=1.5 SGT_I_GAM=0.5 SGT_K_V=10 SGT_I_V=4'
        gsrc = 'it7'
    elif gwant in ('julia', 'auto') and CFG.get('tuning', {}).get('use_in_sitl', True) and os.path.exists(tsets) and ct.get('status') == 'ok' and ct.get('metrics', {}).get('tune_ok'):
        tuned = open(tsets).read().strip(); gsrc = 'julia'
    elif gwant in ('julia',) and os.path.exists(tsets):
        tuned = open(tsets).read().strip(); gsrc = 'julia'   # fly even if tune_ok is stale, when explicitly requested          # RLL_RATE_*/PTCH_RATE_* go to run.parm, SGT_* are set over MAVLink by fly_sitl.py (same mechanism as the SGG_ scenario overrides)
    notes_t = [('SITL flown with the Dyad headless gains (' + (dj.get('plant') if gsrc=='dyad' else '?') + ', SITL-test, not flight-cleared): ' + tuned) if gsrc == 'dyad' else ('SITL flown with the it7 / baseline SITL gains (params/snoopy_sitl.parm + lua defaults, K_TH=3): ' + tuned) if gsrc == 'it7' else ('SITL flown with the candidate gain file ' + gsrc + ': ' + tuned) if gsrc.startswith('file:') else 'SITL flown with the Julia-tuned gains (work/tuned_sets.txt)' if tuned else 'SITL flown with the BASELINE gains (no tuned gains available / tuning gate not ok / disabled)']
    return dict(params=params, tmp=tmp, root=root, geo_env=geo_env, tuned=tuned, gsrc=gsrc, notes_t=notes_t, phys_note=phys_note, phys_mode=phys_mode, act=act)

def sitl_turns():
    S_ = _sitl_setup(); params, tmp, root, geo_env, tuned, gsrc, notes_t, phys_note, phys_mode, act = (S_[k] for k in ('params','tmp','root','geo_env','tuned','gsrc','notes_t','phys_note','phys_mode','act')); sd = P(CFG['paths']['scenario_dir'])
    scen = [dict(x) for x in CFG['heavy_scenarios']]
    q = os.environ.get('SNOOPY_SITL_RUNS')                   # quick validation: SNOOPY_SITL_RUNS="tsc1_lazy:75,tsc2_g5:60" flies only these scenarios, truncated at the given sim time [s]
    if q:
        want = dict((a.split(':')[0], float(a.split(':')[1]) if ':' in a else None) for a in q.split(',') if a)
        scen = [dict(x, tend=want[x['run']] if want[x['run']] is not None else x['tend']) for x in scen if x['run'] in want]
    specs = ' '.join(f'"{s["run"]} {s["env"]} {tuned} --scenario turn1 --tend {s["tend"]}"' for s in scen)
    open(tmp + '/job.sh', 'w').write(f'#!/bin/bash\nset -e\n[ -x ~/snoopy/sitl/ardupilot/build/sitl/bin/arduplane ] || {{ echo NO_ARDUPILOT_SITL_BUILD_ON_THIS_HOST; exit 3; }}\ncd turn_scen\n{geo_env}chmod +x run/*.sh\nrun/queue.sh {specs}\nmkdir -p ../out/logs\nfor d in logs/*/; do n=$(basename $d); mkdir -p ../out/logs/$n; cp $d/physics.csv $d/telem.csv $d/run.parm $d/physics.out ../out/logs/$n/ 2>/dev/null || true; done\n')
    out, info = remote_stage('sitl_turns', tmp, 'bash job.sh', 6 * 3600, hosts=CFG['hosts'].get('sitl', HOSTS))   # ArduPilot SITL build lives only on the hosts listed in hosts.sitl
    sys.path.insert(0, f'{sd}/run'); import turn_lib; turn_lib.ROOT = out      # turn_lib.load() reads ROOT/logs/<run>/physics.csv
    base = jload(P(CFG['paths']['turn_baseline_metrics']), {}); m = {}; per = {}
    for s in scen:
        try:
            d = turn_lib.load(s['run']); r, _ = turn_lib.metrics(d)
        except Exception as e:
            m[f"sitl_{s['run'].split('_')[0]}_completed"] = False; per[s['run']] = dict(error=str(e)); continue
        k = s['run'].split('_')[0]; ref = base.get(s['ref'], {}); per[s['run']] = r
        m.update({f'sitl_{k}_width_m': r['width_m'], f'sitl_{k}_t180_s': r['t_180_s'], f'sitl_{k}_min_float_gap_mm': r['min_float_gap_mm'], f'sitl_{k}_max_bank_deg': r['max_bank_deg'],
                  f'sitl_{k}_max_g': r['max_load_factor'], f'sitl_{k}_completed': r['completed'], f'sitl_{k}_max_sideslip_deg': r['max_sideslip_deg']})
        if ref.get('width_m'): m[f'sitl_{k}_width_over_ref'] = round(r['width_m'] / ref['width_m'], 3)
        try:                                    # abort / capsize / hold-quality metrics that also work for truncated validation runs
            import numpy as _np; te = float(open(f'{out}/logs/{s["run"]}/physics.csv').read().strip().rsplit('\n', 1)[-1].split(',')[0]); fr = _np.asarray(d['V']) > 8.0
            m[f'sitl_{k}_t_end_s'] = round(te, 1); m[f'sitl_{k}_aborted'] = bool(te < float(s['tend']) - 3.0); m[f'sitl_{k}_max_roll_deg'] = round(float(_np.nanmax(_np.abs(d['roll']))), 1)
            if fr.any(): m[f'sitl_{k}_h_dev_mm_max'] = round(1e3 * float(_np.nanmax(_np.abs(_np.asarray(d['h_w'])[fr] - turn_lib.HC))), 1); m[f'sitl_{k}_V_min_flying'] = round(float(_np.nanmin(_np.asarray(d['V'])[fr])), 2)
            # pop-up / descent re-entry: min float gap AFTER peak height (the MC finding: Dyad K_TH=1.36 overshoots gamma at GE entry)
            hw = _np.asarray(d['h_w']); ipk = int(_np.nanargmax(hw)); gap = None
            try:
                import csv as _csv
                rows = list(_csv.DictReader(open(f"{out}/logs/{s['run']}/physics.csv")))
                def _f(r, key):
                    v = r.get(key, '')
                    return float(v) if v not in ('', None) else _np.nan
                tt = _np.array([_f(r,'t_rel') if r.get('t_rel') not in ('', None) else _f(r,'t') for r in rows])
                hww = _np.array([_f(r,'h_w') for r in rows]); fl = _np.array([_f(r,'clr_floatL') for r in rows]); frg = _np.array([_f(r,'clr_floatR') for r in rows])
                fg = _np.nanmin(_np.vstack([fl, frg]), axis=0)
                # use FREE-phase relative time if possible
                ph = _np.array([r.get('phase','') for r in rows]); mask = ph == 'FREE'
                if mask.any(): tt, hww, fg = tt[mask], hww[mask], fg[mask]
                ipk = int(_np.nanargmax(hww)); tpk = float(tt[ipk]); after = tt >= tpk
                # re-entry window: after peak, from first crossing below 0.30 m down to 0.12 m (and a few seconds after)
                below = _np.where(after & (hww < 0.30))[0]
                i0 = int(below[0]) if len(below) else ipk
                # until h has been back under 0.12 m for a bit, or end
                win = slice(i0, None)
                gmin = float(_np.nanmin(fg[win])) if win.start < len(fg) else float('nan')
                hmin = float(_np.nanmin(hww[win])) if win.start < len(hww) else float('nan')
                m[f'sitl_{k}_peak_h_mm'] = round(1e3 * float(hww[ipk]), 1)
                m[f'sitl_{k}_t_peak_s'] = round(tpk, 2)
                m[f'sitl_{k}_reentry_min_float_gap_mm'] = round(1e3 * gmin, 1)
                m[f'sitl_{k}_reentry_min_h_mm'] = round(1e3 * hmin, 1)
                m[f'sitl_{k}_reentry_touch'] = bool(gmin < 0.0)
                m[f'sitl_{k}_capsized'] = bool(float(_np.nanmax(_np.abs(d['roll']))) > 60.0)
            except Exception as e2_:
                m[f'sitl_{k}_reentry_error'] = str(e2_)
        except Exception as e_: m[f'sitl_{k}_extra_metrics_error'] = str(e_)
    gaps = [v for kk, v in m.items() if kk.endswith('min_float_gap_mm') and v is not None]
    m['sitl_min_float_gap_mm'] = min(gaps) if gaps else None; m['sitl_all_completed'] = all(v for kk, v in m.items() if kk.endswith('_completed'))
    # SITL / lua errors, strikes: any run with negative gap
    m['sitl_physics'] = phys_mode; m['sitl_split'] = params.get('split', {}).get('name')
    m['sitl_gains'] = gsrc; m['sitl_actuator_source'] = (act or {}).get('source', 'legacy')
    stage_out('sitl_turns', dict(host=info.get('host'), per_run=per, tuned_sets=tuned), m, notes=notes_t + ([phys_note] if phys_note else []))
    shutil.copytree(out + '/logs', os.path.join(WORK, 'sitl_logs'), dirs_exist_ok=True); print(m)

# ------------------------------------------------------------------------------------------------ advisory / optional heavy stages
GUST_CASES = [   # name, scenario env, scenario, SNOOPY_GUST (axis,amp,t0_rel,H) or None, chop [m], tend [s], gains ('A' = pipeline source, 'it7' = reference), window start [s]
    ('hold_w1_up',  '', 'hold', 'w,1,25,2', 0, 45, 'A', 24), ('hold_w1_dn', '', 'hold', 'w,-1,25,2', 0, 45, 'A', 24),
    ('hold_w2_up',  '', 'hold', 'w,2,25,2', 0, 45, 'A', 24), ('hold_w2_dn', '', 'hold', 'w,-2,25,2', 0, 45, 'A', 24),
    ('hold_y1',     '', 'hold', 'y,1,25,2', 0, 45, 'A', 24), ('hold_y2', '', 'hold', 'y,2,25,2', 0, 45, 'A', 24),
    ('hold_chop10', '', 'hold', None, 0.010, 45, 'A', 10), ('hold_chop15', '', 'hold', None, 0.015, 45, 'A', 10),
    ('turn5_w1_up', 'SGG_ON=1 SGG_H=0.14 SGG_BANK=5', 'turn1', 'w,1,25,2', 0, 45, 'A', 24), ('turn5_w1_dn', 'SGG_ON=1 SGG_H=0.14 SGG_BANK=5', 'turn1', 'w,-1,25,2', 0, 45, 'A', 24),
    ('turn5_y1',    'SGG_ON=1 SGG_H=0.14 SGG_BANK=5', 'turn1', 'y,1,25,2', 0, 45, 'A', 24),
    ('pop_w1_up',   'SGG_ON=0 SGG_RUDFIX=0', 'turn1', 'w,1,14,2', 0, 40, 'A', 13), ('pop_w1_dn', 'SGG_ON=0 SGG_RUDFIX=0', 'turn1', 'w,-1,19,2', 0, 40, 'A', 18),
    ('ref_it7_hold_w1_up', '', 'hold', 'w,1,25,2', 0, 45, 'it7', 24), ('ref_it7_hold_w1_dn', '', 'hold', 'w,-1,25,2', 0, 45, 'it7', 24),
]
def gust_sweep():
    """SITL gust / chop sweep on the SITL host: discrete 1-cosine gusts (vertical +/-1, +/-2 m/s, lateral 1, 2 m/s; H = 2 m) in the 85 mm hold, a 5 deg gentle turn and the pop-up, plus 10 / 15 mm water chop.
    Metrics: gust_w1_min_float_gap_mm (worst of the +/-1 m/s vertical hold cases, the Dyad B2 gate case), gust_min_float_gap_mm (all A-gain cases), chop hold sd / min gap, max bank."""
    en = CFG['optional_heavy']['gust_sweep']
    if not en: return stage_out('gust_sweep', {}, {'gust_sweep_ran': False}, status='skipped', notes=['optional_heavy.gust_sweep=false'])
    S_ = _sitl_setup(); tmp, root, geo_env, tuned, gsrc, notes_t, phys_note, params = (S_[k] for k in ('tmp', 'root', 'geo_env', 'tuned', 'gsrc', 'notes_t', 'phys_note', 'params'))
    ip = os.path.join(PIPE, 'inputs', 'gains_it7.txt'); it7 = open(ip).read().strip()
    cases = [c for c in GUST_CASES if not os.environ.get('SNOOPY_GUST_ONLY') or c[0] in os.environ['SNOOPY_GUST_ONLY'].split(',')]
    lines = []
    for nm, env, scn, g, chop, tend, gs, w0 in cases:
        gains = tuned if gs == 'A' else it7
        pre = f'SNOOPY_GUST="{g}" ' if g else 'unset SNOOPY_GUST; '
        lines.append(f'{pre}run/queue.sh "{nm} {env} {gains} --scenario {scn} --tend {tend}' + (f' --chop {chop}' if chop else '') + '"')
    open(tmp + '/job.sh', 'w').write('#!/bin/bash\nset -e\n[ -x ~/snoopy/sitl/ardupilot/build/sitl/bin/arduplane ] || { echo NO_ARDUPILOT_SITL_BUILD_ON_THIS_HOST; exit 3; }\ncd turn_scen\n' + geo_env + 'chmod +x run/*.sh\n' + '\n'.join(lines)
                                    + '\nmkdir -p ../out/logs\nfor d in logs/*/; do n=$(basename $d); mkdir -p ../out/logs/$n; cp $d/physics.csv $d/telem.csv $d/run.parm $d/physics.out ../out/logs/$n/ 2>/dev/null || true; done\n')
    out, info = remote_stage('gust_sweep', tmp, 'bash job.sh', 4 * 3600, hosts=CFG['hosts'].get('sitl', HOSTS))
    import numpy as _np
    def load(nm):
        rows = [r for r in csv.DictReader(open(f'{out}/logs/{nm}/physics.csv')) if r.get('phase') == 'FREE']
        g = lambda k: _np.array([float(r[k]) if r.get(k) not in ('', None) else _np.nan for r in rows])
        d = {k: g(k) for k in ('t_rel', 'h_w', 'roll', 'V', 'clr_floatL', 'clr_floatR')}; d['gap'] = _np.nanmin(_np.vstack([d['clr_floatL'], d['clr_floatR']]), axis=0); return d
    m = {}; per = {}
    for nm, env, scn, g, chop, tend, gs, w0 in cases:
        try:
            d = load(nm); t = d['t_rel']; te = float(t[-1]); w = (t >= w0) & (t <= w0 + 12); b = (t >= w0 - 6) & (t < w0 - 1) if g else (t >= 20)
            r = dict(t_end_s=round(te, 1), completed=bool(te >= tend - 3), min_gap_mm=round(1e3 * float(_np.nanmin(d['gap'][w])), 1), min_h_mm=round(1e3 * float(_np.nanmin(d['h_w'][w])), 1), max_h_mm=round(1e3 * float(_np.nanmax(d['h_w'][w])), 1),
                     base_gap_mm=round(1e3 * float(_np.nanmean(d['gap'][b])), 1) if b.any() else None, max_roll_deg=round(float(_np.nanmax(_np.abs(d['roll'][w]))), 1), h_sd_mm=round(1e3 * float(_np.nanstd(d['h_w'][b if not g else w])), 1), touch=bool(_np.nanmin(d['gap'][w]) < 0))
            r['capsized'] = bool(r['max_roll_deg'] > 60.0 and not nm.startswith('pop')) or bool(r['max_roll_deg'] > 70.0); per[nm] = r
        except Exception as e: per[nm] = dict(error=str(e))
    ok = lambda nm: nm in per and 'error' not in per[nm]
    A_ = [n for n in per if ok(n) and not n.startswith('ref_')]
    m['gust_cases'] = len(per); m['gust_all_completed'] = all(ok(n) and per[n]['completed'] for n in per)
    w1 = [per[n]['min_gap_mm'] for n in ('hold_w1_up', 'hold_w1_dn') if ok(n)]
    if w1: m['gust_w1_min_float_gap_mm'] = min(w1)
    w2 = [per[n]['min_gap_mm'] for n in ('hold_w2_up', 'hold_w2_dn') if ok(n)]
    if w2: m['gust_w2_min_float_gap_mm'] = min(w2)
    if A_: m['gust_min_float_gap_mm'] = min(per[n]['min_gap_mm'] for n in A_); m['gust_any_touch'] = any(per[n]['touch'] for n in A_); m['gust_any_capsize'] = any(per[n]['capsized'] for n in A_); m['gust_max_bank_deg'] = max(per[n]['max_roll_deg'] for n in A_ if n.startswith('hold'))
    for c in ('10', '15'):
        if ok(f'hold_chop{c}'): m[f'chop{c}_min_float_gap_mm'] = per[f'hold_chop{c}']['min_gap_mm']; m[f'chop{c}_h_sd_mm'] = per[f'hold_chop{c}']['h_sd_mm']
    for n in ('turn5_w1_up', 'turn5_w1_dn', 'turn5_y1', 'pop_w1_up', 'pop_w1_dn'):
        if ok(n): m[f'gust_{n}_min_float_gap_mm'] = per[n]['min_gap_mm']
    m['gust_gains'] = gsrc; m['gust_sweep_ran'] = True
    stage_out('gust_sweep', dict(host=info.get('host'), per_case=per, tuned_sets=tuned), m, notes=notes_t + ([phys_note] if phys_note else []) + ['1-cosine gust, gradient H = 2 m (2H = 4 m long at 12.5 m/s = 0.32 s), applied as an earth-frame wind in the SITL physics (SNOOPY_GUST); the airspeed sent to ArduPilot includes it'])
    shutil.copytree(out + '/logs', os.path.join(WORK, 'gust_logs'), dirs_exist_ok=True); print(m)
def openfoam():
    stamp = jload(P('pipeline/inputs/openfoam_geometry_stamp.json'), {}); cur = need('params')['geometry']['aero_geometry_hash']
    need_rerun = stamp.get('aero_geometry_hash') not in (None, cur)
    stage_out('openfoam', {}, {'openfoam_rerun_needed': bool(need_rerun), 'openfoam_geometry_hash': cur},
              status='skipped', notes=([f"aerodynamic CAD geometry changed since the OpenFOAM tables were run (hash {stamp.get('aero_geometry_hash')} -> {cur}): the h/c tables in of_cases.csv are STALE. "
              'Re-run the OpenFOAM cases (analysis/openfoam_3d_2026-12-06) on a mini, then `python pipeline/run.py stamp-openfoam`.'] if need_rerun else ['aero geometry unchanged since the OpenFOAM tables: no rerun needed']))
def renders():
    stage_out('renders', {}, {}, status='skipped', notes=['optional renders disabled (optional_heavy.renders=false); Blender jobs are owned by the render coordinator, never started by CI'])
def cad_rebuild():
    st = need('params')['metrics'].get('mass_csv_stale')
    stage_out('cad_rebuild', {}, {'cad_rebuild_needed': bool(st)}, status='skipped', notes=['CAD rebuild (cadquery: make_v66.py -> STL -> mass CSV) is not wired for automatic remote execution yet; re-export on a mini then run `python pipeline/run.py stamp-cad`.' if st else 'mass CSV is current w.r.t. CAD sources'])
def dyad_block():
    p = need('params'); g = p['geometry']; m = p['metrics']; tag = need('trim_stab')['metrics'] if os.path.exists(os.path.join(WORK, 'trim_stab.json')) else {}
    blk = f"""## Snoopy parameter block (pipeline {run_id()}, git {git_sha()})
- Mass {p['mass_kg']:.4f} kg, CG x {p['cg']['x_m'] * 1e3:.1f} mm = {p['cg']['pct_mac']:.1f} % MAC, z {p['cg']['z_m'] * 1e3:.1f} mm; ballast {p['ballast']['mass_g']:.1f} g at x {p['ballast']['x_mm']:.0f} mm
- Inertia (point-mass roll-up) Ixx {p['inertia']['Ixx']:.4f}, Iyy {p['inertia']['Iyy']:.4f}, Izz {p['inertia']['Izz']:.4f}, Ixz {p['inertia']['Ixz']:.4f} kg m2
- Wing S {g['wing']['S_m2']:.5f} m2, MAC {g['wing']['MAC_m'] * 1e3:.2f} mm, b {g['wing']['span_m'] * 1e3:.1f} mm; flap {g['flap']['span_m'] * 1e3:.1f} mm x {g['flap']['chord_m'] * 1e3:.1f} mm per side; aileron {g['aileron']['span_m'] * 1e3:.1f} mm per side
- Tail S {g['tail']['S_m2']:.5f} m2, fin S {g['fin']['S_m2']:.5f} m2; static margin at 85 mm {tag.get('static_margin_85mm', 'n/a')}
"""
    open(os.path.join(WORK, 'dyad_param_block.md'), 'w').write(blk)
    import re; stale = []
    for f in ('analysis/dyad_prompt_B_v6p1.txt', 'analysis/dyad_prompt_C_v6p1.txt'):
        t = open(P(f)).read()
        for mm in re.finditer(r'm = ([\d.]+) kg', t):
            if abs(float(mm.group(1)) - p['mass_kg']) > 0.003: stale.append(f'{f}: m={mm.group(1)} kg vs {p["mass_kg"]:.4f}')
        for mm in re.finditer(r'Iyy ([\d.]+) kg', t):
            if abs(float(mm.group(1)) / p['inertia']['Iyy'] - 1) > 0.02: stale.append(f'{f}: Iyy {mm.group(1)} vs {p["inertia"]["Iyy"]:.4f}')
    f = 'analysis/dyad_prompt_v6p4_final_2026-12-06.txt'        # v6.7 final A/B/C prompt (AUW / Iyy of the item-1 airframe: first occurrence only, later ones quote v6.6 for comparison)
    if os.path.exists(P(f)):
        t = open(P(f)).read(); mm = re.search(r'AUW ([\d.]+) kg', t); ii = re.search(r'Iyy ([\d.]+)', t)
        if mm and abs(float(mm.group(1)) - p['mass_kg']) > 0.003: stale.append(f'{f}: AUW={mm.group(1)} kg vs {p["mass_kg"]:.4f}')
        if ii and abs(float(ii.group(1)) / p['inertia']['Iyy'] - 1) > 0.02: stale.append(f'{f}: Iyy {ii.group(1)} vs {p["inertia"]["Iyy"]:.4f}')
    dm = {'dyad_prompts_stale': len(stale)}; dn = []
    tg = P('analysis/dyad_v6p4_headless_2026-12-06/outputs/sB_control_mission/tuned_gains.json')           # Dyad (headless, v6.7 S274 E1) tuned gains: consumed as files when they appear; compared with the Julia tuner, never applied automatically
    if os.path.exists(tg):
        dj = jload(tg, {}); dg = dj.get('gains', {})
        for a_, b_ in (('tuned.parm', 'tuned_dyad.parm'), ('tuned_sets.txt', 'tuned_dyad_sets.txt'), ('tuned_gains.json', 'tuned_dyad_gains.json')):
            if os.path.exists(os.path.join(os.path.dirname(tg), a_)): shutil.copy(os.path.join(os.path.dirname(tg), a_), os.path.join(WORK, b_)); ours = jload(os.path.join(WORK, 'controls_tuning.json'), {}).get('metrics', {})
        rat = {k: v / ours['gain_' + k] for k, v in dg.items() if isinstance(v, (int, float)) and ours.get('gain_' + k)}
        dm.update(dyad_tuned_present=True, dyad_tuned_plant=dj.get('plant'), dyad_tuned_zeta_closed=(dj.get('margins') or {}).get('height_pitch_zeta_closed'), dyad_tuned_gm_db=(dj.get('margins') or {}).get('gm_db'), dyad_tuned_pm_deg=(dj.get('margins') or {}).get('pm_deg'),
                  dyad_tuned_gain_ratio_max=round(max(rat.values()), 2) if rat else None, dyad_tuned_gain_ratio_min=round(min(rat.values()), 2) if rat else None)
        dn.append(f"Dyad tuned gains present ({dj.get('plant')}); ratio Dyad/Julia per gain: " + ', '.join(f'{k} {v:.2f}' for k, v in rat.items()))
    else: dm['dyad_tuned_present'] = False
    stage_out('dyad_block', dict(block=blk, stale=stale), dm, notes=dn + [('Dyad prompt parameters differ from the CAD roll-up: ' + '; '.join(stale)) if stale else 'Dyad prompt parameters match the CAD roll-up'])

if __name__ == '__main__': globals()[sys.argv[1]]()
