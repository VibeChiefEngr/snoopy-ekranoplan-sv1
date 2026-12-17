#!/usr/bin/env python3
"""STAGE a (FAST): CAD roll-up -> work/params.json, the single source of truth every other stage reads.
Inputs : item-level v6.6 mass CSV (exported from the CAD build), CAD geometry module geom40.py (imported, not copied), overrides.json, pipeline.json.
Outputs: mass / CG / point-mass inertia (with nose ballast sized to the target %MAC), wing/tail/fin/float geometry, control-surface areas, geometry hash."""
import os, sys, csv, json, math, hashlib, re, importlib
sys.path.insert(0, os.path.dirname(__file__))
from pcommon import *
import numpy as np

def load_items(path):
    items = []
    for r in csv.DictReader(open(path)):
        if r['item'].startswith('TOTAL') or not r['mass_g']: continue
        items.append(dict(item=r['item'], group=r['group'], mass_g=float(r['mass_g']), x_mm=float(r['x_mm']), y_mm=float(r['y_mm'] or 0), z_mm=float(r['z_mm']), source=r['source']))
    return items

def apply_overrides(items, ov):
    log = []
    for o in ov.get('items', []):
        hit = [it for it in items if o['match'].lower() in it['item'].lower()]
        if not hit: raise SystemExit(f"override match '{o['match']}' hit no mass item")
        for it in hit:
            for k, kk in (('dx_mm', 'x_mm'), ('dy_mm', 'y_mm'), ('dz_mm', 'z_mm'), ('dm_g', 'mass_g')):
                if k in o: it[kk] += o[k]
            for k in ('x_mm', 'y_mm', 'z_mm', 'mass_g'):
                if k in o: it[k] = o[k]
            log.append(f"override on '{it['item'][:50]}': " + ', '.join(f'{k}={v}' for k, v in o.items() if k != 'match'))
    for e in ov.get('extra_items', []):
        items.append(dict(group='override', source='overrides.json', **{k: e[k] for k in ('item', 'mass_g', 'x_mm', 'y_mm', 'z_mm')})); log.append(f"extra item '{e['item']}' {e['mass_g']} g @ x {e['x_mm']}")
    return log

def cg_inertia(items):
    m = np.array([i['mass_g'] for i in items]) / 1e3; p = np.array([[i['x_mm'], i['y_mm'], i['z_mm']] for i in items]) / 1e3
    M = m.sum(); c = (m[:, None] * p).sum(0) / M; r = p - c
    Ixx = (m * (r[:, 1] ** 2 + r[:, 2] ** 2)).sum(); Iyy = (m * (r[:, 0] ** 2 + r[:, 2] ** 2)).sum(); Izz = (m * (r[:, 0] ** 2 + r[:, 1] ** 2)).sum(); Ixz = (m * r[:, 0] * r[:, 2]).sum()
    return M, c, dict(Ixx=Ixx, Iyy=Iyy, Izz=Izz, Ixz=Ixz)

def geometry():
    """Import the CAD geometry module (the same file the CAD build uses) and extract the aero-relevant dimensions [CAD]."""
    gd = P(CFG['paths']['cad_geom_dir']); sys.path.insert(0, gd)
    g = importlib.import_module('geom40')
    semi, cr, ct, te = g.SEMI / 1e3, g.CR / 1e3, g.CT / 1e3, g.TE_CHORD / 1e3
    chord = lambda y: cr + (ct - cr) * abs(y) / semi
    S = 2 * 0.5 * (cr + ct) * semi
    span_f = (g.FLAP_Y[1] - g.FLAP_Y[0]) / 1e3; span_a = (g.AIL_Y[1] - g.AIL_Y[0]) / 1e3
    T = g.TAIL; tb, tcr, tct = T['b'] / 1e3, T['cr'] / 1e3, T['ct'] / 1e3
    tS = tb * (tcr + tct) / 2; tmac = 2 / 3 * (tcr + tct - tcr * tct / (tcr + tct)); ty = tb / 6 * (tcr + 2 * tct) / (tcr + tct)
    tx_ac = T['x_le'] / 1e3 + math.tan(math.radians(T['sweep'])) * ty + 0.25 * tmac
    F = g.FIN; fS = F['h'] / 1e3 * (F['c_root'] + F['c_top']) / 2e3; fx_ac = (F['x_le_root'] + F['x_le_top']) / 2e3 + 0.25 * (F['c_root'] + F['c_top']) / 2e3
    geo = dict(
        wing=dict(span_m=2 * semi, semi_m=semi, c_root_m=cr, c_tip_m=ct, S_m2=S, MAC_m=g.MAC / 1e3, AR=(2 * semi) ** 2 / S, x_mac_le_m=g.X_MAC_LE / 1e3, x_wle_root_m=g.X_WLE / 1e3,
                  le_sweep_deg=math.degrees(math.atan(g.TAN_LE)), te_chord_m=te),
        flap=dict(y_in_m=g.FLAP_Y[0] / 1e3, y_out_m=g.FLAP_Y[1] / 1e3, span_m=span_f, chord_m=te, area_m2=span_f * te, qty=2),
        aileron=dict(y_in_m=g.AIL_Y[0] / 1e3, y_out_m=g.AIL_Y[1] / 1e3, span_m=span_a, chord_m=te, area_m2=span_a * te, qty=2),
        tail=dict(b_m=tb, c_root_m=tcr, c_tip_m=tct, S_m2=tS, MAC_m=tmac, AR=tb ** 2 / tS, x_ac_m=tx_ac, z_m=T['z'] / 1e3, incidence_deg=g.TAIL_INC, sweep_deg=T['sweep']),
        fin=dict(S_m2=fS, h_m=F['h'] / 1e3, x_ac_m=fx_ac, z_top_m=F['z_top'] / 1e3),
        floats=dict(x0_m=g.FLT['x0'] / 1e3, x1_m=g.FLT['x1'] / 1e3, zb_m=g.FLT['zb'] / 1e3, zt_m=g.FLT['zt'] / 1e3, w_m=g.FLT['w'] / 1e3),
        nacelle_axis_z_m=g.NAC['axis_z'] / 1e3, scale=g.SCALE, wing_variant=g.WING)
    # float lateral position: from the physics model contact points [SIM] (CAD value is not exposed as a constant in geom40)
    mt = re.search(r"'float_R_aft':\s*\(([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)\)", open(P(CFG['paths']['physics_model'])).read())
    geo['floats']['y_m'] = float(mt.group(2)) if mt else 0.534
    keyed = json.dumps(dict(w=geo['wing'], f=geo['flap'], a=geo['aileron'], t=geo['tail'], n=geo['fin']), sort_keys=True)
    geo['aero_geometry_hash'] = hashlib.sha256(keyed.encode()).hexdigest()[:12]
    return geo

def main():
    ov = jload(os.path.join(PIPE, 'inputs', 'overrides.json'), {}) or {}
    items = load_items(P(CFG['paths']['mass_csv'])); olog = apply_overrides(items, ov)
    geo = geometry(); w = geo['wing']
    split = os.environ.get('SNOOPY_SPLIT') or ov.get('split') or 'S274'          # flap/aileron split: S274 = as-built CAD (default); S310 / S337 / S370 / S400 = what-if boundary in mm (CAD itself is NOT changed)
    SPL_MM = {'S274': None, 'S310': 310.0, 'S337': 337.0, 'S370': 370.0, 'S400': 400.0}
    if split not in SPL_MM: raise SystemExit(f'unknown split {split!r}; choose {list(SPL_MM)}')
    if SPL_MM[split]:          # hash for the OpenFOAM staleness check was computed from the as-built geometry (flap/aileron boundary does not change the neutral-surface CFD)
        yb = SPL_MM[split] / 1e3; f_, a_ = geo['flap'], geo['aileron']; te = f_['chord_m']
        f_.update(y_out_m=yb, span_m=yb - f_['y_in_m'], area_m2=(yb - f_['y_in_m']) * te); a_.update(y_in_m=yb, span_m=a_['y_out_m'] - yb, area_m2=(a_['y_out_m'] - yb) * te)
    ov_eff = {k: v for k, v in ov.items() if k not in ('split', 'linkage', 'aero_what_if')}          # mass-affecting overrides only
    link = {k: dict(v) for k, v in (jload(os.path.join(PIPE, 'inputs', 'linkage_default.json'), {}) or {}).items() if isinstance(v, dict)}
    mj = jload(P(CFG['paths']['mass_json_ref']), {}) or {}
    def _norm(v):       # accept {'arm_mm','horn_mm'} (v6.7 inputs/linkage.json) and {'arm_servo_m','arm_horn_m'}
        o = {a: b for a, b in v.items() if not a.startswith('_')}
        if 'arm_mm' in o: o['arm_servo_m'] = float(o.pop('arm_mm')) * 1e-3
        if 'horn_mm' in o: o['arm_horn_m'] = float(o.pop('horn_mm')) * 1e-3
        return o
    for src_, blk in (('inputs/linkage.json', jload(os.path.join(PIPE, 'inputs', 'linkage.json'), None)),
                      ('mass json', mj.get('linkage') or (mj.get('v67') or {}).get('linkage') if isinstance(mj, dict) else None), ('overrides.json', ov.get('linkage'))):
        for k, v in (blk or {}).items():
            if isinstance(v, dict): link.setdefault(k, {}).update(_norm(v)); link[k]['_from'] = src_
    laterals = jload(os.path.join(PIPE, 'inputs', 'laterals_cfd.json'), None) or None   # OpenFOAM sideslip laterals of record (Cn_b, Cl_b, CY_b); VLM kept as *_vlm
    if laterals:
        laterals = {k: v for k, v in laterals.items() if not str(k).startswith('_')}
    base_M, base_c, _ = cg_inertia(items)
    tgt = ov.get('target_cg_pct_mac', CFG['rollup']['target_cg_pct_mac']); xb = ov.get('ballast_x_mm', CFG['rollup']['ballast_x_mm'])
    x_t = (w['x_mac_le_m'] + tgt / 100 * w['MAC_m']) * 1e3                    # target CG station [mm]
    # nose ballast mass so that the CG lands on target: (M*xc + mb*xb) = (M+mb)*x_t
    Mg = base_M * 1e3; xc = base_c[0] * 1e3
    mb = max(0.0, Mg * (x_t - xc) / (xb - x_t)) if xb < x_t else 0.0
    ballast_ok = (xc > x_t)   # CG aft of target -> ballast forward helps; if CG already forward of target, no ballast (and CG stays forward)
    if mb > 0: items.append(dict(item='NOSE BALLAST (pipeline sized to target %MAC)', group='ballast', mass_g=mb, x_mm=xb, y_mm=0.0, z_mm=68.8, source='pipeline rollup'))
    M, c, I = cg_inertia(items)
    pct = (c[0] - w['x_mac_le_m']) / w['MAC_m'] * 100
    ref = jload(P(CFG['paths']['mass_json_ref']), {}).get('at45', {})
    refI = ref.get('inertia_point_mass_kgm2', {})
    metrics = dict(mass_kg=round(M, 4), cg_x_mm=round(c[0] * 1e3, 2), cg_y_mm=round(c[1] * 1e3, 2), cg_z_mm=round(c[2] * 1e3, 2), cg_pct_mac=round(pct, 2),
                   ballast_g=round(mb, 1), mass_no_ballast_g=round(Mg, 1), cg_no_ballast_pct_mac=round((xc / 1e3 - w['x_mac_le_m']) / w['MAC_m'] * 100, 2),
                   Ixx=round(I['Ixx'], 4), Iyy=round(I['Iyy'], 4), Izz=round(I['Izz'], 4), Ixz=round(I['Ixz'], 4),
                   flap_span_mm=round(geo['flap']['span_m'] * 1e3, 1), aileron_span_mm=round(geo['aileron']['span_m'] * 1e3, 1),
                   wing_S_m2=round(w['S_m2'], 5), MAC_mm=round(w['MAC_m'] * 1e3, 2), tail_S_m2=round(geo['tail']['S_m2'], 5), fin_S_m2=round(geo['fin']['S_m2'], 5), aero_geometry_hash=geo['aero_geometry_hash'], split=split)
    # consistency vs the stored CAD roll-up (at 45 % MAC); informational, tolerance in gates
    if ref and not ov_eff:
        metrics['d_mass_vs_cad_json_g'] = round((M - ref['mass_kg']) * 1e3, 2); metrics['d_cg_x_vs_cad_json_mm'] = round(c[0] * 1e3 - ref['cg_x_m'] * 1e3, 2)
        metrics['d_Iyy_vs_cad_json_pct'] = round((I['Iyy'] / refI['Iyy'] - 1) * 100, 2)
    # stale-export check: CAD sources changed after the item CSV was exported?
    stamp = jload(P(CFG['paths']['cad_export_stamp']), {})
    cur = {p: sha256(P(p)) for p in CFG['paths']['cad_sources'] if os.path.exists(P(p))}
    stale = [p for p, h in cur.items() if stamp.get('sources', {}).get(p) not in (None, h)]
    metrics['mass_csv_stale'] = bool(stale)
    notes = olog + ([f'CAD source changed since the mass CSV was exported: {stale}. Re-export CAD + mass CSV on a mini (heavy tier: cad_rebuild) before trusting mass/CG.'] if stale else [])
    stage_out('params', dict(mass_kg=M, cg=dict(x_m=c[0], y_m=c[1], z_m=c[2], pct_mac=pct), inertia=I, ballast=dict(mass_g=mb, x_mm=xb, target_pct_mac=tgt), geometry=geo,
                             target_cg_pct_mac=tgt, overrides=ov, linkage=link, laterals_cfd=laterals, split=dict(name=split, boundary_mm=SPL_MM[split] or round(geo['flap']['y_out_m'] * 1e3, 2), as_built=(split == 'S274'), note='what-if: surface geometry and areas follow the split; mass/CG unchanged (CAD not modified)' if split != 'S274' else 'as-built CAD'), n_items=len(items), items=items,
                             inputs=dict(mass_csv_sha=sha256(P(CFG['paths']['mass_csv'])), overrides_sha=sha256(os.path.join(PIPE, 'inputs', 'overrides.json')), cad_sources=cur)),
              metrics, notes=notes)
    print(json.dumps(metrics, indent=1))
if __name__ == '__main__': main()
