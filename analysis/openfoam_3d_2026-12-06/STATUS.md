2026-12-05 22:55 EST started: case setup on box; FEA re-run status on mini being polled
2026-12-05 23:07 EST OML built (hull + fin/pylon voxelised from v6.4 parts, wing/floats/tailplane lofted; all watertight); coarse test mesh started on mini (3 cores)
2026-12-05 23:28 EST meshing test OK: medium mesh 2.2 M cells in 2.4 min (7 ranks), coarse 1.0 M; 7 ranks ~20% faster than 4. Queue started on mini (waits for 5 min with no ccx/gmsh/Foam, then 9 cases in priority order)
2026-12-05 23:34 EST no FEA on the mini for 5 min -> solver queue started (case 1/9: h/c 0.2, alpha 1.5)
2026-12-05 23:43 EST FEA re-run started after the queue; guard script now pauses OpenFOAM (SIGSTOP) while ccx/gmsh run and resumes 5 min after they stop
2026-12-06 00:26 EST check: case 1 in progress; FEA running again so OpenFOAM paused by guard
2026-12-06 00:26 EST case 1 forces flat from ~450 it (CL 0.586 +-0.3%) -> endTime cut to 900 for all cases
2026-12-06 07:26 EST queue finished on mini (all 9 cases done 05:38 EST); guard stopped; pulling results
