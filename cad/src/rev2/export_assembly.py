"""Structured FreeCAD-ready assemblies (named parts, grouped sub-assemblies, colours) from cad_out_rev2/manifest.json.
  airframe : printed/structural parts + COTS envelope placeholders          -> first_print/assembly/orlyonok_a90_airframe_assembly.step
  full     : airframe (no placeholders) + purchased-hardware layer (vendor STEP + envelopes) -> orlyonok_a90_full_with_hardware.step
Run from cad/: venv/bin/python src/rev2/export_assembly.py"""
import sys, os, json, shutil, collections
sys.path[:0] = ['src/rev2hw']
from hw_common import *
OUTD = os.path.join(CAD, 'cad_out_rev2'); DEST = os.path.join(CAD, 'first_print', 'assembly'); os.makedirs(DEST, exist_ok=True)
man = json.load(open(os.path.join(OUTD, 'manifest.json')))
def sub_of(p):
    n, g = p['name'], p['group']
    if n.startswith('cots_'): return 'COTS_placeholders'
    if g == 'hull': return 'Hull'
    if n.startswith('wing_'): return 'Wing'
    if n.startswith('tail') or n.startswith('fin_'): return 'Tail_and_fin'
    if g == 'gear': return 'Landing_gear'
    if g == 'floats': return 'Floats'
    if g == 'wand': return 'Wand_sensor'
    if g == 'propulsion': return 'Propulsion'
    if g == 'bay': return 'Electronics_bay'
    return g
shapes = {}
def shp(p):
    if p['name'] not in shapes: shapes[p['name']] = cq.importers.importStep(os.path.join(OUTD, p['step'])).val()
    return shapes[p['name']]
def build(with_cots, with_hw):
    root = cq.Assembly(name='Orlyonok_A90_1to30')
    af = cq.Assembly(name='Airframe'); subs = collections.OrderedDict()
    for p in man['parts']:
        s = sub_of(p)
        if s == 'COTS_placeholders' and not with_cots: continue
        subs.setdefault(s, cq.Assembly(name=s)).add(shp(p), name=p['name'], color=cq.Color(*p['color'], 0.35 if p['skin'] else 1.0))
    for s, a in subs.items(): af.add(a, name=s)
    root.add(af, name='Airframe')
    if with_hw:
        L, ref_shape = load_layout(); cache = {}; hs = collections.OrderedDict()
        GCOL = dict(servo=(0.95, 0.35, 0.1), fastener=(0.8, 0.8, 0.2), gland=(0.1, 0.7, 0.8), seal=(0.1, 0.1, 0.1), avionics=(0.85, 0.1, 0.55), phase3=(0.6, 0.2, 0.8),
                    battery=(0.2, 0.3, 0.9), propulsion=(0.9, 0.1, 0.1), wand=(0.95, 0.6, 0.0), gear=(0.3, 0.3, 0.3), camera=(0.1, 0.8, 0.3), sensor=(0.9, 0.9, 0.1))
        for it in L['items']:
            if it['proxy']: continue
            if it['ref'] not in cache: cache[it['ref']] = ref_shape(it['ref'])
            hs.setdefault(it['group'], cq.Assembly(name='HW_' + it['group'])).add(cache[it['ref']], name=it['name'], loc=loc_from_M(it['M']), color=cq.Color(*GCOL.get(it['group'], (0.5, 0.5, 0.5)), 1.0))
        hw = cq.Assembly(name='Purchased_hardware')
        for g, a in hs.items(): hw.add(a, name='HW_' + g)
        jh = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'joint_hw.json')))
        hj = cq.Assembly(name='HW_hull_joints')
        cyl = lambda x0, x1_, y, z, r: cq.Solid.makeCylinder(r, x1_ - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0))
        for j, d in jh.items():
            x1 = d['x']; rev = d.get('rev', False); sg = 1 if rev else -1
            for k, (y, z) in enumerate(d['screws']):
                a = x1 + sg * 4.5; b = x1 - sg * 5.5; hd = a + sg * 3.0             # head seat face, shank tip, head top
                scr = cyl(min(a, b), max(a, b), y, z, 1.5).fuse(cyl(min(a, hd), max(a, hd), y, z, 2.75))
                hj.add(scr, name=f'screw_M3x10_J{j}_{k + 1}', color=cq.Color(0.8, 0.8, 0.2, 1.0))
                i0, i1 = (x1 - 5.7, x1) if rev else (x1, x1 + 5.7)
                ins = cyl(i0, i1, y, z, 2.0).cut(cyl(i0 - 1, i1 + 1, y, z, 1.5))
                hj.add(ins, name=f'insert_M3x5.7_J{j}_{k + 1}', color=cq.Color(0.85, 0.65, 0.25, 1.0))
        hw.add(hj, name='HW_hull_joints')
        root.add(hw, name='Purchased_hardware')
    return root
if __name__ == '__main__':
    for nm, (c, h) in (('orlyonok_a90_airframe_assembly', (True, False)), ('orlyonok_a90_full_with_hardware', (False, True))):
        a = build(c, h); fn = os.path.join(DEST, nm + '.step')
        a.export(fn, 'STEP', write_pcurves=False); print('saved', fn, os.path.getsize(fn) // 1000, 'kB', flush=True)
