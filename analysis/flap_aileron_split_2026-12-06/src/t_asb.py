import numpy as np, math, aerosandbox as asb
from aircraft import *
# my VLM wing alone
m=Model(hc=None,parts=('wing',)); d=derivatives(m)
print('mine wing-alone: CLa %.3f Cma %.3f Clp %.3f Clb %.4f Cnp %.4f Cmq %.2f'%(d['CL_a'],d['Cm_a'],d['Cl_p'],d['Cl_b'],d['Cn_p'],d['Cm_q']))
# ASB
ys=[0,SEMI]; 
wing=asb.Wing(name='w',symmetric=True,xsecs=[asb.WingXSec(xyz_le=[XW-XCG,0,0],chord=CR,airfoil=asb.Airfoil('naca0002')),asb.WingXSec(xyz_le=[XW-XCG+TAN*SEMI,SEMI,0],chord=CT,airfoil=asb.Airfoil('naca0002'))])
ap=asb.Airplane(wings=[wing],xyz_ref=[0,0,0],c_ref=MACm,b_ref=Bm,s_ref=S)
op=asb.OperatingPoint(velocity=12.5,alpha=3.5)
v=asb.VortexLatticeMethod(ap,op,spanwise_resolution=12,chordwise_resolution=6).run_with_stability_derivatives()
print({k:round(float(v[k]),4) for k in ['CLa','Cma','Clb','Cnb','Clp','Cnp','Cmq','Clr','Cnr','CYb','CL']})
