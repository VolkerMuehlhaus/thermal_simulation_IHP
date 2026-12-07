"""Figures and the correction table of the footprint calibration (written to img/ and corrections.csv).

Run with the palace venv after the models are solved:  python make_figures.py

The reference is the fine-mesh result of the same transistors in ../../npn_vs_PDK/npn13G2_Rth_vs_Nx: the value
extrapolated from its four mesh sizes ("converged") and its 0.0625 um mesh. The coarse model is always read as the mean
temperature of the footprint (or of the bars), so
    R_corr = Rth_fine - Rth_coarse      (K/W, added:      T_device = T_footprint,mean + P * R_corr)
    F      = Rth_fine / Rth_coarse      (factor:          dT_device = F * dT_footprint,mean)
with Rth_fine from the mean or from the peak temperature of the fine model.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402
from build_models import NX_LIST, FOOTPRINTS, FOOTPRINT_TARGET, H_BARS, H_FOOTPRINT  # noqa: E402

REFERENCE = os.path.join(HERE, "..", "..", "npn_vs_PDK", "npn13G2_Rth_vs_Nx")
REF_MESHES = ("_mesh0.25", "", "_mesh0.0625", "_mesh0.03125")      # 0.25, 0.125, 0.0625, 0.03125 um
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
COLORS = {"fpbox": "#257de0", "fp2": "#f47230", "fp5": "#00b894", "fp10": "#f2a600", "bars": "#ee7fac"}  # slots 1-5
LABELS = {"bars": "heat bars", "fpbox": "footprint: bars' box", "fp2": "footprint ≥ 2 µm", "fp5": "footprint ≥ 5 µm",
          "fp10": "footprint ≥ 10 µm"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def reference(nx):
    """{'converged': (mean, peak), 'mesh0.0625': (mean, peak)} Rth in K/W of the fine models."""
    vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(REFERENCE, f"Nx{nx}", f"npn13G2_Nx{nx}_thermal{s}"))
            for s in REF_MESHES]
    return {"converged": tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1)),
            "mesh0.0625": vals[2]}


def coarse(nx, variant, target, h):
    """Rth in K/W from the mean temperature of the heat source body of a coarse model, None if not solved."""
    model = f"npn13G2_Nx{nx}_{variant}_{target}_h{h:g}"
    path = testcase_tools.temperatures_csv(HERE, f"Nx{nx}", model)
    return testcase_tools.read_rth(path)[0] if os.path.isfile(path) else None


def table():
    rows = []
    for nx in NX_LIST:
        ref = reference(nx)
        runs = [("bars", "HT", h) for h in H_BARS]
        runs += [(fp, FOOTPRINT_TARGET, h) for fp in FOOTPRINTS for h in H_FOOTPRINT]
        for variant, target, h in runs:
            rc = coarse(nx, variant, target, h)
            if rc is None:
                continue
            row = {"nx": nx, "variant": variant, "target": target, "h_um": h, "rth_coarse": round(rc, 1)}
            for name, (mean, peak) in ref.items():
                key = "" if name == "converged" else "_0.0625"
                row[f"rth_fine_mean{key}"] = round(mean, 1)
                row[f"rth_fine_peak{key}"] = round(peak, 1)
                row[f"r_corr_mean{key}"] = round(mean - rc, 1)
                row[f"r_corr_peak{key}"] = round(peak - rc, 1)
                row[f"f_mean{key}"] = round(mean / rc, 4)
                row[f"f_peak{key}"] = round(peak / rc, 4)
            rows.append(row)
    return rows


def write_csv(rows):
    path = os.path.join(HERE, "corrections.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("# npn13G2 in a coarse model: correction from the mean temperature of the coarse heat source to the "
                "device temperature of the fine model (../../npn_vs_PDK/npn13G2_Rth_vs_Nx).\n"
                "# rth_coarse: Rth of the coarse model's heat source body (mean temperature), K/W. rth_fine_*: fine "
                "model, extrapolated (no suffix) or at 0.0625 um mesh (_0.0625).\n"
                "# r_corr = rth_fine - rth_coarse (K/W, added); f = rth_fine / rth_coarse (factor). target: layer of the "
                "heat source, HT = HEAT_TRANSISTOR (40 nm, the bars), Activ (0.4 um, the footprints).\n")
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def series(rows, nx, variant, target, key):
    """(h, value) for all mesh sizes of a variant; NaN where the model is missing (failed to mesh), so that the line
    breaks there instead of bridging the gap."""
    hs = H_BARS if variant == "bars" else H_FOOTPRINT
    got = {r["h_um"]: r[key] for r in rows if r["nx"] == nx and r["variant"] == variant and r["target"] == target}
    return list(hs), [got.get(h, float("nan")) for h in hs]


def legend_below(fig, axes, ncol):
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=ncol, frameon=False, fontsize=9)


def style(ax):
    ax.set_xscale("log")
    ax.set_xticks([0.5, 1, 2, 5])
    ax.set_xticklabels(["0.5", "1", "2", "5"])
    ax.minorticks_off()
    ax.grid(True, color=GRID, lw=0.8)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)


def fig_rth(rows):
    """Rth of the coarse heat source vs mesh size, footprints on Activ and the bars, against the fine reference."""
    fig, axes = plt.subplots(1, len(NX_LIST), figsize=(13, 4), sharex=True)
    for ax, nx in zip(axes, NX_LIST):
        sub = [r for r in rows if r["nx"] == nx]
        if not sub:
            continue
        for variant in ("bars", *FOOTPRINTS):
            target = "HT" if variant == "bars" else "Activ"
            ax.plot(*series(rows, nx, variant, target, "rth_coarse"), color=COLORS[variant], lw=2, marker="o", ms=5,
                    label=LABELS[variant])
        mean = sub[0]["rth_fine_mean"]
        ax.axhline(mean, color=TEXT, lw=1.2, ls="--")
        ax.text(5.2, mean, "fine,\nconverged", fontsize=8, color=TEXT2, va="center")
        ax.set_title(f"Nx = {nx}", fontsize=10)
        ax.set_ylim(0, None)
        ax.set_xlabel("mesh size at the heat source h (µm)")
        style(ax)
    axes[0].set_ylabel("Rth from mean temperature (K/W)")
    legend_below(fig, axes, 5)
    fig.suptitle("Coarse model: heat bars and footprints on Activ (0.4 µm), vs. the fine reference", fontsize=11)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(IMG, "rth_vs_h.png"), dpi=150)
    plt.close(fig)


def fig_rcorr(rows):
    """R_corr (mean) vs mesh size for the footprints on Activ: flat means independent of the mesh."""
    fig, axes = plt.subplots(1, len(NX_LIST), figsize=(13, 4), sharex=True)
    for ax, nx in zip(axes, NX_LIST):
        for variant in FOOTPRINTS:
            ax.plot(*series(rows, nx, variant, "Activ", "r_corr_mean"), color=COLORS[variant], lw=2, marker="o",
                    ms=5, label=LABELS[variant])
        ax.set_title(f"Nx = {nx}", fontsize=10)
        ax.set_ylim(0, None)
        ax.set_xlabel("mesh size h (µm)")
        style(ax)
    axes[0].set_ylabel("R_corr = Rth_fine − Rth_coarse (K/W)")
    legend_below(fig, axes, 4)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(IMG, "rcorr_vs_h.png"), dpi=150)
    plt.close(fig)


# Sketch of the transistor and its heat sources (fig_sketch). Heights in um above the top of the EPI, from
# SG13G2_FEM_200um.xml: Activ 0-0.4 (in the bottom of the SiO2), HEAT_TRANSISTOR the top 40 nm of Activ, Cont and
# EMITTER_CONTACT 0.64 on top of Activ, Metal1 0.42 on top of Cont. gds2palace reads datatypes 0 and 20
# (settings['purpose']): the Activ under the emitters is on 1/20.
SKETCH_NX = 4
SKETCH_FOOTPRINT = "fp10"
Z_ACTIV, Z_HT, Z_CONT, Z_M1 = (0.0, 0.4), (0.36, 0.4), (0.4, 1.04), (1.04, 1.46)
SKETCH_LAYERS = {"Activ": [(1, 0), (1, 20)], "Cont": [(6, 0), (322, 0)], "Metal1": [(8, 0)], "heat": [(202, 0)]}
FILL = {"EPI": "#c6d8ee", "Activ": "#8fb3de", "SiO2": "#fbf3d5", "Cont": "#6f6f6f", "Metal1": "#b4b4b4",
        "heat": "#e8590c"}


def fig_sketch():
    """Top view of the npn13G2 (Nx = 4) with its heat bars and footprints, and two cuts along y through one
    emitter: the PDK heat bars (fine model) and the footprint on Activ (coarse model)."""
    import gdstk
    from matplotlib.patches import Polygon, Rectangle

    def polygons(path, specs):
        cell = gdstk.read_gds(path).top_level()[0].copy("flat").flatten()
        return [p for p in cell.polygons if (p.layer, p.datatype) in specs]

    def cut(polys, x0):
        """(y1, y2) intervals where polys cross the line x = x0."""
        strip = gdstk.rectangle((x0 - 0.005, -1e3), (x0 + 0.005, 1e3))   # gdstk boolean: 1 nm precision
        boxes = [q.bounding_box() for q in gdstk.boolean(polys, strip, "and")] if polys else []
        return sorted((b[0][1], b[1][1]) for b in boxes)

    bars_gds = os.path.join(testcase_tools.layout_dir(HERE), f"thermal_Nx{SKETCH_NX}.gds")
    shapes = {k: polygons(bars_gds, set(v)) for k, v in SKETCH_LAYERS.items()}
    footprints = {fp: polygons(bars_gds.replace(".gds", f"_{fp}.gds"), {(202, 0)})[0].bounding_box()
                  for fp in ("fp5", "fp10")}
    x_cut = sorted((p.bounding_box()[0][0] + p.bounding_box()[1][0]) / 2 for p in shapes["heat"])[1]   # 2nd emitter

    fig = plt.figure(figsize=(15, 6.8))
    grid = fig.add_gridspec(2, 2, width_ratios=(1, 2.1), hspace=0.55, wspace=0.12)

    # top view
    ax = fig.add_subplot(grid[:, 0])
    for p in shapes["Activ"]:
        ax.add_patch(Polygon(p.points, fc=FILL["Activ"], ec="none"))
    for p in shapes["heat"]:
        ax.add_patch(Polygon(p.points, fc=FILL["heat"], ec="none"))
    for fp, color in (("fp5", COLORS["fp5"]), ("fp10", COLORS["fp10"])):
        (x1, y1), (x2, y2) = footprints[fp]
        ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc="none", ec=color, lw=2.2, label=LABELS[fp]))
    ax.plot([x_cut, x_cut], [-6.3, 6.3], color=TEXT, lw=1, ls="--")
    ax.text(x_cut, 6.4, "cut", ha="center", va="bottom", fontsize=9)
    ax.add_patch(Rectangle((0, 0), 0, 0, fc=FILL["Activ"], label="Activ (silicon)"))
    ax.add_patch(Rectangle((0, 0), 0, 0, fc=FILL["heat"], label="PDK heat bars (0.17 × 1.0 µm)"))
    ax.set_xlim(-4, 9.6)
    ax.set_ylim(-6.5, 7.2)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.set_title(f"npn13G2, Nx = {SKETCH_NX}: top view", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False, fontsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # cuts
    (_, fy1), (_, fy2) = footprints[SKETCH_FOOTPRINT]
    cases = [("Fine model: the PDK heat bars on HEAT_TRANSISTOR (top 40 nm of Activ)", None),
             (f"Coarse model: footprint ≥ {SKETCH_FOOTPRINT[2:]} µm on Activ, 0.4 µm of heated silicon down to the "
              "EPI", Z_ACTIV)]
    y_lim, z_lim = (-6.5, 6.5), (-0.45, 1.65)
    for i, (title, z_fp) in enumerate(cases):
        ax = fig.add_subplot(grid[i, 1])
        ax.add_patch(Rectangle((y_lim[0], 0), y_lim[1] - y_lim[0], z_lim[1], fc=FILL["SiO2"], ec="none"))
        ax.add_patch(Rectangle((y_lim[0], z_lim[0]), y_lim[1] - y_lim[0], -z_lim[0], fc=FILL["EPI"], ec="none"))
        for layer, (z1, z2) in (("Activ", Z_ACTIV), ("Cont", Z_CONT), ("Metal1", Z_M1)):
            for y1, y2 in cut(shapes[layer], x_cut):
                ax.add_patch(Rectangle((y1, z1), y2 - y1, z2 - z1, fc=FILL[layer], ec="none"))
        if z_fp is None:
            for y1, y2 in cut(shapes["heat"], x_cut):
                ax.add_patch(Rectangle((y1, Z_HT[0]), y2 - y1, Z_HT[1] - Z_HT[0], fc=FILL["heat"], ec="none"))
            ax.annotate("heat bar, 40 nm", xy=(0.3, 0.4), xytext=(2.0, 1.3), fontsize=9,
                        arrowprops={"arrowstyle": "-", "color": TEXT2, "lw": 0.8})
        else:
            ax.add_patch(Rectangle((fy1, z_fp[0]), fy2 - fy1, z_fp[1] - z_fp[0], fc=FILL["heat"], ec=TEXT, lw=0.6))
        ax.text(y_lim[1] - 0.1, -0.22, "EPI, then the substrate", ha="right", va="center", fontsize=8, color=TEXT2)
        ax.text(y_lim[1] - 0.1, 1.25, "SiO2", ha="right", va="center", fontsize=8, color=TEXT2)
        ax.set_xlim(*y_lim)
        ax.set_ylim(*z_lim)
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_ylabel("z (µm)")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    ax.set_xlabel(f"y (µm), along the cut at x = {x_cut:.2f} µm")
    handles = [Rectangle((0, 0), 1, 1, fc=FILL[k]) for k in ("Activ", "Cont", "Metal1", "heat")]
    fig.legend(handles, ["Activ (silicon)", "Cont, emitter contact (W)", "Metal1", "heat source"],
               loc="lower right", bbox_to_anchor=(0.9, 0.0), ncol=4, frameon=False, fontsize=9)
    fig.suptitle("Where the heat goes in: heat bars vs footprint (cuts about to scale)", fontsize=11)
    fig.subplots_adjust(left=0.05, right=0.98, top=0.88, bottom=0.2)
    fig.savefig(os.path.join(IMG, "footprint_sketch.png"), dpi=150)
    plt.close(fig)


def print_summary(rows):
    print("Activ footprints and bars: Rth_coarse (mean) | R_corr mean / peak | F mean   (K/W; fine = converged)")
    for nx in NX_LIST:
        sub = [r for r in rows if r["nx"] == nx]
        if not sub:
            continue
        print(f"\nNx = {nx}: fine {sub[0]['rth_fine_mean']:.0f} / {sub[0]['rth_fine_peak']:.0f} K/W")
        for variant in ("bars", *FOOTPRINTS):
            target = "HT" if variant == "bars" else "Activ"
            cells = [f"h{r['h_um']:g}: {r['rth_coarse']:.0f} | {r['r_corr_mean']:.0f} / {r['r_corr_peak']:.0f} | "
                     f"{r['f_mean']:.2f}" for r in sorted(sub, key=lambda r: r["h_um"])
                     if r["variant"] == variant and r["target"] == target]
            print(f"  {variant:6s} " + "   ".join(cells))


if __name__ == "__main__":
    rows = table()
    print(f"written: {write_csv(rows)}")
    print_summary(rows)
    fig_rth(rows)
    fig_rcorr(rows)
    fig_sketch()
    print("written:", sorted(os.listdir(IMG)))
