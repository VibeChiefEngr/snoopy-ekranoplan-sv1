import json, cadquery as cq, math
d=json.load(open('src/rev2/joint_hw.json'))['1']
f=cq.importers.importStep('cad_out_rev2/step/hull_seg1.step').val()
a=cq.importers.importStep('cad_out_rev2/step/hull_seg2.step').val()
x=160.0
for (y,z) in d['screws'][:2]:
    print((y,z))
    print(' fwd pocket axis x:',[(xx,int(f.isInside(cq.Vector(xx,y,z),1e-3))) for xx in (161,159,157,155,153,152,151)])
    print(' fwd ring r2.8 at x=157:',[int(f.isInside(cq.Vector(157,y+2.8*math.cos(k*math.pi/4),z+2.8*math.sin(k*math.pi/4)),1e-3)) for k in range(8)])
    print(' aft clear axis x:',[(xx,int(a.isInside(cq.Vector(xx,y,z),1e-3))) for xx in (159,161,163,165,166)])
    print(' aft ring r2.5 at 162:',[int(a.isInside(cq.Vector(162,y+2.5*math.cos(k*math.pi/4),z+2.5*math.sin(k*math.pi/4)),1e-3)) for k in range(8)])
