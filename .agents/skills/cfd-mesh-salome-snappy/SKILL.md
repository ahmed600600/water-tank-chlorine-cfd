---
name: cfd-mesh-salome-snappy
description: >-
  Use this skill when extracting named boundary patch STLs in SALOME 9.16.0 or
  building and validating the layered hexahedral mesh with blockMesh and
  snappyHexMesh in OpenFOAM 14.
---

# SALOME Patch Extraction & OpenFOAM `snappyHexMesh`

## Workflow Steps

1. **Export Named Boundary STLs in SALOME (`mesh/export_patch_stls.py`):**
   ```bash
   salome -t "$PWD/mesh/export_patch_stls.py"
   ```
   - Imports `cad/tank.step` in meters (auto-scales by `0.001` if `zmax > 100.0`).
   - Classifies faces into `inlet`, `outlet`, `top`, and `walls` by centroid and face area.
   - Exports ASCII STLs into `case/constant/geometry/{inlet,outlet,top,walls}.stl` and rewrites `solid <patch>` / `endsolid <patch>` headers so `snappyHexMesh` assigns clean patch names.

2. **Build Layered Hexahedral Mesh in OpenFOAM 14:**
   ```bash
   set +u && source /opt/openfoam14/etc/bashrc && set -u
   cd case
   rm -rf constant/polyMesh
   blockMesh
   snappyHexMesh -overwrite
   checkMesh
   ```

## OpenFOAM 14 `snappyHexMeshDict` Rules
- Geometry entries live under `case/constant/geometry/` and use `type triSurface;` with explicit `name` blocks.
- Use `insidePoint (0 0 3.5);` (OpenFOAM 14 keyword replacing older `locationInMesh`).
- Static VoF interface band (`freeSurfaceZone`: cylinder `z ∈ [5.35, 5.65]`, `R = 2.05 m`) is placed in `snappyHexMeshDict` `refinementRegions` at Level `2` (`0.035 m`).
- `addLayersControls`: 4 surface layers on `walls` and `top` (`inlet` and `outlet` remain unlayered).
- `meshQualityDict`: Keep `maxBoundarySkewness 4;` to prevent boundary skewness failures during snapping/layer extrusion.

## Legacy Baseline Note
`mesh/mesh_tank.py` is the legacy SALOME NETGEN tetrahedral mesher (`62.8k` cells via `ideasUnvToFoam`); the active pipeline uses `mesh/export_patch_stls.py` + `snappyHexMesh`.

## MCP Integration (`salome` & `openfoam`)
You can inspect shapes/groups with `salome` MCP (`import_geometry`, `list_subshapes`, `create_surface_group`, `execute_salome_code`) and validate meshes/dictionaries with `openfoam` MCP (`openfoam_preflight_check`, `openfoam_read_dictionary`).

## Verification
`checkMesh` must end with **`Mesh OK`** (0 illegal faces, 0 failed checks), `~310k` base cells, and all 4 patches (`inlet`, `outlet`, `top`, `walls`) present with `walls` typed as `wall`.
