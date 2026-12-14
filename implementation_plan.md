# Water Tank Chlorine Mixing CFD Simulation — Implementation Plan (Revised)

## Goal Description
Build and execute a fully scripted, end-to-end 3D CFD pipeline in the project root to simulate chlorine mixing over **500 seconds** inside a cylindrical water tank using:
1. **FreeCAD** (headless Python) — parametric 3D CAD creation exported to `.step` (for SALOME) and `.stl` (in meters, per specification).
2. **SALOME 9.16.0** (headless Python) — 3D unstructured tetrahedral meshing (NETGEN 1D-2D-3D) with local pipe refinement and named boundary groups (`inlet`, `outlet`, `top`, `walls`) exported to `.unv`.
3. **OpenFOAM 14** (`foamRun -solver incompressibleVoF`) — transient multiphase Volume-of-Fluid (water up to `5.5 m`, air from `5.5 m` to `7.0 m`), turbulent RAS (`kOmegaSST`), and water-phase chlorine transport (`phaseScalarTransport`) executed in parallel via MPI.
4. **ParaView (`pvpython`) & Matplotlib** — automated 3D animation of chlorine concentration over `0–500 s`, static keyframe snapshots, and a 2D plot + CSV of outlet chlorine concentration vs. time.

---

## Physical & Hydraulic Summary

| Parameter | Value | Notes |
|---|---|---|
| Tank diameter / height | `D = 4.0 m`, `H = 7.0 m` | Cylinder centered at `(0, 0)`, `z ∈ [0, 7.0] m` |
| Initial water height | `h₀ = 5.5 m` | `V_water ≈ 69.12 m³`, initial chlorine `0 kg/m³` |
| Inlet pipe | `d = 0.25 m`, `z = 5.0 m`, `θ = 0°` | Horizontal radial stub (`0.5 m` outside tank wall, cap at `(2.50, 0.00, 5.00) m`) |
| Outlet pipe | `d = 0.25 m`, `z = 1.0 m`, `θ = 140°` | Horizontal radial stub (`0.5 m` outside tank wall, cap at `(-1.9151, 1.6070, 1.00) m`) |
| Fused bounding box | `[-2.00, 2.50] × [-2.00, 2.00] × [0.00, 7.00] m` | Outlet pipe stays within `x ≥ -1.9955 m` and `y ≤ 1.7027 m` |
| Inlet / Outlet velocity | `0.5 m/s` (inward / outward) | `Q = 0.02454 m³/s` (`24.54 L/s`), `Re_pipe ≈ 1.25 × 10⁵` (turbulent) |
| Inlet turbulence (`I = 5%`) | `k_in = 9.375 × 10⁻⁴ m²/s²`, `ω_in = 3.2 s⁻¹` | Hydraulic diameter `d = 0.25 m`, mixing length `l = 0.07 d = 0.0175 m` |
| Inlet chlorine concentration | `C_in = 0.4 kg/m³` | Transported strictly in `water` phase (`chlorine.water`) |
| Chlorine diffusivity | `Sc_mol = 800` (`alphal = 1.25 × 10⁻³`), `Sc_t = 0.7` (`alphat = 1.43`) | `D_eff = alphal·ν + alphat·ν_t` (`D_mol = 1.25 × 10⁻⁹ m²/s`) |
| Simulation duration | `0 → 500 s` | ~17.8% of tank water volume exchanged (`HRT ≈ 2816 s`) |

```mermaid
flowchart LR
    A["FreeCAD<br/>cad/create_tank.py"] -->|"tank.step (mm) &<br/>tank.stl (m)"| B["SALOME 9.16.0<br/>mesh/mesh_tank.py"]
    B -->|"tank.unv (m)"| C["OpenFOAM 14<br/>ideasUnvToFoam +<br/>walls->wall + setFields"]
    C -->|"10s Smoke Test<br/>then 500s mpirun -np 12"| D["Results (0..500 s)<br/>+ outletChlorine.dat<br/>+ waterVolume.dat"]
    D --> E["ParaView pvpython<br/>3D Video (0..500 s)"]
    D --> F["Matplotlib<br/>Outlet C(t) Plot + CSV"]
```

---

## User Review Required

> [!IMPORTANT]
> **Runtime & Mesh Budget (500 s Transient VoF on 24-Core CPU)**
> - Target mesh: **~80,000–140,000 tetrahedral cells** (`~0.035–0.04 m` near the `0.25 m` pipes and pipe–tank junctions, grading smoothly to `~0.22 m` in the bulk tank).
> - With `U = 0.5 m/s` and `Δx_pipe ≈ 0.04 m`, `maxCo = 0.8` gives `Δt ≈ 0.05–0.07 s` (~7,500–10,000 time steps over `500 s`).
> - Running in parallel with **`mpirun -np 12`** (`scotch` decomposition), estimated wall-clock runtime is **~10–25 minutes**.
> - **Two-stage safety gate:** We will first run a **10-second smoke test** (~30 s wall-clock) to verify Courant numbers, water-volume conservation, and boundedness of `chlorine.water ∈ [0, 0.4]` before committing to the full `500 s` run.
>
> **Video Output Format:** `ffmpeg` CLI is not installed, while `libtheora0`/`libogg0` and `libavcodec60` are installed for ParaView. `pvpython` will export **`post/chlorine_mixing_500s.ogv`** (Ogg Theora, playable in VLC/browsers/Linux video players) plus static PNG keyframes (`t = 0, 100, 250, 500 s`). Let me know if you prefer installing `ffmpeg` for `.mp4` (H.264) instead.

---

## Proposed Changes

All project files are organized inside the repository root:

```text
water-tank-chlorine-cfd/
├── cad/
│   └── create_tank.py            # FreeCAD headless script -> tank.step & tank.stl
├── mesh/
│   └── mesh_tank.py              # SALOME 9.16.0 headless script -> tank.unv
├── case/                         # OpenFOAM 14 case
│   ├── 0/
│   │   ├── U, p_rgh, alpha.water, chlorine.water, k, omega, nut
│   ├── constant/
│   │   ├── g, hRef, phaseProperties,
│   │   │   physicalProperties.water, physicalProperties.air,
│   │   │   momentumTransport
│   └── system/
│       ├── controlDict, fvSchemes, fvSolution,
│       │   setFieldsDict, decomposeParDict
├── post/
│   ├── render_video.py           # ParaView pvpython 3D animation + keyframes
│   └── plot_outlet.py            # Matplotlib outlet chlorine vs. time plot + CSV
└── run_all.sh                    # End-to-end execution script
```

---

### 1. CAD Generation (FreeCAD)

#### [NEW] `cad/create_tank.py`
Headless Python script executed via FreeCAD's CLI (`freecad -c` / `FreeCADCmd` inside `~/Download/FreeCAD.AppImage`):
- **Unit convention (critical):** FreeCAD's OpenCASCADE kernel operates in **millimeters (mm)** internally.
  - Main tank cylinder: `R = 2000 mm`, `H = 7000 mm`, base centered at `(0, 0, 0)`.
  - Inlet pipe cylinder: `r = 125 mm`, axis along `+X` (`θ = 0°`), centered at `z = 5000 mm`, spanning from `r = 1500 mm` (overlapping inside tank for robust boolean union) to `r = 2500 mm` (`500 mm` stub outside wall).
  - Outlet pipe cylinder: `r = 125 mm`, axis along `(-cos 40°, sin 40°, 0)` (`θ = 140°`), centered at `z = 1000 mm`, spanning from `r = 1500 mm` to `r = 2500 mm`.
- Performs boolean union (`Part.fuse`), cleans redundant seam edges (`removeSplitter()`), verifies watertight single-solid topology (`len(Solids) == 1`, `isValid()`), and exports:
  - `cad/tank.step` — standard STEP (mm metadata; auto-converted to meters on SALOME import).
  - `cad/tank.stl` — scaled by `0.001` before tessellation (`linearDeflection = 0.005 m`) so the `.stl` file coordinates are directly in **meters** (`D = 4.0`, `H = 7.0`), matching the specification.

---

### 2. Meshing (SALOME 9.16.0)

#### [NEW] `mesh/mesh_tank.py`
Headless Python script executed via `salome -t mesh_tank.py`:
- Imports `cad/tank.step` using `geompy.ImportSTEP(step_path, False, False)` (reads STEP mm units and converts to **meters**) and immediately asserts the bounding box is `[-2.00, 2.50] × [-2.00, 2.00] × [0.00, 7.00] m` (within `1e-3 m`) to guarantee zero 1000× unit-scaling errors.
- Automatically identifies and groups all boundary faces by centroid & normal:
  - `inlet`: circular end-cap at `(2.50, 0.00, 5.00)`, area `≈ 0.04909 m²`
  - `outlet`: circular end-cap at `(-1.9151, 1.6070, 1.00)`, area `≈ 0.04909 m²`
  - `top`: circular tank roof at `z = 7.00 m`, area `≈ 12.566 m²`
  - `walls`: all remaining faces (tank floor, cylindrical tank wall, inlet/outlet pipe sleeves)
  - Also collects `pipe_faces` (inlet cap, outlet cap, and both pipe sleeve faces) into a helper geometry group for local mesh refinement.
- Generates a 3D tetrahedral mesh with **NETGEN 1D-2D-3D**:
  - Global hypothesis: `MinSize = 0.035 m`, `MaxSize = 0.22 m`, `GrowthRate = 0.22`, `Fineness = Moderate`, `Optimize = True`.
  - Local 2D sub-mesh on `pipe_faces` (caps + sleeves): `MaxSize = 0.035 m` (~7–8 elements across the `0.25 m` pipe diameter, ensuring clean velocity profiles and smooth transition into the tank wall).
- Creates 2D mesh groups matching `inlet`, `outlet`, `top`, `walls` and exports `mesh/tank.unv`.

---

### 3. OpenFOAM 14 Simulation Setup

> [!NOTE]
> All dictionaries below are verified directly against the installed **OpenFOAM 14** (`/opt/openfoam14`) source code and tutorials (`incompressibleVoF`, `phaseScalarTransport`, `setFieldsDict`, `patchAverage`).

#### Mesh Import & Patch-Type Post-Processing
Immediately after importing `mesh/tank.unv` into `case/`:
```bash
ideasUnvToFoam ../mesh/tank.unv
foamDictionary constant/polyMesh/boundary -entry entry0/walls/type -set wall
checkMesh
```
Setting `walls` from `patch` (the `ideasUnvToFoam` default) to `wall` is required for `kOmegaSST` wall functions (`kqRWallFunction`, `omegaWallFunction`, `nutkWallFunction`).

#### [NEW] `case/constant/*`
- `g`: `value (0 0 -9.81);`
- `hRef`: `dimensions [length]; value 5.5;` (reference datum at the initial water free surface `z = 5.5 m`, preventing artificial hydrostatic pressure spikes at `t = 0`).
- `phaseProperties`:
  ```cpp
  phases          (water air);
  sigma           0.07;
  ```
- `physicalProperties.water` & `physicalProperties.air` (OpenFOAM 14 syntax):
  ```cpp
  // physicalProperties.water
  viscosityModel  constant;
  nu              1e-06;
  rho             1000;

  // physicalProperties.air
  viscosityModel  constant;
  nu              1.48e-05;
  rho             1.225;
  ```
- `momentumTransport`:
  ```cpp
  simulationType  RAS;
  RAS
  {
      model           kOmegaSST;
      turbulence      on;
  }
  ```

#### [NEW] `case/0/*`
- `U` (`internalField uniform (0 0 0);`):
  - `inlet`: `type surfaceNormalFixedValue; refValue uniform -0.5;` (`-n` = inward `0.5 m/s` into tank)
  - `outlet`: `type surfaceNormalFixedValue; refValue uniform 0.5;` (`+n` = outward `0.5 m/s` out of tank)
  - `top`: `type pressureInletOutletVelocity; value uniform (0 0 0);`
  - `walls`: `type noSlip;`
- `p_rgh` (`internalField uniform 0;`):
  - `top`: `type prghTotalPressure; p0 uniform 0;` (OpenFOAM 14 hydrostatic-consistent atmospheric boundary)
  - `inlet`, `outlet`, `walls`: `type fixedFluxPressure; value uniform 0;`
- `alpha.water` (initialized via `setFields` to `1` for `z ≤ 5.5 m` and `0` for `z > 5.5 m`):
  - `inlet`: `type fixedValue; value uniform 1;`
  - `outlet`: `type zeroGradient;`
  - `top`: `type inletOutlet; inletValue uniform 0; value uniform 0;`
  - `walls`: `type zeroGradient;`
- `chlorine.water` (`dimensions [1 -3 0 0 0 0 0]; internalField uniform 0;`):
  - Named with the `.water` extension as required by OpenFOAM 14 `phaseScalarTransport`.
  - `inlet`: `type fixedValue; value uniform 0.4;`
  - `outlet`, `top`, `walls`: `type zeroGradient;`
- `k`, `omega`, `nut`:
  - `k`: `internalField uniform 1e-5;`, `inlet`: `fixedValue uniform 9.375e-4;`, `outlet` & `top`: `inletOutlet` (`inletValue uniform 1e-5`), `walls`: `kqRWallFunction`.
  - `omega`: `internalField uniform 0.5;`, `inlet`: `fixedValue uniform 3.2;`, `outlet` & `top`: `inletOutlet` (`inletValue uniform 0.5`), `walls`: `omegaWallFunction`.
  - `nut`: `internalField uniform 0;`, `inlet`, `outlet`, `top`: `calculated`, `walls`: `nutkWallFunction`.

#### [NEW] `case/system/*`
- `setFieldsDict` (OpenFOAM 14 `defaultValues` / `zones` syntax):
  ```cpp
  defaultValues
  {
      alpha.water 0;
  }
  zones
  {
      water
      {
          type        box;
          box         (-3 -3 -0.5) (3 3 5.5);
          values
          {
              alpha.water 1;
          }
      }
  }
  ```
- `controlDict`:
  - `solver incompressibleVoF;`
  - `startTime 0; endTime 500; deltaT 0.02; adjustTimeStep yes; maxCo 0.8; maxAlphaCo 0.5; maxDeltaT 0.5;`
  - `writeControl adjustableRunTime; writeInterval 5;` (writes 101 full 3D snapshots over `0–500 s`)
  - `functions`:
    ```cpp
    chlorineTransport
    {
        #includeEtc     "caseDicts/functions/solvers/phaseScalarTransport.cfg"
        field           chlorine.water;
        diffusivity     viscosity;
        alphal          1.25e-3;    // Sc_mol = nu / D_mol = 800
        alphat          1.43;       // Sc_t = 0.7
        writeAlphaField true;       // Also writes alphaChlorine.water = alpha.water * chlorine.water
        writeControl    writeTime;
    }

    outletChlorine
    {
        #includeEtc     "caseDicts/functions/surfaceFieldValue/patchValue.cfg"
        patch           outlet;
        fields          (chlorine.water alpha.water);
        operation       areaAverage;
        writeControl    runTime;
        writeInterval   1;
    }

    waterVolume
    {
        type            volFieldValue;
        libs            ("libfieldFunctionObjects.so");
        select          all;
        fields          (alpha.water);
        operation       volIntegrate;
        writeFields     false;
        writeControl    runTime;
        writeInterval   5;
    }
    ```
- `fvSchemes` (verified for OpenFOAM 14 + unstructured tetrahedra):
  - `ddtSchemes { default Euler; }`
  - `gradSchemes { default cellLimited Gauss linear 1; }`
  - `divSchemes`:
    - `div(rhoPhi,U) Gauss linearUpwind grad(U);`
    - `div(phi,alpha) Gauss interfaceCompression vanLeer 1;` (replaces deprecated `cAlpha`)
    - `div(alphaPhi.water,chlorine.water) Gauss limitedLinear 1;` (bounded convection for `phaseScalarTransport`)
    - `div(phi,k) Gauss upwind;`
    - `div(phi,omega) Gauss upwind;`
    - `div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;`
  - `laplacianSchemes { default Gauss linear limited 0.5; }` (non-orthogonal stability on tetrahedra)
  - `snGradSchemes { default limited 0.5; }`
- `fvSolution`:
  - `alpha.water.*`: MULES (`nCorrectors 2; nSubCycles 1; MULESCorr yes; alphaApplyPrevCorr yes; MULES { nIter 1; }`, no deprecated `cAlpha`).
  - `p_rgh` / `p_rghFinal`: `GAMG` + `DIC`, `tolerance 1e-7`, `relTol 0.01` (`0` for Final).
  - `(U|k|omega).*`: `smoothSolver` + `symGaussSeidel`, `tolerance 1e-7`, `relTol 0.1`.
  - `chlorine.water`: `PBiCGStab` + `DILU`, `tolerance 1e-8`, `relTol 0`, `nCorrectors 1`.
  - `PIMPLE`: `momentumPredictor no; nOuterCorrectors 1; nCorrectors 2; nNonOrthogonalCorrectors 1;`.
- `decomposeParDict`: `numberOfSubdomains 12; method scotch;`.

---

### 4. Visualization & Post-Processing (ParaView + Matplotlib)

#### [NEW] `post/render_video.py`
Headless `pvpython --force-offscreen-rendering` script that:
- Opens `case/case.foam` (Decomposed or Reconstructed OpenFOAM case).
- Renders a 3D multi-layer scene (`1280×720`):
  1. Translucent outer tank + pipes shell (`opacity = 0.12`) showing full `7 m` tank geometry and both pipes.
  2. Vertical cutaway slice passing through the tank centerline & pipes, colored by **`alphaChlorine.water`** (`0.0 → 0.4 kg/m³`, `Turbo` colormap — cleanly shows `0` in air headspace and true concentration in water).
  3. Semi-transparent 3D chlorine iso-surfaces / threshold (`alphaChlorine.water > 0.01 kg/m³`) inside the water volume to reveal the 3D plunging/swirling mixing plume.
  4. Horizontal free-surface contour (`alpha.water = 0.5`) showing the water level at `~5.5 m`.
  5. Color bar (`Chlorine Concentration [kg/m³]`) and live `AnnotateTime` overlay (`Time: %.1f s`).
- Exports:
  - `post/chlorine_mixing_500s.ogv` (`10 fps` across 101 snapshots → ~10 s smooth 3D video of the first `500 s`).
  - Keyframe PNGs (`post/frame_000s.png`, `frame_100s.png`, `frame_250s.png`, `frame_500s.png`) for instant inspection.

#### [NEW] `post/plot_outlet.py`
Python script using `matplotlib` (`MPLCONFIGDIR=/tmp/matplotlib`) that:
- Parses `case/postProcessing/outletChlorine/0/surfaceFieldValue.dat`.
- Generates `post/outlet_chlorine_vs_time.png` (high-DPI plot of outlet chlorine concentration `[kg/m³]` vs. time `[s]` over `0–500 s`, with reference line at `C_in = 0.4 kg/m³`, breakthrough annotation, and final `t = 500 s` value).
- Exports clean tabular data to `post/outlet_chlorine.csv` and a water-volume conservation check plot `post/water_volume_check.png`.

#### [NEW] `run_all.sh`
Executable bash script chaining the full pipeline with `set -euo pipefail`:
1. FreeCAD CAD generation (`create_tank.py`)
2. SALOME meshing (`mesh_tank.py`)
3. OpenFOAM mesh import, `walls` patch-type fix, `checkMesh`, `setFields`, `decomposePar`
4. 10-second smoke test (optional flag `--smoke`) or full 500-second parallel `foamRun` + `reconstructPar`
5. ParaView 3D animation (`render_video.py`) + Matplotlib outlet plot (`plot_outlet.py`)

---

## Verification Plan

### Automated Checks
1. **CAD Verification**: Verify `cad/tank.step` and `cad/tank.stl` are non-empty, watertight (`len(Solids) == 1`), and that `cad/tank.stl` has exact bounding box `[-2.00, 2.50] × [-2.00, 2.00] × [0.00, 7.00] m`.
2. **Mesh Quality (`checkMesh`)**: Verify:
   - `Mesh OK` (zero negative volumes, zero severely skewed faces, max non-orthogonality `< 75°`).
   - All 4 patches (`inlet`, `outlet`, `top`, `walls`) exist, `walls` has `type wall`, and `A_inlet ≈ A_outlet ≈ 0.0491 m²` (within `< 1%` of each other).
3. **10-Second Smoke Test & Full 500-Second Conservation Checks**:
   - Confirm initial water volume from `waterVolume` is `≈ 69.1 m³` (`z ≤ 5.5 m`) and drifts `< 1%` over `0–500 s`.
   - Confirm `chlorine.water` remains bounded in `[0, 0.4] kg/m³` (tolerance `1e-4`), `maxCo` stays controlled, and solver completes cleanly to `t = 500 s` with zero NaNs.
   - Confirm outlet `alpha.water ≈ 1.0` throughout (no air entrainment at outlet).
4. **Deliverable Verification**:
   - Confirm `post/chlorine_mixing_500s.ogv` and keyframe PNGs are generated and non-empty.
   - Confirm `post/outlet_chlorine_vs_time.png` and `post/outlet_chlorine.csv` cover `t = 0..500 s`.

### Manual Verification
- Inspect `post/frame_000s.png` .. `post/frame_500s.png` and `post/outlet_chlorine_vs_time.png` visually.
- Optionally open `cad/tank.stl` or `case/case.foam` in ParaView GUI to interactively orbit the 3D tank and chlorine plume.
