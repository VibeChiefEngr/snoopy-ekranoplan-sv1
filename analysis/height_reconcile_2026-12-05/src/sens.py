import sys; sys.path.insert(0,"src")
import numpy as np
from qs_model import *
L=dict(wing='lat',xac='lat',eps='lat',tail='lat'); D=dict(wing='dyad',xac='dyad',eps='dyad',tail='dyad')
def run(V,hc,p,mode):
    h=hc*p['c']; e=eig(V,h,p,mode,(0.04,-0.02,0.6)); sd=static_derivs(V,h,p,mode)
    return sd['margin'],np.max(e['lam'].real),sd['xh'],sd['xnp']
out=[]
print("== Kscale (fraction of the lattice wing ground-lift gain kept), corrected model, V=10")
for s in (1.0,0.75,0.5,0.35,0.25,0.15,0.0):
    pp=dict(P,Kscale=s); r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
    print("Kscale=%.2f  margin@hc[.15,.2,.3,.5]="%s+str([round(x[0],2) for x in r])+"  maxRe="+str([round(x[1],2) for x in r]))
print("== wing incidence (changes hull-datum trim attitude), corrected model, V=10")
for iw in (0.0,0.035,0.052,0.0873,0.12):
    pp=dict(P,i_w=iw); 
    try:
        r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
        e=eig(10.0,0.2*pp['c'],pp,L,(0.04,-0.02,0.6))
        print("i_w=%.1f deg th=%.2f  margin="%(np.degrees(iw),np.degrees(e['th']))+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
    except Exception as ex: print(iw,ex)
print("== tail height z_t above CG (CAD 0.185), corrected model, V=10")
for zt in (0.0,0.10,0.185,0.30,0.45):
    pp=dict(P,z_t=zt); r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
    print("z_t=%.3f margin="%zt+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
print("== tail area scale, arm scale (corrected), V=10")
for A in (0.7,0.85,1.0,1.3):
    pp=dict(P,tail_area_scale=A); r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
    print("S_t x%.2f margin="%A+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
for A in (0.8,1.0,1.2):
    pp=dict(P,arm_scale=A); r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
    print("arm x%.2f margin="%A+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
print("== CG sweep, corrected, V=10")
for xc in (0.40,0.44,0.476,0.52,0.55):
    pp=dict(P,x_cg=xc); r=[run(10.0,hc,pp,L) for hc in (0.15,0.2,0.3,0.5)]
    print("CG=%.3f margin="%xc+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
print("== what would the Dyad (uncorrected) model need? tail height z_t / area / arm, V=10")
for zt in (0.185,0.3,0.5,0.8,1.2):
    pp=dict(P,z_t=zt); r=[run(10.0,hc,pp,D) for hc in (0.15,0.2,0.3,0.5)]
    print("DYAD z_t=%.3f margin="%zt+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
for A in (1.0,1.5,2.0,3.0):
    pp=dict(P,tail_area_scale=A); r=[run(10.0,hc,pp,D) for hc in (0.15,0.2,0.3,0.5)]
    print("DYAD S_t x%.1f margin="%A+str([round(x[0],2) for x in r])+" maxRe="+str([round(x[1],2) for x in r]))
