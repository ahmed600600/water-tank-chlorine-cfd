---
name: cfd-openfoam-vof-amr
description: >-
  Use this skill when configuring, running, debugging, or resuming the OpenFOAM 14
  incompressibleVoF + kOmegaSST + phaseScalarTransport + 5-field Dynamic AMR
  chlorine mixing simulation.
---

# OpenFOAM 14 `incompressibleVoF` + Dynamic AMR Simulation

## Solver & Physics Stack
- **Solver:** `foamRun -solver incompressibleVoF` (water `alpha.water`, air `alpha.air`, `sigma = 0.07`, `hRef = 5.5 m`)
- **Turbulence:** `RAS` `kOmegaSST`
- **Scalar Transport:** `phaseScalarTransport.cfg` for `chlorine.water` (`C_in = 0.4 kg/m³`, `Sc = 800`, `Sc_t = 0.7`, `writeAlphaField true` writing `alphaChlorine.water`)
- **Dynamic AMR:** `fvMeshTopoChangers::refiner` in `case/constant/dynamicMeshDict` (`refineInterval 20`, `maxCells 2000000`, `nBufferLayers 1`) refining on 5 `volScalarField`s: `alpha.water`, `chlorine.water`, `k`, `magU`, and `magGradChlorine`.

## Mandatory OpenFOAM 14 Stability Rules
1. **`correctFluxes` in `dynamicMeshDict`:** All 7 entries (`phi`, `nHatf`, `rhoPhi`, `alphaPhi.water`, `alphaPhiCorr0.water`, `alphaPhi.air`, `ghf`) MUST map to `none` to prevent `FatalError` during cell unrefinement.
2. **Global `maxRefinement`:** OpenFOAM 14 `refiner` computes `max` across all `refinementRegions`. Keep AMR `maxRefinement 1` and rely on `snappyHexMeshDict` `freeSurfaceZone` for Level-2 VoF interface resolution.
3. **Bounded `chlorine.water` Transport:** Keep `solveAlphaPhi true; p p_rgh; residualAlpha 1e-3;` in `case/system/controlDict`, `Gauss upwind` for `chlorine.water` in `case/system/fvSchemes`, `PBiCGStab` + `DILU` with `tolerance 1e-10; minIter 1; maxIter 200;` in `case/system/fvSolution`, and `boundChlorine` (`min 0`) in `case/constant/fvConstraints`.
4. **Courant Controls:** Keep `maxCo 6.0; maxAlphaCo 1.0;` with `stopAtMinDeltaT` (`minDeltaT 0.01`). Lowering `maxCo` to `1.0` can trip `stopAtMinDeltaT` on initial jet startup.

## Running Fresh (10 s Smoke Gate or 500 s)
From `case/` with OpenFOAM 14 sourced:
```bash
rm -rf processor* postProcessing [1-9]* 0 log.*
cp -r 0.orig 0
setFields
decomposePar -force
foamDictionary system/controlDict -entry endTime -set 10   # 10 s smoke gate first
mpirun --use-hwthread-cpus -np 20 foamRun -parallel > log.foamRun 2>&1
```

## Resuming from a Preserved Checkpoint (e.g. `500 s -> 9000 s`)
Do NOT run `rm -rf processor*` or `decomposePar` when checkpoints exist:
```bash
cd case
source /opt/openfoam14/etc/bashrc
foamDictionary system/controlDict -entry startFrom -set latestTime
foamDictionary system/controlDict -entry endTime -set 9000
foamDictionary system/controlDict -entry writeInterval -set 90
mpirun --use-hwthread-cpus -np 20 foamRun -parallel > log.foamRun_9000 2>&1
reconstructPar -fields '(alpha.water chlorine.water alphaChlorine.water cellLevel U)'
```

## Verification
Check `log.foamRun` for zero `FatalError`/NaNs, `case/postProcessing/waterVolume/0/volFieldValue.dat` for `< 1%` volume drift from `~69.034 m³`, and `chlorineMax`/`chlorineMin` for boundedness within `[0, 0.4] kg/m³`.
