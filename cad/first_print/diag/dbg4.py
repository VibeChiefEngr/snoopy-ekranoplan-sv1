import cadquery as cq, math
s=cq.importers.importStep('cad_out_rev2/step/hull_seg1.step').val()
y,z=19.4,47.69
for r in (0,2.0,2.4,2.8,3.0,3.4):
    print(r,[int(s.isInside(cq.Vector(158.0,y+r*math.cos(a*math.pi/3),z+r*math.sin(a*math.pi/3)),1e-3)) for a in range(6)])
