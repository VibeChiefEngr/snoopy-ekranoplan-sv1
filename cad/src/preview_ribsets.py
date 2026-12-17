import os, sys, glob
sys.path.insert(0, os.path.dirname(__file__))
import preview_svgs as p
R = os.path.join(os.path.dirname(__file__), '..')
s = sorted(glob.glob(os.path.join(R, 'laser/ribsets/*.svg')))
a = [x for x in s if 'balsa2p4' in x]; b = [x for x in s if 'balsa2p4' not in x]
p.montage(a, os.path.join(R, 'renders/ribsets_preview_balsa2p4.png'), 'Wing rib sets, 3/32in balsa, 4x12in strips (red=cut, black=engrave)', pxmm=4)
p.montage(b, os.path.join(R, 'renders/ribsets_preview_ply_and_1p6.png'), 'Ply (3 mm, 300x300) + 1/16in balsa tail/fin ribs', pxmm=4)
print('ok')
