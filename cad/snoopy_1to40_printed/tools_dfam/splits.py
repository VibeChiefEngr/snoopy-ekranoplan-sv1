import json, ast, csv, math, numpy as np, trimesh
ROOT="<repo>/cad/snoopy_1to40_printed"
rows={r['part']:r for r in csv.DictReader(open(ROOT+"/reports/snoopy_1to40_printed_semi_parts_print_table.csv"))}
CAND=['CAL_aileron','CAR_aileron','CFL_flap','CFR_flap','CR_rudder','E1L_elevator_inboard','E1R_elevator_inboard','E2L_elevator_outboard','E2R_elevator_outboard','FLa_float_nose','FRa_float_nose','H3_wing_stub_spar','H4_wing_servo_bay','H5_aft_fin_socket','T0c_nacelle','W1L_wing_inboard','W1R_wing_inboard','W2L_wing_outboard','W2R_wing_outboard','T1L_tailplane_inboard','T2L_tailplane_middle','T3L_tailplane_outboard']
res={}
for n in CAND:
    d=json.load(open(f"out/{n}.json")); w=json.load(open(f"out/{n}_walls.json"))
    H=d['height']; L=d['layers']; zl=np.array([l['z'] for l in L]); ar=np.array([l['area'] for l in L],float)
    nseg=max(2,math.ceil(H/130)) if H>135 else 2
    # candidate for each cut (equal split targets)
    cuts=[]
    for k in range(1,nseg):
        tgt=H*k/nseg; lo,hi=tgt-0.12*H,tgt+0.12*H
        best=None
        for z in np.arange(max(lo,15),min(hi,H-15),1.0):
            sc=0
            for b in d['max_bridge']:
                if abs(b['z']-z)<4: sc+=b['area']/5
            for c in d['flat_ceilings']:
                if abs(c['z']-z)<4: sc+=c['area_mm2']/5
            for b in d['mid_air_islands']:
                if abs(b['z']-z)<4: sc+=5
            for l in w['layers']:
                if l['minwall'] is not None and l['minwall']<0.3 and abs(l['z']-z)<3 and not n.startswith(('C','E','T')): sc+=10
            i=np.argmin(abs(zl-z)); j=max(0,i-3); j2=min(len(zl)-1,i+3)
            sc+=np.abs(np.diff(ar[j:j2+1])).sum()/max(ar[i],1)*10   # section changes
            sc+=abs(z-tgt)*0.2
            if best is None or sc<best[0]: best=(sc,z)
        cuts.append(round(float(best[1]),0))
    # perimeter at cut for added mass/pins
    m=trimesh.load(f"out/{n}_oriented.stl"); 
    pers=[]; areas=[]
    for z in cuts:
        s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
        pers.append(round(float(sum(e.length for e in s.entities and [])) if False else float(s.length),0) if s is not None else 0)
    # assembly station along up
    up=np.array(ast.literal_eval(rows[n]['up']),float)
    ma=trimesh.load(f"{ROOT}/exports_semi/stl/snoopy_1to40_printed_semi_{n}.stl")
    smin=float((ma.vertices@up).min())
    res[n]={'height':H,'n_pieces':nseg,'cuts_z':cuts,'cut_station_along_up_mm':[round(smin+z,1) for z in cuts],'up':list(up),'seg_heights':[round(b-a,0) for a,b in zip([0]+cuts,cuts+[H])],'perimeter_mm':pers}
    print(n,res[n])
json.dump(res,open('out/_splits.json','w'),default=float)
