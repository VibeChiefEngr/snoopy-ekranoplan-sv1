"""Rev 2 laser rib sheets: wing (constant 46 mm TE surfaces), 45-deg T-tail (traced), fin with wiring-conduit holes.
Writes laser/ribsets_rev2/ (fit-300 strips, same materials as rev 1)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], 'fit300']
import ribsets as RS
import airframe2 as F          # rib schedules + make_rib2 (conduit holes)
RS.OUT = os.path.join(HERE, '../../laser/ribsets_rev2'); os.makedirs(RS.OUT, exist_ok=True)
RS.wing_ribs = F.wing_ribs2; RS.tail_ribs = F.tail_ribs2; RS.fin_ribs = F.fin_ribs2; RS.make_rib = F.make_rib2
if __name__ == '__main__':
    RS.main()
