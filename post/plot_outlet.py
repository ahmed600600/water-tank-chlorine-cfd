"""Parse OpenFOAM postProcessing outputs and plot outlet chlorine concentration vs time."""

import csv
import os
import sys

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def parse_dat(filepath: str) -> list[list[float]]:
    rows = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            rows.append([float(x) for x in parts])
    return rows


def main() -> None:
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    post_dir = os.path.join(project_dir, "post")
    os.makedirs(post_dir, exist_ok=True)

    outlet_dat = os.path.join(
        project_dir, "case", "postProcessing", "outletChlorine", "0", "surfaceFieldValue.dat"
    )
    vol_dat = os.path.join(
        project_dir, "case", "postProcessing", "waterVolume", "0", "volFieldValue.dat"
    )

    if not os.path.isfile(outlet_dat):
        raise FileNotFoundError(f"Missing outlet data file: {outlet_dat}")

    outlet_rows = parse_dat(outlet_dat)
    if not outlet_rows:
        raise RuntimeError(f"No data rows found in {outlet_dat}")

    times = [r[0] for r in outlet_rows]
    # Clip tiny numerical under/overshoots (< 1e-12) for clean display while keeping raw CSV
    c_out_raw = [r[1] for r in outlet_rows]
    alpha_out = [r[2] for r in outlet_rows]
    c_out = [max(0.0, v) for v in c_out_raw]

    csv_path = os.path.join(post_dir, "outlet_chlorine.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", "chlorine_outlet_kg_m3", "alpha_water_outlet"])
        for t, c, a in zip(times, c_out_raw, alpha_out):
            writer.writerow([f"{t:.6g}", f"{c:.6e}", f"{a:.6f}"])

    # Outlet chlorine concentration plot
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=180)

    coarse_csv = os.path.join(post_dir, "outlet_chlorine_coarse_tet.csv")
    if os.path.isfile(coarse_csv):
        c_times, c_vals = [], []
        with open(coarse_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                c_times.append(float(row["time_s"]))
                c_vals.append(max(0.0, float(row["chlorine_outlet_kg_m3"])))
        if c_times:
            ax.plot(
                c_times,
                c_vals,
                color="#6c757d",
                linestyle="--",
                linewidth=1.6,
                alpha=0.85,
                label="Coarse Tet Mesh (62.8k cells)",
            )

    nolayer_csv = os.path.join(post_dir, "outlet_chlorine_amr_nolayers.csv")
    if os.path.isfile(nolayer_csv):
        n_times, n_vals = [], []
        with open(nolayer_csv, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                n_times.append(float(row["time_s"]))
                n_vals.append(max(0.0, float(row["chlorine_outlet_kg_m3"])))
        if n_times:
            ax.plot(
                n_times,
                n_vals,
                color="#f4a261",
                linestyle="-.",
                linewidth=1.8,
                alpha=0.9,
                label="Hex + AMR (no layers, 105k–221k)",
            )

    ax.plot(times, c_out, color="#0077b6", linewidth=2.3, label="Layered Hex + Level-2 VoF + AMR")
    ax.axhline(0.4, color="#d62828", linestyle=":", linewidth=1.3, label="Inlet Concentration (0.4 kg/m³)")

    c_final = c_out[-1]
    c_max = max(c_out)
    ax.annotate(
        f"t = {times[-1]:.1f} s\nC = {c_final:.4f} kg/m³",
        xy=(times[-1], c_final),
        xytext=(max(times[0], times[-1] * 0.72), max(c_max * 1.15, 0.05)),
        arrowprops={"arrowstyle": "->", "color": "#023e8a", "lw": 1.2},
        fontsize=10,
        bbox={"boxstyle": "round,pad=0.35", "fc": "#f0f8ff", "ec": "#0077b6"},
    )

    t_end = max(times[-1], 1.0)
    ax.set_title(
        f"Outlet Chlorine Concentration vs. Time (0 – {int(round(t_end))} s)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Time [s]", fontsize=11)
    ax.set_ylabel("Chlorine Concentration [kg/m³]", fontsize=11)
    ax.set_xlim(0, t_end)
    ax.set_ylim(0, max(0.44, c_max * 1.25))
    ax.grid(True, linestyle=":", alpha=0.65)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()

    plot_path = os.path.join(post_dir, "outlet_chlorine_vs_time.png")
    fig.savefig(plot_path)
    plt.close(fig)
    print(f"Saved outlet plot: {plot_path}")
    print(f"Saved outlet CSV:  {csv_path} ({len(times)} samples, final C={c_final:.6f} kg/m^3)")

    # Water volume conservation plot
    if os.path.isfile(vol_dat):
        vol_rows = parse_dat(vol_dat)
        if vol_rows:
            vt = [r[0] for r in vol_rows]
            vv = [r[1] for r in vol_rows]
            v0 = vv[0]
            drift_pct = [100.0 * (v - v0) / v0 for v in vv]

            fig, ax = plt.subplots(figsize=(9, 4.5), dpi=160)
            ax.plot(vt, vv, color="#2a9d8f", linewidth=2.0, marker="o", markersize=3)
            ax.axhline(v0, color="#264653", linestyle="--", linewidth=1.1, label=f"Initial Water Volume ({v0:.3f} m³)")
            ax.set_title(
                f"Tank Water Volume Conservation (Max Drift: {max(abs(d) for d in drift_pct):.3f}%)",
                fontsize=12,
                fontweight="bold",
            )
            ax.set_xlabel("Time [s]", fontsize=11)
            ax.set_ylabel("Water Volume [m³]", fontsize=11)
            ax.set_ylim(v0 * 0.98, v0 * 1.02)
            ax.grid(True, linestyle=":", alpha=0.65)
            ax.legend(loc="best")
            fig.tight_layout()

            vol_plot_path = os.path.join(post_dir, "water_volume_check.png")
            fig.savefig(vol_plot_path)
            plt.close(fig)
            print(f"Saved volume check plot: {vol_plot_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
