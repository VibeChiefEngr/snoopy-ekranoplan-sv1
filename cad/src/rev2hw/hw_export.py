"""export orlyonok_rev2_1_assembly_hw.step (+ exploded) = rev 2.1 structure (non-cots parts) + purchased hardware layer"""
import sys; sys.path[:0] = ['src/rev2hw']
from hw_common import *
OUTD = os.path.join(CAD, 'cad_out_rev2')
L, ref_shape = load_layout(os.environ.get('HW_LAYOUT'))
man = json.load(open(os.path.join(OUTD, 'manifest.json')))
GCOL = dict(servo=(0.95, 0.35, 0.1), fastener=(0.8, 0.8, 0.2), gland=(0.1, 0.7, 0.8), seal=(0.1, 0.1, 0.1), avionics=(0.85, 0.1, 0.55), phase3=(0.6, 0.2, 0.8),
            battery=(0.2, 0.3, 0.9), propulsion=(0.9, 0.1, 0.1), wand=(0.95, 0.6, 0.0), gear=(0.3, 0.3, 0.3), camera=(0.1, 0.8, 0.3), sensor=(0.9, 0.9, 0.1))
GEXP = dict(servo=(0, 0, 250), fastener=(0, 0, 330), gland=(0, 0, 200), seal=(0, 0, 340), avionics=(0, 0, 300), phase3=(0, 0, 360), battery=(0, 0, 100), propulsion=(120, 0, 420),
            wand=(60, 140, -60), gear=(0, 0, -260), camera=(0, 0, 200), sensor=(0, 0, 250))
shapes = {}
for exploded in (False, True):
    asm = cq.Assembly(name='orlyonok_rev2_1_hw' + ('_exploded' if exploded else ''))
    for p in man['parts']:
        if p['name'].startswith('cots_'): continue
        if p['name'] not in shapes: shapes[p['name']] = load(os.path.join(OUTD, p['step']))
        loc = cq.Location(V(*p['explode'])) if exploded else cq.Location()
        asm.add(shapes[p['name']], name=p['name'], loc=loc, color=cq.Color(*p['color'], 0.35 if p['skin'] else 1.0))
    cache = {}
    for it in L['items']:
        if it['proxy']: continue
        if it['ref'] not in cache: cache[it['ref']] = ref_shape(it['ref'])
        loc = loc_from_M(it['M'])
        if exploded: loc = cq.Location(V(*GEXP.get(it['group'], (0, 0, 200)))) * loc
        asm.add(cache[it['ref']], name=('vendor_' if it['cat'] and 0 else '') + it['name'], loc=loc, color=cq.Color(*GCOL.get(it['group'], (0.5, 0.5, 0.5)), 1.0))
    fn = os.path.join(OUTD, 'orlyonok_rev2_1_assembly_hw' + ('_exploded' if exploded else '') + '.step')
    asm.export(fn, 'STEP', write_pcurves=False); print('saved', fn, os.path.getsize(fn) // 1000, 'kB', flush=True)
# swept disc proxies (separate small STEP)
asm = cq.Assembly(name='prop_swept_discs')
for it in L['items']:
    if it['proxy']: asm.add(ref_shape(it['ref']), name=it['name'], loc=loc_from_M(it['M']))
asm.export(os.path.join(CAD, 'vendor_step', 'vendor_prop_swept_discs_PROXY.step'), 'STEP')
