# CFD MCP Servers Setup

This directory provides portable configuration templates and documentation for the four Model Context Protocol (MCP) servers used in this CFD pipeline:

| Server | Upstream Repository | Pinned Commit | License | Notes |
|---|---|---|---|---|
| `freecad` | [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp.git) | `72ec8af` (`v0.1.33`) | MIT | Installed via `uv sync` |
| `openfoam` | [milsonson/openfoam-mcp](https://github.com/milsonson/openfoam-mcp.git) | `1381bde` | Upstream | Requires `mcp<2` pin |
| `paraview` | [LLNL/paraview_mcp](https://github.com/LLNL/paraview_mcp.git) | `30242a0` | Upstream | Requires `--system-site-packages` (for system `paraview.simple`) + [paraview_mcp_server.patch](../tools/patches/paraview_mcp_server.patch) |
| `salome` | [gnshb/salome-mcp](https://github.com/gnshb/salome-mcp.git) | `f9ff494` | GPL-3.0-or-later | Installed via `uv sync` |

> **Note:** Each upstream MCP repository retains its own license when cloned and installed locally.

## Automated Installation

Run the installer script from the repository root:

```bash
./tools/install_mcps.sh
```

Environment variable overrides (with defaults):

- `CFD_MCPS_DIR="$HOME/.local/share/cfd-mcps"` — target directory for cloned MCP repositories and virtual environments
- `OPENFOAM_DIR="/opt/openfoam14"` — OpenFOAM installation root
- `OPENFOAM_VERSION="14"` — OpenFOAM version string (`WM_PROJECT_VERSION`)
- `MCP_CONFIG_PATH="$HOME/.gemini/config/mcp_config.json"` — MCP client configuration file to update

Pass `--skip-config` to install the virtual environments without editing `$MCP_CONFIG_PATH`:

```bash
./tools/install_mcps.sh --skip-config
```

## Environment Verification

Verify all CLI tools, MCP server entrypoints, and config entries:

```bash
./tools/check_env.sh
```

## Manual Registration

If you use another MCP client (such as Claude Desktop, Cursor, or another IDE), render [mcp_config.template.json](mcp_config.template.json) by substituting `${CFD_MCPS_DIR}`, `${OPENFOAM_DIR}`, and `${OPENFOAM_VERSION}` with your local paths and merge the `mcpServers` entries into your client's `mcp_config.json`.
