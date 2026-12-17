"""Independent check of the tail downwash in ground effect: wing-only vortex-ring lattice (Katz-Plotkin, written fresh in numpy) + mirror image,
flat wake parallel to the water, evaluated at the tail quarter-chord line (45 deg sweep, 0.749 m span, z = 0.2715 m above the wing plane).
Compared with the Dyad v3 closed form: far-field pair (semi-span pi b/8) minus its ground image."""
import numpy as np, json, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D2R = np.pi/180
b=1.0395; semi=b/2; cr=.290; ct=.189; xle_r=.456; tanle=np.tan(15*D2R); S=.24896; mac=.24305
tb=.74898; tsemi=tb/2; tcr=.206055; tct=.0568575; txle=1.0858125; tz=.2715; tan_t=np.tan(45*D2R)
xac_w = .520739+0.25*mac; AR=b*b/S
LW=200.0
def seg(P,A,B):
    r1=P-A; r2=P-B; c=np.cross(r1,r2); c2=(c*c).sum(-1)
    r0=B-A; n1=np.linalg.norm(r1,axis=-1); n2=np.linalg.norm(r2,axis=-1)
    f=(r0*r1).sum(-1)/n1-(r0*r2).sum(-1)/n2
    k=np.where(c2>1e-14, f/(4*np.pi*np.maximum(c2,1e-14)), 0.0)
    return c*k[...,None]
def ring_w(P, A,B,C,D, last, ground):
    out=np.zeros(P.shape)
    for g in ((1,-1) if ground else (1,)):
        m=lambda X: X*np.array([1,1,g])
        a,bb,c,d=m(A),m(B),m(C),m(D)
        v=seg(P,a,bb)+seg(P,bb,c)+seg(P,d,a)
        if last:
            v+=seg(P,c,c+np.array([LW,0,0]))+seg(P,d+np.array([LW,0,0]),d)
        else: v+=seg(P,c,d)
        out+=g*v
    return out
def build(alpha,h,ns=24,nc=4):
    a=alpha*D2R; piv=np.array([xac_w,0.0])
    def tog(x,y,z):  # rotate nose-up about wing AC, put wing AC at height h
        dx=x-piv[0]; xx=piv[0]+dx*np.cos(a)+z*np.sin(a); zz=z*np.cos(a)-dx*np.sin(a)+h
        return np.array([xx,y,zz])
    ys=-semi*np.cos(np.pi*np.arange(ns+1)/ns); rings=[]
    ch=lambda y: cr+(ct-cr)*abs(y)/semi; xl=lambda y: xle_r+tanle*abs(y)
    for j in range(ns):
        y0,y1=ys[j],ys[j+1]; c0,c1=ch(y0),ch(y1); x0,x1=xl(y0),xl(y1)
        for i in range(nc):
            f0=i/nc; f1=(i+1)/nc; d0=c0/nc; d1=c1/nc
            A=tog(x0+f0*c0+.25*d0,y0,0); B=tog(x1+f0*c1+.25*d1,y1,0); C=tog(x1+f1*c1+.25*d1,y1,0); D=tog(x0+f1*c0+.25*d0,y0,0)
            cp=tog(.5*((x0+f0*c0+.75*d0)+(x1+f0*c1+.75*d1)),.5*(y0+y1),0)
            rings.append((A,B,C,D,cp,i==nc-1))
    return rings,a
def solve(alpha,h,ground=True,ns=24,nc=4,tilt=0.0):
    rings,a=build(alpha,h,ns,nc); N=len(rings)
    n=np.array([np.sin(a),0,np.cos(a)])
    cps=np.array([r[4] for r in rings])
    AIC=np.zeros((N,N))
    for j,(A,B,C,D,cp,last) in enumerate(rings):
        v=ring_w(cps,A,B,C,D,last,ground); AIC[:,j]=v@n
    G=np.linalg.solve(AIC,-np.sin(a+tilt*D2R)*np.ones(N))  # flat plate, freestream along +x, w.n = -V.n -> rhs = -sin(a)
    return rings,G,a
def lift(rings,G,a,ground,h):
    # Kutta-Joukowski lift (force per rho U^2): sum Gamma * dy of bound-segment (spanwise) of chordwise rows with induced-flow included via simple KJ on bound vortex (free-stream only)+ trailing legs ignored: adequate for CL slope trend
    L=0.0
    for g,(A,B,C,D,cp,last) in zip(G,rings):
        if last: L+=g*(B[1]-A[1])   # telescoping: strip lift = Gamma of the last chordwise ring
    return 2*L/S  # CL (F/(0.5 rho U^2 S)), freestream-only KJ (Trefftz-near-field differences ignored)
def tail_pts(a,h,ny=15):
    ys=np.linspace(-tsemi,tsemi,2*ny+1)[:]
    ys=ys*0.98
    piv=np.array([xac_w,0.0]); pts=[]
    for y in ys:
        c=tcr+(tct-tcr)*abs(y)/tsemi; x=txle+tan_t*abs(y)+.25*c
        dx=x-piv[0]; z=tz
        pts.append([piv[0]+dx*np.cos(a)+z*np.sin(a), y, z*np.cos(a)-dx*np.sin(a)+h]); 
    w=np.array([tcr+(tct-tcr)*abs(y)/tsemi for y in ys]); return np.array(pts),ys,w/ w.sum()
def eps_at_tail(alpha,h,ground=True):
    rings,G,a=solve(alpha,h,ground); P,ys,wt=tail_pts(a,h)
    w=np.zeros(P.shape)
    for g,(A,B,C,D,cp,last) in zip(G,rings): w+=g*ring_w(P,A,B,C,D,last,ground)
    eps=-w[:,2]  # downwash angle per unit U (small angle)
    return eps, ys, wt, lift(rings,G,a,ground,h), P
def dyad_eps_per_cl(h_w, ht_minus_hwk=0.2715):
    s=np.pi*b/8; dz=ht_minus_hwk
    return 2/(np.pi*AR)*s**2*(1/(s**2+dz**2)-1/(s**2+(dz+2*h_w)**2))
def dyad_eps_free_per_cl(dz=0.2715):
    s=np.pi*b/8; return 2/(np.pi*AR)*s**2/(s**2+dz**2)
if __name__=="__main__":
    alpha=6.0; hcs=[0.1,0.15,0.2,0.3,0.5,0.7,1.0,2.0]; rows=[]
    e0,ys,wt,CL0,_=eps_at_tail(alpha,1.0,ground=False)
    free=(e0*wt).sum()/CL0
    print("free: CLw(KJ)=%.3f  eps/CL (tail-area weighted)=%.4f  centreline %.4f   Dyad free eps/CL=%.4f"%(CL0,free,e0[len(e0)//2]/CL0,dyad_eps_free_per_cl()))
    res=[]
    for hc in hcs:
        h=hc*mac
        e,ys,wt,CL,P=eps_at_tail(alpha,h)
        r=(e*wt).sum()/CL
        # d/dh at fixed alpha and per unit CL
        dh=0.03*h
        ep,_,_,CLp,_=eps_at_tail(alpha,h+dh); em,_,_,CLm,_=eps_at_tail(alpha,h-dh)
        d_ratio=((ep*wt).sum()/CLp-(em*wt).sum()/CLm)/(2*dh)
        dyad=dyad_eps_per_cl(h)
        dyad_d=(dyad_eps_per_cl(h+dh)-dyad_eps_per_cl(h-dh))/(2*dh)
        res.append((hc,CL,r,dyad,r/free,dyad/dyad_eps_free_per_cl(),d_ratio*mac,dyad_d*mac,e.copy(),ys))
        print("h/c=%.2f CL=%.3f  eps/CL: lattice %.4f (%.0f%% of free) | Dyad %.4f (%.0f%% of free) | d(eps/CL)/d(h/c): lattice %.3f Dyad %.3f"%(hc,CL,r,100*r/free,dyad,100*dyad/dyad_eps_free_per_cl(),d_ratio*mac,dyad_d*mac))
    json.dump([r[:8] for r in res],open("outputs/eps_check.json","w"))
    with open("outputs/eps_check.csv","w") as f:
        f.write("h_over_c,CLw_KJ,eps_per_CL_lattice,eps_per_CL_dyad,pct_of_free_lattice,pct_of_free_dyad,d_eps_per_CL_d_hc_lattice,d_eps_per_CL_d_hc_dyad\n")
        for r in res: f.write(",".join("%.5f"%v for v in r[:8])+"\n")
    fig,ax=plt.subplots(1,2,figsize=(11,4.2))
    hh=[r[0] for r in res]
    ax[0].semilogx(hh,[r[4]*100 for r in res],"o-",label="independent lattice + image (tail-area weighted)")
    ax[0].semilogx(hh,[r[5]*100 for r in res],"s--",label="Dyad v3 closed form (pair + image)")
    ax[0].set_xlabel("h/c (wing plane)"); ax[0].set_ylabel("tail downwash / free-air value [%]"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
    for r in res[:5]:
        ax[1].plot(r[9],r[8]/r[1],label="h/c=%.2f"%r[0])
    ax[1].set_xlabel("tail span station y [m]"); ax[1].set_ylabel("eps/CL"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3); ax[1].set_title("spanwise downwash at tail AC line")
    plt.tight_layout(); plt.savefig("outputs/eps_ground_check.png",dpi=130)
