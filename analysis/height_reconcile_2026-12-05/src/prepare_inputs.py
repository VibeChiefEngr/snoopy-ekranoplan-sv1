"""Convert the CAD reports into plain TSV/TOML so the Julia code needs no CSV/JSON parser. Inputs only, no analysis."""
import csv, json
R='<repo>/cad/snoopy_1to40_printed/'
out='inputs/'
def clean(s): return s.replace('\t',' ')
for tag,fn in [('lw_3S1300','snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1300.csv'),('lw_3S1000','snoopy_1to40_semi_printed_mass_cg_lwpla062_3S1000.csv')]:
    rows=list(csv.reader(open(R+'reports/'+fn)))
    with open(out+f'mass_design_{tag}.tsv','w') as f:
        for r in rows[1:]:
            if r[0]=='TOTAL': continue
            f.write('\t'.join(clean(x) for x in r[:9])+'\n')
d=json.load(open(R+'shop_next/hull_h1h5_v4_export.json'))
with open(out+'hull_v4_parts.tsv','w') as f:
    for k,v in d.items():
        c=v['centroid_assy']
        f.write('\t'.join(map(str,[k,v['volume_cm3'],v['lwpla_g'],v['hyper_pla_g'],c[0],c[1],c[2],v.get('x0'),v.get('x1')]))+'\n')
p=json.load(open(R+'exports_semi/params.json'))
t=p['tail']; n=p['nac']; fl=p['flt']; fin=p['fin']
toml=f'''# geometry from exports_semi/params.json (semi-scale wing, 1:40). mm, deg.
[wing]
span={p['span']}
cr={p['cr']}
ct={p['ct']}
x_le_root={p['x_wle']}
le_sweep_deg=15.0
mac={p['mac']}
x_mac_le={p['x_mac_le']}
s_ref_mm2={p['s_ref']}
flap_y=[{p['flap_y'][0]},{p['flap_y'][1]}]
ail_y=[{p['ail_y'][0]},{p['ail_y'][1]}]
y_root_hull={p['y_root']}
[tail]
b={t['b']}
cr={t['cr']}
ct={t['ct']}
sweep_deg={t['sweep']}
x_le={t['x_le']}
z={t['z']}
incidence_deg=-4.0
stub_y={p['tail_stub_y']}
joints_y=[{p['t_joints'][0]},{p['t_joints'][1]}]
[fin]
x_le_root={fin['x_le_root']}
z_root={fin['z_root']}
c_root={fin['c_root']}
x_le_top={fin['x_le_top']}
z_top={fin['z_top']}
c_top={fin['c_top']}
[nacelle]
axis_z={n['axis_z']}
x0={n['x0']}
x1={n['x1']}
[float]
x0={fl['x0']}
x1={fl['x1']}
zb={fl['zb']}
zt={fl['zt']}
w={fl['w']}
[hull]
length={p['hull_len']}
x_step=579.5
keel_z=-16.1
'''
open(out+'geometry.toml','w').write(toml)

# --- hull width stations (needs the CAD geometry module: run with uv --with numpy shapely aerosandbox scipy) ---
import sys, numpy as np
sys.path.insert(0, R+'src')
import geom40 as G
from shapely.geometry import Polygon
xs=np.linspace(2,G.HULL_LEN-2,60)
W=[float(np.ptp(np.array(G.sec_yz(x))[:,0])) for x in xs]
A=[float(Polygon(G.sec_yz(x)).area) for x in xs]
ZB=[float(np.array(G.sec_yz(x))[:,1].min()) for x in xs]
with open(out+'geometry.toml','a') as f:
    f.write('[hull_sections]\n')
    f.write('x=['+','.join('%.2f'%v for v in xs)+']\n')
    f.write('width=['+','.join('%.2f'%v for v in W)+']\n')
    f.write('area_mm2=['+','.join('%.1f'%v for v in A)+']\n')
    f.write('z_bottom=['+','.join('%.2f'%v for v in ZB)+']\n')
