s = open('mass60h.py').read()
s = s.replace("snoopy_1to60_revA_hybrid'", "snoopy_1to60_revA_hybrid_h2'").replace("'exports_hybrid')", "'exports_hybrid_h2')")
s = s.replace('"""Project Snoopy Rev A HYBRID (1:60)', '"""[h2: 3S1000 quick-swap pack, no paint, GPS on the H4 lid] Project Snoopy Rev A HYBRID (1:60)', 1)
s = s.replace("""item('sealer / paint on printed shell (2.5 %) + joint sealant 8 g', 'finish', 0.025 * sm + 8.0,""",
"""item('NO PAINT: joint/ledge/servo-exit sealant only (silicone grease O-ring faces + 4 g PU/CA sealant)', 'finish', 4.0,""")
s = s.replace("item('hatch gaskets (1 mm closed-cell tape) + vent baffle grease', 'finish', 1.0, 400, 0, 74, 'A')",
              "item('hatch gaskets (1 mm closed-cell tape, 3 hatches) + vent baffle grease', 'finish', 1.5, 400, 0, 74, 'A')")
s = s.replace("item('CNHL Black 3S 1500 mAh 100C (re-terminated XT90)', 'battery', 143.5, 245.0, 0, G.Z_RAIL[0] + 3.6 + 14.3, 'V')",
"""H = json.load(open(os.path.join(OUT, 'hybrid_params.json'))); BT = H['bat']
item('CNHL MiniStar 3S 1000 mAh 100C (listing 98 g +-5, 28x29x62 mm; verify) on the quick-swap shoe', 'battery', 98.0, BT['pack_cx'], 0, BT['pack_cz'], 'A', note='listing weight; incl. its own leads; weigh the real pack')
item('Amass XT90 pair (plug on shoe, socket in the floating cage)', 'battery', 8.0, BT['xc'], 0, BT['zs'] + 8.0, 'A', note='class mass 7-9 g per pair; verify')
item('2 x velcro pack straps 8 mm x 140 mm', 'battery', 1.0, BT['pack_cx'], 0, BT['zpk'], 'A')""")
s = s.replace("item('ARK SAM GPS MINI (foam-taped under the M3 lid)', 'power/avionics', 8.0, 410.0, 0, G.HATCH_Z + 2.0, 'B')",
              "item('ARK SAM GPS MINI (foam-taped under the H4 servo-bay lid; keeps compass away from the lid cams)', 'power/avionics', 8.0, 472.0, 0, G.HATCH_Z + 2.0, 'B')")
s = s.replace("H = json.load(open(os.path.join(OUT, 'hybrid_params.json')))\nzs = H['shelf_z']", "zs = H['shelf_z']")
s = s.replace("item('battery lead 12 AWG 2x0.20 m (M3 pack -> M2 PAB) + XT90 pair', 'wiring', 2 * 0.20 * 32 + 12.0, 330.0, 0, 45.0, 'A')",
              "item('socket lead 12 AWG 2x0.14 m (cradle socket -> M2 PAB) + heat-shrink', 'wiring', 2 * 0.14 * 32 + 1.0, 320.0, 0, 40.0, 'A')")
# fixed pack position (no detent re-trim); report ideal x for the target
s = s.replace("rail_x0 = G.MODX['M3'][0] + G.T + 0.2; rail_end = 456.0; sled_len = 80.0", "rail_x0 = G.MODX['M3'][0] + G.T + 0.2; rail_end = 456.0; sled_len = 100.0")
s = s.replace("mb = 143.5;", "mb = 98.0;")
i0 = s.index("    det = rail_x0"); i1 = s.index("\nif __name__")
s = s[:i0] + """    det = rail_x0 + 5.0 * np.arange(1, 40); det = det[det + sled_len <= rail_end + 1e-6]
    xc_fix = BT['pack_cx']; idx = int(round((H['cradle_x0'] - rail_x0) / 5))
    return dict(x_centre_ideal=xb, cradle_detent_index=idx, x_centre_detent=xc_fix, pack_offset_from_cradle_x0=xc_fix - H['cradle_x0'],
                x_per_detent_shift_cg_mm=5.0 * mb / m, in_range=bool(det[0] + 62 <= xb <= det[-1] + 62))
""" + s[i1:]
s = s.replace("out['cg_shift_per_detent_mm'] = 5.0 * 143.5 / res['crawl']['mass_g']", "out['cg_shift_per_detent_mm'] = 5.0 * 98.0 / res['crawl']['mass_g']")
open('mass60h2.py', 'w').write(s)
