"""Rev A hybrid (printed parts only): check each printable part is one valid solid and fits the Ender-3 V3 SE (220 x 220 x 250 mm), any orientation incl. diagonal."""
import os, json, math, numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
M = json.load(open(os.path.join(ROOT, 'exports_hybrid_h2', 'manifest.json'))); rows = []
for k, v in M.items():
    if v['kind'] in ('foam', 'ref'): continue   # foam is hot-wire cut, refs are bought rods
    me = trimesh.load(os.path.join(ROOT, 'exports_hybrid_h2', 'stl', v['file'] + '.stl'))
    ext = sorted(me.bounding_box_oriented.primitive.extents); how = None
    for h, (p, q) in [(ext[0], (ext[2], ext[1])), (ext[1], (ext[2], ext[0])), (ext[2], (ext[1], ext[0]))]:
        if h > 250 or how: continue
        for th in np.radians(np.arange(0, 90.1, 0.5)):
            if p * math.cos(th) + q * math.sin(th) <= 220 and p * math.sin(th) + q * math.cos(th) <= 220:
                how = f'{"flat" if th == 0 else f"diagonal {math.degrees(th):.0f} deg"}, height {h:.0f} mm'; break
    rows.append(dict(part=k, module=v['module'], kind=v['kind'], valid=v['valid'], solids=v['n_solids'], obb_mm=[round(e, 1) for e in ext[::-1]], fits=bool(how), how=how or 'DOES NOT FIT'))
json.dump(rows, open(os.path.join(ROOT, 'reports', 'snoopy_1to60_revA_hybrid_h2_bedfit.json'), 'w'), indent=1)
for r in rows: print(f"{r['part']:30s} {str(r['obb_mm']):24s} valid={r['valid']} solids={r['solids']} {r['how']}")
print('ALL OK' if all(r['fits'] and r['valid'] and r['solids'] == 1 for r in rows) else 'PROBLEMS')
