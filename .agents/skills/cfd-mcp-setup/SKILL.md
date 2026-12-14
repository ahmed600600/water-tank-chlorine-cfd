---
name: cfd-mcp-setup
description: >-
  Use this skill when installing, patching, configuring, or troubleshooting the
  four CFD MCP servers (freecad, openfoam, paraview, salome) and CLI wrappers
  for this repository.
---

# CFD MCP Server Installation & Environment Verification

## Pinned MCP Servers
- `freecad-mcp` (`neka-nat/freecad-mcp` @ `72ec8af`)
- `salome-mcp` (`gnshb/salome-mcp` @ `f9ff494`)
- `openfoam-mcp` (`milsonson/openfoam-mcp` @ `1381bde`, requires `mcp<2` pin)
- `paraview-mcp` (`LLNL/paraview_mcp` @ `30242a0`, requires `--system-site-packages` for `paraview.simple` + `tools/patches/paraview_mcp_server.patch`)

## Automated Setup
1. **Install all 4 MCP servers and register them in `~/.gemini/config/mcp_config.json`:**
   ```bash
   ./tools/install_mcps.sh
   ```
   Useful environment overrides:
   - `CFD_MCPS_DIR` (default `$HOME/.local/share/cfd-mcps`)
   - `OPENFOAM_DIR` (default `/opt/openfoam14`)
   - `OPENFOAM_VERSION` (default `14`)
   - `MCP_CONFIG_PATH` (default `$HOME/.gemini/config/mcp_config.json`)
   Pass `--skip-config` to install virtualenvs without modifying `MCP_CONFIG_PATH`.

2. **Install CLI wrappers (if `freecad` / `salome` are not on `PATH`):**
   Copy and customize `tools/wrappers/freecad.example` and `tools/wrappers/salome.example` into `~/.local/bin/{freecad,salome}` (`chmod +x`).

3. **Verify full toolchain & MCP registration:**
   ```bash
   ./tools/check_env.sh
   ```

## Troubleshooting
- **`paraview-mcp` `FastMCP` error (`unexpected keyword argument 'system_prompt'`):** Re-apply `tools/patches/paraview_mcp_server.patch` (changes `system_prompt=default_prompt` to `instructions=default_prompt`).
- **`paraview-mcp` `No module named 'paraview'`:** Recreate `.venv` with `uv venv --system-site-packages .venv` so system `python3-paraview` packages are visible.
- **`openfoam-mcp` dependency incompatibility:** Ensure `"mcp<2"` is installed in `openfoam-mcp/.venv`.

## Verification
`./tools/check_env.sh` exits `0` with `0 failure(s)` and `0 warning(s)`.
