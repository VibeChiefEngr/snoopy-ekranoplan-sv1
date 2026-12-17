import time, math, numpy as np
from aircraft import *
t=time.time(); m=Model(hc=None); print('panels',m.L.M,time.time()-t)
t=time.time(); d=derivatives(m); print(time.time()-t)
for k,v in d.items(): print(k, round(v,4))
tot,per=m.coef()
for k,v in per.items(): print(k,np.round(v,4))
