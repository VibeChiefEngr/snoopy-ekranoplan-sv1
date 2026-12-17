#!/bin/bash
set -e
cd "$(dirname "$0")/../kicad"
kicad-cli sch erc --severity-all -o erc.rpt snoopy_electrical.kicad_sch
rm -rf ../kicad_exports && mkdir -p ../kicad_exports
kicad-cli sch export pdf -o ../kicad_exports/snoopy_electrical_v6.4.pdf snoopy_electrical.kicad_sch
kicad-cli sch export svg -o ../kicad_exports/ snoopy_electrical.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o ../kicad_exports/snoopy_electrical_v6.4.net snoopy_electrical.kicad_sch
kicad-cli sch export bom -o ../kicad_exports/snoopy_electrical_v6.4_bom.csv snoopy_electrical.kicad_sch || true
cd ../kicad_exports
pdftoppm -r 250 -png snoopy_electrical_v6.4.pdf sheet
mv sheet-1.png sch_1_top.png; mv sheet-2.png sch_2_power.png; mv sheet-3.png sch_3_fc_comms.png; mv sheet-4.png sch_4_actuators.png
