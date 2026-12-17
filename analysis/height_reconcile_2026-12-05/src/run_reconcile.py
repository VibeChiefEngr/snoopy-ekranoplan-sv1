import sys; sys.path.insert(0,"src")
import numpy as np, csv, json
from qs_model import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
np.set_printoptions(precision=3,suppress=True)
def summ(V,h,p,mode,x0=(0.04,-0.02,0.6)):
    e=eig(V,h,p,mode,x0); sd=static_derivs(V,h,p,mode)
    lam=e['lam']; re=lam.real; k=np.argmax(re)
    return dict(th=np.degrees(e['th']),de=np.degrees(e['de']),thr=e['thr'],maxre=re[k],maxim=abs(lam[k].imag),lam=lam,**{k2:sd[k2] for k2 in ('xnp','xh','margin')})
p=dict(P)
# --- ablation at V=10, h=0.05 (wing plane at CG station), CG 47.6 %
D=dict(wing='dyad',xac='dyad',eps='dyad',tail='dyad'); L=dict(wing='lat',xac='lat',eps='lat',tail='lat')
steps=[("Dyad v3 (as run)",D),
 ("+ wing lift ratio K from lattice",dict(D,wing='lat')),
 ("+ wing AC shift from lattice (drop assumed +0.083 aft)",dict(D,wing='lat',xac='lat')),
 ("+ tail downwash eps from lattice",dict(D,wing='lat',xac='lat',eps='lat')),
 ("+ tail lift slope 3.77 (45 deg sweep)  = full lattice terms",L),
 ("only tail eps from lattice (all else Dyad)",dict(D,eps='lat')),
 ("only wing K from lattice (all else Dyad)",dict(D,wing='lat')),
 ("only AC shift from lattice (all else Dyad)",dict(D,xac='lat')),
 ("Dyad but NO ground reduction of tail downwash (image off)",None)]
rows=[]
for name,mode in steps:
    if mode is None:
        q=dict(p); import qs_model as Q
        # image off: emulate by huge wake height? use tail eps free-air = pair term only
        old=Q.aero
        def aero_noimg(s,pp,thr,de,mode_,old=old):
            return old(s,pp,thr,de,mode_)
        # direct: modify eps formula via parameter trick -> use eps_free scaled: set h_wk tiny ->image term vanishes? no; implement by flag
        Q.IMG_OFF=True; 
        continue
    r=summ(10.0,0.05,p,mode); rows.append((name,r))
    print("%-62s th=%5.2f de=%5.2f  NP=%5.1f x_h=%6.1f margin=%+.2f  max Re(lam)=%+.2f (Im %.1f)"%(name,r['th'],r['de'],r['xnp'],r['xh'],r['margin'],r['maxre'],r['maxim']))
json.dump([(n,{k:(float(v) if np.isscalar(v) else None) for k,v in r.items() if k!='lam'}) for n,r in rows],open("outputs/ablation.json","w"),indent=1)
# --- sweep hc and V for Dyad vs corrected
hcs=[0.10,0.15,0.20,0.30,0.50,0.70,1.0]
tab=[]
for V in (10.0,12.0):
    for hc in hcs:
        h=hc*p['c']  # wing plane at CG station
        for nm,mode in (("dyad",D),("lattice",L)):
            try:
                r=summ(V,h,p,mode,x0=(0.04,-0.02,0.6))
            except Exception as ex:
                print("fail",V,hc,nm,ex); continue
            tab.append((V,hc,nm,r))
with open("outputs/sweep_height.csv","w") as f:
    f.write("V_mps,h_over_c,model,theta_deg,de_deg,throttle,x_NP_pctMAC,x_h_pctMAC,irodov_margin_MAC,max_re_lambda_per_s,max_re_Im,doubling_time_s\n")
    for V,hc,nm,r in tab:
        td=np.log(2)/r['maxre'] if r['maxre']>1e-6 else float('inf')
        f.write("%.0f,%.2f,%s,%.2f,%.2f,%.3f,%.1f,%.1f,%.3f,%.3f,%.2f,%.1f\n"%(V,hc,nm,r['th'],r['de'],r['thr'],r['xnp'],r['xh'],r['margin'],r['maxre'],r['maxim'],td))
        if V==10.0: print("V=%.0f hc=%.2f %-8s NP=%5.1f x_h=%6.1f margin=%+.2f  maxRe=%+.3f Im=%.2f th=%.2f de=%.2f"%(V,hc,nm,r['xnp'],r['xh'],r['margin'],r['maxre'],r['maxim'],r['th'],r['de']))
        else: print("V=%.0f hc=%.2f %-8s maxRe=%+.3f Im=%.2f margin=%+.2f"%(V,hc,nm,r['maxre'],r['maxim'],r['margin']))
