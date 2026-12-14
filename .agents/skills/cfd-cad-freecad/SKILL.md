---
name: cfd-cad-freecad
description: >-
  Use this skill when generating, modifying, or validating the 3D water tank CAD
  geometry (STEP and STL) via headless FreeCAD or the freecad MCP server.
---

# FreeCAD 3D CAD Generation (`cad/create_tank.py`)

## Geometry Specification
- **Tank Cylinder:** `D = 4.0 m` (`R = 2.0 m`), `H = 7.0 m`, centered at `(0, 0, 0..7.0)`
- **Inlet Pipe:** `d = 0.25 m`, horizontal radial stub at `z = 5.0 m`, `θ = 0°` (cap at `(2.50, 0.00, 5.00) m`)
- **Outlet Pipe:** `d = 0.25 m`, horizontal radial stub at `z = 1.0 m`, `θ = 140°` (cap at `(-1.9151, 1.6070, 1.00) m`)
- **Target Meter Bounding Box:** `X ∈ [-2.00, 2.50]`, `Y ∈ [-2.00, 2.00]`, `Z ∈ [0.00, 7.00]`

## Headless Execution
FreeCAD `-c script.py` opens an interactive REPL instead of executing the file directly. Pipe `exec(open(...))` with `QT_QPA_PLATFORM=offscreen`:

```bash
printf "exec(open('%s/cad/create_tank.py').read(), {'__file__': '%s/cad/create_tank.py', '__name__': '__main__'})\n" \
    "$PWD" "$PWD" \
    | QT_QPA_PLATFORM=offscreen freecad -c
```

## Critical Pitfalls
1. **Units (mm vs. m):** FreeCAD's OpenCASCADE kernel constructs shapes in **millimeters** (`R = 2000`, `H = 7000`). `cad/create_tank.py` exports `cad/tank.step` in mm (SALOME reads STEP units and scales to meters) and scales the tessellated mesh by `0.001` before writing `cad/tank.stl` in **meters**.
2. **Loose B-spline Bounding Boxes:** Always tessellate in mm (`LinearDeflection=5.0`, `AngularDeflection=0.1`) and then apply `scale(0.001, 0.001, 0.001)` rather than scaling B-rep solids prior to meshing.
3. **Boolean Union:** Use `tank.fuse([inlet, outlet]).removeSplitter()` and assert `len(fused.Solids) == 1` and `fused.isValid()`.

## MCP Integration (`freecad`)
When using the `freecad` MCP tools (`execute_code_headless`, `create_document`, `get_objects`, etc.), ensure `~/.local/share/cfd-mcps/freecad-mcp` is installed and verify generated geometry bounding boxes match meter coordinates before proceeding to SALOME.

## Verification
Confirm `cad/tank.step` and `cad/tank.stl` exist, are non-empty, `watertight=True`, and `create_tank.py` prints `STL bounding box (m): X=[-2.0000, 2.5000], Y=[-1.9994..2.0000], Z=[0.0000, 7.0000]`.
