"""Generate 3D tetrahedral mesh (tank.unv) from tank.step using SALOME 9.16.0."""

import math
import os
import sys

import salome

salome.salome_init()

import GEOM
import SMESH
from salome.geom import geomBuilder
from salome.smesh import smeshBuilder


def main() -> None:
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    step_path = os.path.join(project_dir, "cad", "tank.step")
    unv_path = os.path.join(project_dir, "mesh", "tank.unv")

    if not os.path.isfile(step_path):
        raise FileNotFoundError(f"STEP file not found: {step_path}")

    geompy = geomBuilder.New()
    # Import STEP (ignoreUnits=False converts mm -> meters; verify via bounding box below)
    shape = geompy.ImportSTEP(step_path, False, False)

    xmin, xmax, ymin, ymax, zmin, zmax = geompy.BoundingBox(shape)
    if zmax > 100.0:
        print(f"Detected mm units on STEP import (zmax={zmax:.2f}); scaling by 0.001 to meters.")
        shape = geompy.MakeScaleTransform(shape, None, 0.001)
        xmin, xmax, ymin, ymax, zmin, zmax = geompy.BoundingBox(shape)

    geompy.addToStudy(shape, "TankSolid")
    print(
        f"SALOME bounding box (m): "
        f"X=[{xmin:.4f}, {xmax:.4f}], Y=[{ymin:.4f}, {ymax:.4f}], Z=[{zmin:.4f}, {zmax:.4f}]"
    )

    expected = [
        ("XMin", xmin, -2.0),
        ("XMax", xmax, 2.5),
        ("YMin", ymin, -2.0),
        ("YMax", ymax, 2.0),
        ("ZMin", zmin, 0.0),
        ("ZMax", zmax, 7.0),
    ]
    for name, val, target in expected:
        if abs(val - target) > 1e-2:
            raise RuntimeError(
                f"SALOME bounding box check failed for {name}: got {val:.4f}, expected {target:.4f}"
            )

    faces = geompy.ExtractShapes(shape, geompy.ShapeType["FACE"], True)
    print(f"Extracted {len(faces)} faces from solid.")

    theta_out = math.radians(140.0)
    inlet_target = (2.5, 0.0, 5.0)
    outlet_target = (2.5 * math.cos(theta_out), 2.5 * math.sin(theta_out), 1.0)

    inlet_faces = []
    outlet_faces = []
    top_faces = []
    wall_faces = []
    pipe_faces = []

    for idx, face in enumerate(faces):
        cdg = geompy.MakeCDG(face)
        cx, cy, cz = geompy.PointCoordinates(cdg)
        _, area, _ = geompy.BasicProperties(face)
        r_xy = math.hypot(cx, cy)

        d_in = math.sqrt((cx - inlet_target[0]) ** 2 + (cy - inlet_target[1]) ** 2 + (cz - inlet_target[2]) ** 2)
        d_out = math.sqrt((cx - outlet_target[0]) ** 2 + (cy - outlet_target[1]) ** 2 + (cz - outlet_target[2]) ** 2)

        if d_in < 0.05 and abs(area - 0.049087) < 0.01:
            inlet_faces.append(face)
            pipe_faces.append(face)
            label = "inlet"
        elif d_out < 0.05 and abs(area - 0.049087) < 0.01:
            outlet_faces.append(face)
            pipe_faces.append(face)
            label = "outlet"
        elif cz > 6.95 and abs(area - math.pi * 4.0) < 0.1:
            top_faces.append(face)
            label = "top"
        else:
            wall_faces.append(face)
            if r_xy > 2.02:
                pipe_faces.append(face)
            label = "walls"

        print(
            f"  Face {idx}: center=({cx:.4f}, {cy:.4f}, {cz:.4f}), "
            f"area={area:.5f} m^2 -> {label}"
        )

    if len(inlet_faces) != 1 or len(outlet_faces) != 1 or len(top_faces) != 1:
        raise RuntimeError(
            f"Unexpected boundary face counts: inlet={len(inlet_faces)}, "
            f"outlet={len(outlet_faces)}, top={len(top_faces)}, walls={len(wall_faces)}"
        )

    def make_group(name: str, sub_faces):
        grp = geompy.CreateGroup(shape, geompy.ShapeType["FACE"])
        geompy.UnionList(grp, sub_faces)
        geompy.addToStudyInFather(shape, grp, name)
        return grp

    grp_inlet = make_group("inlet", inlet_faces)
    grp_outlet = make_group("outlet", outlet_faces)
    grp_top = make_group("top", top_faces)
    grp_walls = make_group("walls", wall_faces)
    grp_pipes = make_group("pipe_faces", pipe_faces)

    smesh = smeshBuilder.New()
    mesh = smesh.Mesh(shape, "TankMesh")

    # Global NETGEN 1D-2D-3D
    algo_3d = mesh.Tetrahedron(algo=smeshBuilder.NETGEN_1D2D3D)
    params_3d = algo_3d.Parameters()
    params_3d.SetMinSize(0.045)
    params_3d.SetMaxSize(0.20)
    params_3d.SetGrowthRate(0.22)
    params_3d.SetFineness(2)  # Moderate
    params_3d.SetOptimize(1)
    params_3d.SetSecondOrder(0)
    params_3d.SetUseSurfaceCurvature(1)

    # Local 2D refinement on pipe caps and barrels
    algo_pipe = mesh.Triangle(algo=smeshBuilder.NETGEN_1D2D, geom=grp_pipes)
    params_pipe = algo_pipe.Parameters()
    params_pipe.SetMinSize(0.04)
    params_pipe.SetMaxSize(0.05)
    params_pipe.SetGrowthRate(0.20)
    params_pipe.SetFineness(2)
    params_pipe.SetOptimize(1)
    params_pipe.SetSecondOrder(0)

    print("Computing 3D tetrahedral mesh...")
    ok = mesh.Compute()
    if not ok:
        raise RuntimeError("SALOME mesh.Compute() failed")

    nb_nodes = mesh.NbNodes()
    nb_faces = mesh.NbTriangles()
    nb_vols = mesh.NbTetras()
    print(f"Mesh stats: nodes={nb_nodes}, triangles={nb_faces}, tetrahedra={nb_vols}")
    if nb_vols <= 0:
        raise RuntimeError("Generated mesh has zero tetrahedral volumes")

    mesh.GroupOnGeom(grp_inlet, "inlet", SMESH.FACE)
    mesh.GroupOnGeom(grp_outlet, "outlet", SMESH.FACE)
    mesh.GroupOnGeom(grp_top, "top", SMESH.FACE)
    mesh.GroupOnGeom(grp_walls, "walls", SMESH.FACE)

    mesh.ExportUNV(unv_path)
    print(f"Exported UNV mesh: {unv_path} ({os.path.getsize(unv_path)} bytes)")


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
