import sys, json, csv, numpy as np, trimesh
ROOT="<repo>/cad/snoopy_1to40_printed"
rows=list(csv.DictReader(open(ROOT+"/reports/snoopy_1to40_printed_semi_parts_print_table.csv")))
CONTROL={'CAL_aileron','CAR_aileron','CFL_flap','CFR_flap','CR_rudder','E1L_elevator_inboard','E1R_elevator_inboard','E2L_elevator_outboard','E2R_elevator_outboard'}
FLOORS=[0.5,0.8,1.0,1.2]
out={}
for r in rows:
    n=r['part']
    if r['material']!='LW-PLA': continue
    m=trimesh.load(f"out/{n}_oriented.stl"); m.merge_vertices()
    N=16000
    pts,fi=trimesh.sample.sample_surface(m,N,seed=3)
    nn=m.face_normals[fi]
    o=pts-nn*0.01
    rc=trimesh.ray.ray_triangle.RayMeshIntersector(m)
    th=np.full(N,np.nan)
    for a in range(0,N,2000):
        loc,ir,it=rc.intersects_location(o[a:a+2000],-nn[a:a+2000],multiple_hits=False)
        th[a+ir]=np.linalg.norm(loc-o[a+ir],axis=1)+0.01
    A=m.area; V=abs(m.volume)
    res={'part':n,'qty':int(r['qty']),'vol_cm3':V/1000,'area_cm2':A/100,'hit_frac':float(np.mean(~np.isnan(th)))}
    v=th[~np.isnan(th)]
    for f in FLOORS:
        # volume to add if every local wall thinner than f is grown to f (grown inward)
        add=(A/N)/2*np.maximum(0,f-v).sum()*(1/np.mean(~np.isnan(th)))  # scale for misses
        res[f'add_{f}_cm3']=add/1000
        res[f'frac_below_{f}']=float((v<f-0.02).mean())
    out[n]=res
    print(n,flush=True,*[]) if False else print(n, {k:round(x,2) for k,x in res.items() if k.startswith('add')}, 'V',round(V/1000,1))
json.dump(out,open('out/_mass_study.json','w'))
