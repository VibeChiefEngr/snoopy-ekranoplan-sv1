import os, glob, gzip, numpy as np, csv
R='/tmp/bsres'
data={}; rows=[]
def load(f):
    with gzip.open(f,'rt') as fh:
        hdr=next(csv.reader(fh)); arr=np.loadtxt(fh,delimiter=',')
    return {h:arr[:,i] for i,h in enumerate(hdr)}
def win(d,k,a,b):
    m=(d['time']>=a)&(d['time']<=b); return d[k][m]
for f in sorted(glob.glob(R+'/*.csv.gz')):
    n=os.path.basename(f)[:-7]; d=load(f); data[n]=d
    r=dict(case=n)
    r['Vbus_cruise_V']=win(d,'V(VE)',3e-3,4.99e-3).mean()
    r['Vbus_burst_V']=win(d,'V(VE)',8e-3,13.9e-3).mean()
    r['Vbus_min_V']=win(d,'V(VE)',5e-3,40e-3).min()
    r['Vbus_pp_cruise_mV']=1e3*np.ptp(win(d,'V(VE)',3e-3,4.99e-3))
    r['Vbus_pp_burst_mV']=1e3*np.ptp(win(d,'V(VE)',8e-3,13.9e-3))
    for k,lab in [('V(F5)','FC5'),('V(RX)','RX'),('V(P52)','P52'),('V(CAM)','CAM'),('V(VS1)','SRV1'),('V(VS2)','SRV2')]:
        pre=win(d,k,3e-3,4.99e-3).mean(); aft=win(d,k,5e-3,40e-3)
        r[lab+'_pre_V']=pre; r[lab+'_min_V']=aft.min()
        r[lab+'_droop_mV']=1e3*(pre-aft.min())
        r[lab+'_pp_burst_mV']=1e3*np.ptp(win(d,k,8e-3,13.9e-3))
    ifc=0.55*np.minimum(1,d['V(F5)']/4)+(d['V(F5)']-d['V(RX)'])/0.03   # FC regulator output current: +0.55 A load + current into RX
    m=(d['time']>=5e-3); r['Ifc_out_min_A']=ifc[m].min(); r['Ifc_out_max_A']=ifc[m].max()
    d['_ifc']=ifc
    rows.append(r)
keys=list(rows[0].keys())
with open('results/summary_metrics.csv','w',newline='') as fh:
    w=csv.writer(fh); w.writerow(keys)
    for r in rows: w.writerow([r[k] if k=='case' else f'{r[k]:.4g}' for k in keys])
for r in rows:
    print(f"{r['case']:24s} Vbus cr/bu/min {r['Vbus_cruise_V']:.2f}/{r['Vbus_burst_V']:.2f}/{r['Vbus_min_V']:.2f} pp_bu {r['Vbus_pp_burst_mV']:.0f}mV | FC5 min {r['FC5_min_V']:.3f} dr {r['FC5_droop_mV']:.0f} pp {r['FC5_pp_burst_mV']:.1f} | RX min {r['RX_min_V']:.3f} pp {r['RX_pp_burst_mV']:.1f} | P52 min {r['P52_min_V']:.3f} CAM {r['CAM_min_V']:.3f} | S1 min {r['SRV1_min_V']:.3f} dr {r['SRV1_droop_mV']:.0f} | S2 min {r['SRV2_min_V']:.3f} dr {r['SRV2_droop_mV']:.0f}")

