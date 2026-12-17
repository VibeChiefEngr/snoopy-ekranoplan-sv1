import cadquery as cq
s=cq.importers.importStep('cad_out_rev2/step/hull_seg1.step').val()
print([ (x,int(s.isInside(cq.Vector(x,43.11,71.01),1e-3))) for x in (120,140,150,152,153,154,154.5,155,155.5,156,158)])
print([ (x,int(s.isInside(cq.Vector(x,0,70),1e-3))) for x in (120,140,150,152,153,154,155,156,158)])
print(len(s.Solids()), s.isValid(), s.Volume())
