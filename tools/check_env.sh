#!/usr/bin/env bash
# Verify CLI tools, OpenFOAM 14 binaries, Python packages, and installed CFD MCP servers.
set -euo pipefail

CFD_MCPS_DIR="${CFD_MCPS_DIR:-$HOME/.local/share/cfd-mcps}"
OPENFOAM_DIR="${OPENFOAM_DIR:-/opt/openfoam14}"
MCP_CONFIG_PATH="${MCP_CONFIG_PATH:-$HOME/.gemini/config/mcp_config.json}"

failures=0
warnings=0

pass() { printf "[PASS] %s\n" "$1"; }
warn() { printf "[WARN] %s\n" "$1"; warnings=$((warnings + 1)); }
fail() { printf "[FAIL] %s\n" "$1"; failures=$((failures + 1)); }

echo "=== Core CLI Tools ==="
for cmd in git uv python3 freecad salome pvpython mpirun; do
    if command -v "$cmd" >/dev/null 2>&1; then
        pass "$cmd -> $(command -v "$cmd")"
    else
        fail "$cmd not found on PATH"
    fi
done

echo ""
echo "=== Python Dependencies ==="
if python3 -c "import matplotlib" >/dev/null 2>&1; then
    pass "python3 matplotlib available"
else
    fail "python3 matplotlib not importable"
fi

echo ""
echo "=== OpenFOAM Environment ==="
if [[ -f "$OPENFOAM_DIR/etc/bashrc" ]]; then
    pass "Found $OPENFOAM_DIR/etc/bashrc"
    set +u
    # shellcheck disable=SC1091
    source "$OPENFOAM_DIR/etc/bashrc"
    set -u
    for tool in blockMesh snappyHexMesh checkMesh setFields decomposePar foamRun reconstructPar foamDictionary; do
        if command -v "$tool" >/dev/null 2>&1; then
            pass "OpenFOAM tool: $tool"
        else
            fail "OpenFOAM tool missing after sourcing bashrc: $tool"
        fi
    done
else
    fail "OpenFOAM bashrc not found at $OPENFOAM_DIR/etc/bashrc"
fi

echo ""
echo "=== Installed MCP Servers ($CFD_MCPS_DIR) ==="
if [[ -x "$CFD_MCPS_DIR/freecad-mcp/.venv/bin/freecad-mcp" ]]; then
    pass "freecad-mcp executable present"
else
    fail "freecad-mcp executable missing ($CFD_MCPS_DIR/freecad-mcp/.venv/bin/freecad-mcp)"
fi

if [[ -x "$CFD_MCPS_DIR/salome-mcp/.venv/bin/salome-mcp" ]]; then
    pass "salome-mcp executable present"
else
    fail "salome-mcp executable missing ($CFD_MCPS_DIR/salome-mcp/.venv/bin/salome-mcp)"
fi

if [[ -x "$CFD_MCPS_DIR/openfoam-mcp/.venv/bin/python" && -f "$CFD_MCPS_DIR/openfoam-mcp/run_server.py" ]]; then
    pass "openfoam-mcp python + run_server.py present"
else
    fail "openfoam-mcp missing under $CFD_MCPS_DIR/openfoam-mcp"
fi

if [[ -x "$CFD_MCPS_DIR/paraview-mcp/.venv/bin/python" && -f "$CFD_MCPS_DIR/paraview-mcp/paraview_mcp_server.py" ]]; then
    if grep -q 'instructions=default_prompt' "$CFD_MCPS_DIR/paraview-mcp/paraview_mcp_server.py"; then
        pass "paraview-mcp present and patched (instructions=default_prompt)"
    else
        warn "paraview-mcp present but paraview_mcp_server.py patch not detected"
    fi
else
    fail "paraview-mcp missing under $CFD_MCPS_DIR/paraview-mcp"
fi

echo ""
echo "=== MCP Registration ($MCP_CONFIG_PATH) ==="
if [[ -f "$MCP_CONFIG_PATH" ]]; then
    if python3 - "$MCP_CONFIG_PATH" <<'PYEOF'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as f:
    cfg = json.load(f)
servers = cfg.get("mcpServers", {})
expected = ["freecad", "openfoam", "paraview", "salome"]
missing = [k for k in expected if k not in servers]
if missing:
    print("Missing keys:", ", ".join(missing))
    sys.exit(1)
PYEOF
    then
        pass "All 4 MCP servers registered in $MCP_CONFIG_PATH"
    else
        warn "One or more CFD MCP servers missing from $MCP_CONFIG_PATH"
    fi
else
    warn "MCP config file not found at $MCP_CONFIG_PATH"
fi

echo ""
echo "Summary: $failures failure(s), $warnings warning(s)."
if [[ "$failures" -gt 0 ]]; then
    exit 1
fi
