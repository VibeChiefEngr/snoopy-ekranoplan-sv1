import sys, json, ast, csv, math, numpy as np
sys.path.insert(0,'$HOME/agent-data/workflows/fdm-dfam/scripts')
import dfam
ROOT="<repo>/cad/snoopy_1to40_printed"
rows={r['part']:r for r in csv.DictReader(open(ROOT+"/reports/snoopy_1to40_printed_semi_parts_print_table.csv"))}
names=sys.argv[1:] or list(rows)
res={}
for n in names:
    if n.startswith(('PIN','PETG_cam_bar')): continue
    up=np.array(ast.literal_eval(rows[n]['up']),float)
    try:
        s=dfam.load(f"{ROOT}/exports_semi/step/snoopy_1to40_printed_semi_{n}.step")
        recs=[dfam.face_props(f,i) for i,f in enumerate(s.Faces())]
    except Exception as e:
        res[n]={'err':str(e)}; print(n,'ERR',e); continue
    zmin=min(np.dot(np.array(r['centroid']),up) for r in recs)
    oh=dfam.overhangs(recs,zmin,45.0,up)
    bores=[]; vert=[]
    for r in recs:
        if r['surface_type']=='Cylinder' and r.get('concave_hole'):
            ax=np.array(r['axis']); tilt=math.degrees(math.acos(min(1,abs(float(ax@up)))))
            d=2*r['radius_mm']; span=r['axial_span']
            ent={'id':r['id'],'d':round(d,2),'tilt':round(tilt,0),'len':round(span[1]-span[0],1),'area':r['area_mm2'],'c':r['centroid']}
            (bores if tilt>45 else vert).append(ent)
    res[n]={'nfaces':len(recs),'horiz_bores':sorted(bores,key=lambda e:-e['d']),'vert_bores':sorted(vert,key=lambda e:-e['d']),'dfam_overhangs':oh}
    big=[b for b in bores if b['d']>=2.5]
    print(n,'faces',len(recs),'horiz bores',len(bores),'(>=2.5mm:',[(b['d'],b['len']) for b in big][:8],') vert bores',len(vert),[b['d'] for b in sorted(vert,key=lambda e:-e['d'])][:8],'dfam_actionable',sum(o['actionable'] for o in oh))
json.dump(res,open('out/_bores.json','w'),default=float)
