import sys, json, numpy as np, trimesh
from scipy.spatial import cKDTree
name=sys.argv[1]
m=trimesh.load(f"out/{name}_oriented.stl"); m.merge_vertices()
cc=trimesh.graph.connected_components(m.face_adjacency,nodes=np.arange(len(m.faces)))
bs=[m.submesh([c],append=True) for c in cc]
info=[]
for i,b in enumerate(bs):
    info.append(dict(i=i,faces=len(b.faces),vol=round(float(b.volume),1),wt=bool(b.is_watertight),bb=[np.round(b.bounds[0],1).tolist(),np.round(b.bounds[1],1).tolist()]))
pairs=[]
for i in range(len(bs)):
    for j in range(i+1,len(bs)):
        a,b=bs[i],bs[j]
        if np.any(a.bounds[1]<b.bounds[0]-0.05) or np.any(b.bounds[1]<a.bounds[0]-0.05): continue
        va=a.vertices; vb=b.vertices
        ia=0;ib=0
        if b.is_watertight and abs(b.volume)>1: ib=int(b.contains(va[::max(1,len(va)//400)]).sum())
        if a.is_watertight and abs(a.volume)>1: ia=int(a.contains(vb[::max(1,len(vb)//400)]).sum())
        d=cKDTree(vb).query(va)[0].min()
        pairs.append(dict(a=i,b=j,a_in_b=ia,b_in_a=ib,min_vert_dist=round(float(d),3)))
res=dict(part=name,n=len(bs),bodies=info,pairs=pairs)
# classify
kiss=[p for p in pairs if p['a_in_b']==0 and p['b_in_a']==0]
ov=[p for p in pairs if p['a_in_b'] or p['b_in_a']]
res['n_overlap_pairs']=len(ov); res['n_nonoverlap_adjacent_pairs']=len(kiss)
res['volumes_sorted']=sorted([b['vol'] for b in info],reverse=True)[:6]
res['isolated_bodies']=[b['i'] for b in info if not any(p['a']==b['i'] or p['b']==b['i'] for p in pairs)]
json.dump(res,open(f"out/{name}_bodies.json","w"))
print(name,res['n'],'overlap pairs',len(ov),'bbox-adjacent no-overlap',len(kiss),'isolated',len(res['isolated_bodies']),'vols',res['volumes_sorted'])
