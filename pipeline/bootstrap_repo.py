#!/usr/bin/env python3
"""Idempotent git bootstrap for Project Snoopy. Tracks only pipeline-relevant SOURCES (scripts, Lua, configs, small json/csv/md/txt <200 kB).
Big outputs (frames, videos, STEP/STL/BREP, venvs, logs, images) are excluded here AND by .gitignore. Safe to re-run: it only `git add -f`s."""
import os, subprocess, fnmatch, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); os.chdir(ROOT)
PRUNE_DIRS = ['.git', '__pycache__', '*env', 'venv', '.venv', 'site-packages', 'node_modules', 'logs', 'video*', 'renders*', 'stills*', 'frames', 'supercut', 'audio',
              'prints', 'releases', 'social', 'cad_out*', 'vendor_step', 'deliver_*', 'asm_*', 'mesh_cache', 'exports', 'exports_semi', 'slice_out', 'reference',
              '*bak*', 'runs', 'work', 'outbox', 'state', 'fea_v66', 'overnight_fea*', 'v65_fea*', 'dyad_20*', '*.egg-info', 'drawings', '_cache', 'regen*', 'new_parts', 'datasheets']
EXT = {'.py', '.jl', '.lua', '.sh', '.toml', '.parm', '.dyad', '.yaml', '.yml', '.plist', '.json', '.csv', '.md', '.txt'}
SKIP_FILES = ['viz_v66.npz', 'hlr_views.json']
files = []
for d, dn, fn in os.walk('.'):
    dn[:] = [x for x in dn if not any(fnmatch.fnmatch(x, p) for p in PRUNE_DIRS)]
    for f in fn:
        p = os.path.join(d, f)
        if (os.path.splitext(f)[1] in EXT or f == 'Makefile') and f not in SKIP_FILES and '__pycache__' not in p and not os.path.islink(p) and os.path.getsize(p) < 200_000 \
           and not any(fnmatch.fnmatch(f, '*bak*') for _ in [0]):
            files.append(p[2:])
if not os.path.isdir('.git'): subprocess.check_call(['git', 'init', '-q', '-b', 'main'])
for k, v in (('user.name', 'Snoopy Pipeline'), ('user.email', 'pipeline@snoopy.local')):
    if subprocess.run(['git', 'config', k], capture_output=True).returncode: subprocess.check_call(['git', 'config', k, v])
for i in range(0, len(files), 500): subprocess.check_call(['git', 'add', '-f', '--'] + files[i:i + 500])
print('tracked', len(subprocess.check_output(['git', 'ls-files']).split(b'\n')) - 1, 'files')
