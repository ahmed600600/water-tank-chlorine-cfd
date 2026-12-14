#!/usr/bin/env bash
# Install and register the four pinned CFD MCP servers (freecad, openfoam, paraview, salome).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PATCH_FILE="$PROJECT_DIR/tools/patches/paraview_mcp_server.patch"

CFD_MCPS_DIR="${CFD_MCPS_DIR:-$HOME/.local/share/cfd-mcps}"
OPENFOAM_DIR="${OPENFOAM_DIR:-/opt/openfoam14}"
OPENFOAM_VERSION="${OPENFOAM_VERSION:-14}"
MCP_CONFIG_PATH="${MCP_CONFIG_PATH:-$HOME/.gemini/config/mcp_config.json}"

SKIP_CONFIG=0
for arg in "$@"; do
    case "$arg" in
        --skip-config)
            SKIP_CONFIG=1
            ;;
        -h|--help)
            cat <<EOF
Usage: $(basename "$0") [--skip-config]

Installs pinned freecad-mcp, openfoam-mcp, paraview-mcp, and salome-mcp into:
  CFD_MCPS_DIR=$CFD_MCPS_DIR

Options:
  --skip-config   Install MCP repositories and venvs without updating $MCP_CONFIG_PATH
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

for cmd in git uv python3; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: Required command '$cmd' not found on PATH." >&2
        exit 1
    fi
done

clone_or_checkout() {
    local repo_url="$1"
    local target_dir="$2"
    local commit="$3"

    if [[ -d "$target_dir/.git" ]]; then
        echo "Updating existing repo: $target_dir"
        git -C "$target_dir" fetch --tags origin
    else
        echo "Cloning $repo_url -> $target_dir"
        git clone "$repo_url" "$target_dir"
    fi
    git -C "$target_dir" checkout --quiet "$commit"
}

mkdir -p "$CFD_MCPS_DIR"

echo "=== 1/4 Installing freecad-mcp (72ec8af) ==="
FREECAD_DIR="$CFD_MCPS_DIR/freecad-mcp"
clone_or_checkout "https://github.com/neka-nat/freecad-mcp.git" "$FREECAD_DIR" "72ec8af"
(cd "$FREECAD_DIR" && uv sync)

echo "=== 2/4 Installing salome-mcp (f9ff494) ==="
SALOME_DIR="$CFD_MCPS_DIR/salome-mcp"
clone_or_checkout "https://github.com/gnshb/salome-mcp.git" "$SALOME_DIR" "f9ff494"
(cd "$SALOME_DIR" && uv sync)

echo "=== 3/4 Installing openfoam-mcp (1381bde, mcp<2) ==="
OPENFOAM_MCP_DIR="$CFD_MCPS_DIR/openfoam-mcp"
clone_or_checkout "https://github.com/milsonson/openfoam-mcp.git" "$OPENFOAM_MCP_DIR" "1381bde"
(
    cd "$OPENFOAM_MCP_DIR"
    uv venv --allow-existing .venv
    uv pip install --python .venv/bin/python -e . "mcp<2"
)

echo "=== 4/4 Installing paraview-mcp (30242a0, --system-site-packages + patch) ==="
PARAVIEW_DIR="$CFD_MCPS_DIR/paraview-mcp"
clone_or_checkout "https://github.com/LLNL/paraview_mcp.git" "$PARAVIEW_DIR" "30242a0"
if grep -q 'instructions=default_prompt' "$PARAVIEW_DIR/paraview_mcp_server.py"; then
    echo "paraview_mcp_server.py patch already applied."
else
    git -C "$PARAVIEW_DIR" apply "$PATCH_FILE"
    echo "Applied $PATCH_FILE to paraview_mcp_server.py."
fi
(
    cd "$PARAVIEW_DIR"
    uv venv --allow-existing --system-site-packages .venv
    uv pip install --python .venv/bin/python "mcp[cli]" httpx
)

if [[ "$SKIP_CONFIG" -eq 0 ]]; then
    echo "=== Registering MCP servers in $MCP_CONFIG_PATH ==="
    python3 - "$MCP_CONFIG_PATH" "$CFD_MCPS_DIR" "$OPENFOAM_DIR" "$OPENFOAM_VERSION" <<'PYEOF'
import json
import os
import sys

config_path, mcps_dir, foam_dir, foam_ver = sys.argv[1:5]
os.makedirs(os.path.dirname(os.path.abspath(config_path)), exist_ok=True)

data = {}
if os.path.isfile(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)

if not isinstance(data, dict):
    data = {}
servers = data.setdefault("mcpServers", {})
if not isinstance(servers, dict):
    servers = {}
    data["mcpServers"] = servers

servers.update({
    "freecad": {
        "command": f"{mcps_dir}/freecad-mcp/.venv/bin/freecad-mcp",
        "disabled": False,
    },
    "openfoam": {
        "command": f"{mcps_dir}/openfoam-mcp/.venv/bin/python",
        "args": [f"{mcps_dir}/openfoam-mcp/run_server.py"],
        "disabled": False,
        "env": {
            "FOAM_APPBIN": f"{foam_dir}/platforms/linux64GccDPInt32Opt/bin",
            "FOAM_TUTORIALS": f"{foam_dir}/tutorials",
            "OPENFOAM_MCP_TRANSPORT": "stdio",
            "WM_PROJECT_DIR": foam_dir,
            "WM_PROJECT_VERSION": foam_ver,
        },
    },
    "paraview": {
        "command": f"{mcps_dir}/paraview-mcp/.venv/bin/python",
        "args": [f"{mcps_dir}/paraview-mcp/paraview_mcp_server.py"],
        "disabled": False,
    },
    "salome": {
        "command": f"{mcps_dir}/salome-mcp/.venv/bin/salome-mcp",
        "disabled": False,
    },
})

with open(config_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\n")

print(f"Updated MCP config: {config_path}")
PYEOF
else
    echo "Skipped MCP config registration (--skip-config)."
fi

echo "=== MCP installation complete ==="
