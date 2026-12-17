import gzip, csv, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
R='/tmp/bsres'
def load(n):
    import glob
    f=glob.glob(f'{R}/{n}*.csv.gz')[0]
    with gzip.open(f,'rt') as fh:
        hdr=next(csv.reader(fh)); a=np.loadtxt(fh,delimiter=',')
    return {h:a[:,i] for i,h in enumerate(hdr)}
plt.rcParams.update({'figure.dpi':130,'font.size':9,'axes.grid':True,'grid.alpha':.3})
ms=1e3
def env(t,y,nb=800):  # min/max envelope for dense ripple traces, mean line
    idx=np.linspace(0,len(t),nb+1).astype(int)
    tc=[];lo=[];hi=[];mn=[]
    for a,b in zip(idx[:-1],idx[1:]):
        if b>a: tc.append(t[a:b].mean()); lo.append(y[a:b].min()); hi.append(y[a:b].max()); mn.append(y[a:b].mean())
    return map(np.array,(tc,lo,hi,mn))
def marks(ax,ts=14):
    ax.axvline(5,c='k',ls=':',lw=.8); ax.axvline(ts,c='m',ls=':',lw=.8)
A,B,C=load('A_'),load('B_'),load('C_')
# ---- Fig 1: bus, FC/RX rails
fig,ax=plt.subplots(3,1,figsize=(9,9),sharex=False)
for d,lab,c in [(A,'full 12.6 V','tab:green'),(B,'nominal 11.1 V','tab:blue'),(C,'late 10.8 V','tab:red')]:
    t,lo,hi,mn=env(d['time']*ms,d['V(VE)']); ax[0].fill_between(t,lo,hi,color=c,alpha=.25); ax[0].plot(t,mn,c=c,label=f'{lab} (min/max band, mean)')
ax[0].axhline(10,c='gray',ls='--'); ax[0].text(25,10.1,'ARK PAB spec min 10 V @ 6 A',fontsize=8)
ax[0].axhline(6.2,c='gray',ls='--'); ax[0].text(25,6.3,'BEC / FC regulator need ~6.2 V in (Pololu dropout 0.7-1.5 V)',fontsize=8)
ax[0].axhline(5.5,c='gray',ls='--'); ax[0].text(25,5.6,'ARK FPV VBAT min 5.5 V',fontsize=8)
marks(ax[0]); ax[0].set_ylim(5,13.2); ax[0].set_ylabel('ESC / bus voltage (V)'); ax[0].legend(loc='lower left',fontsize=8)
ax[0].set_title('Project Snoopy v6.4 power path: throttle step 7 A -> 57 A at 5 ms (1 ms ramp), 4 servos stall at 14 ms\n3S, IR 15 mOhm/cell, 48 kHz ESC PWM all channels in phase (worst case); behavioural regulators')
for d,lab,c in [(C,'late 10.8 V','tab:red')]:
    for k,nm,ls in [('V(F5)','FC 5.0 V rail','-'),('V(RX)','RP1 RX pin (after D1-OR)','--'),('V(P52)','PAB 5.2 V rail',':')]:
        t,lo,hi,mn=env(d['time']*ms,d[k]); ax[1].fill_between(t,lo,hi,alpha=.25); ax[1].plot(t,mn,ls,lw=1.3,label=nm)
ax[1].axhline(4.5,c='r',ls='--',lw=.8); ax[1].text(25,4.52,'assumed FC / RX warning limit 4.5 V',fontsize=8)
marks(ax[1]); ax[1].set_ylim(4.3,5.4); ax[1].set_ylabel('rail voltage (V)'); ax[1].legend(fontsize=8,loc='lower left'); ax[1].set_title('FC / RX / camera rails, late-flight case (10.8 V OCV): droop vs time (band = ripple)')
w=(C['time']>=8e-3)&(C['time']<=8.5e-3)
for k,nm in [('V(F5)','FC 5.0 V'),('V(RX)','RX pin')]:
    ax[2].plot(C['time'][w]*ms,(C[k][w]-C[k][w].mean())*1e3,label=nm)
ax[2].set_xlabel('time (ms)'); ax[2].set_ylabel('AC ripple (mV)'); ax[2].set_title('Zoom, full-throttle 48 kHz ripple at FC / RX (47 uF rail cap, PSRR 1 % assumed)'); ax[2].legend(fontsize=8)
ax[0].set_xlabel('time (ms)'); ax[1].set_xlabel('time (ms)')
plt.tight_layout(); plt.savefig('plots/fig1_fc_rx_rail_throttle_step.png'); plt.close()

# ---- Fig 2: servo rail
fig,ax=plt.subplots(2,1,figsize=(9,7.5))
cases=[('K_','no reservoir cap','tab:gray'),('I_','220 uF','tab:orange'),('B_','470 uF (baseline)','tab:blue'),('J_','1000 uF','tab:green'),('R_','470 uF + 20 AWG B1/B2','tab:purple'),('S_','470 uF + 20 AWG + BEC set to 5.5 V','tab:red')]
for p,lab,c in cases:
    d=load(p); w=(d['time']>=12e-3)&(d['time']<=26e-3)
    ax[0].plot(d['time'][w]*ms,d['V(VS1)'][w],c=c,label=lab,lw=1.1); ax[1].plot(d['time'][w]*ms,d['V(VS2)'][w],c=c,lw=1.1)
for a,tt in zip(ax,['Servo bay tap (aileron + flap servos, 470 uF here)','Far end: rudder + elevator servos (650 mm of 22 AWG beyond the tap)']):
    a.axhline(4.8,c='k',ls='--',lw=.9); a.text(18,4.81,'ES08MA II min 4.8 V',fontsize=8); a.axvline(14,c='m',ls=':'); a.set_ylabel('V (V)'); a.set_title(tt); a.set_xlabel('time (ms)')
ax[0].legend(fontsize=7.5,loc='lower right'); fig.suptitle('Servo rail during 4-servo stall at 14 ms (4 x 0.7 A, 1.5x inrush decaying over 10 ms); 11.1 V pack',y=1.0)
plt.tight_layout(); plt.savefig('plots/fig2_servo_rail_stall.png'); plt.close()

# ---- Fig 3: brownout margin vs pack IR
r=np.linspace(5,35,100)*1e-3
fig,ax=plt.subplots(figsize=(8,5))
for ocv,c in [(12.6,'tab:green'),(11.1,'tab:blue'),(10.8,'tab:red')]:
    ax.plot(r*1e3,ocv-57*(3*r+4e-3),c=c,label=f'bus at 57 A burst, OCV {ocv} V')
for n,x,ocv in [('A',15,12.6),('B',15,11.1),('C',15,10.8),('D',8,10.8),('T',25,10.8),('U',30,10.8)]:
    d=load(n+'_'); v=d['V(VE)'][(d['time']>8e-3)&(d['time']<13.9e-3)].mean(); ax.plot(x,v,'ko',ms=4)
ax.axhline(10,c='gray',ls='--'); ax.text(5.5,10.15,'ARK PAB spec: 10 V min @ 6 A out',fontsize=8)
ax.axhline(6.2,c='gray',ls='--'); ax.text(5.5,6.3,'BEC + FC regulator need ~6.2 V (dropout)',fontsize=8)
ax.axhline(5.5,c='gray',ls='--'); ax.text(5.5,5.6,'FC UVLO 5.5 V',fontsize=8)
ax.set_xlabel('pack internal resistance per cell (mOhm)'); ax.set_ylabel('mean bus voltage during burst (V)'); ax.set_ylim(4.5,13); ax.legend(fontsize=8)
ax.set_title('Brownout margin at full-throttle burst (57 A) vs pack IR (dots = simulated)')
plt.tight_layout(); plt.savefig('plots/fig3_brownout_margin_vs_IR.png'); plt.close()

# ---- Fig 4: cap sweeps (ripple)
def pp(d,k): m=(d['time']>=8e-3)&(d['time']<=13.9e-3); return np.ptp(d[k][m])*1e3
fig,ax=plt.subplots(1,2,figsize=(10,4))
bus=[('B_',0),('L_',330)]; ax[0].bar(['no extra cap','+330 uF low-ESR\n(10 mOhm)'],[pp(load(p),'V(VE)') for p,_ in bus],color=['tab:gray','tab:blue']); ax[0].set_ylabel('ESC-bus ripple at full throttle, p-p (mV)'); ax[0].set_title('ESC bus (450 uF in ESC, ESR 15 mOhm assumed)')
cf=[('P_',10),('B_',47),('Q_',100)]
ax[1].plot([c for _,c in cf],[pp(load(p),'V(F5)') for p,_ in cf],'o-',label='FC 5.0 V rail'); ax[1].plot([c for _,c in cf],[pp(load(p),'V(RX)') for p,_ in cf],'s--',label='RX pin'); ax[1].set_xlabel('bulk cap on FC 5 V and PAB 5.2 V rails (uF)'); ax[1].set_ylabel('48 kHz ripple p-p (mV)'); ax[1].legend(); ax[1].set_title('FC / RX rail ripple vs local capacitance')
plt.tight_layout(); plt.savefig('plots/fig4_cap_sweeps.png'); plt.close()
print('ok')
