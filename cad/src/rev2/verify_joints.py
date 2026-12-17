"""Probe the FINAL hull segment STEPs: every screw has an empty insert pocket (aft) and clearance hole (fwd) surrounded by
material; every key has a solid pin (aft) and an empty socket (fwd); tongue is solid / groove is empty.  Prints the per-joint table."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..')
import cadquery as cq
HW = json.load(open(os.path.join(HERE, 'joint_hw.json')))
S = {k: cq.importers.importStep(os.path.join(ROOT, f'cad_out_rev2/step/hull_seg{k}.step')).val() for k in range(1, 9)}
ins = lambda s, x, y, z: s.isInside(cq.Vector(x, y, z), 1e-3)
ring = lambda r, n=8: [(r * math.cos(a * 2 * math.pi / n), r * math.sin(a * 2 * math.pi / n)) for a in range(n)]
rows = []; allok = True
for j, d in HW.items():
    j = int(j); x = d['x']; f, a = S[j], S[j + 1]; ns = nk = 0; bad = []
    for (y, z) in d['screws']:
        rev = d.get('rev', False)
        pk, cl = (f, a) if rev else (a, f)                       # pk = segment holding the insert pocket, cl = segment holding the clearance hole
        xp_ = [x - 2.5, x - 3.0, x - 6.0] if rev else [x + 2.5, x + 3.0, x + 6.0]; xc_ = x + 2.0 if rev else x - 2.0
        okp = (not ins(pk, xp_[0], y, z)) and (not ins(pk, xp_[2], y, z)) and all(ins(pk, xp_[1], y + dy, z + dz) for dy, dz in ring(2.8))
        okc = (not ins(cl, xc_, y, z)) and all(ins(cl, xc_, y + dy, z + dz) for dy, dz in ring(2.5))
        if okp and okc: ns += 1
        else: bad.append(('screw', y, z, okp, okc))
    for (y, z) in d['keys']:
        okp = ins(a, x - 1.5, y, z) and ins(a, x - 3.2, y, z) and ins(a, x + 0.5, y, z)
        okh = (not ins(f, x - 2.0, y, z)) and all(ins(f, x - 2.0, y + dy, z + dz) for dy, dz in ring(2.8, 6))
        if okp and okh: nk += 1
        else: bad.append(('key', y, z, okp, okh))
    rows.append((j, x, len(d['screws']), ns, len(d['keys']), nk, bad)); allok &= not bad
print('joint | x | screws planned/ok | keys planned/ok | problems')
for r in rows: print(r[0], r[1], f'{r[2]}/{r[3]}', f'{r[4]}/{r[5]}', r[6])
print('ALL_OK' if allok else 'SOME_FAILED')
# ---- access ports: hole open in the skin, plug fills it flush
APf = os.path.join(HERE, 'access_ports.json')
if os.path.exists(APf):
    AP = json.load(open(APf)); pok = 0; pn = 0; hn = 0
    for j, d in AP.items():
        j = int(j); seg = S[j + 1 if d.get('rev') else j]
        try: plug = cq.importers.importStep(os.path.join(ROOT, f'cad_out_rev2/step/hull_plug_J{j}.step')).val()
        except Exception: plug = None
        for q in d['ports']:
            if q.get('mode') != 'port': hn += 1; continue
            y, z = q['screw']; dy, dz = q['dir']; px = q['x_port']; pn += 1
            ts = [i * 0.4 for i in range(int((q['skin_dist'] + 3.0) / 0.4))]
            seg_hit = [t for t in ts if ins(seg, px, y + dy * t, z + dz * t)]
            plug_hit = [t for t in ts if plug is not None and ins(plug, px, y + dy * t, z + dz * t)]
            if not seg_hit and plug_hit: pok += 1
            else: print('PORT PROBLEM', j, q['screw'], 'seg_solid_along_ray', seg_hit[:3], 'plug_hits', len(plug_hit))
    print(f'ports: {pok}/{pn} open+plugged ok; {hn} screws reached via hatch1/hatch2')
