import json,glob,os,sys
root='<repo>/cad/snoopy_1to40_printed/slice_out'
pats=sys.argv[1:] or ['*_v6*']
seen=set()
for p in pats:
  for f in sorted(glob.glob(root+'/'+p+'/*_verdict.json')):
    if f in seen: continue
    seen.add(f); d=json.load(open(f)); n=os.path.basename(os.path.dirname(f)).replace('snoopy_1to40_','').replace('_centered_v6','')
    s=d['slice']; print(f"== {n}: {d['verdict']} {s['time_h']}h {s.get('grams_est')}g")
    for x in d['layer_findings']:
        if x.get('severity')=='FAIL': print('   FAIL',x.get('kind'),x.get('message','')[:150])
