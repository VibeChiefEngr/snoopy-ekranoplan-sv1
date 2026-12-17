#!/bin/bash
# final v6.5 geometry: W1 back to iteration 1 (aft 40 mm skin only), then roll-up, STLs, assemblies
cd <repo>/cad/snoopy_1to40_printed/hardware_integration
S=$HOME/agent-data/workflows/vendor-step-assembly/scripts; ALLOW="$(tr '\n' ' ' < allow_link.txt)"
nice -n 15 ./uvpy python v65/make_v65_fixes.py W1 > v65/log_W1_final.txt 2>&1 && echo W1_DONE
for p in 7x5 6x4; do python3 src/mass_rollup_v65.py hull=lw prop=$p cots=1; done > v65/log_mass_final.txt
nice -n 15 ./uvpy python src/export_v65_stl.py > v65/log_stl_final.txt 2>&1 && echo STL_DONE
rm -rf asm_v11_v65_7x5 asm_v11_v65_6x4
nice -n 15 ./uvpy python $S/assemble.py --placements placements_v65.csv --parts-dir . --out asm_v11_v65_7x5 --clearance 1.0 $ALLOW > v65/log_asm_7x5.txt 2>&1 &
nice -n 15 ./uvpy python $S/assemble.py --placements placements_v65_6x4.csv --parts-dir . --out asm_v11_v65_6x4 --clearance 1.0 $ALLOW > v65/log_asm_6x4.txt 2>&1 &
wait; echo FINALIZE_DONE
