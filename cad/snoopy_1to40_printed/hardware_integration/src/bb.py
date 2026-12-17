import sys, cadquery as cq
for p in sys.argv[1:]:
    s = cq.importers.importStep(p).val(); b = s.BoundingBox(); c = s.Center()
    print(f'{p.split("/")[-1]:60s} x {b.xmin:8.2f}..{b.xmax:8.2f}  y {b.ymin:7.2f}..{b.ymax:7.2f}  z {b.zmin:7.2f}..{b.zmax:7.2f}  c=({c.x:.1f},{c.y:.1f},{c.z:.1f})')
