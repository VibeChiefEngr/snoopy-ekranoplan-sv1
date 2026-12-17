# pipeline/inputs

* `overrides.json` – what-if overrides applied by the roll-up stage (a tracked input: committing a change here reruns the chain).
  Example (move the battery 10 mm aft, add 5 g at the tail, change the CG target):
  ```json
  {"items": [{"match": "CNHL", "dx_mm": 10}],
   "extra_items": [{"item": "tail weight", "mass_g": 5, "x_mm": 1100, "y_mm": 0, "z_mm": 100}],
   "target_cg_pct_mac": 46.0}
  ```
  `items[].match` is a case-insensitive substring of the mass-CSV `item` column; keys `dx_mm dy_mm dz_mm dm_g` (or absolute `x_mm`, `mass_g`).
* `cad_export_stamp.json` – hash of the CAD source files at the time the item-level mass CSV was exported. If the sources change and the stamp does not, the fast tier warns "mass CSV stale: re-export CAD on a mini".
