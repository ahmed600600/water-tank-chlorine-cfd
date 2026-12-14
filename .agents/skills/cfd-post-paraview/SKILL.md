---
name: cfd-post-paraview
description: >-
  Use this skill when generating 3D ParaView animations and keyframes via pvpython,
  plotting outlet chlorine breakthrough curves with Matplotlib, or using the
  paraview MCP server.
---

# ParaView 3D Rendering & Matplotlib Post-Processing

## Scripts
1. **Outlet Concentration & Volume Conservation Plots (`post/plot_outlet.py`):**
   ```bash
   MPLCONFIGDIR=/tmp/matplotlib python3 post/plot_outlet.py
   ```
   - Reads `case/postProcessing/outletChlorine/0/surfaceFieldValue.dat` and `case/postProcessing/waterVolume/0/volFieldValue.dat`.
   - Writes `post/outlet_chlorine.csv`, `post/outlet_chlorine_vs_time.png` (3-way mesh comparison against `outlet_chlorine_coarse_tet.csv` and `outlet_chlorine_amr_nolayers.csv`), and `post/water_volume_check.png`.

2. **3D Offscreen ParaView Animation & Keyframes (`post/render_video.py`):**
   ```bash
   pvpython --force-offscreen-rendering post/render_video.py
   ```
   - Opens `case/case.foam` (requires reconstructed time steps via `reconstructPar`).
   - Renders translucent tank shell, `Y = 0` centerline slice with mesh edges (`alphaChlorine.water`), 3D chlorine plume threshold (`>= 0.005 kg/m³`), and `alpha.water = 0.5` free surface.
   - Exports `post/frame_0000s.png`, `frame_0125s.png`, `frame_0250s.png`, `frame_0500s.png` (scaled dynamically to `t_end`), and `post/chlorine_mixing_<t_end>s.ogv` (fallback `.avi`).

## Critical Pitfalls
- **Color Range Lock:** ParaView `LockDataRange` fails in headless `pvpython` 5.11.2; `post/render_video.py` sets `lut.AutomaticRescaleRangeMode = "Never"` and rescales `[0.0, 0.4]` **after** all `ColorBy(...)` calls.
- **Offscreen X11/EGL:** Always pass `--force-offscreen-rendering` to `pvpython` and ensure X11/offscreen display access is available if running inside a restricted sandbox.
- **Matplotlib Cache:** Set `MPLCONFIGDIR=/tmp/matplotlib` when running in read-only or ephemeral home environments.

## MCP Integration (`paraview`)
The `paraview` MCP server (`load_data`, `create_slice`, `create_isosurface`, `color_by`, `get_screenshot`, etc.) connects to a running ParaView Python/GUI session and wraps `paraview.simple` via `--system-site-packages`.

## Verification
Verify `post/outlet_chlorine.csv`, `post/outlet_chlorine_vs_time.png`, `post/water_volume_check.png`, the four `post/frame_*s.png` files, and `post/chlorine_mixing_*s.ogv` are non-empty and reflect the latest reconstructed `t_end`.
