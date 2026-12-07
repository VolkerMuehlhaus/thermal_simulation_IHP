"""Figures for the README of this test case (written to img/).

First the layout screenshot:
    python -m gds_viewer layout/MFT2.gds --screenshot img/layout_MFT2_raw.png --width 1400 --fill-alpha 0.3
then, after the models are solved:  python make_figures.py
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.tri as mtri  # noqa: E402
import pyvista as pv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"      # categorical slot 1: peak
ORANGE = "#f47230"    # categorical slot 2: mean
CMAP = "Oranges"
T_BACK = 298.0
Z_SI_TOP = 734.27     # um, silicon surface with total_thickness = 750
MEASURED = {"MFT1": 11500, "MFT2": 9040}    # K/W, centre emitter, Korndoerfer et al. SiRF 2018, Table II
LENGTH = {"MFT1": 0.48, "MFT2": 0.84}
MESHES = [(0.25, "mesh0.25"), (0.125, "base"), (0.0625, "mesh0.0625"), (0.03125, "mesh0.03125")]
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def rth(name):
    """Rth (mean, peak) of the model <device>_<variant>, in models/<device>/."""
    with open(testcase_tools.temperatures_csv(HERE, name.split("_")[0], name)) as f:
        row = next(csv.DictReader(line for line in f if not line.startswith("#")))
    p = float(row["power_W"])
    return float(row["dT_mean_K"]) / p, float(row["dT_max_K"]) / p


def extrapolate(values):
    """Converged value from the last three of a sequence that halves the mesh size each step (geometric series)."""
    a, b, c = values[-3:]
    r = (c - b) / (b - a)
    return c + (c - b) * r / (1 - r)


def fig_layout():
    raw = plt.imread(os.path.join(IMG, "layout_MFT2_raw.png"))
    x0, y0, x1, y1 = -3.35, -3.3, 10.75, 3.75
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.imshow(raw, extent=(x0, x1, y0, y1))
    ax.annotate("heated", (3.7, 0.5), xytext=(3.7, 5.0), ha="center", color=TEXT, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2))
    for group, xtext in (((0.0, 1.85), 0.9), ((5.55, 7.4), 6.5)):
        for i, xe in enumerate(group):
            ax.annotate("not heated" if i == 0 else "", (xe, 0.5), xytext=(xtext, 4.6), ha="center", color=TEXT2,
                        arrowprops=dict(arrowstyle="-", color=TEXT2, lw=1))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, 5.8)
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "layout_MFT2.png"), dpi=150)
    plt.close(fig)


def fig_convergence():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=False)
    for ax, dev in zip(axes, ("MFT1", "MFT2")):
        h = [m[0] for m in MESHES]
        vals = [rth(f"{dev}_{m[1]}") for m in MESHES]
        mean = [v[0] for v in vals]
        peak = [v[1] for v in vals]
        ax.axhline(MEASURED[dev], color=TEXT2, lw=2, ls="--")
        ax.text(0.28, MEASURED[dev], f" measured {MEASURED[dev]:,} K/W", color=TEXT, va="bottom", ha="left",
                fontsize=9)
        ax.plot(h, peak, color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2, label="simulated, peak")
        ax.plot(h, mean, color=ORANGE, lw=2, marker="o", ms=8, mec="white", mew=2, label="simulated, mean")
        for vals_, color in ((peak, BLUE), (mean, ORANGE)):
            conv = extrapolate(vals_)
            ax.plot([0.03125, 0.022], [vals_[-1], conv], color=color, lw=1.5, ls=":")
            ax.plot([0.022], [conv], marker="D", ms=6, color=color, mec="white", mew=1.5)
        ax.text(0.022, extrapolate(peak), "converged\n(extrapolated)", fontsize=8, color=TEXT2, ha="center",
                va="bottom")
        ax.set_xscale("log")
        ax.set_xticks([0.25, 0.125, 0.0625, 0.03125])
        ax.set_xticklabels(["0.25", "0.125", "0.0625", "0.031"])
        ax.minorticks_off()
        ax.set_xlim(0.3, 0.018)
        ax.set_xlabel("mesh size at the heat source (µm)")
        ax.set_title(f"{dev}: emitter 0.12 × {LENGTH[dev]} µm", color=TEXT, fontsize=11)
        ax.grid(True, color=GRID, lw=1)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("thermal resistance (K/W)")
    axes[0].legend(frameon=False, loc="lower right", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "rth_convergence.png"), dpi=150)
    plt.close(fig)


def fig_temperature():
    mesh = pv.read(testcase_tools.result_vtu(HERE, "MFT2", "MFT2_mesh0.03125"))
    mesh.points = mesh.points * 1e6
    sl = mesh.slice(normal="z", origin=(0, 0, Z_SI_TOP - 0.02)).triangulate()
    faces = sl.faces.reshape(-1, 4)[:, 1:]
    tri = mtri.Triangulation(sl.points[:, 0], sl.points[:, 1], faces)
    fig, ax = plt.subplots(figsize=(9, 3.6))
    im = ax.tripcolor(tri, sl.point_data["temperature"] - T_BACK, cmap=CMAP, vmin=0, shading="gouraud",
                      rasterized=True)
    ax.set_xlim(-3, 10.4)
    ax.set_ylim(-3, 3)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.set_title("MFT2, centre emitter heated with 1 mW: temperature rise in the silicon surface", color=TEXT,
                 fontsize=11)
    cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.02)
    cb.set_label("temperature rise (K)")
    fig.savefig(os.path.join(IMG, "temperature_MFT2.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_layout()
    fig_convergence()
    fig_temperature()
    for dev in ("MFT1", "MFT2"):
        vals = [rth(f"{dev}_{m[1]}") for m in MESHES]
        for k, name in ((0, "mean"), (1, "peak")):
            conv = extrapolate([v[k] for v in vals])
            print(f"{dev} {name}: converged {conv:.0f} K/W ({100 * (conv / MEASURED[dev] - 1):+.1f} % vs measured)")
    print("written:", sorted(os.listdir(IMG)))
