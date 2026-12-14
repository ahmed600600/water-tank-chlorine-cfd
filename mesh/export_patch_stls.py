"""Export named boundary patch STLs (in meters) from tank.step using SALOME 9.16.0."""

import math
import os
import sys

import salome

salome.salome_init()

import GEOM
from salome.geom import geomBuilder


def rewrite_stl_solid_name(stl_path: str, patch_name: str) -> None:
    with open(stl_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    if not lines:
        raise RuntimeError(f"Empty STL file: {stl_path}")
    lines[0] = f"solid {patch_name}\n"
    for i in range(len(lines) - 1, -1, -1):
        if lines[i].lstrip().startswith("endsolid"):
            lines[i] = f"endsolid {patch_name}\n"
            break
    with open(stl_path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def main() -> None:
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    step_path = os.path.join(project_dir, "cad", "tank.step")
    geom_dir = os.path.join(project_dir, "case", "constant", "geometry")
    os.makedirs(geom_dir, exist_ok=True)

    if not os.path.isfile(step_path):
        raise FileNotFoundError(f"STEP file not found: {step_path}")

    geompy = geomBuilder.New()
    shape = geompy.ImportSTEP(step_path, False, False)

    xmin, xmax, ymin, ymax, zmin, zmax = geompy.BoundingBox(shape)
    if zmax > 100.0:
        print(f"Detected mm units on STEP import (zmax={zmax:.2f}); scaling by 0.001 to meters.")
        shape = geompy.MakeScaleTransform(shape, None, 0.001)
        xmin, xmax, ymin, ymax, zmin, zmax = geompy.BoundingBox(shape)

    print(
        f"SALOME bounding box (m): "
        f"X=[{xmin:.4f}, {xmax:.4f}], Y=[{ymin:.4f}, {ymax:.4f}], Z=[{zmin:.4f}, {zmax:.4f}]"
    )

    faces = geompy.ExtractShapes(shape, geompy.ShapeType["FACE"], True)
    theta_out = math.radians(140.0)
    inlet_target = (2.5, 0.0, 5.0)
    outlet_target = (2.5 * math.cos(theta_out), 2.5 * math.sin(theta_out), 1.0)

    groups = {"inlet": [], "outlet": [], "top": [], "walls": []}
    for face in faces:
        cdg = geompy.MakeCDG(face)
        cx, cy, cz = geompy.PointCoordinates(cdg)
        _, area, _ = geompy.BasicProperties(face)

        d_in = math.sqrt((cx - inlet_target[0]) ** 2 + (cy - inlet_target[1]) ** 2 + (cz - inlet_target[2]) ** 2)
        d_out = math.sqrt((cx - outlet_target[0]) ** 2 + (cy - outlet_target[1]) ** 2 + (cz - outlet_target[2]) ** 2)

        if d_in < 0.05 and abs(area - 0.049087) < 0.01:
            groups["inlet"].append(face)
        elif d_out < 0.05 and abs(area - 0.049087) < 0.01:
            groups["outlet"].append(face)
        elif cz > 6.95 and abs(area - math.pi * 4.0) < 0.1:
            groups["top"].append(face)
        else:
            groups["walls"].append(face)

    if len(groups["inlet"]) != 1 or len(groups["outlet"]) != 1 or len(groups["top"]) != 1:
        raise RuntimeError(f"Unexpected boundary face counts: { {k: len(v) for k, v in groups.items()} }")

    for name, sub_faces in groups.items():
        grp = geompy.CreateGroup(shape, geompy.ShapeType["FACE"])
        geompy.UnionList(grp, sub_faces)
        stl_path = os.path.join(geom_dir, f"{name}.stl")
        # Export ASCII STL with 0.002 m deflection
        geompy.ExportSTL(grp, stl_path, True, 0.002, False)
        rewrite_stl_solid_name(stl_path, name)
        print(f"Exported {name}.stl: {stl_path} ({os.path.getsize(stl_path)} bytes, {len(sub_faces)} face(s))")


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
