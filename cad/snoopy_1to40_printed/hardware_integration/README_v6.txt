
== v6.3 COTS lock (2026-12-05 late) ==
Read reports/v6_cots_lock_report_2026-12-05.md. Master BOM: reports/master_bom_v6_2026-12-05.csv. Wire table: reports/wire_table_v6_2026-12-05.csv.
Roll-up: mass_rollup_v6.py hull=lw prop=7x5 cots=1 (trim=0 to drop the starboard-float trim ballast). Assembly: asm_v9_ark_{7x5,6x4}. Renders: renders_v6/. Prompt: analysis/dyad_prompts_merged_2026-12-05_v3.md.
Hull part H3b now has the ToF window hole (v6_parts/H3b_wing_stub_tof_v6.*); print STLs in exports_semi/stl_print/*_tof_*_v6.stl and *_wand_*_v6.stl (orientations are first guesses; wand hub STL is not watertight after cleanup).

== v6.4 (2026-12-05 night) == read reports/v6_4_report_2026-12-05.md: CNHL Ver.2.0 130C 113 g battery (shoe/tray regenerated), Pololu D24V50F5 servo BEC in H2, trim ballast kept, original RunCam Thumb kept, 3 wand joints in allow_link.txt. Roll-up tag _v64; assemblies asm_v10_v64_*; param notes reports/ardupilot_param_notes_v6.4.md; prompt analysis/dyad_prompts_merged_2026-12-05_v4.md.
