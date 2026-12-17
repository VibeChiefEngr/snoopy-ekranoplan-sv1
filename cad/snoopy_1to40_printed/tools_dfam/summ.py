import json,glob,csv,numpy as np,trimesh
rows=[]
for f in sorted(glob.glob('out/*.json')):
    if f.endswith('_bodies.json'): continue
    d=json.load(open(f))
    m=trimesh.load(f.replace(".json","_oriented.stl"));m.merge_vertices(); 
    cc=trimesh.graph.connected_components(m.face_adjacency,nodes=np.arange(len(m.faces)))
    vols=[m.submesh([c],append=True).volume for c in cc]
    d['solid_bodies']=int(sum(v>0 for v in vols)); d['void_shells']=int(sum(v<0 for v in vols))
    json.dump(d,open(f,'w'))
    print(f"{d['part'][:26]:26s} h{d['height']:6.1f} bb{d['bbox'][0]:6.1f}x{d['bbox'][1]:6.1f} wt{int(d['watertight'])} sol{d['solid_bodies']} void{d['void_shells']:2d} base{d['bed_contact_area_mm2']:7.0f} fl{d['first_layer_area_mm2']:7.0f} rect{d.get('first_layer_rect')} oh45 {d['oh_area_gt45_mm2']:7.0f} ceil {d['flat_ceiling_area_mm2']:6.0f} br{d['n_bridge_events']:3d} isl{d['n_mid_air']:3d} dang{d['dangling_layers']} wp05 {d.get('wall_p05')} med {d.get('wall_median')} <0.8 {d.get('wall_lt08_frac')} <1.0 {d.get('wall_lt10_frac')} t.4 {d['thin_frac_0.4']} t.8 {d['thin_frac_0.8']}")
