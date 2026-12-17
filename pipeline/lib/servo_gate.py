#!/usr/bin/env python3
"""FAST-tier gate stage `servo_gate` for the Snoopy pipeline (ADD-ON, does not modify existing pipeline files).
Checks, per channel (aileron, flap, elevator, rudder), with the ES08MA II servo model and the hinge load H = q*S_f*c_f*(Ch_a*alpha + Ch_d*delta):
  * torque safety factor  SF = stall torque @ 4.8 V (worst supply) / hinge torque at full commanded deflection, at 16 m/s (dive/max-speed) and 13 m/s   -> gate SF >= 3
  * rate check: surface rate available at full hinge load vs the rate the manoeuvres demand (turn log pop-up peak, or [ASSUMED] 60 deg/s)           -> gate margin >= 1.5
  * achievable deflection at 16 m/s (servo stalls before full travel?)                                                                            -> gate reach >= 100 % of needed
Surface areas/spans follow work/params.json (CAD roll-up) so a CAD flap/aileron split change is picked up automatically.
Install: copy this file + servo_model.py + servo_consts.json to pipeline/lib/ (or keep here and set SERVO_GATE_DIR), add the dodo line and the gates from servo_gates.json."""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
PIPE_LIB = os.environ.get('PIPE_LIB', os.path.join(HERE, '..', '..', '..', 'pipeline', 'lib'))
sys.path.insert(0, os.path.abspath(PIPE_LIB))
from pcommon import need, stage_out, jload, P
import servo_model as SM
DEMAND_RATE_DPS = {'aileron': 60.0, 'flap': 10.0, 'elevator': 60.0, 'rudder': 60.0}          # [ASSUMED] surface rate demanded by the autopilot (logged pop-up aileron ~ 50-60 dps)
def apply_params(params):
    g = params['geometry']; mm = 1.0
    for k in ('aileron', 'flap'):
        s = g[k]; SM.SURF[k].update(span=s['span_m'], chord=s['chord_m'], area=s['area_m2'], y=(s['y_in_m'], s['y_out_m']))
    yb = os.environ.get('SERVO_GATE_YB_MM')                     # what-if: move the flap/aileron boundary (mm), e.g. 337
    if yb:
        yb = float(yb) * 1e-3; ye = g['aileron']['y_out_m']; y0 = g['flap']['y_in_m']; c = g['flap']['chord_m']
        SM.SURF['flap'].update(span=yb - y0, area=c * (yb - y0), y=(y0, yb)); SM.SURF['aileron'].update(span=ye - yb, area=c * (ye - yb), y=(yb, ye))
    SM.set_linkage(params.get('linkage'))                       # arms from params (inputs/linkage_default.json < mass json 'linkage' < overrides.json 'linkage')
    # elevator / rudder: 30 % of the movable-tail areas [CAD]
    SM.SURF['elevator']['area'] = 0.3 * g['tail']['S_m2']; SM.SURF['rudder']['area'] = 0.3 * g['fin']['S_m2']
def servo_gate():
    params = need('params'); apply_params(params); m = {}; rows = []
    for V in (13.0, 16.0):
        for kind in ('aileron', 'flap', 'elevator', 'rudder'):
            for ch in ('thin', 'dyad'):
                a = SM.achievable(kind, V, ch=ch, alpha_deg=6.0, vs=4.8)
                rows.append(dict(V=V, kind=kind, ch=ch, SF=a['SF'], torque_Nm=a['torque_full_Nm'], reach_pct=100 * a['surf_reach_deg'] / a['surf_need_deg'],
                                 rate_full_load=a['rate_full_load_dps'], rate_noload=a['rate_noload_dps']))
    for r in rows:
        if r['ch'] == 'thin':                                         # thin-airfoil Ch is the gate; Dyad Ch is reported as a cross-check
            k = f"{r['kind']}_{int(r['V'])}"; m[f'servo_SF_{k}'] = round(r['SF'], 2); m[f'servo_reach_pct_{k}'] = round(min(r['reach_pct'], 100.0), 1)
            m[f'servo_rate_margin_{k}'] = round(r['rate_full_load'] / DEMAND_RATE_DPS[r['kind']], 2)
        else: m[f"servo_SF_dyadCh_{r['kind']}_{int(r['V'])}"] = round(r['SF'], 2)
    # flaps are only deployed for take-off/landing (<= 13 m/s [ASSUMED]; retracted above): flap SF gated at 13 m/s only
    m['servo_SF_min_16'] = min(v for k, v in m.items() if k.startswith('servo_SF_') and k.endswith('_16') and 'dyad' not in k and 'flap' not in k)
    m['servo_SF_min_13'] = min(v for k, v in m.items() if k.startswith('servo_SF_') and k.endswith('_13') and 'dyad' not in k)
    m['servo_rate_margin_min_16'] = min(v for k, v in m.items() if k.startswith('servo_rate_margin_') and k.endswith('_16') and 'flap' not in k)
    worst = min((r for r in rows if r['ch'] == 'thin' and r['V'] == 16.0 and r['kind'] != 'flap'), key=lambda r: r['SF']); m['servo_worst_channel_16'] = worst['kind']
    stage_out('servo_gate', dict(rows=rows, surfaces={k: SM.SURF[k]['area'] for k in ('aileron', 'flap', 'elevator', 'rudder')}), m,
              notes=['servo = ES08MA II @ 4.8 V worst case, Ch from thin-airfoil Glauert (dyad Ch cross-check); demand rate [ASSUMED]'])
    print(json.dumps(m, indent=1))
if __name__ == '__main__': servo_gate()
