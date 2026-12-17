# Hull joints - hardware and install-access table

Each joint: 4 x M3x10 screw -> M3x5.7 heat-set insert, 2 printed dowel pins (deck-centre + one off-centre key), 2 mm tongue-and-groove.
Screw coordinates (y, z mm, port side; starboard is the mirror).  Access = how the 2.5 mm hex L-key reaches the head with the whole hull assembled.

| joint | x mm | screws (port side y,z) | keys (y,z) | access path | reachable | fix applied |
|---|---|---|---|---|---|---|
| J1 | 160 | (35.45,65.86), (51,123.6) | (0,146.76), (19.4,47.69) | 4 radial d9 ports in the AFT segment skin at x=178 (L-key short arm 14 mm) | Y | d9 port + press-in plug; joint REVERSED (nose taper blocks reach from the nose side); screws moved inboard to inset ~5.2 mm; groove interrupted at screws |
| J2 | 380 | (33.05,164.77), (53.65,43.67) | (0,166.04), (20.12,13.32) | 4 radial d9 ports in the forward segment skin at x=362 (L-key short arm 14 mm) | Y | d9 port + press-in plug |
| J3 | 600 | (33.05,160.44), (56,56.38) | (0,161.7), (21.75,4.21) | 2 radial d9 ports in the forward segment skin at x=582 (L-key short arm 14 mm); 2 deck-corner screws via the removable hatch1 opening | Y | d9 port + press-in plug; hatch ledge corridor cut |
| J4 | 814 | (35.86,158.27), (56,52.29) | (0,160.5), (56,67.36) | 4 radial d9 ports in the forward segment skin at x=796 (L-key short arm 14 mm) | Y | d9 port + press-in plug |
| J5 | 1000 | (35.86,158.27), (56,49.28) | (0,160.5), (32.5,4.57) | 2 radial d9 ports in the forward segment skin at x=982 (L-key short arm 14 mm); 2 deck-corner screws via the removable hatch2 opening | Y | d9 port + press-in plug; hatch ledge corridor cut |
| J6 | 1159 | (33,159.12), (55.5,60.84) | (0,160.5), (55.5,36.74) | 4 radial d9 ports in the forward segment skin at x=1140 (L-key short arm 14 mm) | Y | d9 port + press-in plug |
| J7 | 1350 | (29.64,157.77), (46.34,71.26) | (0,160.5), (21.23,32.28) | 4 radial d9 ports in the forward segment skin at x=1332 (L-key short arm 14 mm) | Y | d9 port + press-in plug |

Last closed joint (J7, seg7/seg8): its ports are on the seg7 skin, outside the part still being closed, so the last screws are tightened from OUTSIDE after seg8 is on - no extra panel needed.
Order: all joints can be dowelled/tongue-seated first and screwed last from outside, or in any order.
Probe results: scripts src/rev2/verify_joints.py (screws 28/28, keys 14/14, ports 24/24 open+plugged) - log first_print/diag/verify_joints3.log.
