"""Import every raw vendor STEP once; save BREP + per-solid bbox summary (fast reload later)."""
import sys, glob, json
sys.path.insert(0, 'src/rev2hw')
from hwlib import *
FILES = {
 'savox_SV1250MGP': 'savox_SV-1250MGP.STEP', 'savox_SW0250MGP': 'savox_SW-0250MGP.STEP', 'kst_X10Mini': 'X10 Mini_DM.STEP',
 'adafruit_AS5600_6357': 'adafruit_6357_AS5600.step', 'ark_FPV': 'ark_ARK_FPV_Rev_1.0.step', 'ark_12S_PAB': 'ark_ARK_12S_PAB_Power_Module_Rev_3.0.step',
 'ark_4IN1_ESC': 'ark_ARK_4_IN_1_ESC_Rev_3.1.step', 'ark_CANnode': 'ark_ARK_CANNODE_Rev_1_3D_Model.step', 'ark_SAM_GPS_MINI': 'ark_ARK_SAM_GPS_PCB_MINI_Rev_1.0.step',
 'holybro_UBEC12A': 'holybro_UBEC-full_asm.stp', 'amphenol_VENT_PS1NBK': 'amph_vent/VENT-PS1XXX-XXXXX-STP/VENT-PS1XXX-XXXXX-STP.stp',
 'rpi5': 'rpi5/rpi-5b_no_graphics.step', 'rpi_cam3': 'picam3/Camera_module_3_std_model_simple.stp', 'luxonis_OAKDLite_PCBA': 'luxonis_DM9095_PCBA_20R3M2E4.step',
 'luxonis_OAKDLite_encl': 'luxonis_DM9095_enclosure.stp'}
only = sys.argv[1:]
info = {}
for k, f in FILES.items():
    if only and k not in only: continue
    t = time.time(); s = load(os.path.join(RAW, f))
    s.exportBrep(os.path.join(CAD, 'vendor_step', 'cache', k + '.brep'))
    so = s.Solids(); bb = s.BoundingBox()
    info[k] = dict(file=f, n=len(so), bbox=[bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax], vol=sum(x.Volume() for x in so),
                   big=[[round(c, 2) for c in (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)] for b in sorted((x.BoundingBox() for x in so), key=lambda b: -b.xlen * b.ylen * b.zlen)[:4]])
    print(k, info[k]['n'], [round(v, 1) for v in info[k]['bbox']], 'big', info[k]['big'][:2], f'{time.time()-t:.1f}s', flush=True)
json.dump(info, open(os.path.join(CAD, 'vendor_step', 'cache', 'info%s.json' % ('_' + '_'.join(only) if only else '')), 'w'), indent=1)
