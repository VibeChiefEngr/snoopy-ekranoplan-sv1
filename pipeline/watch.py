#!/usr/bin/env python3
"""Snoopy CI trigger.  Detects (a) a new git commit or (b) changed CAD/CG input FILE CONTENT (any file_dep of the doit graph, incl. inputs/overrides.json and the mass CSV)
and runs the tiered pipeline.  Deferred tiers (minis busy with Blender) are retried on every poll until they complete.
  watch.py --once            one poll (use from cron / a bot routine / the git post-commit hook)
  watch.py --loop [SEC]      poll forever (default 300 s)           watch.sh start|stop|status  wraps this
  watch.py --status          what would trigger / what is pending
Single instance (flock). Debounce: inputs must be quiet for 60 s. Never commits, never pushes, never sends anything: results land in runs/ and outbox/."""
import os, sys, time, json, fcntl, subprocess, hashlib
PIPE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(PIPE); sys.path.insert(0, os.path.join(PIPE, 'lib')); sys.path.insert(0, PIPE)
from pcommon import *
STATEF = os.path.join(STATE, 'watch.json'); LOCKF = os.path.join(STATE, 'watch.lock')
DEBOUNCE = 60; RETRY_MIN_S = 540
def inputs():
    import dodo
    fs = set()
    for n in dir(dodo):
        if n.startswith('task_'):
            for f in getattr(dodo, n)().get('file_dep', []):
                if not f.startswith(WORK) and os.path.isfile(f): fs.add(f)
    return sorted(fs)
def fingerprint(fs):
    h = hashlib.sha256()
    for f in fs: h.update(f.encode()); h.update(sha256(f, 32).encode())
    return h.hexdigest()[:16]
def head():
    try: return subprocess.check_output(['git', '-C', ROOT, 'rev-parse', 'HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception: return None
def poll(status_only=False):
    os.makedirs(STATE, exist_ok=True); st = jload(STATEF, {}); fs = inputs(); fp = fingerprint(fs); hd = head()
    newest = max((os.path.getmtime(f) for f in fs), default=0); quiet = time.time() - newest
    reason = None
    if fp != st.get('fp'): reason = 'input content changed' + (' (new commit)' if hd != st.get('head') else '')
    elif hd != st.get('head'): reason = 'new commit (inputs identical)'
    elif st.get('pending') and time.time() - st.get('last_attempt', 0) > RETRY_MIN_S: reason = f"retry pending tiers {st['pending']} (minis were busy)"
    if status_only:
        print(json.dumps(dict(fingerprint=fp, head=hd, last=st, would_trigger=reason, quiet_s=round(quiet)), indent=1)); return
    if not reason: print(time.strftime('%H:%M:%S'), 'no change'); return
    if quiet < DEBOUNCE and not st.get('pending'): print(f'inputs changed {quiet:.0f}s ago - debouncing'); return
    env = dict(os.environ)
    if st.get('pending') and fp == st.get('fp') and st.get('run'): env['SNOOPY_RESUME_RUN'] = st['run']
    print(time.strftime('%H:%M:%S'), 'TRIGGER:', reason)
    st.update(fp=fp, head=hd, last_attempt=time.time()); jdump(st, STATEF)
    p = subprocess.run([sys.executable, os.path.join(PIPE, 'run.py'), 'all'], cwd=PIPE, env=env)
    latest = os.path.realpath(os.path.join(PIPE, 'runs', 'latest')); m = jload(os.path.join(latest, 'metrics.json'), {}).get('_tiers', {})
    pend = [t for t, s in m.items() if s == 'DEFERRED'] + ([t for t in ('medium', 'heavy') if t not in m] if m.get('fast', '').startswith('PASS') else [])
    st.update(run=os.path.basename(latest), tiers=m, pending=sorted(set(pend), key=['fast', 'medium', 'heavy'].index), rc=p.returncode); jdump(st, STATEF)
    print('result:', m, 'pending:', st['pending'])
def main():
    a = sys.argv[1:]; os.makedirs(STATE, exist_ok=True)
    if '--status' in a: return poll(True)
    lk = open(LOCKF, 'w')
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: print('another pipeline run/watcher holds the lock - skipping this poll'); return
    if '--loop' in a:
        i = a.index('--loop'); sec = int(a[i + 1]) if len(a) > i + 1 and a[i + 1].isdigit() else 300
        while True:
            try: poll()
            except Exception as e: print('poll error', e)
            sys.stdout.flush(); time.sleep(sec)
    else: poll()
if __name__ == '__main__': main()
