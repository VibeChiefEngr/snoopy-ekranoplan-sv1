import json,glob,os,sys
root='<repo>/cad/snoopy_1to40_printed/slice_out'
pat=sys.argv[1] if len(sys.argv)>1 else 'v4'
for f in sorted(glob.glob(f'{root}/*{pat}*/*_verdict.json')):
    d=json.load(open(f)); s=d['slice']; m=d.get('metrics',{})
    n=os.path.basename(f).replace('_verdict.json','').replace('snoopy_1to40_','')
    print(f"\n== {n}: {d['verdict']}  {s['time_h']} h  {s.get('grams_est')} g  span={m.get('max_span_mm')}")
    for x in d['layer_findings']:
        if x.get('severity') in ('FAIL','WARN') or x.get('level') in ('FAIL','WARN'):
            sev=x.get('severity',x.get('level'))
            print(f"  {sev:4s} {x.get('code',x.get('kind'))} z{x.get('z_range')} v={x.get('value')} xy={x.get('xy_bbox')}")
