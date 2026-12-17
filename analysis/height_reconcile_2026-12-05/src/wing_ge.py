"""Wing-alone lattice + mirror image: lift augmentation K(h/c) and centre-of-pressure shift at fixed alpha. Same code base as eps_check.py."""
import numpy as np, sys
sys.path.insert(0,"src")
from eps_check import *
import eps_check as E
def wing_forces(alpha,h,ground=True,ns=24,nc=6,tilt=0.0):
    rings,G,a=solve(alpha,h,ground,ns,nc,tilt)
    # strip lift from bound segments: dGamma*dy at the segment midpoint; ground axes x
    L=0.0; M=0.0; idx=0
    nr=len(rings)//ns
    for j in range(ns):
        for i in range(nc):
            k=j*nc+i; A,B=rings[k][0],rings[k][1]
            dG=G[k]-(G[k-1] if i>0 else 0.0)
            f=dG*(B[1]-A[1]); xm=0.5*(A[0]+B[0]); L+=f; M+=f*(xac_w-xm)   # nose-up moment about the AC x (ground axes), freestream-KJ
    return 2*L/S, M*2/(S*mac)
if __name__=="__main__":
    ag=5.0; tl=5.0   # geometric attitude of the flat bottom 5 deg, camber/incidence boundary tilt 5 deg -> alpha_eff 10 deg
    CLf,Cmf=wing_forces(ag,1.0,ground=False,tilt=tl)
    print("free: CL=%.4f slope(alpha_eff)=%.3f/rad"%(CLf,CLf/((ag+tl)*D2R)))
    out=[]
    for hc in [0.10,0.15,0.20,0.25,0.30,0.40,0.50,0.70,1.0,1.5,2.0]:
        CL,Cm=wing_forces(ag,hc*mac,tilt=tl)
        xcp=-Cm/CL
        out.append((hc,CL/CLf,xcp)); print("hc_ac=%.2f  K=%.3f  (x_cp-x_ac)/c=%+.3f  TEheight/c=%.3f"%(hc,CL/CLf,xcp,hc-0.75*np.sin(ag*D2R)))
    np.savetxt("outputs/wing_ge_K.csv",np.array(out),delimiter=",",header="hc_ac,K_lift_ratio,xcp_minus_xac_over_c",comments="")
