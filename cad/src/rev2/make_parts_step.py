import os, json, shutil, zipfile
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); OUT = R + '/cad_out_rev2'; D = R + '/first_print/parts_step'
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
man = json.load(open(OUT + '/manifest.json'))['parts']
def sub_of(p):
    n, g = p['name'], p['group']
    if n.startswith('cots_'): return 'COTS_placeholders'
    if g == 'hull': return 'Hull'
    if n.startswith('wing_'): return 'Wing'
    if n.startswith('tail') or n.startswith('fin_'): return 'Tail_and_fin'
    if g == 'gear': return 'Landing_gear'
    if g == 'floats': return 'Floats'
    if g == 'wand': return 'Wand_sensor'
    if g == 'propulsion': return 'Propulsion'
    if g == 'bay': return 'Electronics_bay'
    return g
n = 0
for p in man:
    sd = D + '/' + sub_of(p); os.makedirs(sd, exist_ok=True); shutil.copy(OUT + '/' + p['step'], sd + '/' + p['name'] + '.step'); n += 1
zf = R + '/first_print/orlyonok_a90_part_steps.zip'
with zipfile.ZipFile(zf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, _, fs in os.walk(D):
        for f in fs: z.write(os.path.join(root, f), os.path.relpath(os.path.join(root, f), D))
print(n, 'part STEPs ->', zf, os.path.getsize(zf) // 1000, 'kB')
