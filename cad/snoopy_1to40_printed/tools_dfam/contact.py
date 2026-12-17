import sys, json, numpy as np, trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
name=sys.argv[1]; outdir="<repo>/cad/snoopy_1to40_printed/reports/dfam_review/"
d=json.load(open(f"out/{name}.json")); w=json.load(open(f"out/{name}_walls.json"))
m=trimesh.load(f"out/{name}_oriented.stl"); m.merge_vertices()
H=d['height']
zs=[0.1]
for b in sorted(d['max_bridge'],key=lambda b:-b['area'])[:3]: zs.append(b['z'])
for b in d['mid_air_islands'][:2]: zs.append(b['z'])
bad=[l for l in w['layers'] if l['minwall'] is not None and l['minwall']<0.15]
if bad: zs.append(min(bad,key=lambda l:l['minwall'])['z'])
zs+= [H*0.5, H-0.9]
zz=[]
for z in sorted(zs):
    if not zz or abs(z-zz[-1])>3: zz.append(z)
zz=zz[:8]
fig=plt.figure(figsize=(17,11))
gs=fig.add_gridspec(3,max(4,len(zz)//2+1 if len(zz)>6 else 4))
# heatmaps
pts,fi=trimesh.sample.sample_surface(m,50000,seed=2)
nz=m.face_normals[fi][:,2]; ang=np.degrees(np.arcsin(np.clip(-nz,-1,1))); ang[nz>=0]=0
onbed=(nz<-0.999)&(pts[:,2]<0.06)
cls=np.zeros(len(pts),int); cls[ang>45.5]=1; cls[ang>60]=2; cls[ang>80]=3; cls[onbed]=0
col=np.array(['#c8c8c8','#f2d600','#ff8c00','#e00000'])
for k,(ix,lab) in enumerate([(0,'X'),(1,'Y')]):
    ax=fig.add_subplot(gs[0,k]); order=np.argsort(cls)
    ax.scatter(pts[order,ix],pts[order,2],s=0.4,c=col[cls[order]],linewidths=0); ax.set_aspect('equal'); ax.set_title(f"overhang heatmap, side view ({lab}-Z) grey ok / yellow 45-60 / orange 60-80 / red >80°",fontsize=6)
ax=fig.add_subplot(gs[0,2]); order=np.argsort(cls)
ax.scatter(pts[order,0],pts[order,1],s=0.4,c=col[cls[order]],linewidths=0); ax.set_aspect('equal'); ax.set_title("heatmap, top view (X-Y)",fontsize=6)
# layer plots
ax=fig.add_subplot(gs[0,3]); L=d['layers']
zl=[l['z'] for l in L]; ax.plot(zl,[l['area'] for l in L],label='section area mm²'); ax.set_yscale('log')
ax2=ax.twinx(); mw=[(l['z'],l['minwall']) for l in w['layers'] if l['minwall'] is not None]
if mw: ax2.plot(*zip(*mw),color='r',lw=0.8,label='min wall mm'); ax2.set_ylim(0,2.5); ax2.axhline(0.8,color='r',ls=':',lw=0.6)
ax.set_title(f"area & min wall (red) vs Z; height {H} mm",fontsize=6)
import itertools
from shapely.geometry import Polygon
cols=3 if len(zz)>3 else len(zz)
for i,z in enumerate(zz):
    r=1+i//4; c=i%4
    if r>2: break
    ax=fig.add_subplot(gs[r,c])
    s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    if s is not None:
        p,_=s.to_2D()
        try:
            for P in p.polygons_full:
                ex=np.array(P.exterior.coords); ax.fill(ex[:,0],ex[:,1],facecolor='#6baed6',edgecolor='k',lw=0.4)
                for it in P.interiors:
                    ii=np.array(it.coords); ax.fill(ii[:,0],ii[:,1],facecolor='white',edgecolor='k',lw=0.3)
        except Exception:
            pass
        for e in p.discrete: ax.plot(e[:,0],e[:,1],color='k',lw=0.3)
    ax.set_aspect('equal'); ax.set_title(f"section z={z:.1f} mm",fontsize=6)
fig.suptitle(f"{name}  ({d['material']}, up={d['up']}, bbox {d['bbox']} mm, flat ceilings {d['flat_ceiling_area_mm2']} mm², overhang>45° {d['oh_area_gt45_mm2']} mm²)",fontsize=10)
plt.tight_layout(rect=[0,0,1,0.96]); plt.savefig(outdir+f"{name}.png",dpi=70); plt.close()
print(name,'png')
