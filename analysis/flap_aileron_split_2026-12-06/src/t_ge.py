import numpy as np, math, csv
from aircraft import *
R={r['case']:r for r in csv.DictReader(open('<repo>/flight_sw/turn_scenarios_2026-12-06/model/data/of_cases.csv'))}
fv=lambda c,k: float(R[c][k])
a1,a2=math.radians(1.5),math.radians(4.0)
def of(c1,c2,comp):
    return (fv(c2,comp)-fv(c1,comp))/(a2-a1)
rows=[('free',None,'free_a15','free_a40'),('0.5',0.5,'h050_a15','h050_a40'),('0.3',0.3,'h030_a15','h030_a40'),('0.2',0.2,'h020_a15','h020_a40')]
print('hc | VLM wingonly CLa | VLM all CLa Cma | OF wing CLa | OF all CLa Cma ; ratios')
for n,hc,c1,c2 in rows:
    mw=Model(hc=hc,parts=('wing',)); dw=derivatives(mw)
    ma=Model(hc=hc); da=derivatives(ma)
    print(n, '%.2f | %.2f %.2f | %.2f %.2f | %.2f | %.2f %.2f | CLa_all ratio %.2f Cma ratio %.2f  | wing GE amp VLM %.2f OF %.2f'%(0,dw['CL_a'],0,da['CL_a'],da['Cm_a'],of(c1,c2,'Cl_wing'),of(c1,c2,'Cl_all'),of(c1,c2,'Cm_all'),da['CL_a']/of(c1,c2,'Cl_all'),da['Cm_a']/of(c1,c2,'Cm_all'), dw['CL_a']/3.806, of(c1,c2,'Cl_wing')/of('free_a15','free_a40','Cl_wing')))
