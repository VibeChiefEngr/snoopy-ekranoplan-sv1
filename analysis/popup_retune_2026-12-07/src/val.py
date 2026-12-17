import plant, sys, statistics as S
vb=float(sys.argv[1]) if len(sys.argv)>1 else -0.6
for gs in ['it7','dyad','julia']:
    for mode in ['turn','hop']:
        o,tr=plant.run(0,disp=False,mode=mode,gains=gs,vbias=vb)
        print(gs,mode,f"peak {o['peak_h']*1000:.0f} mingap {o['min_gap']*1000:.1f} gap_after {o['min_gap_after']*1000:.1f} strikes {o['strikes']} div {o.get('diverged',0)} tset {o['t_settle']} tdesc {o['t_desc_rel']}")
    o,tr=plant.run(0,disp=True,mode='hold',gains=gs,T_END=25,vbias=vb)
    h=[x[1] for x in o['hold'] if x[0]>8]
    print(gs,'hold mean',round(S.mean(h)*1000,1),'sd',round(S.pstdev(h)*1000,1))
