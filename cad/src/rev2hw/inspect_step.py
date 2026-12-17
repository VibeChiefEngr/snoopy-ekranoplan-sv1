import sys, time, cadquery as cq
from cadquery import importers
for f in sys.argv[1:]:
    t=time.time()
    try:
        w=importers.importStep(f)
        v=w.val(); bb=v.BoundingBox()
        so=w.solids().vals()
        print(f"{f}: solids={len(so)} vol={sum(s.Volume() for s in so):.0f} bbox=({bb.xmin:.1f},{bb.xmax:.1f}) ({bb.ymin:.1f},{bb.ymax:.1f}) ({bb.zmin:.1f},{bb.zmax:.1f}) size=({bb.xlen:.1f},{bb.ylen:.1f},{bb.zlen:.1f}) t={time.time()-t:.1f}s",flush=True)
    except Exception as e: print(f, 'ERR', e)
