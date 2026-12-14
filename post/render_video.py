"""Render 3D chlorine mixing animation (0-500 s) and keyframe PNGs using pvpython."""

import os
import sys

from paraview.simple import *

paraview.simple._DisableFirstRenderCameraReset()


def main() -> None:
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    case_foam = os.path.join(project_dir, "case", "case.foam")
    post_dir = os.path.join(project_dir, "post")
    os.makedirs(post_dir, exist_ok=True)

    if not os.path.isfile(case_foam):
        raise FileNotFoundError(f"Case file not found: {case_foam}")

    reader = OpenFOAMReader(registrationName="case.foam", FileName=case_foam)
    reader.MeshRegions = ["internalMesh"]
    reader.CellArrays = ["alpha.water", "chlorine.water", "alphaChlorine.water", "cellLevel", "U"]
    reader.UpdatePipeline()

    scene = GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    tk = GetTimeKeeper()
    timesteps = list(tk.TimestepValues)
    if not timesteps:
        raise RuntimeError("No timesteps found in OpenFOAM case")
    print(f"Loaded {len(timesteps)} timesteps: {timesteps[0]:.2f} s .. {timesteps[-1]:.2f} s")

    # Configure render view
    view = GetActiveViewOrCreate("RenderView")
    view.ViewSize = [1280, 720]
    view.Background = [0.10, 0.12, 0.16]
    view.BackgroundColorMode = "Single Color"
    view.OrientationAxesVisibility = 1

    # 1. Outer tank + pipes translucent wireframe/surface shell
    tank_surf = ExtractSurface(registrationName="TankShell", Input=reader)
    tank_disp = Show(tank_surf, view, "GeometryRepresentation")
    tank_disp.Representation = "Surface"
    tank_disp.ColorArrayName = [None, ""]
    tank_disp.DiffuseColor = [0.78, 0.82, 0.88]
    tank_disp.Opacity = 0.14

    # Color lookup table for chlorine concentration [0, 0.4 kg/m^3]
    lut = GetColorTransferFunction("alphaChlorine.water")
    lut.ApplyPreset("Turbo", True)
    lut.RescaleTransferFunction(0.0, 0.4)
    op_tf = GetOpacityTransferFunction("alphaChlorine.water")
    op_tf.RescaleTransferFunction(0.0, 0.4)

    # 2. Vertical slice through tank axis (Y = 0 plane, passes through inlet at theta=0)
    slice_y = Slice(registrationName="CenterSlice", Input=reader)
    slice_y.SliceType = "Plane"
    slice_y.SliceType.Origin = [0.0, 0.0, 3.5]
    slice_y.SliceType.Normal = [0.0, 1.0, 0.0]
    slice_disp = Show(slice_y, view, "GeometryRepresentation")
    slice_disp.Representation = "Surface With Edges"
    slice_disp.EdgeColor = [0.22, 0.25, 0.30]
    slice_disp.LineWidth = 0.5
    ColorBy(slice_disp, ("CELLS", "alphaChlorine.water"))
    slice_disp.SetScalarBarVisibility(view, True)
    slice_disp.Opacity = 0.85

    # 3. 3D chlorine plume threshold (alphaChlorine.water >= 0.005 kg/m^3)
    cell_to_pt = CellDatatoPointData(registrationName="CellToPoint", Input=reader)
    cell_to_pt.CellDataArraytoprocess = ["alpha.water", "alphaChlorine.water", "chlorine.water"]

    plume = Threshold(registrationName="ChlorinePlume", Input=cell_to_pt)
    plume.Scalars = ["POINTS", "alphaChlorine.water"]
    plume.ThresholdMethod = "Between"
    plume.LowerThreshold = 0.005
    plume.UpperThreshold = 1.0
    plume_disp = Show(plume, view, "UnstructuredGridRepresentation")
    plume_disp.Representation = "Surface"
    ColorBy(plume_disp, ("POINTS", "alphaChlorine.water"))
    plume_disp.Opacity = 0.65

    # 4. Water free surface contour (alpha.water = 0.5 at ~5.5 m)
    free_surf = Contour(registrationName="WaterSurface", Input=cell_to_pt)
    free_surf.ContourBy = ["POINTS", "alpha.water"]
    free_surf.Isosurfaces = [0.5]
    fs_disp = Show(free_surf, view, "GeometryRepresentation")
    fs_disp.Representation = "Surface"
    fs_disp.ColorArrayName = [None, ""]
    fs_disp.DiffuseColor = [0.25, 0.72, 0.95]
    fs_disp.Opacity = 0.28

    # Lock color range strictly to [0.0, 0.4] kg/m^3 after all ColorBy calls
    lut.AutomaticRescaleRangeMode = "Never"
    lut.RescaleTransferFunction(0.0, 0.4)
    op_tf.RescaleTransferFunction(0.0, 0.4)

    # Scalar bar formatting
    sb = GetScalarBar(lut, view)
    sb.Title = "Chlorine Concentration"
    sb.ComponentTitle = "[kg/m^3]"
    sb.TitleFontSize = 14
    sb.LabelFontSize = 12
    sb.TitleColor = [1.0, 1.0, 1.0]
    sb.LabelColor = [1.0, 1.0, 1.0]
    sb.WindowLocation = "Lower Right Corner"

    # Timestamp overlay
    ann_time = AnnotateTimeFilter(registrationName="TimeLabel", Input=reader)
    ann_time.Format = "Time: {time:.1f} s"
    ann_disp = Show(ann_time, view, "TextSourceRepresentation")
    ann_disp.FontSize = 18
    ann_disp.Color = [1.0, 1.0, 1.0]
    ann_disp.WindowLocation = "Upper Left Corner"

    # Camera angled to show the full 7 m tank height (z=0..7) and both pipes without cropping
    view.CameraPosition = [10.2, -11.8, 6.2]
    view.CameraFocalPoint = [0.1, 0.1, 3.5]
    view.CameraViewUp = [0.0, 0.0, 1.0]
    view.CameraViewAngle = 36.0
    Render()

    # Export keyframe PNGs scaled to simulation end time
    t_end = timesteps[-1]
    keyframes = [0.0, 0.25 * t_end, 0.5 * t_end, t_end]
    for target_t in keyframes:
        nearest = min(timesteps, key=lambda t: abs(t - target_t))
        scene.AnimationTime = nearest
        Render()
        png_path = os.path.join(post_dir, f"frame_{int(round(target_t)):04d}s.png")
        SaveScreenshot(png_path, view, ImageResolution=[1280, 720])
        print(f"Saved keyframe: {png_path} (t={nearest:.2f} s)")

    # Export 3D animation (.ogv, fallback to .avi if needed)
    tag = f"{int(round(t_end))}s"
    ogv_path = os.path.join(post_dir, f"chlorine_mixing_{tag}.ogv")
    avi_path = os.path.join(post_dir, f"chlorine_mixing_{tag}.avi")
    try:
        SaveAnimation(
            ogv_path,
            view,
            ImageResolution=[1280, 720],
            FrameRate=10,
            FrameWindow=[0, len(timesteps) - 1],
        )
        print(f"Saved 3D animation: {ogv_path} ({os.path.getsize(ogv_path)} bytes)")
    except Exception as exc:
        print(f"OGV export failed ({exc}); trying AVI fallback...", file=sys.stderr)
        SaveAnimation(
            avi_path,
            view,
            ImageResolution=[1280, 720],
            FrameRate=10,
            FrameWindow=[0, len(timesteps) - 1],
        )
        print(f"Saved 3D animation: {avi_path} ({os.path.getsize(avi_path)} bytes)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
