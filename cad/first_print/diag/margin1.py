import json, cadquery as cq, math, sys
old=cq.importers.importStep('cad_out_rev2/step_pre_joint_bak/hull_seg1.step').val()
ins=lambda x,y,z: old.isInside(cq.Vector(x,y,z),1e-4)
def margin(x,y,z):
    # min over directions of distance from point to outer surface (last solid hit along ray, from point outward)
    m=99
    for k in range(24):
        a=k*math.pi/12; dy,dz=math.cos(a),math.sin(a); last=None
        for i in range(0,70):
            t=i*0.25
            if ins(x,y+dy*t,z+dz*t): last=t
        if last is None: continue
        else: m=min(m,last)
    return m
import itertools
res=[]
for y in range(14,50,3):
    for z in range(50,160,6):
        if not ins(160-0.6,y,z) and True:
            pass
        res.append((y,z,margin(155.0,y,z)))
for r in res: print(r)
