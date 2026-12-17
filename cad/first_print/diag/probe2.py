import sys, math, json
sys.path.insert(0,'<repo>/cad/src/rev2'); sys.path.insert(0,'<repo>/cad/src')
import os; os.chdir('<repo>/cad/src/rev2')
import airframe2 as F
import cadquery as cq
O='<repo>/cad/cad_out_rev2/step/'
segs={k:cq.importers.importStep(O+f'hull_seg{k}.step').val() for k in range(1,9)}
ins=lambda s,x,y,z: s.isInside(cq.Vector(x,y,z),1e-3)
out={}
for j,xj in enumerate(F.SEG_X[1:-1],1):
    aft = xj>=F.X_STEP-1e-6
    bp=F.hull_params(xj, False if xj<=F.X_STEP+1e-6 else True); bq=F.hull_params(xj,aft)
    yc=(max(bp[0],bq[0])-7.2+min(bp[0],bq[0]))/2
    zc=bq[1]+bq[3]; zt=bq[2]-bq[4]
    row={}
    for sy in (1,-1):
        zs=[]
        z=zc+6
        while z<zt-3:
            ok=True
            for dy,dz in [(0,0),(3,0),(-3,0),(0,3),(0,-3)]:
                y=sy*yc+dy
                if not ins(segs[j],xj-1.5,y,z+dz) or not ins(segs[j+1],xj+2.25,y,z+dz): ok=False;break
            if ok: zs.append(round(z))
            z+=4
        row[sy]=zs
    print(j,xj,'yc %.2f zc %.1f zt %.1f'%(yc,zc,zt),'port',row[1],'stbd',row[-1],flush=True)
    out[j]=dict(yc=yc,zc=zc,zt=zt,port=row[1],stbd=row[-1])
json.dump(out,open('<repo>/cad/first_print/diag/probe2.json','w'))
