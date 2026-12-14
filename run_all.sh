#!/usr/bin/env bash
# End-to-end 3D CFD pipeline with Dynamic AMR:
# FreeCAD -> SALOME (patch STLs) -> blockMesh + snappyHexMesh -> OpenFOAM 14 AMR -> ParaView & Matplotlib
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="${1:-full}"   # Pass "smoke" for a 10 s check or "full" for the 9000 s simulation
OPENFOAM_BASHRC="${OPENFOAM_BASHRC:-/opt/openfoam14/etc/bashrc}"
NPROCS="${NPROCS:-20}"

echo "=== 1. Generating 3D CAD (STEP & STL) in FreeCAD ==="
printf "exec(open('%s/cad/create_tank.py').read(), {'__file__': '%s/cad/create_tank.py', '__name__': '__main__'})\n" \
    "$PROJECT_DIR" "$PROJECT_DIR" \
    | QT_QPA_PLATFORM=offscreen freecad -c

echo "=== 2. Exporting Named Boundary Patch STLs in SALOME ==="
salome -t "$PROJECT_DIR/mesh/export_patch_stls.py"

echo "=== 3. Building Hexahedral Base Mesh (blockMesh + snappyHexMesh) ==="
set +u
# shellcheck disable=SC1090
source "$OPENFOAM_BASHRC"
set -u

cd "$PROJECT_DIR/case"
rm -rf processor* postProcessing constant/polyMesh [1-9]* log.*
if [[ -d 0.orig ]]; then
    rm -rf 0
    cp -r 0.orig 0
fi

blockMesh
snappyHexMesh -overwrite
checkMesh
setFields
foamDictionary system/decomposeParDict -entry numberOfSubdomains -set "$NPROCS"
decomposePar -force

if [[ "$MODE" == "smoke" ]]; then
    foamDictionary system/controlDict -entry endTime -set 10
else
    foamDictionary system/controlDict -entry endTime -set 9000
fi

echo "=== 4. Running Parallel OpenFOAM 14 AMR Simulation ($NPROCS ranks) ==="
mpirun --use-hwthread-cpus -np "$NPROCS" foamRun -parallel > log.foamRun 2>&1

echo "=== 5. Reconstructing AMR Fields ==="
reconstructPar -fields '(alpha.water chlorine.water alphaChlorine.water cellLevel U)'

echo "=== 6. Generating ParaView 3D AMR Video & Outlet Comparison Plot ==="
MPLCONFIGDIR=/tmp/matplotlib python3 "$PROJECT_DIR/post/plot_outlet.py"
pvpython --force-offscreen-rendering "$PROJECT_DIR/post/render_video.py"

echo "=== Pipeline Complete ==="
