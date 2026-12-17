import cadquery as cq
O='cad_out_rev2/step/'
s1=cq.importers.importStep(O+'hull_seg1.step').val(); s2=cq.importers.importStep(O+'hull_seg2.step').val()
for z in (84,90,98,106,112):
    print(z,'seg1@158.5',[int(s1.isInside(cq.Vector(158.5,y,z),1e-3)) for y in (50,51,52,53,54,55,56)],'seg2@162.25',[int(s2.isInside(cq.Vector(162.25,y,z),1e-3)) for y in (50,51,52,53,54,55,56)])
