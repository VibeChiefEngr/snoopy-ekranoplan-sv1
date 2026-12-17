"""Rev 2 checks: STEP re-import, STL watertight, Ender-3 V3 bed fit (220x220x250), laser sheet sizes."""
import os, sys, json, glob, re
import cadquery as cq, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'cad_out_rev2')
M = json.load(open(os.path.join(OUT, 'manifest.json')))
BED = sorted((220.0, 220.0, 250.0))
res = []; bad = []
for p in M['parts']:
    s = cq.importers.importStep(os.path.join(OUT, p['step'])).val()
    ok_step = s.isValid()
    t = trimesh.load(os.path.join(OUT, p['stl']))
    wt = t.is_watertight
    fit = None
    if p['printed']:
        ext = sorted(t.extents)
        fit = all(e <= b for e, b in zip(ext, BED))
        if not fit:   # try the diagonal (rotate about Z) for long thin parts
            ext2 = sorted(t.bounding_box_oriented.extents); fit = all(e <= b for e, b in zip(ext2, BED))
    res.append(dict(name=p['name'], step_valid=ok_step, stl_watertight=wt, printed=p['printed'], bed_fit=fit, extents=[round(e) for e in t.extents]))
    if not ok_step or (p['printed'] and (not wt or not fit)): bad.append(res[-1])
asm = cq.importers.importStep(os.path.join(OUT, 'orlyonok_rev2_assembly.step'))
n_asm = len(asm.solids().vals())
sheets = []
for f in sorted(glob.glob(os.path.join(ROOT, 'laser/ribsets_rev2/*.svg'))):
    head = open(f).read(600)
    w = re.search(r'width="([\d.]+)mm"', head); h = re.search(r'height="([\d.]+)mm"', head)
    sheets.append((os.path.basename(f), w and float(w.group(1)), h and float(h.group(1))))
out = dict(parts=len(res), printed=sum(r['printed'] for r in res), step_invalid=[r['name'] for r in res if not r['step_valid']],
           printed_not_watertight=[r['name'] for r in res if r['printed'] and not r['stl_watertight']],
           printed_not_fitting=[r['name'] for r in res if r['printed'] and not r['bed_fit']], assembly_solids=n_asm, laser_sheets=sheets, detail=res)
json.dump(out, open(os.path.join(OUT, 'verify_rev2.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'detail'}, indent=1))
