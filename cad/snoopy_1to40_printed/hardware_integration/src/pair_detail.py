import sys, csv, importlib.util, os, tempfile
H = os.path.abspath(os.path.dirname(__file__) + '/..')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
pairs = [p.split(':') for p in sys.argv[2:]]
need = {n for p in pairs for n in p}
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r['instance'] in need]
tf = tempfile.NamedTemporaryFile('w', suffix='.csv', delete=False); w = csv.DictWriter(tf, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows); tf.close()
items = {i['name']: i for i in A.load_placements(tf.name, H)}
for a, b in pairs:
    i = items[a]['shape'].intersect(items[b]['shape'])
    print(a, b, round(i.Volume(), 2))
    for s in i.Solids():
        bb = s.BoundingBox(); print('   ', round(s.Volume(), 2), [round(v, 2) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)])
