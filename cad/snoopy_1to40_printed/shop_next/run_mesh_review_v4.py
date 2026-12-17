#!/usr/bin/env python3
"""Run tools_dfam/mesh_review.py against every H1–H5 v4 print file."""
import json, os, sys, traceback
ROOT = "<repo>/cad/snoopy_1to40_printed"
sys.path.insert(0, ROOT + "/tools_dfam")
import mesh_review as mr

exp = json.load(open(ROOT + "/shop_next/hull_h1h5_v4_export.json"))
# table aliases for pieces that aren't official part names
ALIAS = {
    "H1a_bow": "H1_bow_edf_camera",
    "H1b_edf_camera": "H1_bow_edf_camera",
    "H2_battery_avionics_bay": "H2_battery_avionics_bay",
    "H3a_wing_stub": "H3_wing_stub_spar",
    "H3b_wing_stub": "H3_wing_stub_spar",
    "H4a_servo_bay": "H4_wing_servo_bay",
    "H4b_aft": "H4_wing_servo_bay",
    "H5a_fin_socket": "H5_aft_fin_socket",
    "H5b_tailcone": "H5_aft_fin_socket",
    "LID_battery_hatch": "LID_battery_hatch",
    "LID_servo_hatch": "LID_servo_hatch",
}
for name, rec in exp.items():
    mr.PRE[name] = rec["stl"]

# patch orient/table lookup
_orig_main = mr.main

def main(name):
    # inject a table alias by temporarily copying the official row
    T = mr.load_table()
    alias = ALIAS[name]
    if name not in T:
        T[name] = dict(T[alias])
        # monkeypatch load_table
        mr.load_table = lambda: T
    _orig_main(name)

# allow running one or all
names = sys.argv[1:] or list(exp.keys())
for n in names:
    try:
        main(n)
    except Exception as e:
        print("FAIL", n, type(e).__name__, e)
        traceback.print_exc()
        json.dump({"part": n, "error": str(e)}, open(ROOT + f"/tools_dfam/out/{n}.json", "w"))
