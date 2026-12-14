"""Generate the 3D water tank geometry (STEP in mm, STL in meters) using FreeCAD."""

import math
import os
import sys

import FreeCAD
import MeshPart
import Part


def main() -> None:
    out_dir = os.path.dirname(os.path.abspath(__file__))
    step_path = os.path.join(out_dir, "tank.step")
    stl_path = os.path.join(out_dir, "tank.stl")

    # FreeCAD OpenCASCADE kernel works in mm internally.
    # Tank: D = 4.0 m (R = 2000 mm), H = 7.0 m (7000 mm), base at z = 0
    tank = Part.makeCylinder(
        2000.0,
        7000.0,
        FreeCAD.Vector(0.0, 0.0, 0.0),
        FreeCAD.Vector(0.0, 0.0, 1.0),
    )

    # Inlet pipe: d = 0.25 m (r = 125 mm), z = 5.0 m (5000 mm), theta = 0 deg
    # Starts at r = 1500 mm inside tank and extends to r = 2500 mm (0.5 m outside wall)
    inlet = Part.makeCylinder(
        125.0,
        1000.0,
        FreeCAD.Vector(1500.0, 0.0, 5000.0),
        FreeCAD.Vector(1.0, 0.0, 0.0),
    )

    # Outlet pipe: d = 0.25 m (r = 125 mm), z = 1.0 m (1000 mm), theta = 140 deg
    theta = math.radians(140.0)
    outlet_dir = FreeCAD.Vector(math.cos(theta), math.sin(theta), 0.0)
    outlet_start = outlet_dir * 1500.0 + FreeCAD.Vector(0.0, 0.0, 1000.0)
    outlet = Part.makeCylinder(
        125.0,
        1000.0,
        outlet_start,
        outlet_dir,
    )

    fused = tank.fuse([inlet, outlet]).removeSplitter()

    if len(fused.Solids) != 1:
        raise RuntimeError(f"Expected 1 solid after fuse, got {len(fused.Solids)}")
    if not fused.isValid():
        raise RuntimeError("Fused solid failed FreeCAD geometry validity check")

    fused.exportStep(step_path)

    # Tessellate fused solid in mm (5.0 mm = 0.005 m linear deflection),
    # then scale the triangle mesh by 0.001 so STL coordinates are in meters.
    mesh = MeshPart.meshFromShape(
        Shape=fused,
        LinearDeflection=5.0,
        AngularDeflection=0.1,
        Relative=False,
    )
    scale_mat = FreeCAD.Matrix()
    scale_mat.scale(0.001, 0.001, 0.001)
    mesh.transform(scale_mat)

    bb = mesh.BoundBox
    print(
        f"STL bounding box (m): "
        f"X=[{bb.XMin:.4f}, {bb.XMax:.4f}], "
        f"Y=[{bb.YMin:.4f}, {bb.YMax:.4f}], "
        f"Z=[{bb.ZMin:.4f}, {bb.ZMax:.4f}]"
    )

    expected = [
        ("XMin", bb.XMin, -2.0),
        ("XMax", bb.XMax, 2.5),
        ("YMin", bb.YMin, -2.0),
        ("YMax", bb.YMax, 2.0),
        ("ZMin", bb.ZMin, 0.0),
        ("ZMax", bb.ZMax, 7.0),
    ]
    for name, val, target in expected:
        if abs(val - target) > 1e-2:
            raise RuntimeError(
                f"Bounding box check failed for {name}: got {val:.5f}, expected {target:.5f}"
            )

    mesh.write(stl_path)

    print(f"Exported STEP: {step_path} ({os.path.getsize(step_path)} bytes)")
    print(
        f"Exported STL:  {stl_path} ({os.path.getsize(stl_path)} bytes, "
        f"{mesh.CountFacets} facets, watertight={mesh.isSolid()})"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
