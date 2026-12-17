import json,glob,os,sys
root='<repo>/cad/snoopy_1to40_printed/slice_out'
for f in sorted(glob.glob(root+'/*_v6/*_verdict.json')):
    d=json.load(open(f)); n=os.path.basename(f).replace('_verdict.json','').replace('snoopy_1to40_','').replace('_centered_v6','')
    s=d['slice']; print(f"== {n}: {d['verdict']} {s['time_h']}h {s.get('grams_est')}g")
    for x in d['layer_findings']:
        sev=x.get('severity',x.get('level'))
        if sev=='FAIL' or (len(sys.argv)>1 and sev=='WARN'): print('   ',sev,x.get('code',x.get('kind')), str(x.get('z_range') or ''), (x.get('message') or x.get('msg') or x.get('detail') or '')[:170])
