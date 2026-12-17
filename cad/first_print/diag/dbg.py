import cadquery as cq
O='cad_out_rev2/step/'
for k,x in ((4,812.5),(5,816.25),(6,1157.5),(7,1161.0)):
    s=cq.importers.importStep(O+f'hull_seg{k}.step').val()
    bb=s.BoundingBox(); print(k,'bbox x',round(bb.xmin),round(bb.xmax),'y',round(bb.ymin),round(bb.ymax),'z',round(bb.zmin),round(bb.zmax), s.isValid())
    for y in (51,53,55,56,57,58,59):
        print('  y',y,[int(s.isInside(cq.Vector(x,y,z),1e-3)) for z in (50,80,100,120,140)])
