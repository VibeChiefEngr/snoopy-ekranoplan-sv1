import csv, json, hashlib, os
H = os.path.abspath(os.path.dirname(__file__) + '/..')
meta = json.load(open(H + '/vendor_step/modeled/standins_meta.json'))
LIC = 'own model (CC0 within project) built from public datasheet/listing dimensions; no vendor CAD used'
SRC = {
 'aeo_powerx_30mm_edf': ('2x AEO RC Power-X 30 mm EDF', 2, 'turbines-rc.com AEO RC Power-X 30 mm listing (OD 32 / ID 30, 25.8 g); length 40 ASSUMED - no drawing'),
 'aeo_powerx_30mm_edf_envelope': ('AEO 30 mm EDF keep-out envelope', 0, 'as above'),
 'himax_cr2805_contra': ('Himax CR2805-1430 contra', 1, 'Himax/Maxx Products CR2805 dimension drawings (datasheets/Himax_CR2805_*.jpg/png, dim1.jpg); mass 62.8 g ESTIMATE'),
 'apc_6x4E_disc': ('APC 6x4E / 6x4EP prop disc', 2, 'APC 6x4E spec (dia 152.4, 5.1 g); swept disc only'),
 'apc_7x5E_disc': ('APC 7x5E prop disc (Himax combo default, not placed)', 0, 'APC 7x5E spec'),
 'cnhl_black_3s1300_100c': ('CNHL Black 3S 1300 100C', 1, 'chinahobbyline.com listing: 78x35x28, 125 g, XT60'),
 'cnhl_ministar_3s1000_100c': ('CNHL MiniStar 3S 1000 100C (option)', 0, 'chinahobbyline.com listing: 62x29x28, 98 g, XT60'),
 'speedybee_bls35a_mini_v2_esc': ('SpeedyBee BLS 35A Mini Ver.2 4-in-1 ESC', 1, 'speedybee.com spec: 35x35x5.5, 20x20 M3 (3.5 holes), 7.2 g'),
 'esc_470uF_35V_cap': ('470 uF 35 V low-ESR cap', 1, 'generic 10x16 can'),
 'speedybee_f405_wing_mini': ('SpeedyBee F405 WING MINI FC', 1, 'speedybee.com spec 37x26x14 (+3 connector), 19 g; ArduPilot hardware page'),
 'hobbywing_ubec_5a': ('Hobbywing UBEC 5A', 1, 'hobbywing.com spec 50x17x10, 21 g; leads modelled to 74 mm'),
 'radiomaster_rp1_v2_rx': ('RadioMaster RP1 Ver.2 ELRS RX', 1, 'radiomaster.com spec 13x11x3, 2.2 g, 65 mm antenna'),
 'runcam_thumb_pro_4k': ('RunCam Thumb Pro 4K', 1, 'runcam.com spec 54x25.5x21, 16 g; real STEP exists only on Thingiverse thing:5433478 (blocked fetch)'),
 'emax_es08ma2_servo': ('EMAX ES08MA II servo', 4, 'emaxmodel.com spec 23x11.5x24, tabs 32.5, 12.9 g; real STEP on Thingiverse thing:6942898 / GrabCAD es08maii-servo-motor-1 (blocked / login)'),
 'emax_servo_horn_1arm15': ('EMAX 1-arm horn', 2, 'stock horn, estimated'),
 'emax_servo_horn_2arm12': ('EMAX 2-arm horn', 2, 'stock horn, estimated'),
}
rows = list(csv.DictReader(open(H + '/vendor_step/vendor_parts.csv')))
rows = [r for r in rows if r['model_status'] != 'modeled']
for k, (part, qty, src) in SRC.items():
    f = f'modeled/{k}.step'; m = meta[k]; bb = m['bbox']
    rows.append(dict(part=part, pn=k, qty=qty, source_url=src, license_note=LIC, file=f,
                     sha256=hashlib.sha256(open(H + '/vendor_step/' + f, 'rb').read()).hexdigest(),
                     bbox_mm='x'.join(str(round(v, 2)) for v in bb), solids='', volume_mm3=m['volume_mm3'], unit_mass_g=m['mass_g'],
                     model_status='modeled', note=m.get('note', '') or 'datasheet-dimensioned stand-in'))
with open(H + '/vendor_step/vendor_parts.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows')
