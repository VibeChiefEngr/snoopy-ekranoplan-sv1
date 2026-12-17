"""write vendor_step/vendor_parts.csv from the layout catalog (part, PN, qty, source URL or 'modeled from datasheet <url>', dims used, mass g)"""
import sys; sys.path[:0] = ['src/rev2hw']
import csv
from hw_common import *
L, _ = load_layout(os.environ.get('HW_LAYOUT'))
rows = []
for cid, r in L['cat'].items():
    if r['qty'] == 0: continue
    rows.append([r['part'], r['pn'], r['qty'], r['source'], r['dims'], r['mass_g'], r['status'], r.get('note', '')])
rows.sort(key=lambda x: (x[6] != 'vendor_STEP', x[0]))
with open(os.path.join(CAD, 'vendor_step', 'vendor_parts.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['part', 'PN', 'qty', 'source_url_or_modeled_from', 'dims_used_mm', 'unit_mass_g', 'model_status', 'note']); w.writerows(rows)
print(len(rows), 'rows;', sum(1 for r in rows if r[6] == 'vendor_STEP'), 'vendor STEP,', sum(1 for r in rows if r[6] != 'vendor_STEP'), 'envelope')
