# CFD Project Agent Rules

This repository implements an end-to-end 3D multiphase CFD pipeline simulating chlorine mixing inside a cylindrical water storage tank:

```text
FreeCAD (CAD) -> SALOME 9.16.0 (Boundary STLs) -> OpenFOAM 14 (blockMesh + snappyHexMesh + incompressibleVoF + Dynamic AMR) -> ParaView & Matplotlib
```

## Critical Invariants

1. **Unit Convention:** FreeCAD operates internally in **millimeters** (`cad/create_tank.py` exports `tank.step` in mm and scales `tank.stl` by `0.001` to **meters**). SALOME, OpenFOAM, and ParaView operate strictly in **meters** (`[-2.00, 2.50] × [-2.00, 2.00] × [0.00, 7.00] m`).
2. **Preserve `case/0.orig/` & Checkpoints:** `case/0.orig/` is the clean ASCII initial/boundary condition template; never overwrite it with post-`setFields` runtime `case/0/` files. Never delete `case/processor*`, `case/[1-9]*`, or `case/postProcessing/` without explicit user confirmation.
3. **Never Commit Heavy Simulation Artifacts:** Keep `case/processor*`, runtime `case/0/` and time directories, `case/constant/polyMesh/`, `case/postProcessing/`, `case/log.*`, `mesh/tank.unv`, and `post/post.rar` ignored via `.gitignore`.
4. **OpenFOAM 14 Solver & AMR Rules:**
   - Solver is `incompressibleVoF` with `kOmegaSST` RAS turbulence and `phaseScalarTransport` (`chlorine.water`).
   - `constant/dynamicMeshDict` (`topoChanger` `refiner`) MUST keep `(phi none) (nHatf none) (rhoPhi none) (alphaPhi.water none) (alphaPhiCorr0.water none) (alphaPhi.air none) (ghf none)` in `correctFluxes` to avoid `FatalError` during unrefinement.
   - `maxRefinement` in OpenFOAM 14 `refiner` is global (`max` across all `refinementRegions`); keep dynamic AMR at `maxRefinement 1` and static Level-2 refinement (`freeSurfaceZone`) in `case/system/snappyHexMeshDict`.
   - Keep `solveAlphaPhi true; p p_rgh; residualAlpha 1e-3;` in `case/system/controlDict`, `Gauss upwind` for `chlorine.water` convection in `case/system/fvSchemes`, `minIter 1` + `tolerance 1e-10` in `case/system/fvSolution`, and `boundChlorine` in `case/constant/fvConstraints`.
   - Keep `maxBoundarySkewness 4;` in `case/system/meshQualityDict` for clean snapping and 4-layer extrusion.

## Workspace Skills (`.agents/skills/`)

Load the relevant skill when working on a specific stage:

- `cfd-cad-freecad`: Headless FreeCAD CAD generation, mm-to-m STL scaling, and `freecad` MCP usage.
- `cfd-mesh-salome-snappy`: SALOME named boundary STL extraction, OpenFOAM 14 `blockMesh` + `snappyHexMesh` layering, and `salome` MCP usage.
- `cfd-openfoam-vof-amr`: OpenFOAM 14 `incompressibleVoF`, `phaseScalarTransport`, 5-field Dynamic AMR, 10 s smoke gate, parallel runs, checkpoint continuation, and `openfoam` MCP usage.
- `cfd-post-paraview`: Offscreen `pvpython` 3D rendering, color-range locking, Matplotlib breakthrough/volume plots, and `paraview` MCP usage.
- `cfd-mcp-setup`: Installing the 4 pinned MCP servers (`tools/install_mcps.sh`), applying patches, and verifying the environment (`tools/check_env.sh`).
