import json, cadquery as cq, sys, math
AP=json.load(open('src/rev2/access_ports.json'))
for j,seg in ((2,2),(7,7)):
    s=cq.importers.importStep(f'cad_out_rev2/step/hull_seg{seg}.step').val()
    pl=cq.importers.importStep(f'cad_out_rev2/step/hull_plug_J{j}.step').val()
    print('plug bbox',[round(v) for v in (pl.BoundingBox().xmin,pl.BoundingBox().xmax,pl.BoundingBox().ymin,pl.BoundingBox().ymax,pl.BoundingBox().zmin,pl.BoundingBox().zmax)])
    for q in AP[str(j)]['ports'][:1]:
        y,z=q['screw']; dy,dz=q['dir']; xp=q['x_port']; print(j,q)
        for t in (0,1,2,3,q['skin_dist']-1.5,q['skin_dist']-0.6,q['skin_dist']-0.2,q['skin_dist']+0.5):
            print('  t %.1f seg %d plug %d'%(t,s.isInside(cq.Vector(xp,y+dy*t,z+dz*t),1e-3),pl.isInside(cq.Vector(xp,y+dy*t,z+dz*t),1e-3)))
