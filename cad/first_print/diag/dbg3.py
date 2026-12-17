import cadquery as cq
O='cad_out_rev2/step_pre_joint_bak/'
s2=cq.importers.importStep(O+'hull_seg2.step').val(); s3=cq.importers.importStep(O+'hull_seg3.step').val()
for z in (160,162,164,165,166,167,168,169):
    print(z,'seg2@378.5',[int(s2.isInside(cq.Vector(378.5,y,z),1e-3)) for y in (0,)],'seg3@382.25',[int(s3.isInside(cq.Vector(382.25,y,z),1e-3)) for y in (0,)])
