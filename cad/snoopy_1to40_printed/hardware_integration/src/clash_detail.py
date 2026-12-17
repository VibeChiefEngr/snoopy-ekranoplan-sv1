import sys, csv, importlib.util, os
H = os.path.abspath(os.path.dirname(__file__) + '/..')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
items = {i['name']: i for i in A.load_placements(sys.argv[1], H)}
for r in csv.DictReader(open(sys.argv[2])):
    a, b = items[r['a']]['shape'], items[r['b']]['shape']
    if r['status'].startswith('CLASH'):
        bb = a.intersect(b).BoundingBox()
        print(f"{r['a']:34s} {r['b']:22s} V={float(r['overlap_mm3']):8.1f}  x {bb.xmin:7.1f}..{bb.xmax:7.1f} y {bb.ymin:6.1f}..{bb.ymax:6.1f} z {bb.zmin:6.1f}..{bb.zmax:6.1f}")
    else:
        print(f"{r['a']:34s} {r['b']:22s} TIGHT {r['min_clearance_mm']}")
for n in sys.argv[3:]:
    bb = items[n]['shape'].BoundingBox(); print('BBOX', n, [round(v, 2) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)])
