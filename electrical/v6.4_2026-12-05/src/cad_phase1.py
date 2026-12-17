"""Phase 1: load the v6.4 render placements (real ARK STEPs), cache meshes, dump bboxes."""
import sys, os, json, hashlib, importlib.util
import cadquery as cq
H = '<repo>/cad/snoopy_1to40_printed/hardware_integration'
OUT = os.path.abspath(os.path.dirname(__file__) + '/../cad')
spec = importlib.util.spec_from_file_location('A', '$HOME/agent-data/workflows/vendor-step-assembly/scripts/assemble.py')
A = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(spec.origin)); spec.loader.exec_module(A)
items = A.load_placements(H + '/placements_v6_render.csv', H)
os.makedirs(OUT + '/mesh', exist_ok=True)
bb = {}
for it in items:
    f = f'{OUT}/mesh/{it["name"]}.stl'
    if not os.path.exists(f):
        cq.exporters.export(cq.Workplane().add(it['shape']), f, tolerance=0.15, angularTolerance=0.2)
    b = it['shape'].BoundingBox()
    bb[it['name']] = dict(part=it['part'], group=it['group'], color=it['color'], mass_g=it['mass_g'],
                          min=[round(b.xmin, 2), round(b.ymin, 2), round(b.zmin, 2)], max=[round(b.xmax, 2), round(b.ymax, 2), round(b.zmax, 2)])
    print(it['name'], bb[it['name']]['min'], bb[it['name']]['max'], flush=True)
json.dump(bb, open(OUT + '/bboxes_v64.json', 'w'), indent=1)
