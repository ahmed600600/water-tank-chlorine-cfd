# Water Tank Chlorine Mixing — End-to-End 3D CFD Pipeline (`FreeCAD` + `SALOME` + `OpenFOAM 14` + `ParaView`)

A reproducible, fully scripted 3D transient multiphase Computational Fluid Dynamics (CFD) pipeline modeling chlorinated water mixing inside a cylindrical water storage tank (`D = 4.0 m`, `H = 7.0 m`, initial water fill `z = 5.5 m`), complete with **AI Agent Skills** (`.agents/skills/`) and automated **MCP Server** tooling (`freecad-mcp`, `salome-mcp`, `openfoam-mcp`, `paraview-mcp`).

```mermaid
flowchart LR
    A["FreeCAD<br/>cad/create_tank.py"] -->|"tank.step & tank.stl"| B["SALOME 9.16.0<br/>mesh/export_patch_stls.py"]
    B -->|"inlet/outlet/top/walls.stl"| C["OpenFOAM 14<br/>blockMesh + snappyHexMesh<br/>(4 layers + Level-2 VoF)"]
    C -->|"setFields + decomposePar<br/>20 MPI ranks"| D["foamRun -solver incompressibleVoF<br/>+ kOmegaSST + phaseScalarTransport<br/>+ 5-Field Dynamic AMR"]
    D -->|"reconstructPar + postProcessing"| E["ParaView pvpython<br/>3D Video + Keyframes"]
    D -->|"surfaceFieldValue + volFieldValue"| F["Matplotlib<br/>Outlet C(t) + Volume Drift"]
```

---

## Key Physics & Case Parameters

| Parameter | Value | Details |
|---|---|---|
| Tank Geometry | `D = 4.0 m`, `H = 7.0 m` | Vertical cylinder (`V = 87.93 m³`) |
| Initial Water Level | `h₀ = 5.5 m` | Initial water volume `69.034 m³`; air headspace `5.5 → 7.0 m` |
| Inlet Pipe | `d = 0.25 m`, `z = 5.0 m`, `θ = 0°` | Radial stub, `U_in = 0.5 m/s` (`Q = 24.54 L/s`, `C_in = 0.4 kg/m³`) |
| Outlet Pipe | `d = 0.25 m`, `z = 1.0 m`, `θ = 140°` | Radial stub, `U_out = 0.5 m/s` |
| Multiphase & Turbulence | `incompressibleVoF` + `kOmegaSST` | `water` / `air` (`σ = 0.07 N/m`), `Sc = 800`, `Sc_t = 0.7` |
| Mesh & Dynamic AMR | `310,409 → 444,305` cells | `4` wall/top layers, static Level-2 VoF zone + 5-field `refiner` AMR |

---

## Verified 500 s Simulation Results

- **Mesh Quality:** `310,409` base cells (`92.2%` hexahedra, `Mesh OK`, `0` illegal faces), peaking at `444,305` cells under Dynamic AMR.
- **Water Volume Conservation:** `69.03396 m³` (`t = 0 s`) → `69.09819 m³` (`t = 500 s`, **`+0.093%` drift**).
- **Scalar Boundedness:** `chlorine.water` remained strictly bounded in `[0.0, 0.4000056] kg/m³`.
- **3D Animation (`5.0–500.0 s`):** [post/chlorine_mixing_500s.ogv](post/chlorine_mixing_500s.ogv)

### 3-Way Mesh Sensitivity Comparison (`0 – 500 s`)

| Run | Mesh Cells | Wall Boundary Layers | Free-Surface Zone | `C_outlet(500 s)` | Data |
|---|---|---|---|---|---|
| Coarse Tet | `62,770` | None | None | `0.04896 kg/m³` | [outlet_chlorine_coarse_tet.csv](post/outlet_chlorine_coarse_tet.csv) |
| Hex + AMR | `105,097 → 220,709` | None | Dynamic AMR Level 1 | `0.07081 kg/m³` | [outlet_chlorine_amr_nolayers.csv](post/outlet_chlorine_amr_nolayers.csv) |
| **Layered Hex + Level-2 VoF + AMR** | **`310,409 → 444,305`** | **`4` on `walls`/`top`** | **Static Level 2 (`0.035 m`) + AMR** | **`0.05412 kg/m³`** | [outlet_chlorine.csv](post/outlet_chlorine.csv) |

### Plots & 3D Keyframes

| Outlet Breakthrough Comparison | Water Volume Conservation |
|---|---|
| ![Outlet Chlorine vs Time](post/outlet_chlorine_vs_time.png) | ![Water Volume Conservation](post/water_volume_check.png) |

| `t = 0 s` | `t = 125 s` |
|---|---|
| ![t = 0 s](post/frame_0000s.png) | ![t = 125 s](post/frame_0125s.png) |
| `t = 250 s` | `t = 500 s` |
| ![t = 250 s](post/frame_0250s.png) | ![t = 500 s](post/frame_0500s.png) |

---

## Prerequisites & Quickstart

### Software Requirements
- **FreeCAD** (`freecad` on `PATH` supporting headless `QT_QPA_PLATFORM=offscreen freecad -c`)
- **SALOME 9.16.0** (`salome` on `PATH`)
- **OpenFOAM 14** (`/opt/openfoam14/etc/bashrc`, override via `OPENFOAM_BASHRC`)
- **MPI** (`mpirun`, default `NPROCS=20`, override via `NPROCS`)
- **ParaView** (`pvpython`) & **Python 3** with `matplotlib`
- **uv** & **git** (for installing the MCP servers)

> See [tools/wrappers/](tools/wrappers/) for example `~/.local/bin/{freecad,salome}` launcher scripts.

### Run the Pipeline

```bash
# 1. Verify environment
./tools/check_env.sh

# 2. Run a fast 10-second smoke test
./run_all.sh smoke

# 3. Run the full simulation (default endTime = 9000 s, NPROCS=20)
NPROCS=20 ./run_all.sh full
```

To resume from an existing decomposed checkpoint (e.g., `500 s → 9000 s`), see Section 8 of [CASE_SETUP_AND_SUMMARY.md](CASE_SETUP_AND_SUMMARY.md).

---

## AI Agent Skills & MCP Servers

This repository includes Antigravity agent rules ([AGENTS.md](AGENTS.md)), five specialized workflow skills under [.agents/skills/](.agents/skills/), and an automated installer for the four CFD MCP servers:

- **Skills:**
  - [cfd-cad-freecad](.agents/skills/cfd-cad-freecad/SKILL.md) — FreeCAD headless CAD & mm→m STL export
  - [cfd-mesh-salome-snappy](.agents/skills/cfd-mesh-salome-snappy/SKILL.md) — SALOME boundary STLs & OpenFOAM `snappyHexMesh` layering
  - [cfd-openfoam-vof-amr](.agents/skills/cfd-openfoam-vof-amr/SKILL.md) — `incompressibleVoF` + `phaseScalarTransport` + 5-field Dynamic AMR
  - [cfd-post-paraview](.agents/skills/cfd-post-paraview/SKILL.md) — Offscreen `pvpython` rendering & Matplotlib post-processing
  - [cfd-mcp-setup](.agents/skills/cfd-mcp-setup/SKILL.md) — Installing and verifying the 4 CFD MCP servers

- **Install & Register MCP Servers (`freecad`, `openfoam`, `paraview`, `salome`):**
  ```bash
  ./tools/install_mcps.sh
  ./tools/check_env.sh
  ```
  See [mcp/README.md](mcp/README.md) and [mcp/mcp_config.template.json](mcp/mcp_config.template.json) for pinned upstream commits, patches, and manual client configuration.

---

## Repository Structure

```text
.
├── AGENTS.md                         # Project-level AI agent rules & invariants
├── CASE_SETUP_AND_SUMMARY.md         # Detailed physics, solver notes & troubleshooting log
├── LICENSE                           # MIT License
├── README.md                         # This overview
├── implementation_plan.md            # Original architectural design plan
├── run_all.sh                        # End-to-end CAD -> Mesh -> OpenFOAM -> Post pipeline
├── .agents/skills/                   # Antigravity workflow skills (5 skills)
├── cad/                              # FreeCAD generator script, STEP, and meter-scale STL
├── mesh/                             # SALOME boundary STL exporter & legacy UNV script
├── case/
│   ├── case.foam                     # ParaView reader handle
│   ├── 0.orig/                       # Clean ASCII initial & boundary fields
│   ├── constant/                     # Physical properties, dynamicMeshDict, geometry STLs
│   └── system/                       # blockMeshDict, snappyHexMeshDict, controlDict, schemes
├── mcp/                              # Portable MCP config template & documentation
├── tools/                            # install_mcps.sh, check_env.sh, patches/, wrappers/
└── post/                             # ParaView render script, Matplotlib plotter, CSVs, visuals
```
