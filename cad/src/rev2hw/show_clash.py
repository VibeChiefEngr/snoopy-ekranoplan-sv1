import json,sys
r=json.load(open('cad_out_rev2/hw_clash_report.json'))
rows=r if isinstance(r,list) else r.get('rows',r)
for x in sorted(rows,key=lambda x:(x['kind'],-x['value'] if x['kind']!='clearance_mm' else x['value'])): print(x['kind'],x['value'],x['a'],'|',x['b'])
