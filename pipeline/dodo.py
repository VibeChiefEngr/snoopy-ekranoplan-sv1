"""doit task graph for the Snoopy CAD/CG -> analysis chain.  Run through run.py (or `make fast|medium|heavy`), not directly.
doit decides what to rerun by the MD5 CONTENT of file_dep files (not mtimes) and of upstream stage outputs; tiers are task groups; a tier runs only if the previous tier's gate task passed."""
import os, sys, glob, json
PIPE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(PIPE); sys.path.insert(0, os.path.join(PIPE, 'lib'))
CFG = json.load(open(os.path.join(PIPE, 'pipeline.json'))); PA = CFG['paths']
PY = sys.executable; WORK = os.environ.get('SNOOPY_WORK', os.path.join(PIPE, 'work'))
DOIT_CONFIG = {'dep_file': os.path.join(PIPE, 'state', 'doit.db'), 'default_tasks': ['fast'], 'verbosity': 2, 'check_file_uptodate': 'md5', 'continue': True}
def R(p): return os.path.join(ROOT, p)
def L(p): return os.path.join(PIPE, 'lib', p)
def W(s): return os.path.join(WORK, s + '.json')
def srcs(*pats):
    out = []
    for p in pats: out += sorted(f for f in glob.glob(R(p), recursive=True) if os.path.isfile(f) and '__pycache__' not in f)
    return out
def stage(name, script, deps, doc, tier, where='box', extra_targets=()):
    if name == 'controls_tuning': extra_targets = ('tuned.parm', 'tuned_sets.txt', 'loops_bode.csv')
    stale = ' '.join([W(name), os.path.join(WORK, name + '.meta.json')] + [os.path.join(WORK, e) for e in extra_targets])           # a failed stage must not leave its previous output for the gates to read
    return dict(name=None, actions=[f'rm -f {stale}', f'{PY} {L(script)} ' + (name if script in ('stages.py', 'fast.py', 'medium.py') else '')], file_dep=deps, targets=[W(name)], doc=f'[{tier}/{where}] {doc}', verbosity=2)
CAD_DEPS = [R(p) for p in PA['cad_sources']] + [R(PA['cad_geom_dir'] + '/geom40.py')]
COMMON = [L('pcommon.py'), os.path.join(PIPE, 'pipeline.json')]
PROP = [R(p_) for p_ in ((CFG.get('propulsion') or {}).get('thrust_table'), (CFG.get('propulsion') or {}).get('thrust_table_soc30')) if p_]    # propulsion trade candidate tables (inputs/propulsion/*.csv)

def task_params():
    t = stage('params', 'rollup.py', [R(PA['mass_csv']), R(PA['mass_json_ref']), os.path.join(PIPE, 'inputs', 'overrides.json'), os.path.join(PIPE, 'inputs', 'linkage_default.json'), os.path.join(PIPE, 'inputs', 'laterals_cfd.json'),] + ([os.path.join(PIPE, 'inputs', 'linkage.json')] if os.path.exists(os.path.join(PIPE, 'inputs', 'linkage.json')) else []) + [ R(PA['cad_export_stamp']), R(PA['physics_model']), L('rollup.py')] + CAD_DEPS + COMMON,
              'CAD roll-up -> params.json (mass, CG, inertia, geometry): single source of truth', 'fast'); t.pop('name'); return t
def task_derivatives():
    t = stage('derivatives', 'aero.py', [W('params'), R(PA['physics_model']), R(PA['of_cases']), R(PA['thrust_table']), L('aero.py'), R(CFG['aero']['geom_module'])] + srcs(PA['geom_model_dir'] + '/data/*') + COMMON + PROP, 'aero derivatives (backend from pipeline.json: geom = CAD/VLM-derived incl. flaps, split from params.json)', 'fast'); t.pop('name'); return t
def _fast(name, doc): 
    t = stage(name, 'fast.py', [W('params'), W('derivatives'), L('fast.py'), R(PA['aero_requirements'])] + COMMON, doc, 'fast'); t.pop('name'); return t
def task_trim_stab():
    t = stage('trim_stab', 'fast.py', [W('params'), W('derivatives'), L('fast.py'), R(PA['aero_requirements']), R(PA['dyad_ingest_dir'] + '/outputs/v4/E4_static_attitude_vs_throttle.csv')] + COMMON + PROP, 'static margin, NP, trim at 85 mm + h/c 0.2/0.3/0.5, control-surface trim margins, takeoff static nose-down check', 'fast'); t.pop('name'); return t
def task_deriv_sanity(): return _fast('deriv_sanity', 'derivative signs / magnitudes / CAD cross-checks')
def task_clearance(): return _fast('clearance', 'float / water clearance vs bank & height, ballast fit')
def task_actuators():
    t = stage('actuators', 'actuators.py', [W('params'), W('derivatives'), L('actuators.py'), L('servo_model.py'), L('servo_gate.py'), L('servo_consts.json'), os.path.join(PIPE, 'inputs', 'actuators_interim.json')] + srcs('**/outputs/sA_airframe_servos/*.json', '**/outputs/sA_airframe_servos/*.csv', PA['dyad_ingest_dir'] + '/outputs/s1_electrical/propulsion_step*.csv', PA['dyad_ingest_dir'] + '/outputs/s1_electrical/propulsion_dyad.json') + COMMON,
              'servo bandwidth / rate / torque margins + motor lag: Dyad model of record if present, else INTERIM = ES08MA II servo model of model_geom (tagged)', 'fast'); t.pop('name'); return t
def task_servo_gate():
    t = stage('servo_gate', 'servo_gate.py', [W('params'), L('servo_gate.py'), L('servo_model.py'), L('servo_consts.json')] + COMMON,
              'ES08MA II torque SF >= 3 / rate / reach per channel at 13 and 16 m/s, surface geometry from work/params.json (split study add-on)', 'fast'); t.pop('name'); return t
def task_openfoam():
    t = stage('openfoam', 'stages.py', [W('params'), L('stages.py'), os.path.join(PIPE, 'inputs', 'openfoam_geometry_stamp.json')], 'advisory: are the OpenFOAM tables stale w.r.t. aero geometry?', 'fast'); t.pop('name'); return t
def task_dyad_block():
    t = stage('dyad_block', 'stages.py', [W('params'), L('stages.py'), R('analysis/dyad_prompt_B_v6p1.txt'), R('analysis/dyad_prompt_C_v6p1.txt'), R('analysis/dyad_prompt_v6p4_final_2026-12-06.txt')] + srcs('analysis/dyad_v6p4_headless_2026-12-06/tuned_gains.json', 'analysis/dyad_v6p4_headless_2026-12-06/tuned.parm'), '(g, optional) Dyad parameter block + stale-prompt check', 'fast'); t.pop('name'); return t
def _gate(tier, deps):
    return dict(actions=[f'{PY} {L("report.py")} gates {tier}'], task_dep=deps, uptodate=[False], targets=[], doc=f'GATE {tier}: previous tier must pass (SNOOPY_OVERRIDE=1 to bypass)', verbosity=2)
FAST = ['params', 'derivatives', 'actuators', 'servo_gate', 'trim_stab', 'deriv_sanity', 'clearance', 'openfoam', 'dyad_block']
def task_gate_fast(): return _gate('fast', FAST)
def task_fast(): return dict(actions=[], task_dep=FAST + ['gate_fast'], doc='TIER FAST (seconds, box): roll-up, aero, SM/NP, trim, control margins, sanity, clearance')
# ---- medium
def _med(name, script, deps, doc, where='box'):
    t = stage(name, script, deps + COMMON, doc, 'medium', where); t.pop('name'); t['task_dep'] = ['gate_fast']; return t
def task_linmodes(): return _med('linmodes', 'medium.py', [W('params'), W('derivatives'), L('medium.py'), L('fast.py')], 'linear stability modes vs h/c (box, seconds)')
def task_quickturn(): return _med('quickturn', 'medium.py', [W('params'), W('derivatives'), L('medium.py'), R(PA['turn_baseline_metrics'])], 'reduced-order 180 deg turns, no SITL (box, seconds)')
def task_julia_takeoff():
    return _med('julia_takeoff', 'stages.py', [W('params'), L('stages.py'), L('remote.py'), os.path.join(PIPE, 'julia', 'takeoff_pipeline.jl'), R(PA['julia_takeoff_src'])] +
                srcs('analysis/takeoff_planar_2026-12-06_traces/outputs/thrust_vs_airspeed*.csv'), 'Julia EDF-assist/planing takeoff cases (mini; queued behind renders)', 'mini')
def task_controls_tuning():
    return _med('controls_tuning', 'stages.py', [W('params'), W('derivatives'), W('actuators'), L('stages.py'), L('plant.py'), L('remote.py'), os.path.join(PIPE, 'julia', 'controls_tuning.jl'), os.path.join(PIPE, 'julia', 'Project.toml'),
                os.path.join(PIPE, 'julia', 'Manifest.toml'), R(PA['scenario_dir'] + '/params/snoopy_sitl.parm'), R(PA['scenario_dir'] + '/lua/snoopy_popup.lua')],
                'Julia controls tuning: roll / pitch / GE-height / speed loops with servo + motor lags -> ArduPilot params + Lua gains (mini; queued behind renders)', 'mini')
def task_dyad_xcheck():
    return _med('dyad_xcheck', 'medium.py', [W('params'), W('derivatives'), L('medium.py'), L('plant.py'), L('aero.py'), L('fast.py'), R(CFG['aero']['geom_module'])] + srcs(PA['geom_model_dir'] + '/data/*', PA['dyad_ingest_dir'] + '/outputs/v4/*.csv'),
                'cross-check of the linear longitudinal model vs the Dyad v4 model (height-pitch mode, neutral point, CG limit, out-of-GE phugoid)')
def task_gate_medium(): return _gate('medium', ['linmodes', 'quickturn', 'julia_takeoff', 'dyad_xcheck', 'controls_tuning'])
def task_medium(): return dict(actions=[], task_dep=['fast', 'linmodes', 'quickturn', 'julia_takeoff', 'dyad_xcheck', 'controls_tuning', 'gate_medium'], doc='TIER MEDIUM (minutes): linear modes, quick turns, Julia takeoff, Julia controls tuning')
# ---- heavy
SC = CFG['paths']['scenario_dir']
def task_sitl_turns():
    t = stage('sitl_turns', 'stages.py', [W('params'), W('derivatives'), W('actuators'), W('controls_tuning'), L('stages.py'), L('remote.py'), L('physpatch.py'), R(PA['physics_model'])] + srcs(PA['geom_model_dir'] + '/*.py', PA['geom_model_dir'] + '/*.json', PA['geom_model_dir'] + '/data/*', SC + '/lua/*.lua', SC + '/run/*.sh', SC + '/run/*.py', SC + '/params/*', SC + '/model/data/*') + COMMON,
              '5 SITL/Lua turn scenarios on a mini (one job per mini, behind Blender)', 'heavy', 'mini'); t.pop('name'); t['task_dep'] = ['gate_medium']; return t
def _opt(name, doc):
    t = stage(name, 'stages.py', [W('params'), L('stages.py')], doc, 'heavy', 'mini'); t.pop('name'); t['task_dep'] = ['gate_medium']; return t
def task_gust_sweep():
    t = stage('gust_sweep', 'stages.py', [W('params'), W('derivatives'), W('actuators'), L('stages.py'), L('remote.py'), R(PA['physics_model'])] + srcs(PA['geom_model_dir'] + '/*.py', PA['geom_model_dir'] + '/*.json', PA['geom_model_dir'] + '/data/*', SC + '/lua/*.lua', SC + '/run/*.sh', SC + '/run/*.py', SC + '/params/*') + COMMON,
              'SITL gust (1-cosine, vertical/lateral) and chop sweep on the SITL mini; the 1 m/s float-gap gate case', 'heavy', 'mini'); t.pop('name'); t['task_dep'] = ['gate_medium', 'sitl_turns']; return t
def task_renders(): return _opt('renders', 'optional: Blender renders (never started by CI)')
def task_cad_rebuild(): return _opt('cad_rebuild', 'optional: CAD re-export on a mini (advisory until wired)')
def task_gate_heavy(): return _gate('heavy', ['sitl_turns', 'gust_sweep', 'renders', 'cad_rebuild'])
def task_heavy(): return dict(actions=[], task_dep=['medium', 'sitl_turns', 'gust_sweep', 'renders', 'cad_rebuild', 'gate_heavy'], doc='TIER HEAVY (tens of minutes - hours): SITL turns, gusts, OpenFOAM check, renders')
