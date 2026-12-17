"""Hydrostatics of the 1:40 semi-scale Snoopy from the CAD meshes (assembly axes: x aft from bow, y port, z up, z=0 = wing flat bottom).
Sealed outer envelope (interior cavities not flooded). Station slicing (planes normal to x), silhouette = filled loops, clipped at the waterline.
Groups: hull H1-H5 (V-bottom, keel z=-16.1), floats FL*/FR* (z=-21.8), wing W* (flat bottom z=0). Stations where the (non-watertight, hatch-open) H1/H2 mesh gives no section
are linearly interpolated from the neighbouring stations (hull only)."""
import trimesh, numpy as np, json
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
D="<repo>/cad/snoopy_1to40_printed/exports_semi/stl/snoopy_1to40_printed_semi_"
G={"hull":["H1_bow_edf_camera","H2_battery_avionics_bay","H3_wing_stub_spar","H4_wing_servo_bay","H5_aft_fin_socket"],
   "floats":["FLa_float_nose","FLb_float_tail","FRa_float_nose","FRb_float_tail"],
   "wing":["W1L_wing_inboard","W1R_wing_inboard","W2L_wing_outboard","W2R_wing_outboard"]}
M={n:trimesh.load(D+n+".stl") for g in G.values() for n in g}
def fill(loops):
    out=[]
    for l in loops:
        if len(l)>=4:
            pg=Polygon(l)
            if not pg.is_valid: pg=pg.buffer(0)
            if pg.area>1e-6: out.append(Polygon(pg.exterior) if pg.geom_type=='Polygon' else pg)
    return out
def silhouette(names,x):
    polys=[]; ok=False
    for n in names:
        m=M[n]
        if x<m.bounds[0][0] or x>m.bounds[1][0]: continue
        s=m.section(plane_origin=[x,0,0],plane_normal=[1,0,0])
        if s is None or len(s.discrete)==0: continue
        polys+=fill([[(p[1],p[2]) for p in d] for d in s.discrete]); ok=True
    return (unary_union(polys) if polys else None), ok
DX=5.0; XS=np.arange(2.5,1150.5,DX)
SIL={g:[silhouette(G[g],x) for x in XS] for g in G}
def sub_area(geom,zw):
    if geom is None: return 0.0
    c=geom.intersection(box(-1000,-1000,1000,zw)); return 0.0 if c.is_empty else c.area
def width_at(geom,zw,band=0.5):
    if geom is None: return 0.0
    c=geom.intersection(box(-1000,zw-band/2,1000,zw+band/2)); return 0.0 if c.is_empty else c.area/band
def curve(g,fun):
    """fun(geom)->value per station, gaps (no section) interpolated for hull between valid neighbours"""
    v=np.array([fun(s[0]) for s in SIL[g]]); ok=np.array([s[1] for s in SIL[g]])
    if g=="hull" and not ok.all():
        idx=np.where(ok)[0]; v=np.interp(np.arange(len(v)),idx,v[idx])
    return v
def disp(g,zw_of_x):
    A=np.array([0.0]*len(XS))
    v=np.array([sub_area(s[0],zw_of_x(x)) for s,x in zip(SIL[g],XS)]); ok=np.array([s[1] for s in SIL[g]])
    if g=="hull" and not ok.all():
        idx=np.where(ok)[0]; v=np.interp(np.arange(len(v)),idx,v[idx])
    V=v.sum()*DX; xc=(v*XS).sum()*DX/V if V>0 else np.nan
    return V,xc,v
def wp(g,zw):
    w=np.array([width_at(s[0],zw) for s in SIL[g]]); ok=np.array([s[1] for s in SIL[g]])
    if g=="hull" and not ok.all():
        idx=np.where(ok)[0]; w=np.interp(np.arange(len(w)),idx,w[idx])
    A=w.sum()*DX; xc=(w*XS).sum()*DX/A if A>0 else np.nan
    I=(w*(XS-xc)**2).sum()*DX if A>0 else 0.0
    return A,xc,I
if __name__=="__main__":
    m=1.534; rho=1000.0; Vreq=m/rho*1e9; xcg=520.739+0.476*243.049
    print("x_cg=%.1f mm; required displaced volume %.3f L (fresh water)"%(xcg,Vreq/1e6))
    zs=np.arange(-22,14.01,1.0); tab=[]
    for z in zs:
        r=[z]
        tot=0; mom=0
        for g in G:
            V,xc,_=disp(g,lambda x:z); A,xa,I=wp(g,z)
            r+= [V/1e6,xc if V>0 else np.nan,A/1e6]; tot+=V; mom+=V*(xc if V>0 else 0)
        r+=[tot/1e6,mom/tot if tot>0 else np.nan]; tab.append(r)
    tab=np.array(tab)
    hdr="z_wl_mm,V_hull_L,LCB_hull_mm,Awp_hull_m2,V_floats_L,LCB_floats_mm,Awp_floats_m2,V_wing_L,LCB_wing_mm,Awp_wing_m2,V_total_L,LCB_total_mm"
    np.savetxt("outputs/hydro_table.csv",tab,delimiter=",",header=hdr,comments="",fmt="%.4f")
    for r in tab[::2]: print("z=%+5.1f  hull %.3f L (A %.4f)  floats %.3f L (A %.4f)  wing %.3f L (A %.3f)  total %.3f L  LCB %.1f"%(r[0],r[1],r[3],r[4],r[6],r[7],r[9],r[10],r[11]))
    # level waterline
    zl=np.interp(Vreq/1e6,tab[:,10],tab[:,0]); print("level waterline z_w=%.2f mm above wing bottom"%zl)
    # trimmed equilibrium: z_w(x)=z0+(x-xcg)tan(th)
    def tot_at(z0,th):
        V=0;Mx=0;parts={}
        for g in G:
            v,xc,_=disp(g,lambda x:z0+(x-xcg)*np.tan(th)); parts[g]=(v/1e6,xc); V+=v; Mx+=v*(xc if v>0 else 0)
        return V,Mx/V,parts
    th=0.0
    for it in range(20):
        zz=np.arange(-6,14,0.25); VV=[tot_at(z,th)[0] for z in zz]; z0=np.interp(Vreq,VV,zz)
        V,lcb,parts=tot_at(z0,th); d=0.001
        zz2=np.arange(-6,14,0.25); z02=np.interp(Vreq,[tot_at(z,th+d)[0] for z in zz2],zz2); _,lcb2,_=tot_at(z02,th+d)
        dl=(lcb2-lcb)/d; thn=th-(lcb-xcg)/dl
        if abs(thn-th)<1e-6: th=thn; break
        th=thn
    zz=np.arange(-6,14,0.25); z0=np.interp(Vreq,[tot_at(z,th)[0] for z in zz],zz); V,lcb,parts=tot_at(z0,th)
    print("EQUILIBRIUM: waterline at CG station z_w=%.2f mm above wing bottom; trim %.2f deg (+ bow up); V=%.3f L; LCB=%.1f mm (CG %.1f)"%(z0,np.degrees(th),V/1e6,lcb,xcg))
    for g,(v,xc) in parts.items(): print("   %-7s displaces %.3f L (%.0f%%) at x=%.0f mm"%(g,v,100*v/(V/1e6),xc))
    print("   keel depth below waterline: %.1f mm ; floats bottom depth: %.1f mm ; wing bottom immersion: %.1f mm (at x=480..760: %.1f..%.1f)"%(z0+16.1,z0+21.8,z0,z0+(480-xcg)*np.tan(th),z0+(760-xcg)*np.tan(th)))
    A,xa,I=wp("hull",z0); Af,xf,If=wp("floats",z0); Aw,xw,Iw=wp("wing",z0)
    print("   waterplane at rest: hull %.4f m2 (LCF %.0f), floats %.4f m2 (LCF %.0f), wing %.4f m2 (LCF %.0f); total %.4f m2"%(A/1e6,xa,Af/1e6,xf,Aw/1e6,xw,(A+Af+Aw)/1e6))
    # lumped two-point equivalent about CG for the total waterplane: keep x_fb=+0.30 m fwd of CG, find x_ab, A_fb, A_ab to match A, first and second moments about the CG
    At=A+Af+Aw; xc_t=(A*xa+Af*xf+Aw*xw)/At; It=sum(wp(g,z0)[2]+wp(g,z0)[0]*(wp(g,z0)[1]-xc_t)**2 for g in G)
    # moments about the CG (x aft positive in CAD, Dyad x_fb positive forward)
    mu1=(xcg-xc_t)/1000.0 # forward of CG positive = centroid ahead of CG
    I_cg=(It+At*(xc_t-xcg)**2)/1e12; A_m2=At/1e6
    print("   total waterplane about CG: A=%.4f m2 centroid %.1f mm (%.1f mm %s of CG), I_cg=%.5f m4"%(A_m2,xc_t,abs(xc_t-xcg),"aft" if xc_t>xcg else "fwd",I_cg))
    json.dump(dict(x_cg_mm=xcg,z_level=zl,z0=z0,trim_deg=float(np.degrees(th)),V_L=V/1e6,lcb=lcb,parts={g:list(v) for g,v in parts.items()},A_hull=A/1e6,A_floats=Af/1e6,A_wing=Aw/1e6,xa=xa,xf=xf,xw=xw,I_cg=I_cg,A_total=A_m2),open("outputs/hydro_summary.json","w"),indent=1,default=float)
