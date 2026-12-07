"""Figures for the README of this test case (written to img/).

Run with the palace venv after the models are solved:  python make_figures.py
First make the layout screenshot:  python -m gds_viewer layout/npn13G2_Nx4.gds --screenshot img/layout_Nx4_raw.png
    --width 1400 --fill-alpha 0.3
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.tri as mtri  # noqa: E402
import numpy as np  # noqa: E402
import pyvista as pv  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
BLUE = "#257de0"      # categorical slot 1
ORANGE = "#f47230"    # categorical slot 2
CMAP = "Oranges"      # sequential, one hue
T_BACK = 298.0
Z_SI_TOP = 734.27     # um, top of Activ (silicon surface) with total_thickness = 750
NX = [1, 4, 8, 10]
MESHES = [(0.25, "_mesh0.25"), (0.125, ""), (0.0625, "_mesh0.0625"), (0.03125, "_mesh0.03125")]   # um, name suffix
FINEST = "_mesh0.03125"   # temperature maps
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def pdk_rth(nx):
    return 3260.0 * (4.0 / np.asarray(nx, dtype=float)) ** 0.9


def read_result(name):
    """Rth (mean, peak) of the model npn13G2_Nx<N>_thermal<suffix>, in models/Nx<N>/."""
    with open(testcase_tools.temperatures_csv(HERE, name.split("_")[1], name)) as f:
        row = next(csv.DictReader(line for line in f if not line.startswith("#")))
    p = float(row["power_W"])
    return float(row["dT_mean_K"]) / p, float(row["dT_max_K"]) / p


def extrapolate(values):
    """Converged value from the last three of a sequence that halves the mesh size each step (geometric series)."""
    a, b, c = values[-3:]
    r = (c - b) / (b - a)
    return c + (c - b) * r / (1 - r)


def mesh_series(nx):
    """Rth (mean, peak) for each mesh size in MESHES, coarse to fine."""
    return [read_result(f"npn13G2_Nx{nx}_thermal{suffix}") for _, suffix in MESHES]


def converged(nx):
    vals = mesh_series(nx)
    return extrapolate([v[0] for v in vals]), extrapolate([v[1] for v in vals])


def slope(values):
    """Exponent of a power law Rth ~ Nx^-n fitted to the values at NX."""
    return -np.polyfit(np.log(NX), np.log(values), 1)[0]


# ---------------------------------------------------------------- Rth vs Nx
def fig_rth():
    nx = NX
    res = [converged(n) for n in nx]
    mean = [r[0] for r in res]
    peak = [r[1] for r in res]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    xs = np.linspace(1, 10, 100)
    ax.plot(xs, pdk_rth(xs), color=TEXT2, lw=2, ls="--", label="PDK model: 3260 K/W · (4/Nx)^0.9")
    ax.plot(nx, peak, color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2, label="simulation, peak temperature")
    ax.plot(nx, mean, color=ORANGE, lw=2, marker="o", ms=8, mec="white", mew=2, label="simulation, mean temperature")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(nx)
    ax.set_xticklabels([str(n) for n in nx])
    ax.set_yticks([1000, 2000, 5000, 10000])
    ax.set_yticklabels(["1000", "2000", "5000", "10000"])
    ax.minorticks_off()
    ax.set_xlabel("number of emitters Nx")
    ax.set_ylabel("thermal resistance (K/W)")
    ax.grid(True, color=GRID, lw=1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.annotate("peak", (10, peak[-1]), xytext=(8, 4), textcoords="offset points", color=TEXT, va="bottom")
    ax.annotate("mean", (10, mean[-1]), xytext=(8, -4), textcoords="offset points", color=TEXT, va="top")
    ax.annotate("PDK", (1, pdk_rth(1)), xytext=(8, 2), textcoords="offset points", color=TEXT, va="bottom")
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    ax.set_title("Simulation: converged values, extrapolated from four mesh sizes", color=TEXT, fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "rth_vs_nx.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- mesh convergence
def fig_convergence():
    fig, axes = plt.subplots(1, 4, figsize=(14, 3.9))
    h = [m[0] for m in MESHES]
    for ax, nx in zip(axes, NX):
        vals = mesh_series(nx)
        mean = [v[0] for v in vals]
        peak = [v[1] for v in vals]
        pdk = float(pdk_rth(nx))
        ax.axhline(pdk, color=TEXT2, lw=2, ls="--")
        ax.text(0.29, pdk, f" PDK {pdk:,.0f}", color=TEXT, va="bottom", ha="left", fontsize=9)
        ax.plot(h, peak, color=BLUE, lw=2, marker="o", ms=8, mec="white", mew=2, label="peak")
        ax.plot(h, mean, color=ORANGE, lw=2, marker="o", ms=8, mec="white", mew=2, label="mean")
        for v, color in ((peak, BLUE), (mean, ORANGE)):
            conv = extrapolate(v)
            ax.plot([0.03125, 0.022], [v[-1], conv], color=color, lw=1.5, ls=":")
            ax.plot([0.022], [conv], marker="D", ms=6, color=color, mec="white", mew=1.5)
        ax.set_xscale("log")
        ax.set_xticks([0.25, 0.125, 0.0625, 0.03125])
        ax.set_xticklabels(["0.25", "0.125", "0.0625", "0.031"])
        ax.minorticks_off()
        ax.set_xlim(0.3, 0.018)
        lo, hi = min(mean + [pdk]), max(peak + [extrapolate(peak), pdk])
        ax.set_ylim(lo - 0.06 * (hi - lo), hi + 0.12 * (hi - lo))
        ax.set_xlabel("mesh size at the heat source (µm)")
        ax.set_title(f"Nx = {nx}", color=TEXT, fontsize=11)
        ax.grid(True, color=GRID, lw=1)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
    axes[0].set_ylabel("thermal resistance (K/W)")
    axes[0].legend(frameon=False, loc="lower right", fontsize=9)
    axes[-1].text(0.022, converged(NX[-1])[1], "converged\n(extrapolated)", fontsize=8, color=TEXT2,
                  ha="center", va="bottom")
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "rth_convergence.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- one emitter: papers vs. this test case
def fig_single_emitter():
    """Measured Rth of single heated SG13S emitters (Korndoerfer et al., SiRF 2018, Table II: centre emitter of
    MFT and MTA) next to the npn13G2 Nx = 1 simulation and the PDK model."""
    mean1, peak1 = converged(1)
    rows = [  # label, low, high, color, kind
        ("SG13S, 0.12 × 0.48 µm\nmeasured", 11500, 11900, BLUE, "range"),
        ("SG13S, 0.12 × 0.84 µm\nmeasured", 9040, 9170, BLUE, "range"),
        ("npn13G2, 0.07 × 0.9 µm\nsimulated, mean to peak", mean1, peak1, ORANGE, "range"),
        ("npn13G2, 0.07 × 0.9 µm\nPDK model", float(pdk_rth(1)), float(pdk_rth(1)), TEXT2, "point"),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for i, (label, lo, hi, color, kind) in enumerate(rows):
        y = len(rows) - 1 - i
        if kind == "range" and hi > lo:
            ax.plot([lo, hi], [y, y], color=color, lw=6, solid_capstyle="round", alpha=0.5)
        ax.plot([lo, hi] if kind == "range" else [lo], [y, y] if kind == "range" else [y], "o", color=color, ms=8,
                mec="white", mew=2)
        text = f"{lo:,.0f}" if hi == lo else f"{lo:,.0f} to {hi:,.0f}"
        ax.annotate(text + " K/W", (hi, y), xytext=(10, 0), textcoords="offset points", va="center", color=TEXT,
                    fontsize=9)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in reversed(rows)])
    ax.set_xlim(8000, 13500)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("thermal resistance of one heated emitter (K/W)")
    ax.grid(True, axis="x", color=GRID, lw=1)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "single_emitter_vs_papers.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- model sketch
def fig_sketch():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.15, 1]})

    # left: the whole model, not to scale
    a.set_xlim(-0.2, 10.6)
    a.set_ylim(-1.4, 9.4)
    a.axis("off")
    a.set_title("The whole model (not to scale)", color=TEXT, fontsize=11, pad=14)
    a.add_patch(Rectangle((0, 0), 10, 5.6, fc="#dceefe", ec=TEXT2))
    a.add_patch(Rectangle((0, 5.6), 10, 0.9, fc="#f3f3f3", ec=TEXT2))
    a.add_patch(Rectangle((0, 6.5), 10, 1.6, fc="white", ec=TEXT2, ls=":"))
    a.text(5, 2.8, "silicon substrate, 750 µm", ha="center", va="center")
    a.text(5, 6.05, "oxide with metal layers, 16 µm", ha="center", va="center", fontsize=9)
    a.text(5, 7.3, "air, 200 µm", ha="center", va="center", color=TEXT2)
    a.add_patch(Rectangle((4.7, 5.45), 0.6, 0.3, fc=ORANGE, ec=TEXT))
    a.annotate("npn13G2\n(heat source)", (5.3, 5.6), xytext=(7.2, 4.4), ha="center",
               arrowprops=dict(arrowstyle="-", color=TEXT2))
    for x0, x1 in ((4.6, 2.6), (5.0, 5.0), (5.4, 7.4)):
        a.add_patch(FancyArrowPatch((x0, 5.3), (x1, 0.6), arrowstyle="-|>", mutation_scale=14, color=ORANGE, lw=1.5))
    a.plot([0, 10], [0, 0], color=BLUE, lw=5, solid_capstyle="butt")
    a.text(5, -0.45, "backside held at 298 K (heat sink)", ha="center", va="top", color=TEXT)
    a.text(-0.1, 2.8, "no heat flow", rotation=90, ha="right", va="center", color=TEXT2, fontsize=9)
    a.text(10.1, 2.8, "no heat flow", rotation=90, ha="left", va="center", color=TEXT2, fontsize=9)
    a.annotate("", (0, 8.4), (10, 8.4), arrowprops=dict(arrowstyle="<->", color=TEXT2))
    a.text(5, 8.45, "1000 µm", ha="center", va="bottom", color=TEXT2)

    # right: one emitter, to scale in um
    b.set_title("Close-up of one emitter (to scale)", color=TEXT, fontsize=11)
    b.set_xlim(-0.9, 0.9)
    b.set_ylim(-0.55, 1.25)
    b.set_aspect("equal")
    b.add_patch(Rectangle((-0.9, -0.55), 1.8, 0.55, fc="#dceefe", ec="none"))
    b.add_patch(Rectangle((-0.9, 0), 1.8, 1.25, fc="#f3f3f3", ec="none"))
    b.add_patch(Rectangle((-0.6, 0.64), 1.2, 0.42, fc="#9dc8f7", ec=TEXT2))
    b.add_patch(Rectangle((-0.035, 0), 0.07, 0.64, fc="#8c8c8c", ec=TEXT2))
    b.add_patch(Rectangle((-0.085, -0.04), 0.17, 0.04, fc=ORANGE, ec=TEXT))
    b.text(0, 0.85, "Metal1 (emitter wiring)", ha="center", va="center", fontsize=9)
    b.text(-0.85, -0.3, "silicon", va="center", fontsize=9)
    b.text(-0.85, 0.3, "oxide", va="center", fontsize=9, color=TEXT2)
    b.annotate("emitter contact\n(tungsten, 0.07 µm wide)", (0.035, 0.4), xytext=(0.25, 0.32), fontsize=9,
               va="center", arrowprops=dict(arrowstyle="-", color=TEXT2))
    b.annotate("heat source: 0.17 µm wide,\n40 nm thick, top of the silicon", (0.085, -0.03), xytext=(0.2, -0.3),
               fontsize=9, va="center", arrowprops=dict(arrowstyle="-", color=TEXT2))
    b.set_xlabel("x (µm)")
    b.set_ylabel("height above silicon surface (µm)")
    for s in ("top", "right"):
        b.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "model_sketch.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- layout
def fig_layout():
    """gds_viewer's screenshot of layout/npn13G2_Nx4.gds (img/layout_Nx4_raw.png) with um axes and labels. The screenshot
    spans exactly the cell's bounding box."""
    raw = plt.imread(os.path.join(IMG, "layout_Nx4_raw.png"))
    x0, y0, x1, y1 = -3.35, -3.33, 8.9, 3.78
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.imshow(raw, extent=(x0, x1, y0, y1))
    for i, xe in enumerate([0.0, 1.85, 3.7, 5.55]):
        ax.annotate("emitters" if i == 0 else "", (xe, 0.45), xytext=(1.0, 4.6), ha="center", color=TEXT,
                    arrowprops=dict(arrowstyle="-", color=TEXT2, lw=1))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, 5.4)
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "layout_Nx4.png"), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- temperature maps
def load(nx):
    mesh = pv.read(testcase_tools.result_vtu(HERE, f"Nx{nx}", f"npn13G2_Nx{nx}_thermal{FINEST}"))
    mesh.points = mesh.points * 1e6          # m -> um
    return mesh


def tri_plot(ax, sl, ix, iy, vmax, y_offset=0.0):
    sl = sl.triangulate()
    faces = sl.faces.reshape(-1, 4)[:, 1:]
    tri = mtri.Triangulation(sl.points[:, ix], sl.points[:, iy] - y_offset, faces)
    return ax.tripcolor(tri, sl.point_data["temperature"] - T_BACK, cmap=CMAP, vmin=0, vmax=vmax,
                        shading="gouraud", rasterized=True)


def fig_top():
    bboxes = {1: (-3.35, 3.35), 4: (-3.35, 8.9), 10: (-3.35, 20.0)}
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), gridspec_kw={"width_ratios": [1, 1.4, 2.6]})
    for ax, nx in zip(axes, (1, 4, 10)):
        sl = load(nx).slice(normal="z", origin=(0, 0, Z_SI_TOP - 0.02))
        im = tri_plot(ax, sl, 0, 1, 16)
        x0, x1 = bboxes[nx]
        ax.set_xlim(x0 - 2, x1 + 2)
        ax.set_ylim(-5, 5)
        ax.set_aspect("equal")
        ax.set_title(f"Nx = {nx}, {nx} mW", color=TEXT, fontsize=11)
        ax.set_xlabel("x (µm)")
    axes[0].set_ylabel("y (µm)")
    cb = fig.colorbar(im, ax=axes, shrink=0.85, pad=0.02)
    cb.set_label("temperature rise (K)")
    fig.savefig(os.path.join(IMG, "temperature_top.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_section():
    sl = load(4).slice(normal="y", origin=(0, 0.0, 0))
    fig, ax = plt.subplots(figsize=(9, 3.6))
    im = tri_plot(ax, sl, 0, 2, 14, y_offset=Z_SI_TOP)
    ax.set_xlim(-6, 11.5)
    ax.set_ylim(-6, 3)
    ax.set_aspect("equal")
    ax.axhline(0, color=TEXT2, lw=0.8, ls=":")
    ax.text(-5.8, 0.15, "silicon surface", color=TEXT2, fontsize=9, va="bottom")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("height above silicon surface (µm)")
    ax.set_title("Nx = 4, 4 mW: vertical cut through the emitters", color=TEXT, fontsize=11)
    cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.02)
    cb.set_label("temperature rise (K)")
    fig.savefig(os.path.join(IMG, "temperature_section.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_layout()
    fig_rth()
    fig_convergence()
    fig_single_emitter()
    fig_sketch()
    fig_top()
    fig_section()
    print("Nx | " + " | ".join(f"mesh {m[0]:g}" for m in MESHES) + " | converged | PDK   (mean / peak, K/W)")
    for nx in NX:
        vals = mesh_series(nx)
        conv = converged(nx)
        print(f"{nx:2d} | " + " | ".join(f"{v[0]:.0f} / {v[1]:.0f}" for v in vals)
              + f" | {conv[0]:.0f} / {conv[1]:.0f} | {float(pdk_rth(nx)):.0f}")
    conv = [converged(n) for n in NX]
    print(f"slope n in Rth ~ Nx^-n (converged): mean {slope([c[0] for c in conv]):.3f}, "
          f"peak {slope([c[1] for c in conv]):.3f}")
    print("written:", sorted(os.listdir(IMG)))
