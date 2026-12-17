#!/usr/bin/env python3
"""Generate the pipeline's copy of the SITL physics model with the CAD roll-up values patched in (mass, inertia, CG, control/damping derivatives).
The ORIGINAL model file is never modified. Every substitution must match exactly once, otherwise we stop (layout drift = loud failure).
CG handling the original lacks: its tables are Cm about 45 % MAC, with no CG term -> we add  Cm += CL*DXC  and shift contact points / EDF-independent geometry."""
import os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *

def sub1(src, pat, rep, flags=0):
    new, n = re.subn(pat, lambda m: rep, src, count=0, flags=flags)
    if n != 1: raise SystemExit(f'physics patch: pattern {pat!r} matched {n} times (expected 1) - snoopy_physics.py layout changed')
    return new

def patch(params, D, template=None, act=None):
    src = open(template or P(CFG['paths']['physics_model'])).read()
    I = params['inertia']; zc = params['cg']['z_m']; ref = D['ref']; MAC = params['geometry']['wing']['MAC_m']
    DXM = params['cg']['x_m'] - ref['x_ref45_m']; DXC = DXM / MAC
    src = sub1(src, r"^m = [\d.]+\s*$", f"m = {params['mass_kg']:.5f}", re.M)
    src = sub1(src, r"^I = np\.array\(\[\[.*\]\]\).*$", f"I = np.array([[{I['Ixx']:.5f}, 0, {-I['Ixz']:.5f}], [0, {I['Iyy']:.5f}, 0], [{-I['Ixz']:.5f}, 0, {I['Izz']:.5f}]])     # pipeline: CAD point-mass roll-up", re.M)
    src = sub1(src, r"^ZCG = [\d.]+", f"ZCG = {zc:.5f}", re.M)
    c, d, s = D['ctrl'], D['damp'], D['stab']
    src = sub1(src, r"^CL_de, Cm_de = .*$", f"CL_de, Cm_de = {c['CL_de']:.5f}, {c['Cm_de']:.5f}                    # pipeline (derivatives.json)", re.M)
    src = sub1(src, r"^Cl_da, Cn_da = .*$", f"Cl_da, Cn_da = {c['Cl_da']:.5f}, {c['Cn_da']:.5f}", re.M)
    src = sub1(src, r"^Cn_dr, CY_dr, Cl_dr = .*$", f"Cn_dr, CY_dr, Cl_dr = {c['Cn_dr']:.5f}, {c['CY_dr']:.5f}, {c['Cl_dr']:.5f}", re.M)
    src = sub1(src, r"^Cm_q, Cl_p, Cn_r, Cl_r, Cn_p = .*$", f"Cm_q, Cl_p, Cn_r, Cl_r, Cn_p = {d['Cm_q']:.5f}, {d['Cl_p']:.5f}, {d['Cn_r']:.5f}, {d['Cl_r']:.5f}, {d['Cn_p']:.5f}", re.M)
    src = sub1(src, r"^CY_b, Cn_b, Cl_b = .*$", f"CY_b, Cn_b, Cl_b = {s['CY_b']:.5f}, {s['Cn_b']:.5f}, {s['Cl_b']:.5f}", re.M)
    src = re.sub(r"^(    Cm = c\[2\] \+ c\[3\] \* al \+ Cm_de \* de \+ Cm_q \* qq \* qh)$", lambda m: m.group(1) + "  + CL * DXC          # pipeline: CG-shift term (tables are about 45 % MAC)", src, count=1, flags=re.M)
    if 'CL * DXC' not in src: raise SystemExit('physics patch: Cm line not found')
    if act:      # servo model of record (Dyad) or INTERIM: first-order lag + rate limit (the original had a plain 0.04 s lag, no rate limit)
        tf = act['servo_tf']; src = sub1(src, r"^(        srv \+= )\(np\.r_\[cmd\[0\], cmd\[1\], 0, cmd\[3\]\] - srv\) \* min\(1, h / 0\.04\); srv\[2\] = 0$",
            f"        _d = (np.r_[cmd[0], cmd[1], 0, cmd[3]] - srv) * min(1, h / {tf['tau_s']:.5f}); _l = np.radians({tf['rate_dps']:.1f}) * h / np.array([DA_MAX, DE_MAX, 1e9, DR_MAX]); srv += np.clip(_d, -_l, _l); srv[2] = 0   # pipeline: actuator model ({act['source']})", re.M)
    hook = f"""
# ---- pipeline CG patch: contact points are body-FRD relative to the CG; move them with the CG ----
DXC = {DXC:.6f}; _DXM = {DXM:.6f}; _DZM = ZCG - 0.0805
PTS = {{k_: (v_[0] - _DXM, v_[1], v_[2] + _DZM) for k_, v_ in PTS.items()}}
P_TOF = P_TOF - np.array([_DXM, 0.0, 0.0]); P_WAND = P_WAND - np.array([_DXM, 0.0, 0.0])
"""
    src = re.sub(r"^(P_WAND = .*)$", lambda m: m.group(1) + hook, src, count=1, flags=re.M)
    if 'pipeline CG patch' not in src: raise SystemExit('physics patch: P_WAND anchor not found')
    return src

if __name__ == '__main__':
    out = sys.argv[1]
    params = need('params'); D = need('derivatives'); tpl = D.get('physics_template'); tpl = P(tpl) if tpl else None
    src = patch(params, D, tpl, jload(os.path.join(WORK, 'actuators.json'))); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); open(out, 'w').write(src)
    import py_compile; py_compile.compile(out, doraise=True); print('patched model ->', out)
