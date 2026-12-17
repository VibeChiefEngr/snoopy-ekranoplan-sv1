import json, cadquery as cq, math
d=json.load(open('src/rev2/joint_hw.json'))['1']
f=cq.importers.importStep('cad_out_rev2/step/hull_seg1.step').val()
for (y,z) in d['screws']:
    print((y,z))
    for r in (2.4,2.8,3.2):
        for xx in (154.5,156,158,159.5):
            print('  r',r,'x',xx,''.join(str(int(f.isInside(cq.Vector(xx,y+r*math.cos(k*math.pi/8),z+r*math.sin(k*math.pi/8)),1e-3))) for k in range(16)))
