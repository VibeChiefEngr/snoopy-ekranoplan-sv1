import sys; sys.path.insert(0,"src")
import numpy as np, json
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from qs_model import *
L=dict(wing='lat',xac='lat',eps='lat',tail='lat'); D=dict(wing='dyad',xac='dyad',eps='dyad',tail='dyad')
hcs=np.array([0.15,0.2,0.25,0.3,0.4,0.5,0.6,0.7,0.85,1.0])
def run(V,hc,mode):
    p=dict(P); h=hc*p['c']; e=eig(V,h,p,mode,(0.04,-0.02,0.6)); sd=static_derivs(V,h,p,mode); return sd['margin'],np.max(e['lam'].real)
res={(nm,V):np.array([run(V,hc,m) for hc in hcs]) for nm,m in (("dyad",D),("corr",L)) for V in (10.0,12.0)}
J=np.genfromtxt("../julia_stability_2026-12-05/outputs/static_vs_height.csv",delimiter=",",skip_header=1,usecols=(0,6),invalid_raise=False); J=J[~np.isnan(J).any(axis=1)]; J=J[J[:,0]>=0.15]
fig,ax=plt.subplots(1,3,figsize=(16,4.6))
ax[0].semilogx(hcs,res[("dyad",10.0)][:,0],"s--",c="C3",label="Dyad v3 (replica matches its eigenvalues)")
ax[0].semilogx(hcs,res[("corr",10.0)][:,0],"o-",c="C0",label="Dyad structure + lattice ground terms")
ax[0].semilogx(J[:,0],J[:,1],"^:",c="C2",label="Julia lattice, full aircraft (TE-based h/c)")
ax[0].axhline(0,c="k",lw=.8); ax[0].set_xlabel("h/c (wing plane at CG station)"); ax[0].set_ylabel("Irodov margin (x_NP - x_h)/MAC"); ax[0].legend(fontsize=7); ax[0].grid(alpha=.3,which="both"); ax[0].set_title("Irodov margin, CG 47.6 %, 10 m/s")
for V,ls in ((10.0,"-"),(12.0,"--")):
    ax[1].semilogx(hcs,res[("dyad",V)][:,1],ls,c="C3",marker="s",label="Dyad v3 %g m/s"%V); ax[1].semilogx(hcs,res[("corr",V)][:,1],ls,c="C0",marker="o",label="corrected %g m/s"%V)
ax[1].axhline(0,c="k",lw=.8); ax[1].set_xlabel("h/c"); ax[1].set_ylabel("largest Re(lambda) [1/s]"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3,which="both"); ax[1].set_title("Height-mode growth rate (+ = unstable)")
ab=json.load(open("outputs/ablation.json")); vals=[a[1]['maxre'] for a in ab]
short=["Dyad v3","+wing K (lattice)","+AC shift (lattice)","+eps (lattice)","+tail slope = all lattice","only eps lattice","only wing K lattice","only AC shift lattice"]
ax[2].barh(short[::-1],vals[::-1],color=["C0" if v<0 else "C3" for v in vals[::-1]]); ax[2].axvline(0,c="k",lw=.8); ax[2].set_xlabel("largest Re(lambda) at h=0.05 m, 10 m/s [1/s]"); ax[2].set_title("Which term flips the root?"); ax[2].grid(alpha=.3,axis="x")
plt.tight_layout(); plt.savefig("outputs/height_reconcile.png",dpi=130)
