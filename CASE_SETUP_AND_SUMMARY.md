# Cylindrical Water Tank Chlorine Mixing CFD Simulation — Case Setup & Whole-Chat Summary

**Project Root:** `.` (repository root)  
**Solver Stack:** FreeCAD (CAD) → SALOME 9.16.0 (Boundary STLs) → OpenFOAM 14 (`incompressibleVoF` + `kOmegaSST` + `phaseScalarTransport` + Dynamic AMR) → ParaView 5.11.2 (`pvpython`) & Matplotlib 3.6.3  
**Current Checkpoint:** Completed verified **500 s** simulation (`case/processor0/500`–`processor19/500` preserved ready to continue to `9,000 s`)

---

## 1. Project Overview & Pipeline Architecture

This project models transient 3D multiphase mixing of chlorinated water entering a cylindrical water storage tank filled initially with clean water up to `z = 5.5 m` and air above up to `z = 7.0 m`.

### Software & Hardware Stack
- **CAD:** FreeCAD headless (`QT_QPA_PLATFORM=offscreen freecad -c`)
- **Geometry Patch Extraction:** SALOME 9.16.0 (`salome -t`)
- **CFD Solver & Meshing:** OpenFOAM 14 (`/opt/openfoam14`), `blockMesh`, `snappyHexMesh`, `setFields`, `decomposePar`, `foamRun -solver incompressibleVoF`, `reconstructPar`
- **Post-Processing:** ParaView 5.11.2 (`/usr/bin/pvpython --force-offscreen-rendering`), Matplotlib 3.6.3
- **Compute:** AMD Ryzen 9 7900X (12 physical cores / 24 SMT threads), executed on **20 MPI ranks** (`mpirun --use-hwthread-cpus -np 20`)
- **MCP Servers Installed:** `freecad-mcp`, `salome-mcp`, `openfoam-mcp`, `paraview-mcp` (registered via `tools/install_mcps.sh` in `~/.gemini/config/mcp_config.json`)

```mermaid
flowchart LR
    A["FreeCAD<br/>cad/create_tank.py"] -->|"tank.step & tank.stl"| B["SALOME 9.16.0<br/>mesh/export_patch_stls.py"]
    B -->|"inlet/outlet/top/walls.stl"| C["OpenFOAM 14<br/>blockMesh + snappyHexMesh<br/>(4 layers + Level-2 VoF)"]
    C -->|"setFields + decomposePar<br/>20 MPI ranks"| D["foamRun -solver incompressibleVoF<br/>+ kOmegaSST + phaseScalarTransport<br/>+ 5-Field Dynamic AMR"]
    D -->|"reconstructPar + postProcessing"| E["ParaView pvpython<br/>3D Video + Keyframes"]
    D -->|"surfaceFieldValue + volFieldValue"| F["Matplotlib<br/>Outlet C(t) + Volume Drift"]
```

### Directory Structure
```text
water-tank-chlorine-cfd/
├── CASE_SETUP_AND_SUMMARY.md       # This documentation file
├── implementation_plan.md          # Original architectural plan
├── run_all.sh                      # End-to-end orchestration script
├── cad/
│   ├── create_tank.py              # FreeCAD headless CAD generator
│   ├── tank.step                   # Watertight CAD (27,933 bytes)
│   └── tank.stl                    # Tessellated CAD in meters (82,984 bytes, 1,658 facets)
├── mesh/
│   ├── export_patch_stls.py        # SALOME named boundary STL exporter
│   ├── mesh_tank.py                # Legacy SALOME tet mesher (62.8k baseline)
│   └── tank.unv                    # Legacy tet UNV mesh (8,896,583 bytes)
├── case/
│   ├── case.foam                   # ParaView reader handle
│   ├── 0.orig/                     # Clean ASCII initial & boundary fields
│   ├── 0/                          # Working t=0 fields (updated by setFields)
│   ├── 5/ .. 500/                  # Reconstructed 3D snapshots (5 s interval)
│   ├── processor0/ .. processor19/ # Decomposed 20-rank directories (t=500 checkpoints preserved)
│   ├── constant/
│   │   ├── geometry/               # inlet.stl, outlet.stl, top.stl, walls.stl
│   │   ├── polyMesh/               # Active layered hex base mesh (310,409 cells)
│   │   ├── dynamicMeshDict         # Dynamic AMR (topoChanger refiner)
│   │   ├── fvConstraints           # Chlorine non-negativity bound
│   │   ├── g, hRef                 # Gravity (0 0 -9.81) & free-surface datum (5.5 m)
│   │   ├── momentumTransport       # RAS kOmegaSST
│   │   ├── phaseProperties         # Two-phase (water air), sigma = 0.07
│   │   └── physicalProperties.{water,air}
│   ├── system/
│   │   ├── blockMeshDict, snappyHexMeshDict, meshQualityDict
│   │   ├── controlDict, fvSchemes, fvSolution
│   │   ├── setFieldsDict, decomposeParDict
│   └── postProcessing/             # outletChlorine, waterVolume, chlorineMax, chlorineMin
└── post/
    ├── plot_outlet.py              # Outlet concentration & volume conservation plotter
    ├── render_video.py             # ParaView 3D offscreen animation & keyframe script
    ├── outlet_chlorine.csv         # Active 0-500 s outlet data (501 samples)
    ├── outlet_chlorine_coarse_tet.csv
    ├── outlet_chlorine_amr_nolayers.csv
    ├── outlet_chlorine_vs_time.png
    ├── water_volume_check.png
    ├── chlorine_mixing_500s.ogv    # 3D mixing animation (467,002 bytes)
    └── frame_{0000,0125,0250,0500}s.png
```

---

## 2. Geometry & CAD Specification

Generated via [create_tank.py](cad/create_tank.py):

| Geometric / Hydraulic Parameter | Value | Details |
|---|---|---|
| Tank Diameter / Radius | `D = 4.0 m`, `R = 2.0 m` | Vertical cylinder centered at `(0, 0)`, `z ∈ [0.0, 7.0] m` |
| Tank Height | `H = 7.0 m` | Total domain volume `87.9275 m³` (mesh) |
| Initial Water Height `h₀` | `5.5 m` | Initial water volume `69.034 m³` (air headspace `5.5 → 7.0 m`) |
| Inlet Pipe | `d = 0.25 m`, `z = 5.0 m`, `θ = 0°` | Horizontal radial `0.5 m` stub; cap at `(2.50, 0.00, 5.00) m` |
| Outlet Pipe | `d = 0.25 m`, `z = 1.0 m`, `θ = 140°` | Horizontal radial `0.5 m` stub; cap at `(-1.9151, 1.6070, 1.00) m` |
| CAD Bounding Box (`tank.stl`) | `[-2.0000, 2.5000] × [-1.9994, 1.9994] × [0.0000, 7.0000] m` | Verified in meters |
| Inlet / Outlet Velocity | `0.5 m/s` | `Q = 0.02454 m³/s` (`24.54 L/s`), `Re_pipe ≈ 1.25 × 10⁵`, `HRT ≈ 2816 s` |
| Inlet Chlorine Concentration | `C_in = 0.4 kg/m³` | Transported strictly inside the `water` phase (`chlorine.water`) |

---

## 3. Meshing & Dynamic AMR Setup

### 3.1 Named Boundary Patch STLs (SALOME)
[export_patch_stls.py](mesh/export_patch_stls.py) imports [tank.step](cad/tank.step) in meters and exports four ASCII STL surfaces into `case/constant/geometry/`:
- `inlet.stl` (`6,099` bytes)
- `outlet.stl` (`6,101` bytes)
- `top.stl` (`24,817` bytes)
- `walls.stl` (`123,997` bytes)

### 3.2 Base Background Grid & `snappyHexMesh`
Configured in [blockMeshDict](case/system/blockMeshDict), [snappyHexMeshDict](case/system/snappyHexMeshDict), and [meshQualityDict](case/system/meshQualityDict):
- **`blockMesh`:** Box `(-2.24, -2.24, -0.14)` to `(2.80, 2.24, 7.14)` with `(36, 32, 52)` divisions → uniform `0.14 m` hexahedra (`59,904` initial cells).
- **Surface Refinement (`castellatedMeshControls`):**
  - `walls` (`type wall`): Level `(1 1)` (`0.07 m`)
  - `top` (`type patch`): Level `(1 1)` (`0.07 m`)
  - `inlet` (`type patch`): Level `(2 2)` (`0.035 m`)
  - `outlet` (`type patch`): Level `(2 2)` (`0.035 m`)
- **Volumetric Refinement Zones (`refinementRegions`):**
  - `inletPipeZone`: Cylinder `(1.65, 0, 5.0)` → `(2.60, 0, 5.0)`, `radius 0.22 m`, **Level 2** (`0.035 m`)
  - `outletPipeZone`: Cylinder `(-1.264, 1.061, 1.0)` → `(-1.992, 1.671, 1.0)`, `radius 0.22 m`, **Level 2** (`0.035 m`)
  - `freeSurfaceZone`: Cylinder `(0, 0, 5.35)` → `(0, 0, 5.65)`, `radius 2.05 m`, **Level 2** (`0.035 m`, static VoF free-surface band around `z = 5.5 m`)
- **Boundary Layers (`addLayersControls`):**
  - `walls`: `nSurfaceLayers 4`
  - `top`: `nSurfaceLayers 4`
  - Parameters: `relativeSizes true`, `expansionRatio 1.25`, `finalLayerThickness 0.4`, `minThickness 0.1`, `featureAngle 130`, `nLayerIter 50`.
- **Quality Override (`meshQualityDict`):** `maxBoundarySkewness 4;` (resolves boundary skewness during snapping/layering).

### 3.3 Verified Base Mesh Statistics (`checkMesh` & `log.snappy`)
- **Total Cells:** `310,409` (`286,231` hexahedra = `92.2%`, `8,593` prisms, `15,504` polyhedra, `81` tet wedges; `0` tetrahedra)
- **Refinement Level Breakdown:** Level 0: `19,853` | Level 1: `160,183` | Level 2: `130,373`
- **Boundary Patches:** `inlet` (`124` faces, `patch`), `outlet` (`82` faces, `patch`, area `4.810e-2 m²`), `top` (`2,568` faces, `patch`), `walls` (`22,528` faces, `wall`)
- **Layer Extrusion:** `walls`: `3.82` avg layers (`92.3%` coverage, `0.0667 m`) | `top`: `3.69` avg layers (`85%` coverage, `0.0702 m`)
- **Mesh Quality:** **`Mesh OK`** (0 illegal faces, 0 failed checks) — Max non-orthogonality `64.7683°` (avg `7.446°`), Max skewness `3.40041`, Max aspect ratio `14.0669`.

### 3.4 Dynamic Adaptive Mesh Refinement (`constant/dynamicMeshDict`)
Configured using OpenFOAM 14 `fvMeshTopoChangers::refiner` ([dynamicMeshDict](case/constant/dynamicMeshDict)):
- `refineInterval 20`, `nBufferLayers 1`, `maxCells 2000000`, `dumpLevel true`
- **5 Active `volScalarField` Refinement Criteria** (with `magU`, `gradChlorine`, and `magGradChlorine` computed via `functionObjects` in `controlDict`):

| Region Name | Field | Lower Threshold | Upper Threshold | `maxRefinement` |
|---|---|---|---|---|
| `freeSurface` | `alpha.water` | `0.001` | `0.999` | `1` |
| `chlorinePlume` | `chlorine.water` | `0.005` | `0.395` | `1` |
| `turbulence` | `k` | `1e-4` | `1e6` | `1` |
| `velocityMag` | `magU` | `0.05` | `1e6` | `1` |
| `chlorineGradient` | `magGradChlorine` | `0.02` | `1e6` | `1` |

- **Flux Mapping (`correctFluxes`):** `(phi none) (nHatf none) (rhoPhi none) (alphaPhi.water none) (alphaPhiCorr0.water none) (alphaPhi.air none) (ghf none)`.  
  *(Verified in OpenFOAM 14 `refiner_fvMeshTopoChanger.C`: `none` is required on all 7 fluxes to avoid `FatalError` during unrefinement, and `maxRefinement` is computed globally as the `max` across all `refinementRegions`, which is why static Level-2 refinement at `z ≈ 5.5 m` is placed in `snappyHexMeshDict` rather than `dynamicMeshDict`.)*

---

## 4. Physics, Fluid Properties & Boundary / Initial Conditions

### 4.1 Governing Models (`case/constant/`)
- **Multiphase Solver:** `incompressibleVoF` ([phaseProperties](case/constant/phaseProperties): `phases (water air); sigma 0.07;`)
- **Gravity & Reference Datum:** [g](case/constant/g) `(0 0 -9.81)`, [hRef](case/constant/hRef) `5.5` m
- **Water (`physicalProperties.water`):** `viscosityModel constant; nu 1e-06; rho 1000;`
- **Air (`physicalProperties.air`):** `viscosityModel constant; nu 1.48e-05; rho 1.225;`
- **Turbulence (`momentumTransport`):** `simulationType RAS; model kOmegaSST; turbulence on;`
- **Chlorine Transport (`controlDict` → `chlorineTransport`):** `phaseScalarTransport.cfg`
  - `field chlorine.water;`
  - `solveAlphaPhi true; p p_rgh; residualAlpha 1e-3;`
  - `diffusivity viscosity; alphal 1.25e-3;` (`Sc = 800`), `alphat 1.43;` (`Sc_t = 0.7`)
  - `writeAlphaField true;` (writes `alphaChlorine.water = alpha.water * chlorine.water`)
- **Phase Initialization (`setFieldsDict`):** `defaultValues { alpha.water 0; }`, box `(-3 -3 -0.5) (3 3 5.5)` set to `alpha.water 1;`.

### 4.2 Initial & Boundary Conditions (`case/0.orig/`)

| Field | `internalField` | `inlet` | `outlet` | `top` | `walls` |
|---|---|---|---|---|---|
| `U` `[m/s]` | `uniform (0 0 0)` | `surfaceNormalFixedValue` `uniform -0.5` | `surfaceNormalFixedValue` `uniform 0.5` | `pressureInletOutletVelocity` | `noSlip` |
| `p_rgh` `[Pa]` | `uniform 0` | `fixedFluxPressure` | `fixedFluxPressure` | `prghTotalPressure` (`p0 uniform 0`) | `fixedFluxPressure` |
| `alpha.water` `[-]` | `0` (`1` for `z ≤ 5.5 m` via `setFields`) | `fixedValue uniform 1` | `zeroGradient` | `inletOutlet` (`inletValue 0`) | `zeroGradient` |
| `chlorine.water` `[kg/m³]` | `uniform 0` | `fixedValue uniform 0.4` | `zeroGradient` | `zeroGradient` | `zeroGradient` |
| `k` `[m²/s²]` | `uniform 1e-5` | `fixedValue uniform 9.375e-4` | `inletOutlet` (`1e-5`) | `inletOutlet` (`1e-5`) | `kqRWallFunction` |
| `omega` `[s⁻¹]` | `uniform 0.5` | `fixedValue uniform 3.2` | `inletOutlet` (`0.5`) | `inletOutlet` (`0.5`) | `omegaWallFunction` |
| `nut` `[m²/s]` | `uniform 0` | `calculated` | `calculated` | `calculated` | `nutkWallFunction` |

---

## 5. Numerical Schemes, Linear Solvers & Run Controls

### 5.1 Discretization (`case/system/fvSchemes`)
- `ddtSchemes`: `Euler`
- `gradSchemes`: `cellLimited Gauss linear 1`
- `divSchemes`:
  - `div(rhoPhi,U)`: `Gauss linearUpwind grad(U)`
  - `div(phi,alpha)`: `Gauss interfaceCompression vanLeer 1`
  - `div(alphaPhi.water,chlorine.water)` & `"div\(.*alphaPhi\.water,chlorine\.water\)"`: `Gauss upwind`
  - `div(phi,k)`, `div(phi,omega)`: `Gauss upwind`
  - `div(((rho*nuEff)*dev2(T(grad(U)))))`: `Gauss linear`
- `laplacianSchemes`: `Gauss linear limited 0.5` | `snGradSchemes`: `limited 0.5` | `wallDist`: `meshWave`

### 5.2 Solvers & Constraints (`fvSolution` & `constant/fvConstraints`)
- `alpha.water.*`: MULES (`nCorrectors 2`, `nSubCycles 1`, `MULESCorr yes`, `alphaApplyPrevCorr yes`, `MULES { nIter 1; }`), `smoothSolver` (`symGaussSeidel`, `tolerance 1e-8`, `relTol 0`, `minIter 1`)
- `p_rgh` / `p_rghFinal`: `GAMG` + `DIC`, `tolerance 1e-7`, `relTol 0.01` (`0` for `p_rghFinal`)
- `(U|k|omega).*`: `smoothSolver` + `symGaussSeidel`, `tolerance 1e-7`, `relTol 0.1`, `minIter 1`
- `chlorine.water`: `PBiCGStab` + `DILU`, `tolerance 1e-10`, `relTol 0`, `minIter 1`, `maxIter 200`, `nCorrectors 1`
- `PIMPLE`: `momentumPredictor no`, `nOuterCorrectors 1`, `nCorrectors 2`, `nNonOrthogonalCorrectors 0`
- `fvConstraints`: `boundChlorine` (`type bound; field chlorine.water; min 0;`)

### 5.3 Execution Controls (`controlDict` & `decomposeParDict`)
- `decomposeParDict`: `numberOfSubdomains 20; method scotch;`
- `controlDict` (500 s run): `startFrom startTime; startTime 0; endTime 500; deltaT 0.02; writeControl adjustableRunTime; writeInterval 5; writeFormat binary; adjustTimeStep yes; maxCo 6.0; maxAlphaCo 1.0; maxDeltaT 0.5;`
- Function Objects: `chlorineTransport`, `magU`, `gradChlorine`, `magGradChlorine`, `outletChlorine` (`writeInterval 1`), `waterVolume` (`writeInterval 5`), `chlorineMax` (`writeInterval 5`), `chlorineMin` (`writeInterval 5`), and `stopAtMinDeltaT` (`minDeltaT 0.01; action writeNow;`).

---

## 6. Verified 500-Second Results & 3-Way Mesh Comparison

### Active Run Metrics (`0 → 500 s`)
- **Mesh Evolution (AMR):** `310,409` base cells → **`444,305` peak cells**
- **Wall-Clock / Runtime:** `ExecutionTime = 10,000.7 s`, `ClockTime = 10,002 s` on 20 ranks; steady `deltaT = 0.03988 s`, `Courant max = 5.95`, `Interface Courant max = 0.57`
- **Water Volume Conservation:** `69.03396 m³` (`t = 0 s`) → `69.09819 m³` (`t = 500 s`, **`+0.093%` drift**)
- **Scalar Boundedness:** Global `chlorine.water` remained within **`[0.0, 0.4000056] kg/m³`** (`[9.26e-20, 0.4000001]` at `t = 500 s`)
- **Outlet Integrity:** `alpha.water = 1.000015` at `t = 500 s`, `C_outlet(500 s) = 0.054120 kg/m³`

### Mesh Sensitivity Comparison (`0 – 500 s`)

| Run | Mesh Cells | Wall Boundary Layers | Free-Surface Zone | `C_outlet(500 s)` | Data File |
|---|---|---|---|---|---|
| Coarse Tet | `62,770` | None | None | `0.04896 kg/m³` | [outlet_chlorine_coarse_tet.csv](post/outlet_chlorine_coarse_tet.csv) |
| Hex + AMR | `105,097 → 220,709` | None | Dynamic AMR Level 1 | `0.07081 kg/m³` | [outlet_chlorine_amr_nolayers.csv](post/outlet_chlorine_amr_nolayers.csv) |
| **Layered Hex + Level-2 VoF + AMR** | **`310,409 → 444,305`** | **`4` on `walls`/`top`** | **Static Level 2 (`0.035 m`) + AMR** | **`0.05412 kg/m³`** | [outlet_chlorine.csv](post/outlet_chlorine.csv) |

### Outputs
- **3D Animation (`5.0–500.0 s`, `467,002` bytes):** [chlorine_mixing_500s.ogv](post/chlorine_mixing_500s.ogv)
- **Plots:** [outlet_chlorine_vs_time.png](post/outlet_chlorine_vs_time.png), [water_volume_check.png](post/water_volume_check.png)
- **3D Keyframes:** [frame_0000s.png](post/frame_0000s.png), [frame_0125s.png](post/frame_0125s.png), [frame_0250s.png](post/frame_0250s.png), [frame_0500s.png](post/frame_0500s.png)

---

## 7. Whole-Chat Chronological Summary & Troubleshooting Log

1. **Environment Discovery & MCP Installation:**
   - Verified FreeCAD AppImage (`~/Download/FreeCAD.AppImage`), SALOME 9.16.0 (`~/Download/SALOME-9.16.0-native-UB24.04-SRC`), OpenFOAM 14 (`/opt/openfoam14`), ParaView 5.11.2 (`/usr/bin/pvpython`), `mpirun`, and `matplotlib`.
   - Installed and registered `freecad-mcp`, `salome-mcp`, `openfoam-mcp` (pinned `mcp<2`), and `paraview-mcp` (`--system-site-packages`, patched `system_prompt` → `instructions`).

2. **CAD Generation (FreeCAD):**
   - Built [create_tank.py](cad/create_tank.py) to fuse the `4 m × 7 m` tank with `0.25 m` radial inlet (`z = 5 m`, `θ = 0°`) and outlet (`z = 1 m`, `θ = 140°`) stubs.
   - **Fixes:** Passed script via `printf "exec(open(...))" | QT_QPA_PLATFORM=offscreen freecad -c` (since `freecad -c script.py` opens a REPL), and tessellated in mm before transforming by `0.001` to avoid FreeCAD OpenCASCADE loose B-spline bounding boxes.

3. **Initial 62.8k Tetrahedral Baseline (`SALOME` → `OpenFOAM 14`):**
   - Meshed in SALOME (`mesh/mesh_tank.py` → `tank.unv`), imported with `ideasUnvToFoam`, and fixed `walls` patch type (`patch` → `wall`).
   - Completed a 500 s baseline run (`C_outlet(500 s) = 0.04896 kg/m³`, archived in `post/outlet_chlorine_coarse_tet.csv`).

4. **Upgrade to Hexahedral `snappyHexMesh` + Dynamic AMR + ParaView Video:**
   - Exported named STL patches from SALOME (`mesh/export_patch_stls.py`) and built a `105,097`-cell hexahedral base mesh with 2-field AMR (`105k → 220.7k` cells, `C_outlet(500 s) = 0.07081 kg/m³`, archived in `post/outlet_chlorine_amr_nolayers.csv`).
   - **Fixes:** Used OpenFOAM 14 `defaultValues`/`zones` in `setFieldsDict` and `constant/geometry` + `insidePoint` + `type triSurface` in `snappyHexMeshDict`; switched `correctFluxes` to `none` for all 7 surfaceScalarFields (required by OF14 `refiner`); ran `pvpython` outside sandbox (`BypassSandbox: true`) for X11 offscreen rendering and replaced `LockDataRange` with `AutomaticRescaleRangeMode = "Never"`.

5. **Boundary Layers, 5-Field AMR & Scaling to 20 MPI Ranks (`9,000 s` Prep):**
   - Added `4` boundary layers on `walls` & `top` (`unlayered` `inlet`/`outlet`), expanded AMR to 5 `volScalarField`s (`alpha.water`, `chlorine.water`, `k`, `magU`, `magGradChlorine`) with `maxCells 2,000,000`, and scaled `decomposeParDict` to `20` subdomains (`--use-hwthread-cpus`).
   - **Fix:** Resolved 8 skewed boundary faces (`7.056`) in `checkMesh` by adding `maxBoundarySkewness 4;` to [meshQualityDict](case/system/meshQualityDict), restoring `Mesh OK` (`Max skewness = 3.40`, `92.3%` `walls` coverage).

6. **Diagnosis & Resolution of `chlorine.water` Numerical Blow-Up:**
   - During the first extended run, `chlorine.water` diverged to `1.29e+56` (`6.28e+73` in air cells) around `t ≈ 1,170–1,425 s`.
   - **Root Cause:** Default `residualAlpha (~1.5e-8)`, non-divergence-consistent `alphaPhi.water` across dynamic AMR splits, dispersive `limitedLinear 1` convection at `maxCo = 6`, and solver tolerance `1e-8` with no `minIter` (allowing `DILUPBiCGStab` to skip iterations once residuals appeared small relative to unphysical spikes).
   - **Fix:** Added `solveAlphaPhi true; p p_rgh; residualAlpha 1e-3;` in `controlDict`, switched chlorine convection to `Gauss upwind` in `fvSchemes`, tightened `chlorine.water` solver to `tolerance 1e-10; minIter 1; maxIter 200;` in `fvSolution`, and added `boundChlorine` (`min 0`) in `constant/fvConstraints`. Verified bounded `[0, 0.4]` behavior in testing.

7. **VoF Interface Mesh Refinement & Multiphase Confirmation:**
   - User requested VoF mesh refinement (`"Finer VoF interface refinement"`) and asked about `multiphaseEuler` vs. VoF (`"it must be vof phase eulerien multiphase water and air for the scalar field is chorlien"` → confirmed `"Keep incompressibleVoF"`).
   - **Design Check:** Verified in OF14 `refiner_fvMeshTopoChanger.C` that `maxRefinement` is applied globally as the `max` over all `refinementRegions` (`maxRefinement 2` on one region would push total AMR cells `> 1.4M`). Added static Level-2 (`0.035 m`) `freeSurfaceZone` (`z ∈ [5.35, 5.65] m`, `R = 2.05 m`) in `snappyHexMeshDict` while keeping dynamic AMR at `maxRefinement 1`.

8. **500-Second Staged Verification & Execution (Current State):**
   - User requested running **500 s first** before extending to `9,000 s` after checking results.
   - Rebuilt the layered + Level-2 VoF mesh (`310,409` cells, `Mesh OK`).
   - **10 s Gate Catch:** Initial 10 s test with `maxCo 1.0` dropped `deltaT` to `0.00879 s < minDeltaT 0.01 s`, triggering `stopAtMinDeltaT` at step 1. Restored `maxCo 6.0` (retaining `maxAlphaCo 1.0` for VoF interface stability), passed the 10 s gate (`min deltaT = 0.0168 s`, `117 s` wall-clock), ran the full 500 s simulation (`Time = 500s`, `ClockTime = 10,002 s`), reconstructed fields (`reconstructPar`), plotted the 3-way mesh comparison (`plot_outlet.py`), and rendered the 3D `.ogv` animation & keyframes (`render_video.py`) while keeping `processor*/500` checkpoints intact.

---

## 8. Resuming to 9,000 Seconds After Review

Because `case/processor0/500`–`processor19/500` are preserved, continuing from `t = 500 s` to `t = 9,000 s` requires no re-meshing or re-running of `0–500 s`:

1. Edit [controlDict](case/system/controlDict):
   - `startFrom       latestTime;`
   - `endTime         9000;`
   - `writeInterval   90;` *(or preferred interval, e.g. `45` or `90` s)*
2. Launch parallel continuation from `case/`:
   ```bash
   source /opt/openfoam14/etc/bashrc
   mpirun --use-hwthread-cpus -np 20 foamRun -parallel > log.foamRun_9000 2>&1
   ```
3. Reconstruct and re-run post-processing from the repository root:
   ```bash
   reconstructPar -fields '(alpha.water chlorine.water alphaChlorine.water cellLevel U)'
   MPLCONFIGDIR=/tmp/matplotlib python3 post/plot_outlet.py
   pvpython --force-offscreen-rendering post/render_video.py
   ```
