"""Generate an OpenFOAM v2606 simpleFoam case for Snoopy (half model, moving ground).
usage: make_case.py NAME HC|free ALPHA_DEG [coarse|medium] [NPROC] [NITER]"""
import os, sys, json, math, shutil
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, '..')
GP = json.load(open(f'{B}/geom/geom_params.json'))
MAC = GP['MAC']; XMLE = GP['X_MAC_LE']; SREF = GP['S_REF']
PIV = np.array([XMLE + 0.25 * MAC, 0.0, 0.0])      # flat-bottom MAC quarter-chord (height reference, VLM/SU2 convention)
REF = np.array([XMLE + 0.45 * MAC, 0.0, 0.0])      # moment reference: 45 % MAC (CG station) on the flat-bottom plane
U = 10.0; NU = 1.5e-5; RHO = 1.225
SURF = dict(wing=(4, 5), tailplane=(4, 5), floats=(4, 4), hull=(3, 4), fin_pylon=(3, 4))

def xform(p_mm, alpha, z0):
    a = math.radians(alpha); c, s = math.cos(a), math.sin(a)
    d = p_mm - PIV; x = d[..., 0] * c + d[..., 2] * s; z = -d[..., 0] * s + d[..., 2] * c
    out = np.stack([x + PIV[0], d[..., 1], z], axis=-1) * 1e-3; out[..., 2] += z0; return out

HDR = lambda cls, obj, loc='': f"""FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    {('location \"' + loc + '\";') if loc else ''}\n    object {obj};\n}}\n"""

def main():
    name, hcs, alpha = sys.argv[1], sys.argv[2], float(sys.argv[3])
    res = sys.argv[4] if len(sys.argv) > 4 else 'medium'; nproc = int(sys.argv[5]) if len(sys.argv) > 5 else 7
    niter = int(sys.argv[6]) if len(sys.argv) > 6 else 1500
    free = hcs == 'free'; hc = None if free else float(hcs)
    dl = -1 if res == 'coarse' else 0
    C = f'{B}/cases/{name}'; shutil.rmtree(C, ignore_errors=True)
    for d in ('0.orig', 'constant/triSurface', 'system'): os.makedirs(f'{C}/{d}')
    z0 = 0.0 if free else hc * MAC * 1e-3
    zlo, zhi = (-1.52, 1.52) if free else (0.0, 1.52)
    for n in SURF:
        m = trimesh.load(f'{B}/geom/{n}.stl'); m.vertices = xform(m.vertices, alpha, z0); m.export(f'{C}/constant/triSurface/{n}.stl')
    ref = xform(REF, alpha, z0); piv = xform(PIV, alpha, z0)
    allv = np.vstack([trimesh.load(f'{C}/constant/triSurface/{n}.stl').vertices for n in SURF])
    lo, hi = allv.min(0), allv.max(0)
    gmin = None if free else float(lo[2])
    D0 = 0.04
    x0, x1 = -2.0, 5.6; nx, ny, nz = int(round((x1 - x0) / D0)), 38, int(round((zhi - zlo) / D0))
    W = lambda f, s: open(f'{C}/{f}', 'w').write(s)
    W('system/blockMeshDict', HDR('dictionary', 'blockMeshDict') + f"""
scale 1;
vertices ( ({x0} 0 {zlo}) ({x1} 0 {zlo}) ({x1} 1.52 {zlo}) ({x0} 1.52 {zlo}) ({x0} 0 {zhi}) ({x1} 0 {zhi}) ({x1} 1.52 {zhi}) ({x0} 1.52 {zhi}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
boundary (
 inlet {{ type patch; faces ((0 4 7 3)); }}
 outlet {{ type patch; faces ((1 2 6 5)); }}
 ground {{ type {'patch' if free else 'wall'}; faces ((0 3 2 1)); }}
 top {{ type patch; faces ((4 5 6 7)); }}
 side {{ type patch; faces ((3 7 6 2)); }}
 symmetry {{ type symmetry; faces ((0 1 5 4)); }}
);
""")
    W('system/surfaceFeatureExtractDict', HDR('dictionary', 'surfaceFeatureExtractDict') + ''.join(
        f"{n}.stl {{ extractionMethod extractFromSurface; includedAngle 150; subsetFeatures {{ nonManifoldEdges no; openEdges yes; }} writeObj no; }}\n" for n in SURF))
    L = lambda a: max(0, a + dl)
    zc = lo[2] - 0.0
    # refinement boxes (m): far wake L2, near body L3, gap under the wing/floats L4 (ground cases)
    te = lambda xmm: xform(np.array([xmm, 0, 0]), alpha, z0)[0]
    zb = zlo if not free else lo[2] - 0.45
    boxes = [('far', (lo[0] - 0.5, 0, zb), (hi[0] + 2.0, hi[1] + 0.35, hi[2] + 0.35), 1),
             ('wake', (te(760.0), 0, (zlo if not free else lo[2] - 0.05)), (te(760.0) + 0.40, 0.56, piv[2] + 0.09), 3),
             ('twake', (te(1500.0), 0, hi[2] - 0.10), (te(1500.0) + 0.25, 0.40, hi[2] + 0.03), 3)]
    if not free:
        boxes.append(('gap', (te(440.0), 0, 0), (te(800.0), 0.54, min(piv[2], 0.06)), 4))
    geo = ''.join(f" {n} {{ type triSurfaceMesh; file \"{n}.stl\"; }}\n" for n in SURF)
    geo += ''.join(f" {b[0]} {{ type searchableBox; min ({b[1][0]:.4f} {b[1][1]:.4f} {b[1][2]:.4f}); max ({b[2][0]:.4f} {b[2][1]:.4f} {b[2][2]:.4f}); }}\n" for b in boxes)
    feats = ''.join(f"  {{ file \"{n}.eMesh\"; level {L(SURF[n][1])}; }}\n" for n in SURF)
    surfs = ''.join(f"  {n} {{ level ({L(SURF[n][0])} {L(SURF[n][1])}); patchInfo {{ type wall; }} }}\n" for n in SURF)
    regs = ''.join(f"  {b[0]} {{ mode inside; levels ((1e15 {L(b[3])})); }}\n" for b in boxes)
    regs += ''.join(f"  {n} {{ mode distance; levels ((0.05 {L(3)}) (0.16 {L(2)})); }}\n" for n in SURF)
    W('system/snappyHexMeshDict', HDR('dictionary', 'snappyHexMeshDict') + f"""
castellatedMesh true; snap true; addLayers false;
geometry {{
{geo}}};
castellatedMeshControls {{
 maxLocalCells 2000000; maxGlobalCells 12000000; minRefinementCells 10; maxLoadUnbalance 0.10; nCellsBetweenLevels 3;
 features (
{feats} );
 refinementSurfaces {{
{surfs} }};
 resolveFeatureAngle 25;
 refinementRegions {{
{regs} }};
 locationInMesh (3.513 1.017 {0.807 if not free else 0.907});
 allowFreeStandingZoneFaces true;
}};
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 50; nRelaxIter 5; nFeatureSnapIter 10; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false; }};
addLayersControls {{ relativeSizes true; layers {{ }}; expansionRatio 1.2; finalLayerThickness 0.5; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }};
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed {{ maxNonOrtho 75; }} }};
mergeTolerance 1e-6;
""")
    W('system/decomposeParDict', HDR('dictionary', 'decomposeParDict') + f"numberOfSubdomains {nproc};\nmethod scotch;\n")
    body = '(wing tailplane floats hull fin_pylon)'
    Aref = 0.5 * SREF * 1e-6; lref = MAC * 1e-3
    a = math.radians(alpha)
    def fc(nm, patches):
        return f""" fc_{nm} {{ type forceCoeffs; libs (forces); writeControl timeStep; writeInterval 1; patches {patches}; rho rhoInf; rhoInf {RHO};
   CofR ({ref[0]:.6f} {ref[1]:.6f} {ref[2]:.6f}); liftDir (0 0 1); dragDir (1 0 0); pitchAxis (0 1 0); magUInf {U}; lRef {lref:.6f}; Aref {Aref:.6f}; }}\n"""
    planes = ''.join(f"  y{int(round(yy*1000)):03d} {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 {yy} 0); normal (0 1 0); }} interpolate false; }}\n" for yy in (0.002, 0.15, 0.30, 0.45))
    W('system/controlDict', HDR('dictionary', 'controlDict') + f"""
application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime {niter}; deltaT 1;
writeControl timeStep; writeInterval {niter}; purgeWrite 1; writeFormat binary; writePrecision 8; timeFormat general; runTimeModifiable true;
functions {{
{fc('all', body)}{fc('wing', '(wing floats)')}{fc('tail', '(tailplane)')}{fc('hull', '(hull)')}{fc('finpylon', '(fin_pylon)')}
 Cp {{ type pressure; libs (fieldFunctionObjects); mode staticCoeff; rho rhoInf; rhoInf {RHO}; pInf 0; UInf ({U} 0 0); result Cp; writeControl writeTime; executeControl writeTime; }}
 yPlus {{ type yPlus; libs (fieldFunctionObjects); writeControl writeTime; executeControl writeTime; }}
 surf {{ type surfaces; libs (sampling); writeControl writeTime; executeControl writeTime; surfaceFormat vtk; fields (p Cp U); interpolationScheme cellPoint;
  surfaces {{
   body {{ type patch; patches {body}; interpolate false; }}
{planes}  }}
 }}
 res {{ type solverInfo; libs (utilityFunctionObjects); fields (U p k omega); writeResidualFields no; }}
}}
""")
    W('system/fvSchemes', HDR('dictionary', 'fvSchemes') + """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1; grad(omega) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited 0.333; }
interpolationSchemes { default linear; }
snGradSchemes { default limited 0.333; }
wallDist { method meshWave; }
""")
    W('system/fvSolution', HDR('dictionary', 'fvSolution') + """
solvers {
 p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
 Phi { solver GAMG; smoother GaussSeidel; tolerance 1e-6; relTol 0.01; }
 "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
SIMPLE { nNonOrthogonalCorrectors 0; consistent yes; residualControl { p 1e-6; U 1e-7; "(k|omega)" 1e-7; } }
potentialFlow { nNonOrthogonalCorrectors 3; }
relaxationFactors { equations { U 0.7; ".*" 0.6; } fields { p 1; } }
""")
    W('constant/transportProperties', HDR('dictionary', 'transportProperties') + f"transportModel Newtonian;\nnu {NU};\n")
    W('constant/turbulenceProperties', HDR('dictionary', 'turbulenceProperties') + "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n")
    W('constant/momentumTransport', HDR('dictionary', 'momentumTransport') + "simulationType RAS;\nRAS { model kOmegaSST; turbulence on; printCoeffs off; }\n")
    k0 = 1.5 * (U * 0.005) ** 2; om0 = k0 / (NU * 2.0)
    walls = '"(wing|tailplane|floats|hull|fin_pylon)"'
    if free:
        gU, gp, gk, gw, gn = 'slip', 'zeroGradient', 'zeroGradient', 'zeroGradient', 'zeroGradient'
        gU = 'type slip;'; gk = gw = gn = gp = 'type zeroGradient;'
        gn = 'type calculated; value uniform 0;'
    else:
        gU = f'type movingWallVelocity; value uniform ({U} 0 0);'; gU = f'type fixedValue; value uniform ({U} 0 0);'
        gp = 'type zeroGradient;'; gk = f'type kqRWallFunction; value uniform {k0};'; gw = f'type omegaWallFunction; value uniform {om0};'; gn = 'type nutkWallFunction; value uniform 0;'
    def field(nm, cls, dim, internal, inlet, outlet, wall, ground):
        return HDR(cls, nm, '0') + f"""dimensions {dim};\ninternalField uniform {internal};\nboundaryField {{
 #includeEtc "caseDicts/setConstraintTypes"
 inlet {{ {inlet} }}\n outlet {{ {outlet} }}\n ground {{ {ground} }}\n top {{ type slip; }}\n side {{ type slip; }}\n symmetry {{ type symmetry; }}\n {walls} {{ {wall} }}
}}\n"""
    W('0.orig/U', field('U', 'volVectorField', '[0 1 -1 0 0 0 0]', f'({U} 0 0)', f'type fixedValue; value uniform ({U} 0 0);',
                        f'type inletOutlet; inletValue uniform (0 0 0); value uniform ({U} 0 0);', 'type noSlip;', gU))
    W('0.orig/p', field('p', 'volScalarField', '[0 2 -2 0 0 0 0]', '0', 'type zeroGradient;', 'type fixedValue; value uniform 0;', 'type zeroGradient;', gp))
    W('0.orig/k', field('k', 'volScalarField', '[0 2 -2 0 0 0 0]', k0, f'type fixedValue; value uniform {k0};', f'type inletOutlet; inletValue uniform {k0}; value uniform {k0};', f'type kqRWallFunction; value uniform {k0};', gk))
    W('0.orig/omega', field('omega', 'volScalarField', '[0 0 -1 0 0 0 0]', om0, f'type fixedValue; value uniform {om0};', f'type inletOutlet; inletValue uniform {om0}; value uniform {om0};', f'type omegaWallFunction; value uniform {om0};', gw))
    W('0.orig/nut', field('nut', 'volScalarField', '[0 2 -1 0 0 0 0]', 0, 'type calculated; value uniform 0;', 'type calculated; value uniform 0;', 'type nutUSpaldingWallFunction; value uniform 0;', gn))
    meta = dict(name=name, hc=hc, alpha=alpha, res=res, nproc=nproc, niter=niter, z_pivot_m=float(piv[2]), ref_m=ref.tolist(), Aref=Aref, lref=lref,
                min_body_z_m=gmin, te_height_m=(None if free else float(xform(np.array([XMLE + MAC, 0, 0]), alpha, z0)[2])))
    json.dump(meta, open(f'{C}/case.json', 'w'), indent=1)
    shutil.copy(f'{HERE}/run_case.sh', f'{C}/run_case.sh'); print(json.dumps(meta))

if __name__ == '__main__': main()
