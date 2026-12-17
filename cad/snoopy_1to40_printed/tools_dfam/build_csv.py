import json, csv, ast, numpy as np
ROOT="<repo>/cad/snoopy_1to40_printed"
tab=list(csv.DictReader(open(ROOT+"/reports/snoopy_1to40_printed_semi_parts_print_table.csv")))
bed={r['part']:r for r in csv.DictReader(open(ROOT+"/reports/exports_semi_bedfit.csv"))}
ms=json.load(open('out/_mass_study.json')); sp=json.load(open('out/_splits.json')); bor=json.load(open('out/_bores.json'))
CONTROL={'CAL_aileron','CAR_aileron','CFL_flap','CFR_flap','CR_rudder','E1L_elevator_inboard','E1R_elevator_inboard','E2L_elevator_outboard','E2R_elevator_outboard'}
SUP={'H1_bow_edf_camera','H2_battery_avionics_bay','LID_battery_hatch'}
def I(rating,problem,loc,fix,effort): return dict(rating=rating,problem=problem,location=loc,fix=fix,effort=effort)
mirror=lambda n:n.replace('R_','L_').replace('CR_','CL_') 
ISS={}
ail=I('Must','245 mm tall single 0.5 mm wall standing on a 133 mm² footprint (9x28 mm): will wobble and tip, tolerance stack-up shows as gaps; closing cap bridges 6x20 mm','whole part; top cap z=244 (print); station y=+/-395 mm for the split','Split in 2 at y=395 mm (2 x ~122 mm) with 3 keyed pins + rod as spine; 5-8 mm brim or mouse ears; wall 0.8-1.0 mm (see wall option C)','CAD 0.5 h per part type; +1 print job and ~10 min hands-on per aileron')
ISS['CAL_aileron']=ail; ISS['CAR_aileron']=ail
fl=I('Must','124 mm tall single 0.5 mm wall on only 30 mm² footprint (7x12 mm) in the current orientation; 201 mm² of overhang','whole part; table orientation stands it on the small end','Flip it: print on the other end (footprint 223 mm², overhang 50 mm²: table up-vector sign change only, no CAD); add 5 mm brim; optional split at y=209 mm','Table change 5 min; split optional 0.5 h')
ISS['CFL_flap']=fl; ISS['CFR_flap']=fl
ISS['CR_rudder']=I('Must','Closing cap at the top bridges 56x11 mm (428 mm² flat ceiling); only 127 mm² on the bed for 140 mm height; raked hinge wall leans 52 deg (2400 mm² past 45 deg); 0.5 mm wall; inclined 3.3 mm hinge bore 99 mm long','top cap z~137 (x 43..107 mm print); bed footprint 7x33 mm','Split at z=67 (2 x ~70 mm); give the cap a 45 deg roof (pointed) or leave it open and close with a printed 1 mm lid; brim; ream 3.3 mm bore with a 3 mm drill after printing','CAD 1 h; +1 job, 10 min hands-on')
e1=I('Should','118 mm single 0.5 mm wall; top closure bridges 5.2x31 mm (LW-PLA limit ~5); 360 mm² footprint is OK','top cap z=117','5 mm brim; wall 0.8-1.0; 45 deg roof on the cap. Split not needed at 118 mm if wall >= 0.8','CAD 0.5 h')
ISS['E1L_elevator_inboard']=e1; ISS['E1R_elevator_inboard']=e1
e2=I('Must','237 mm tall single 0.5 mm wall on 194 mm² footprint (7.6x45 mm); a rib/boss touches the skin (wall = 0.0 mm for 15 layers, same defect class as the H1 cracks)','print z=125..139 near x=-3,y=0.5; whole part for height','Split in 2 at y=255 mm (2 x ~118 mm); overlap the touching boss into the skin by 0.3 mm so it fuses; brim; wall 0.8-1.0','CAD 1 h per part type; +1 job, 10 min hands-on')
ISS['E2L_elevator_outboard']=e2; ISS['E2R_elevator_outboard']=e2
ISS['FLa_float_nose']=I('Must','208 mm tall on a 13.5x51 mm base (tall-skinny, 15:1 on the short side); 1.0 mm sealed shell OK; open path segment at layers z=0.1 and 2.1; closing cap bridges 25x5 mm','whole part; cap z~205; z=0.1/2.1','Split nose half in 2 at x=-584 mm (2 x 104 mm) with 3 pins; brim 5 mm; check open segment in slicer preview','CAD 1 h; +1 job per float; 12 min hands-on each')
ISS['FRa_float_nose']=I('Must','Mesh/geometry defect: the inside cavity drifts through the skin, wall thins from 0.8 mm at the bulkhead to 0.0 mm between z=89 and z=158 (33 layers cross). The left float (FLa) does not have it, so the mirror/boolean differs. Slicer will print an open or single-line wall. Also tall-skinny like FLa','print z=89..158, x~+22 mm, y~-3 mm (lower right corner of section)','Rebuild FRa as an exact mirror of FLa (or fix the cavity offset), re-run section check; then split like FLa','CAD 0.5-1 h')
fb=I('Should','80 mm tall on 13.5x51 mm base (6:1) - OK with brim; cap bridges 43x4.4 mm (just inside LW limit)','cap z~77','5 mm brim; keep as is','none')
ISS['FLb_float_tail']=fb; ISS['FRb_float_tail']=fb
ISS['H3_wing_stub_spar']=I('Should','234 mm tall hull piece; wall 0.8-1.0 mm (17% of surface < 0.8); ledge ceilings 2-5 mm wide, 85-95 mm long at z=15, 87, 176, 195 (bridge ~5 mm, OK in PLA, marginal LW); 8.3 mm horizontal spar bore 99 mm long (crown prints over air, needs teardrop/diamond or support); 3 tiny 2.5 mm² islands at z=222-224; wall touch (0.0-0.1 mm) at z=7 and z=227','ledges at x~39-40 mm (print), y +/-43 mm; islands at (-65,11) and (41,36) mm; spar bore along print Y','Split at x=573 mm (2 x 117 mm); wall 1.0 (LW) / 1.2 (Hyper); make the spar bore a diamond (45 deg top) or print it 7.8 mm and ream to 8.3; fuse the touching bosses','CAD 2 h; +1 job; 12 min hands-on')
ISS['H4_wing_servo_bay']=I('Must','Servo-hatch opening has a flat ceiling 85x26 mm (174 mm² flat, 98 mm² bridge at z=180) - the same bug as H2; 4-11 open section segments at z=180-197 (coincident faces); 230 mm tall at 0.8-1.0 mm wall; 5.4 mm horizontal holes','print z=179..197, x -69..53 mm; assembly x 696-760 hatch','Give the hatch opening 45 deg pointed ends (reuse the H2 v3 chevron routine) or Cura tree support touching buildplate; fuse the open edges; split at x=805 mm','CAD 1.5 h; slicer verify 0.5 h')
ISS['H5_aft_fin_socket']=I('Must','Closed aft cap: a full-width flat roof (2000 mm², 51x41 mm unsupported) at the TOP of the print; plus a wall pinch where the cavity touches the skin (0.0-0.1 mm) over z=104..145 near x=-59, y=13 and at z=227-228. Printing as-is bridges 50 mm in air','roof z=229 (print); pinch z=104-145, x=-59,y=13','Flip it (stand on the aft cap, open joint face up): bed 2023 mm², overhang 215 mm² instead of 2152, ceiling 212 instead of 2102. Table change only. Fix the pinch by offsetting the cavity 0.3 mm. Split at x=1010 mm if kept tall','Table change 5 min + CAD 1 h')
ISS['LID_servo_hatch']=I('Should','Outer-down curved lid: 63x5 mm strips bridge in the first layers, 1050 mm² past 45 deg; 0.8 mm wall','z=1..4','Cura: tree support touching buildplate (small) or print flat side down; wall 1.0','CAD 0.5 h or Cura-only')
ISS['PETG_cam_knob_1']=I('Should','Table says print on its side but the up-vector stands it 18 mm tall on a 30 mm² base (tip-over, weak layer lines on a shaft)','whole part','Lay the knob on its side (up = +/-Y), 100 % infill, brim off','Table change 5 min')
for k in (2,3): ISS[f'PETG_cam_knob_{k}']=ISS['PETG_cam_knob_1']
ISS['T0_fin_lower']=I('Must','Internal horizontal plate (135x19 mm) at z=14 prints over air (1922 mm² ceiling, 15 mm bridge, 89 bridge events); 0.5 mm skin 84 mm tall; wall under 0.4 mm over 69 of 84 layers','z=14 (x -105..30 print); ceiling inside the fin shell','Cut the plate into a 45 deg ridge (pointed arch) or replace by ribs; or move it to the part bottom so it is the first layers; skin 0.8-1.0','CAD 2 h')
ISS['T0_fin_upper']=I('Must','Floating plates: 420 mm² island that starts in mid-air at z=34 (x=23..32) and 342 mm² ceiling at z=60 (22x17 mm); 11 small islands at the top z=71 (12-16 mm²); skin 0.5 mm','z=34 and z=60 (print)','Chamfer the underside of both plates to 45 deg or tie them to a wall with 45 deg gussets; brim; skin 0.8-1.0','CAD 2 h')
ISS['T0b_stub_pylon']=I('Should','Known: needs tree support (4500 mm² past 45 deg, 3900 mm² flat ceilings at z=10-12); bores 4.3 mm x 23 mm horizontal; wall touch at z=9','z=10-12 (print)','Accept tree support touching buildplate, or add 45 deg roofs under the stub-wing roots; brim','Cura-only, or CAD 2 h')
ISS['T0c_nacelle']=I('Should','188 mm tall tube on 38x41 mm base (4.6:1), 1.0 mm wall; a few wall touches; 7 mm horizontal hole','whole part','5 mm brim; optional split at x=1066 mm (2 x ~94 mm); keep wall 1.0','Cura-only; split 1 h')
tl=I('Should','121 mm single 0.5 mm wall (88 % of the surface is under 1.0 mm); top end is open: 2-5 small islands (<=10 mm²) at z=119-120 where the swept tip cuts the ribs; LE leans 45 deg (limit)','z=119-120','Wall 0.8 (Hyper fit prints: 1.2); brim; optional split at 60 mm','CAD 0.5 h per segment')
for n in ['T1L_tailplane_inboard','T1R_tailplane_inboard','T2L_tailplane_middle','T2R_tailplane_middle','T3L_tailplane_outboard','T3R_tailplane_outboard']: ISS[n]=tl
w1=I('Must','226 mm tall thin shell (0.5 mm skin and ribs, 88 % of surface <1.0 mm), 290x39 mm airfoil base on the bed is fine (7400 mm² root cap); the open swept top end leaves free-standing 0.5 mm rib lines at the last 2 mm (islands); 8.3 mm spar bore vertical (OK); 3.4 mm horizontal hole','whole part; top z=224-226','Split at span y=176 mm (126+100 mm) on the spar line with 3 pins; wall 0.8 (lean) or 1.0 (rule); brim not needed (root cap)','CAD 2 h per panel type; +1 job per panel; 15 min hands-on')
ISS['W1L_wing_inboard']=w1; ISS['W1R_wing_inboard']=w1
w2=I('Must','248 mm tall (Z margin only 2 mm on a 250 mm bed - any Z hop or brim lift will crash); 0.5 mm skin; 4 islands 11-18 mm² start mid-air at z=247 (swept tip); 8.3 mm spar bore vertical','z=247 (print); whole part','Split at span y=405 mm (131+117 mm) on the spar line; wall 0.8-1.0; two 124 mm halves also give 126 mm Z margin','CAD 2 h per panel type; +1 job per panel; 15 min hands-on')
ISS['W2L_wing_outboard']=w2; ISS['W2R_wing_outboard']=w2
out=[]
for r in tab:
    n=r['part']; d=json.load(open(f'out/{n}.json')); w=json.load(open(f'out/{n}_walls.json'))
    iss=ISS.get(n)
    if n in SUP: iss=I('Superseded','Replaced by v3 files today (H1a/H1b v3, H2 v3, lid ver2); reviewed as-is: ' + {'H1_bow_edf_camera':'cracks at channel kisses, open deck ~12 mm, 2612 mm² past 45 deg, 18 bridge events, wall 0.57 mm at 5th percentile','H2_battery_avionics_bay':'hatch ceiling 217 mm² flat at z=209, strips 71x2 mm at z=15, 3 islands (2.5 mm²), wall touch 0.13 mm at z=207','LID_battery_hatch':'curved lid prints over air: 7700 mm² of flat ceiling in 7 mm height'}[n],'see other worker','n/a - being fixed by another worker','n/a')
    if iss is None: iss=I('OK','none significant','','','')
    rr=d.get('first_layer_rect'); slender=round(d['height']/rr[0],1) if rr and rr[0]>0 else ''
    mb=sorted([b for b in d['max_bridge'] if b['area']>=20],key=lambda b:-b['short'])
    wb=mb[0] if mb else None
    bor_h=[b for b in bor.get(n,{}).get('horiz_bores',[]) if b['d']>=5]
    bf=bed.get(n,{})
    msn=ms.get(n)
    rho=0.62
    row=dict(part=n,qty=r['qty'],material=r['material'],rating=iss['rating'],print_up=r['up'],height_mm=d['height'],footprint_bbox_mm=f"{d['bbox'][0]}x{d['bbox'][1]}",bedfit_diag_footprint=f"{bf.get('footprint_long_mm','')}x{bf.get('footprint_short_mm','')}",z_margin_mm=round(250-d['height'],1),
      watertight=d['watertight'],solid_bodies=d.get('solid_bodies'),sealed_void_shells=d.get('void_shells'),open_section_layers=d['dangling_layers'],
      first_layer_mm2=d['first_layer_area_mm2'],first_layer_rect_mm=str(rr),height_over_short_side=slender,com_inside_base=d.get('com_inside_base_hull'),
      design_wall_mm=r['min_wall_mm'],wall_ray_median_mm=d.get('wall_median'),wall_ray_p05_mm=d.get('wall_p05'),surface_frac_lt_0p8=d.get('wall_lt08_frac'),surface_frac_lt_1p0=d.get('wall_lt10_frac'),
      min_wall_geom_mm=w['min_wall_geom'],near_zero_wall_layers=sum(1 for l in w['layers'] if l['minwall'] is not None and l['minwall']<0.12),wall_cross_layers=w['cross_layers'],
      overhang_gt45_mm2=d['oh_area_gt45_mm2'],overhang_gt60_mm2=d['oh_area_gt60_mm2'],flat_ceiling_mm2=d['flat_ceiling_area_mm2'],
      worst_bridge_short_mm=wb['short'] if wb else 0,worst_bridge_long_mm=wb['long'] if wb else 0,worst_bridge_z=wb['z'] if wb else '',
      midair_islands=d['n_mid_air'],largest_island_mm2=max([b['area'] for b in d['mid_air_islands']],default=0),horiz_bores_ge5mm=';'.join(f"d{b['d']}x{b['len']}" for b in bor_h),
      split_cut_z_mm=';'.join(map(str,sp[n]['cuts_z'])) if n in sp and iss['rating'] in('Must','Should') else '',
      mass_now_g=r['mass_g_062'],
      add_g_wall0p8=round(msn['add_0.8_cm3']*rho,1) if msn else '',add_g_wall1p0=round(msn['add_1.0_cm3']*rho,1) if msn else '',add_g_wall1p2=round(msn['add_1.2_cm3']*rho,1) if msn else '',
      hyper_fit_g_now=round(float(r['volume_cm3'])*1.24,0) if r['material']=='LW-PLA' else '',hyper_fit_g_wall1p2=round((float(r['volume_cm3'])+msn['add_1.2_cm3'])*1.24,0) if msn else '',
      problem=iss['problem'],location=iss['location'],fix=iss['fix'],effort=iss['effort'])
    out.append(row)
# reference rows
REFN={'REF_H1a_v3':'H1a_v3 (reference, other worker)','REF_H1b_v3':'H1b_v3 (reference, other worker)','REF_H2_v3':'H2_v3 (reference, other worker)','REF_LID_ver2':'LID_battery_hatch_ver2 (reference, other worker)'}
REFI={'REF_H1a_v3':('Note','Cap bridges 18x15 mm at z=79 (210 mm² flat); wall touch 0.01 mm at z=6-7 near x=30,y=6; 5th percentile wall 0.82 mm; overhang 391 mm²','Chevron/45 deg roof on the cap; fuse the touching boss'),
'REF_H1b_v3':('Note','Big roof 77x36 mm (223 mm² bridge, 400 mm² flat) at z=153; 6 open section segments at z=152 and wall 0.0 at z=153-154; wall touch at z=45 and z=97; 11 islands (9 mm² pairs at z=44 and z=86, x=-56..-63, y=+/-19); 3730 mm² past 45 deg; 32 mm EDF bores','Give the roof a 45 deg profile or split above it; fuse the touches; check channel pairs'),
'REF_H2_v3':('Note','File is only 12.5 mm tall and 10.5 cm³ (H2 ver2 was 216 mm, 83.8 cm³) with 0.6 mm² on the bed: looks like a partial export; flipped it would have 2134 mm² on the bed','Re-export the full H2 v3 and re-check'),
'REF_LID_ver2':('Note','Outer-down curved lid still has 6700 mm² of flat ceilings and 9500 mm² past 45 deg in 7.5 mm height; first layers z=1-4 bridge 1500-2650 mm² areas (81-150 mm long, 51-65 mm short)','Print with tree support touching buildplate, or flatten the lid outer face, or print inner-face-down with a flat gasket land')}
for n,(rt,pb,fx) in REFI.items():
    d=json.load(open(f'out/{n}.json')); w=json.load(open(f'out/{n}_walls.json'))
    out.append(dict(part=REFN[n],qty=1,material='LW-PLA (v3 reference)',rating=rt,print_up='as exported',height_mm=d['height'],footprint_bbox_mm=f"{d['bbox'][0]}x{d['bbox'][1]}",watertight=d['watertight'],solid_bodies=d.get('solid_bodies'),open_section_layers=d['dangling_layers'],first_layer_mm2=d['first_layer_area_mm2'],wall_ray_median_mm=d.get('wall_median'),wall_ray_p05_mm=d.get('wall_p05'),min_wall_geom_mm=w['min_wall_geom'],near_zero_wall_layers=sum(1 for l in w['layers'] if l['minwall'] is not None and l['minwall']<0.12),overhang_gt45_mm2=d['oh_area_gt45_mm2'],flat_ceiling_mm2=d['flat_ceiling_area_mm2'],midair_islands=d['n_mid_air'],problem=pb,fix=fx,effort='other worker'))
keys=[]
for r in out:
    for k in r:
        if k not in keys: keys.append(k)
with open(ROOT+'/reports/dfam_review_2026-12-05_summary.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=keys); wr.writeheader(); [wr.writerow(r) for r in out]
from collections import Counter
print(Counter(r['rating'] for r in out))
json.dump(out,open('out/_summary_rows.json','w'),default=str)
