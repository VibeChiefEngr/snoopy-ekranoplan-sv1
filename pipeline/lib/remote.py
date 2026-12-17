#!/usr/bin/env python3
"""Queue-aware remote job runner for the minis (the box only coordinates).
  remote.py probe                                   -> prints busy/free per host (read-only)
  remote.py run --stage S --payload DIR --entry 'bash job.sh' --fetch OUTDIR [--wait SEC] [--timeout SEC] [--kind heavy|light] [--hosts the compute node,the compute node]
Rules: ONE pipeline job per mini at a time (mkdir lock ~/snoopy/pipeline/locks/job.lock on the mini); never start while a busy-pattern process is running
(Blender by default; also SITL / Julia / OpenFOAM jobs of any origin).  If every mini is busy: exit 75 (DEFERRED) unless --wait is given, in which case poll every 60 s.
No admin rights are needed (user-level files only).  Job dirs live in ~/snoopy/pipeline/jobs/<run>/<stage> and are removed after the results are fetched."""
import os, sys, subprocess, time, argparse, shlex, json
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
H = CFG['hosts']; SSH = ['ssh', '-F', H['ssh_config'], '-o', 'ConnectTimeout=10', '-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=30']
DEFERRED = 75
def ssh(host, cmd, inp=None, timeout=60):
    return subprocess.run(SSH + [host, cmd], input=inp, capture_output=True, timeout=timeout)
def busy_once(host):
    """returns (is_busy, reason). Pattern trick [B]lender stops pgrep matching its own command line."""
    pats = '|'.join(('[' + p[0] + ']' + p[1:]) if p[0].isalpha() else p for p in H['busy_patterns'])
    r = ssh(host, f"pgrep -fl -i '{pats}' 2>/dev/null | head -3; echo ---; if [ -d ~/snoopy/pipeline/locks/job.lock ]; then echo LOCKED $(cat ~/snoopy/pipeline/locks/job.lock/owner 2>/dev/null); fi")
    if r.returncode not in (0, 1): return True, f'ssh failed rc={r.returncode}: {r.stderr.decode()[:120]}'
    out = r.stdout.decode(); procs, _, lock = out.partition('---')
    if procs.strip(): return True, 'running: ' + procs.strip().splitlines()[0][:110]
    if 'LOCKED' in lock:
        owner = lock.strip().split(' ', 1)[-1]
        if ssh(host, f"p=$(echo '{owner}' | awk '{{print n/a}}'); [ -n \"$p\" ] && kill -0 $p 2>/dev/null && echo alive").stdout.decode().strip() == 'alive': return True, 'pipeline job running: ' + owner
        ssh(host, 'rm -rf ~/snoopy/pipeline/locks/job.lock')                                      # stale lock from a dead job
    return False, 'free'
def busy(host):
    for i in range(H.get('quiet_probes', 1)):
        b, why = busy_once(host)
        if b: return b, why
        if i < H.get('quiet_probes', 1) - 1: time.sleep(H.get('quiet_gap_s', 10))
    return False, f"free ({H.get('quiet_probes', 1)} clear probes)"
def probe(hosts):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(len(hosts)) as ex: return dict(zip(hosts, ex.map(busy, hosts)))
def acquire(host, tag):
    r = ssh(host, f"mkdir -p ~/snoopy/pipeline/locks && mkdir ~/snoopy/pipeline/locks/job.lock && echo '{tag} '$$ > ~/snoopy/pipeline/locks/job.lock/owner && echo got")
    return r.stdout.decode().strip().endswith('got')
def release(host): ssh(host, 'rm -rf ~/snoopy/pipeline/locks/job.lock')

def run_remote(stage, payload, entry, fetch, hosts, wait=0, timeout=3600, log=None):
    deadline = time.time() + wait
    while True:
        st = probe(hosts); free = [h for h, (b, _) in st.items() if not b]
        for h in free:
            if acquire(h, f'{run_id()}/{stage}'): break
        else:
            h = None
        if h: break
        if time.time() >= deadline:
            return DEFERRED, dict(host=None, reason='; '.join(f'{k}: {v[1]}' for k, v in st.items()))
        time.sleep(60)
    jd = f'~/snoopy/pipeline/jobs/{run_id()}/{stage}'; t0 = time.time()
    try:
        tar = subprocess.run(['tar', 'czf', '-', '-C', payload, '.'], capture_output=True, check=True).stdout
        r = ssh(h, f'rm -rf {jd}; mkdir -p {jd} && tar xzf - -C {jd}', inp=tar, timeout=300)
        if r.returncode: return 1, dict(host=h, reason='payload copy failed: ' + r.stderr.decode()[:200])
        r = ssh(h, f"cd {jd} && export PATH=$HOME/.juliaup/bin:$HOME/.local/bin:$PATH && nice -n 10 timeout {timeout} {entry}", timeout=timeout + 120)
        if log: open(log, 'wb').write(r.stdout + b'\n--- stderr ---\n' + r.stderr)
        os.makedirs(fetch, exist_ok=True)
        f = subprocess.run(SSH + [h, f'cd {jd}/out 2>/dev/null && tar czf - .'], capture_output=True, timeout=600)
        if f.stdout: subprocess.run(['tar', 'xzf', '-', '-C', fetch], input=f.stdout, check=False)
        return r.returncode, dict(host=h, seconds=round(time.time() - t0, 1), fetched_bytes=len(f.stdout))
    finally:
        ssh(h, f'rm -rf {jd}'); release(h)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd'); ap.add_argument('--stage'); ap.add_argument('--payload'); ap.add_argument('--entry'); ap.add_argument('--fetch')
    ap.add_argument('--wait', type=int, default=0); ap.add_argument('--timeout', type=int, default=3600); ap.add_argument('--hosts', default=','.join(H['heavy'])); ap.add_argument('--log')
    a = ap.parse_args(); hosts = a.hosts.split(',')
    if a.cmd == 'probe':
        for h, (b, why) in probe(hosts).items(): print(f'{h}: {"BUSY" if b else "free"} - {why}')
    else:
        rc, info = run_remote(a.stage, a.payload, a.entry, a.fetch, hosts, a.wait, a.timeout, a.log); print(json.dumps(info)); sys.exit(rc)
