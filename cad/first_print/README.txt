ORLYONOK A-90 1:30 - printable parts (rev 2.2 joint build)
==============================================================

Bed: Ender-3 V3 SE 220x220x250.  Every STL is in the design (assembly) frame: X forward->aft, Y span, Z up.  Re-orient in Cura as noted.

PRINT ORIENTATION (hull segments): stand each segment on its REAR (groove) face - groove face on the bed, tongue/pins/insert pockets point UP.
  Ready-rotated copies: stl_oriented/hull_segN_rear_down.stl (all 8 fit the 220x220x250 bed; tallest 223.5 incl. nothing over 250).  Nose seg1: rear face down, nose up.
  No supports needed for the joints; bosses are 45-deg cones; the hatch/seat ledge bridges <10 mm.  Joint-1 pockets/dowel sockets are in seg1 (see JOINT 1 note).

JOINT SYSTEM (each of the 7 hull joints):
  tongue 2.0 mm high x 2.0 mm wide on the aft segment front face, groove 2.4 deep x 2.4 wide in the forward segment (0.2 mm/side FDM clearance, 0.4 mm axial slack), stepped 0.4/0.2 mm lead-in on the tongue
  2 dowel pins d4.0 x 3.5 mm proud (cone lead-in) -> d4.4 x 4.0 deep sockets (0.2 mm/side): one on the deck centreline, one off-centre (poka-yoke)
  4 x M3x5.7 heat-set inserts (hole d4.0 x 6.4 deep, blind) in the aft segment; 4 x M3 x10 socket-head screws through d3.3 holes in the 4.5 mm forward flange (5.5 mm thread engagement)
  CLEARANCES (FDM, 0.4 mm hotend): tongue/groove 0.2 mm per side (0.4 mm axial slack, groove 2.4 deep vs tongue 2.0 high); dowel 0.2 mm per side (d4.0 pin -> d4.4 socket);
    M3 clearance hole d3.3; heat-set insert hole d4.0 x 6.4 deep (use a 4.0 mm drill-out if the print is tight); access port d9.0, plug body d8.8 (0.1 mm per side).  If parts are too tight/loose, scale only these in the CAD: FIT, PIN_HOLE_R, PORT_FIT in airframe2.py.
  JOINT 1 (nose) is REVERSED: the nose tapers, so the insert pockets + dowel sockets are in seg1 (inserts, boss inside the nose) and the screw heads/clearance holes + dowel pins are in seg2.  Its screws sit deeper (inset ~5.2 mm) to clear the taper; the groove/tongue is interrupted around each screw.
  totals: 28 screws + 28 inserts, 14 dowel pins (printed in), 24 L-key access ports with press-in plugs, 4 screws reached through hatch1/hatch2

ACCESS: screw heads are inside the forward segment (joint 1: inside seg2).  Use a 2.5 mm L hex key (short arm 14-18 mm) through the 9 mm radial skin port beside each head (plug removed);
  deck-corner screws of joints 3 and 5 are reached through the open hatch1/hatch2.  Plugs: plug_sheet_hull_ports.stl (30 plugs, print cap-down; body d8.8 x 1.6, cap d11.5 x 0.8 sits 0.8 mm proud - sand or tape).

REMOVABLE GEAR: main yoke 4 x M3x12 into inserts + 2 d3 locating pins (asymmetric); nose mount 2 x M3 + 1 pin; nose fork strut captive by an M3x6 cup-point grub screw (castoring free).
  Gear off: fit plug_sheet_gear_blanks.stl pegs (8 x d3.8 for the insert holes, 5 x d3.2 for the pin sockets; print cap-down) in the open screw/pin holes.

PARTS
--------------------------------------------------------------
part                        material  bbox x y z (mm)         
outlet_L                    PETG          61 x   61 x   64
outlet_R                    PETG          61 x   61 x   64
edf_bulkhead                PETG           3 x  116 x  148
glazing_L                   PETG         168 x   37 x   60
glazing_R                   PETG         168 x   37 x   60
bay_elec                    PETG         160 x  112 x   64
lid_elec                    PETG         160 x   91 x    6
batt_cradle                 PETG         156 x  116 x   71
float_L_front               LW-PLA       196 x   21 x   64
float_L_rear                LW-PLA       195 x   20 x   63
float_R_front               LW-PLA       196 x   21 x   64
float_R_rear                LW-PLA       195 x   20 x   63
wand_pod                    PETG          33 x   26 x   31
wand_hub                    PETG          28 x    7 x   17
wand_skid                   PETG          29 x   13 x    6
gear_main_yoke              PETG          50 x   96 x   43
gear_nose_mount             PETG          43 x   28 x   33
gear_nose_fork              PETG          24 x   24 x   91
gear_float_skid_L           PETG          40 x   12 x   20
gear_float_skid_R           PETG          40 x   12 x   20
hull_seg1                   LW-PLA       161 x  114 x  127
hull_seg2                   LW-PLA       225 x  192 x  183
hull_seg3                   LW-PLA       224 x  121 x  187
hull_seg4                   LW-PLA       219 x  121 x  183
hull_seg5                   LW-PLA       190 x  119 x  164
hull_seg6                   LW-PLA       163 x  119 x  186
hull_seg7                   LW-PLA       196 x  119 x  167
hull_seg8                   LW-PLA       190 x  104 x  150
belly_pan1                  LW-PLA       214 x   65 x   24
belly_pan2                  LW-PLA       188 x   64 x   22
hatch1                      LW-PLA       169 x  120 x   31
hatch2                      LW-PLA       165 x  115 x   24
fillet_L                    LW-PLA       192 x   76 x   53
fillet_R                    LW-PLA       192 x   76 x   53
nacelle_pylon               LW-PLA       190 x   32 x   44
tail_nacelle                PETG         245 x   55 x   55

Not in the zip (use the sheets above instead): hull_plug_J*, gear_blank_plugs (design-position compounds).  Also not in the zip: wing/tail/fin structure + film (laser-cut balsa/ply + film, see laser/), cots_* envelopes (purchased parts).

HARDWARE for the hull joints: M3x5.7 heat-set inserts x28, M3x10 socket-head screws x28 (stainless), 2.5 mm hex key (L, >=18 mm short arm).
