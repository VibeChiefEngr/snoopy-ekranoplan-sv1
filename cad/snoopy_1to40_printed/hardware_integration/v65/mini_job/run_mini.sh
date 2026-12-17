#!/bin/bash
# runs on the compute node in ~/snoopy/v65_cad : STLs then the two clash assemblies, one at a time, 4 threads, nice 10
cd ~/snoopy/v65_cad/hardware_integration; export PATH=$HOME/.local/bin:$PATH OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
UV="uv run -q --python 3.12 --with cadquery --with numpy --with shapely --with scipy --with trimesh --with matplotlib"
nice -n 10 $UV python ../mini_export_stl.py > log_stl.txt 2>&1; echo "STL exit $?"
ALLOW="$(tr '\n' ' ' < allow_link.txt)"
for c in "placements_v65.csv 7x5" "placements_v65_6x4.csv 6x4"; do set -- $c; rm -rf asm_v11_v65_$2
  nice -n 10 $UV python ../scripts/assemble.py --placements $1 --parts-dir . --out asm_v11_v65_$2 --clearance 1.0 $ALLOW > log_asm_$2.txt 2>&1; echo "asm $2 exit $?"; done
echo MINI_JOB_DONE
