s = open('build60h.py').read()
s = s.replace("exports_hybrid')", "exports_hybrid_h2')")
s = s.replace("G.TAG = 'snoopy_1to60_revA_hybrid'", "G.TAG = 'snoopy_1to60_revA_hybrid_h2'")
s = s.replace('"""Project Snoopy Rev A HYBRID (1:60)', '"""Project Snoopy Rev A HYBRID h2 (1:60) - lightening + quick-swap battery pass.\nRun: ../venv/bin/python src/build60h2.py. Derived from build60h.py (h1 stays untouched, exports_hybrid/).\nNew: 3S1000 pack on a drop-in SHOE, blind-mate XT90 in a floating cage on a fixed CRADLE, separate tool-free battery hatch (H3, 2 quarter-turn cams),\nservo/electronics hatch H4, no paint.\nOriginal docstring: Project Snoopy Rev A HYBRID (1:60)', 1)
s = s.replace("G.HATCHES['H3']['x'] = HY['h3']",
"""HY.update(cradle_x0=350.2, h3=(344.0, 452.0), h4=(456.0, 489.0), cam_x=(369.8, 426.2), bail_dx=48.0)
G.HATCHES['H3']['x'] = HY['h3']
G.HATCHES['H4'] = dict(mod='M3', x=HY['h4'])
PK = dict(L=62.0, W=29.0, H=28.0)       # CNHL MiniStar 3S 1000 mAh (listing 28x29x62 mm, +-1-5 mm) - verify
XT = dict(L=10.6, W=21.2, H=16.0, depth=9.0)   # XT90 housing envelope (x,y,z when mated vertically) - verify against Amass drawing""")
# hatches: custom battery hatch for H3
s = s.replace("""                sh = B.hatch(sh, outer, h['x'], name, feats)""",
"""                if hn == 'H3': sh = hatch_tf(sh, outer, h['x'], 'M3_H3', feats)
                elif hn == 'H4': sh = B.hatch(sh, outer, h['x'], 'M3_H4', feats)
                else: sh = B.hatch(sh, outer, h['x'], name, feats)""")
# vent lids
s = s.replace("(('M2_hatch_lid', G.HATCHES['H2']['x']), ('M3_hatch_lid', G.HATCHES['H3']['x']))", "(('M2_hatch_lid', G.HATCHES['H2']['x']), ('M3_H4_hatch_lid', G.HATCHES['H4']['x']))")
s = s.replace("H2: ESC/FC + BEC heat, H3: battery/servo bay breathing", "H2: ESC/FC + BEC heat, H4: servo bay breathing")
# sled
s = s.replace("    B.sled('SLED_battery_M3', HY['batt_sled_x0'], HY['batt_sled_x0'] + 80.0, G.Z_RAIL[0], mod='M3')\n", "    battery_system()\n")
new = open('_h2_block.py').read()
s = s.replace("def vent_lid():", new + "\ndef vent_lid():", 1)
open('build60h2.py', 'w').write(s)
