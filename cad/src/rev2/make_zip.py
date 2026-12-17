"""first_print/orlyonok_a90_printables.zip : printed-part STLs (+ README.txt with bbox, material, hardware) and the per-part STEP folder zip."""
import os, json, zipfile, shutil, math
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); OUT = ROOT + '/cad_out_rev2'; FP = ROOT + '/first_print'
man = json.load(open(OUT + '/manifest.json'))['parts']
JH = json.load(open(os.path.dirname(__file__) + '/joint_hw.json'))
AP = json.load(open(os.path.dirname(__file__) + '/access_ports.json')) if os.path.exists(os.path.dirname(__file__) + '/access_ports.json') else {}
pr = [p for p in man if p['printed'] and not p['name'].startswith('cots_') and not p['name'].endswith('_film') and not p['name'].startswith('hull_plug') and p['name'] != 'gear_blank_plugs']
nscr = sum(len(d['screws']) for d in JH.values()); nkey = sum(len(d['keys']) for d in JH.values())
nport = sum(1 for d in AP.values() for q in d['ports'] if q.get('mode') == 'port'); nhatch = sum(1 for d in AP.values() for q in d['ports'] if q.get('mode') == 'hatch')
L = ['ORLYONOK A-90 1:30 - printable parts (rev 2.2 joint build)', '=' * 62, '',
     'Bed: Ender-3 V3 SE 220x220x250.  Every STL is in the design (assembly) frame: X forward->aft, Y span, Z up.  Re-orient in Cura as noted.', '',
     'PRINT ORIENTATION (hull segments): stand each segment on its REAR (groove) face - groove face on the bed, tongue/pins/insert pockets point UP.', '  Ready-rotated copies: stl_oriented/hull_segN_rear_down.stl (all 8 fit the 220x220x250 bed; tallest 223.5 incl. nothing over 250).  Nose seg1: rear face down, nose up.', '  No supports needed for the joints; bosses are 45-deg cones; the hatch/seat ledge bridges <10 mm.  Joint-1 pockets/dowel sockets are in seg1 (see JOINT 1 note).', '',
     'JOINT SYSTEM (each of the 7 hull joints):', f'  tongue 2.0 mm high x 2.0 mm wide on the aft segment front face, groove 2.4 deep x 2.4 wide in the forward segment (0.2 mm/side FDM clearance, 0.4 mm axial slack), stepped 0.4/0.2 mm lead-in on the tongue',
     '  2 dowel pins d4.0 x 3.5 mm proud (cone lead-in) -> d4.4 x 4.0 deep sockets (0.2 mm/side): one on the deck centreline, one off-centre (poka-yoke)',
     '  4 x M3x5.7 heat-set inserts (hole d4.0 x 6.4 deep, blind) in the aft segment; 4 x M3 x10 socket-head screws through d3.3 holes in the 4.5 mm forward flange (5.5 mm thread engagement)',
     '  CLEARANCES (FDM, 0.4 mm hotend): tongue/groove 0.2 mm per side (0.4 mm axial slack, groove 2.4 deep vs tongue 2.0 high); dowel 0.2 mm per side (d4.0 pin -> d4.4 socket);',
     '    M3 clearance hole d3.3; heat-set insert hole d4.0 x 6.4 deep (use a 4.0 mm drill-out if the print is tight); access port d9.0, plug body d8.8 (0.1 mm per side).  If parts are too tight/loose, scale only these in the CAD: FIT, PIN_HOLE_R, PORT_FIT in airframe2.py.',
     '  JOINT 1 (nose) is REVERSED: the nose tapers, so the insert pockets + dowel sockets are in seg1 (inserts, boss inside the nose) and the screw heads/clearance holes + dowel pins are in seg2.  Its screws sit deeper (inset ~5.2 mm) to clear the taper; the groove/tongue is interrupted around each screw.',
     f'  totals: {nscr} screws + {nscr} inserts, {nkey} dowel pins (printed in), {nport} L-key access ports with press-in plugs, {nhatch} screws reached through hatch1/hatch2', '',
     'ACCESS: screw heads are inside the forward segment (joint 1: inside seg2).  Use a 2.5 mm L hex key (short arm 14-18 mm) through the 9 mm radial skin port beside each head (plug removed);', '  deck-corner screws of joints 3 and 5 are reached through the open hatch1/hatch2.  Plugs: plug_sheet_hull_ports.stl (30 plugs, print cap-down; body d8.8 x 1.6, cap d11.5 x 0.8 sits 0.8 mm proud - sand or tape).', '',
     'REMOVABLE GEAR: main yoke 4 x M3x12 into inserts + 2 d3 locating pins (asymmetric); nose mount 2 x M3 + 1 pin; nose fork strut captive by an M3x6 cup-point grub screw (castoring free).',
     '  Gear off: fit plug_sheet_gear_blanks.stl pegs (8 x d3.8 for the insert holes, 5 x d3.2 for the pin sockets; print cap-down) in the open screw/pin holes.', '',
     'PARTS', '-' * 62, f'{"part":28s}{"material":10s}{"bbox x y z (mm)":24s}']
for p in pr:
    b = p['bbox']; L.append(f'{p["name"]:28s}{p["material"]:10s}{b[0]:6.0f} x{b[1]:5.0f} x{b[2]:5.0f}')
L += ['', 'Not in the zip (use the sheets above instead): hull_plug_J*, gear_blank_plugs (design-position compounds).  Also not in the zip: wing/tail/fin structure + film (laser-cut balsa/ply + film, see laser/), cots_* envelopes (purchased parts).', '',
      'HARDWARE for the hull joints: M3x5.7 heat-set inserts x%d, M3x10 socket-head screws x%d (stainless), 2.5 mm hex key (L, >=18 mm short arm).' % (nscr, nscr)]
open(FP + '/README.txt', 'w').write('\n'.join(L) + '\n')
zf = FP + '/orlyonok_a90_printables.zip'
with zipfile.ZipFile(zf, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(FP + '/README.txt', 'README.txt')
    for p in pr: z.write(OUT + '/' + p['stl'], 'stl/' + p['name'] + '.stl')
    PD = FP + '/printables'
    for f in ('plug_sheet_hull_ports.stl', 'plug_sheet_gear_blanks.stl'): z.write(PD + '/' + f, 'stl/' + f)
    for k in range(1, 9): z.write(PD + f'/oriented/hull_seg{k}_rear_down.stl', f'stl_oriented/hull_seg{k}_rear_down.stl')
print('zip', zf, os.path.getsize(zf) // 1000, 'kB;', len(pr), 'STLs')
