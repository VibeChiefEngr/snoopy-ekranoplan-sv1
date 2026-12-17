import csv, json, numpy as np, trimesh, os
R='<repo>/cad/snoopy_1to40_printed/'
rows=list(csv.DictReader(open(R+'reports/snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv')))
man=json.load(open(R+'exports_semi/manifest.json'))
HULL=('H1_','H2_','H3_','H4_','H5_','LID_')
def build(hull_scale, extra_pin=0.0):
    items=[]
    for r in rows:
        if r['item']=='TOTAL': continue
        m=float(r['mass_g'])/1000; q=int(r['qty'])
        x,y,z=float(r['x_mm']),float(r['y_mm']),float(r['z_mm'])
        if r['item'].startswith(HULL): m*=hull_scale
        items.append(dict(name=r['item'],m=m*q if False else m,x=x,y=y,z=z,group=r['group']))
    return items
def inertia(items):
    M=sum(i['m'] for i in items); cg=np.array([sum(i['m']*i[k] for i in items)/M for k in 'xyz'])
    I=np.zeros((3,3))
    for it in items:
        m=it['m']; p=np.array([it['x'],it['y'],it['z']])-cg
        # own inertia from STL if printed structural part
        own=np.zeros((3,3))
        fn=None
        for k in man:
            if it['name'].startswith(k) and it['group'].startswith('printed') and not k.startswith('PIN'):
                fn=k
        if fn:
            f=R+'exports_semi/stl/snoopy_1to40_printed_semi_%s.stl'%fn
            if os.path.exists(f):
                me=trimesh.load(f)
                try:
                    Ic=me.moment_inertia/ me.volume if me.volume>0 else None
                except Exception: Ic=None
                if Ic is not None and np.isfinite(Ic).all(): own=Ic*m  # unit-density tensor about the mesh COM, scaled to mass; mm^2
        elif 'spar tube' in it['name']:
            L=792.0; own=np.diag([0,m*L**2/12,0]); own[0,0]=0; own[2,2]=m*L**2/12; own[1,1]=0  # along y: Ixx,Izz
            own=np.diag([m*L**2/12,0,m*L**2/12])
        elif 'torque rod' in it['name']:
            L=506.0; own=np.diag([m*L**2/12,0,m*L**2/12])
        d=p@p*np.eye(3)-np.outer(p,p)
        I+= (own+m*d)
    return M,cg,I*1e-6   # kg m^2 (mm^2->m^2)
for label,s,pin in (('official_1369',1.0,0),('v4_1534',461.6/292.4,2.3e-3)):
    items=build(s)
    if pin: items.append(dict(name='extra pins',m=pin,x=632.5,y=0,z=0,group='pins'))
    M,cg,I=inertia(items)
    # body frame: x forward, y left(port), z up, origin at CG.  CAD x aft -> x_b=-x ; y same; z same.
    T=np.diag([-1,1,1]); Ib=T@I@T.T
    print(label,'M=%.4f kg'%M,'cg_mm',np.round(cg,1),'cgMAC=%.3f'%((cg[0]-520.739)/243.049))
    print(' Ixx %.5f Iyy %.5f Izz %.5f  Ixy %.5f Ixz %.5f Iyz %.5f'%(Ib[0,0],Ib[1,1],Ib[2,2],Ib[0,1],Ib[0,2],Ib[1,2]))
    # group masses
    g={}
    for it in items: g[it['group']]=g.get(it['group'],0)+it['m']
    print({k:round(v*1000,1) for k,v in g.items()})
