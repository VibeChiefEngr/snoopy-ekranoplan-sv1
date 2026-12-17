"""Python re-implementation of the Dyad v3 SnoopyLongitudinal aerodynamics (hull off, 5 states u,h_cg,w,theta,q) with switchable wing-GE / tail-downwash models.
mode 'dyad'  : exactly the Dyad v3 equations (Wieselsberger AR_eff lift slope, assumed AC shift, far-field pair + image downwash, flat-plate tail slope 4.65)
mode 'lattice': wing lift ratio K(h_ac/c), centre-of-pressure shift and eps/CL from the mirror-image lattice tables (outputs/ge_terms_julia.csv), tail slope from the lattice
Extra knobs: tail height z_t, tail area scale, tail arm scale."""
import numpy as np, csv
pi=np.pi
P=dict(m=1.534,L_ov=1.25,ky=0.25,x_cg=0.476,z_cg=0.087,g=9.81,rho=1.225,b=1.0395,S=0.24896,c=0.24305,a0=5.655,alpha0=-0.05236,i_w=0.08727,Cm0=-0.05,CD0=0.035,e_w=0.85,
       x_ac0=0.25,dx_ac_ge=0.083,hc_ac=0.3,h_min=0.005,S_t=0.09846,b_t=0.74898,l_t_ac=0.6925,z_t=0.185,a0_t=5.655,e_t=0.8,CD0_t=0.02,eta_t=1.0,i_t=0.0,tau_e=0.5,
       TW=0.82,V_T0=22.0,z_T=0.224,tail_area_scale=1.0,Kscale=1.0,arm_scale=1.0,CLa_t_override=None)
T_=np.genfromtxt("outputs/ge_terms_julia.csv",delimiter=",",skip_header=1,comments="#")
HAC,KK,XCP,EPS=T_[:,1],T_[:,3],T_[:,4],T_[:,5]
def interp(x,tab):  # log-h linear interpolation, clamped
    return float(np.interp(np.log(max(x,HAC[0])),np.log(HAC),tab))
def aero(s,p,thr,de,mode):
    M_=mode if isinstance(mode,dict) else {k:mode for k in ('wing','xac','eps','tail')}
    u,hcg,w,th,q=s; m=p['m']; c=p['c']; b=p['b']; S=p['S']
    V=np.sqrt(u*u+w*w+1e-4); gam=np.arctan2(w,np.sqrt(u*u+1e-4)); al=th-gam; qb=0.5*p['rho']*(u*u+w*w)
    h=hcg-p['z_cg']*np.cos(th); h_w=h+(p['x_cg']-p['x_ac0'])*c*np.sin(th); hc=max(h_w,p['h_min'])/c
    AR=b*b/S; a0=p['a0']
    sig=max((1-1.32*hc*c/b)/(1.05+7.4*hc*c/b),0.0); ARe=AR/(1-sig)
    CLa_free=a0/(1+a0/(pi*AR)); ae=al+p['i_w']-p['alpha0']
    CLw=(a0/(1+a0/(pi*ARe)) if M_['wing']=='dyad' else CLa_free*(1+p['Kscale']*(interp(hc,KK)-1)))*ae
    x_ac=p['x_ac0']+(p['dx_ac_ge']*np.exp(-hc/p['hc_ac']) if M_['xac']=='dyad' else interp(hc,XCP))
    CDw=p['CD0']+CLw**2/(pi*p['e_w']*ARe)
    S_t=p['S_t']*p['tail_area_scale']; AR_t=p['b_t']**2/p['S_t']  # area scaled by chord at fixed span
    AR_t=p['b_t']**2/S_t
    CLa_t=p['a0_t']/(1+p['a0_t']/(pi*AR_t))
    if p['CLa_t_override']: CLa_t=p['CLa_t_override']
    if M_['tail']!='dyad': CLa_t=3.773*( (AR_t/(p['b_t']**2/p['S_t']))**0.5 )  # mild AR scaling for the area sweeps (lattice slope 3.77 at AR_t 5.70)
    l_t_ac=p['l_t_ac']*p['arm_scale']; l_t=l_t_ac+(p['x_ac0']-p['x_cg'])*c
    h_t=hcg+p['z_t']*np.cos(th)-l_t*np.sin(th); h_wk=max(hc*c-l_t_ac*np.sin(gam),p['h_min'])
    if M_['eps']=='dyad':
        s2=(pi*b/8)**2; eps=2*CLw/(pi*AR)*s2*(1/(s2+(h_t-h_wk)**2)-1/(s2+(h_t+h_wk)**2))
    else:
        # lattice eps/CL table is for the CAD tail height (0.2715 m above the wing plane) and arm; rescale with the pair+image closed form ratio for other tail geometry
        s2=(pi*b/8)**2
        f=lambda ht,hw,lt: s2*(1/(s2+(ht-hw)**2)-1/(s2+(ht+hw)**2))
        h_t_cad=h_t-(p['z_t']-0.185)*np.cos(th)+(l_t-(0.6925+(p['x_ac0']-p['x_cg'])*c))*np.sin(th)   # same state, CAD tail height and arm
        f_ref=f(h_t_cad,h_wk,0.6925)
        geo=f(h_t,h_wk,l_t_ac)/max(f_ref,1e-9)
        arm_corr=1.0
        if abs(p['arm_scale']-1)>1e-9:   # far-field pair: downwash rises as the tail moves back (bound-vortex contribution fades)
            x0=0.6925; x1=l_t_ac; sw=b*pi/8
            g=lambda x: 0.5*(1+x/np.sqrt(x*x+sw*sw)); arm_corr=g(x1)/g(x0)
        eps=interp(hc,EPS)*CLw*geo*arm_corr
    alt=al+p['i_t']+p['tau_e']*de-eps+q*l_t/V
    CLt=CLa_t*alt; CDt=p['CD0_t']+CLt**2/(pi*p['e_t']*AR_t)
    Lw=qb*S*CLw; Dw=qb*S*CDw; Lt=p['eta_t']*qb*S_t*CLt; Dt=p['eta_t']*qb*S_t*CDt; L=Lw+Lt; D=Dw+Dt
    Mw=(Lw*np.cos(al)+Dw*np.sin(al))*(p['x_cg']-x_ac)*c+p['z_cg']*(Lw*np.sin(al)-Dw*np.cos(al))+qb*S*c*p['Cm0']
    Mt=-(Lt*np.cos(al)+Dt*np.sin(al))*l_t-p['z_t']*(Lt*np.sin(al)-Dt*np.cos(al))
    Ts=p['TW']*m*p['g']; T=Ts*thr*(thr-V/p['V_T0'])
    Fx=-L*np.sin(gam)-D*np.cos(gam)+T*np.cos(th); Fz=L*np.cos(gam)-D*np.sin(gam)+T*np.sin(th)
    My=Mw+Mt-p['z_T']*T
    return Fx,Fz,My,dict(L_w=Lw,L_t=Lt,CLw=CLw,CLt=CLt,eps=eps,x_ac=x_ac,hc=hc,T=T)
def rhs(s,p,thr,de,mode):
    Fx,Fz,My,_=aero(s,p,thr,de,mode); u,hcg,w,th,q=s; Iyy=p['m']*(p['ky']*p['L_ov'])**2
    return np.array([Fx/p['m'],w,(Fz-p['m']*p['g'])/p['m'],q,My/Iyy])
def trim(V,h,p,mode,x0=(0.05,-0.03,0.6)):
    def res(x):
        th,de,thr=x; s=np.array([V,h+p['z_cg']*np.cos(th),0.0,th,0.0]); f=rhs(s,p,thr,de,mode); return np.array([f[0],f[2],f[4]])
    x=np.array(x0,float)
    for _ in range(60):
        r=res(x); J=np.zeros((3,3))
        for k in range(3):
            d=np.zeros(3); d[k]=1e-6; J[:,k]=(res(x+d)-res(x-d))/2e-6
        dx=np.linalg.solve(J,-r)
        x=x+np.clip(dx,-0.2,0.2)
        if np.max(np.abs(r))<1e-10: break
    return x,np.max(np.abs(res(x)))
def eig(V,h,p,mode,x0=(0.05,-0.03,0.6)):
    (th,de,thr),r=trim(V,h,p,mode,x0)
    s0=np.array([V,h+p['z_cg']*np.cos(th),0.0,th,0.0]); n=5; J=np.zeros((n,n))
    st=np.array([1e-4,1e-5,1e-4,1e-5,1e-4])
    for k in range(n):
        d=np.zeros(n); d[k]=st[k]; J[:,k]=(rhs(s0+d,p,thr,de,mode)-rhs(s0-d,p,thr,de,mode))/(2*st[k])
    # drop the h_cg column dependence nothing; states u,h_cg,w,theta,q
    lam=np.linalg.eigvals(J)
    return dict(th=th,de=de,thr=thr,res=r,lam=lam,J=J,s0=s0)
def static_derivs(V,h,p,mode):
    """Quasi-static height / pitch derivatives at trim: x_NP (rotation about CG at fixed h_cg, V), x_h (centre of height), Irodov margin, all % MAC from MAC LE."""
    (th,de,thr),r=trim(V,h,p,mode)
    s0=np.array([V,h+p['z_cg']*np.cos(th),0.0,th,0.0]); c=p['c']; qb=0.5*p['rho']*V*V
    def FM(s):
        Fx,Fz,My,d=aero(s,p,thr,de,mode); return Fz,My
    dth=1e-5; dh=1e-5
    Fp,Mp=FM(s0+np.array([0,0,0,dth,0])*1); Fm,Mm=FM(s0-np.array([0,0,0,dth,0])*1)
    # pitch at fixed flight path: change theta with w term kept 0 => alpha changes by dth
    Fa=(Fp-Fm)/(2*dth); Ma=(Mp-Mm)/(2*dth)
    Fp,Mp=FM(s0+np.array([0,dh,0,0,0])); Fm,Mm=FM(s0-np.array([0,dh,0,0,0]))
    Fh=(Fp-Fm)/(2*dh); Mh=(Mp-Mm)/(2*dh)
    # note: Fa, Ma exclude the thrust-line effects of thrust change; thrust is held constant (T*z_T is constant) -> contribution of dT/dtheta none.
    x_cg=p['x_cg']; xnp=x_cg-Ma/Fa/c   # nose-up moment M, lift F: M = -(x-x_cg)c F => x_np = x_cg - M_a/F_a (/c)
    xh=x_cg-Mh/Fh/c
    return dict(xnp=100*xnp,xh=100*xh,margin=(xnp-xh),Fa=Fa,Fh=Fh,Ma=Ma,Mh=Mh,CL=None,th=th,de=de,thr=thr)
if __name__=="__main__":
    np.set_printoptions(precision=3,suppress=True)
    p=dict(P)
    for mode in ('dyad','lattice'):
        e=eig(10.0,0.05,p,mode,x0=(0.0543,-0.0343,0.6)); print(mode,"trim th=%.2fdeg de=%.2fdeg thr=%.3f res=%.1e"%(np.degrees(e['th']),np.degrees(e['de']),e['thr'],e['res']))
        print("  eig:",np.sort_complex(e['lam']))
        sd=static_derivs(10.0,0.05,p,mode); print("  x_NP=%.1f x_h=%.1f margin=%.3f MAC"%(sd['xnp'],sd['xh'],sd['margin']))
