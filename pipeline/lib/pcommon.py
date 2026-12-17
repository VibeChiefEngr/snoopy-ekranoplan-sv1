"""Shared helpers for the Snoopy pipeline (stdlib + numpy only)."""
import os, sys, json, hashlib, time, subprocess, math
PIPE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ROOT = os.path.abspath(os.path.join(PIPE, '..'))
WORK = os.environ.get('SNOOPY_WORK', os.path.join(PIPE, 'work'))
STATE = os.path.join(PIPE, 'state')
CFG = json.load(open(os.path.join(PIPE, 'pipeline.json')))
def P(rel): return os.path.join(ROOT, rel)
def sha256(path, n=16):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:n]
def jload(path, default=None):
    try: return json.load(open(path))
    except Exception: return default
def jdump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'; json.dump(obj, open(tmp, 'w'), indent=1, sort_keys=False, default=float); os.replace(tmp, path)
def run_id(): return os.environ.get('SNOOPY_RUN_ID', 'adhoc')
def stage_out(stage, payload, metrics=None, status='ok', notes=None, meta=None):
    """Every stage writes work/<stage>.json = {stage,status,metrics{flat name->value},notes[],...payload}: DETERMINISTIC (no timestamps) so that downstream
    content-hash change detection only fires when values really change.  Run bookkeeping goes to work/<stage>.meta.json."""
    d = dict(stage=stage, status=status, metrics=metrics or {}, notes=notes or [])
    d.update(payload or {}); jdump(d, os.path.join(WORK, stage + '.json'))
    jdump(dict(run_id=run_id(), ts=time.strftime('%Y-%m-%d %H:%M:%S'), git=git_sha(), **(meta or {})), os.path.join(WORK, stage + '.meta.json')); return d
def need(stage):
    d = jload(os.path.join(WORK, stage + '.json'))
    if d is None: raise SystemExit(f'missing work/{stage}.json (run that stage first)')
    return d
def params(): return need('params')
def git_sha(short=True):
    try:
        s = subprocess.check_output(['git', '-C', ROOT, 'rev-parse', '--short=8', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
        dirty = subprocess.run(['git', '-C', ROOT, 'diff', '--quiet', 'HEAD', '--'], stderr=subprocess.DEVNULL).returncode != 0
        return s + ('+dirty' if dirty else '')
    except Exception: return 'nogit'

def view(D, key):
    """derivative set at one h/c table: ctrl/damp/stab/flap/GE-roll scheduled in h/c when the backend provides by_hc (geom), otherwise the flat set (stub)."""
    v = (D.get('by_hc') or {}).get(key)
    if not v: return D
    E = dict(D); E.update(ctrl=v['ctrl'], damp=v['damp'], stab=v['stab'], flap=v.get('flap'), ge_roll_per_CL=D['ge_roll_per_CL'], ge_yaw_cur=v.get('ge_yaw_per_CL')); return E
