"""Figures and results table of the cluster validation (written to img/ and validation.csv).

Run with the palace venv after the models are solved, and after ../npn13G2_footprint/make_figures.py has written
corrections.csv:  python make_figures.py

For every transistor of the cluster, the coarse model (footprints on Activ) predicts the temperature rise from the mean
temperature of its footprint body:
    additive    dT = dT_footprint,mean + P * R_corr
    factor      dT = F * dT_footprint,mean
with R_corr and F of the isolated transistor from ../npn13G2_footprint/corrections.csv (same footprint and mesh size).
Both are taken against the isolated fine model at 0.0625 um, the mesh of the fine cluster model here, so the fine
model's own mesh error (about 6 % too cool) cancels. The mean (peak) temperature of the fine model's heat bars is
compared with the prediction from R_corr_mean (R_corr_peak), and likewise for F. An unheated transistor (P = 0, case
"mid") gets no additive correction.
"""
import csv
import math
import os
import sys

import matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402
from build_models import GAPS, CASES, H_FINE, FOOTPRINTS, H_COARSE, LAYOUT, nx_of_layer  # noqa: E402

CORRECTIONS = os.path.join(HERE, "..", "npn13G2_footprint", "corrections.csv")
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)
DEVICES = (1, 4, 10)                  # Nx, left to right in the row

TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
COARSE = [(fp, h) for fp in FOOTPRINTS for h in H_COARSE]
COLORS = {("fp5", 2.0): "#00b894", ("fp5", 5.0): "#257de0", ("fp10", 2.0): "#f2a600", ("fp10", 5.0): "#f47230"}
# footprint colours as in ../npn13G2_footprint (fp5 green, fp10 yellow), the h = 5 um variants blue and orange
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def corrections():
    """{(nx, variant, h): row} for the footprints on Activ, from corrections.csv."""
    with open(CORRECTIONS, encoding="utf-8") as f:
        rows = csv.DictReader(line for line in f if not line.startswith("#"))
        return {(int(r["nx"]), r["variant"], float(r["h_um"])): r for r in rows if r["target"] == "Activ"}


def device_temperatures(gap, case, variant, h):
    """{nx: (power W, dT_mean K, dT_max K)} of one model, None if it was not solved."""
    model = f"cluster_g{gap}_{case}_{variant}_h{h:g}"
    path = testcase_tools.temperatures_csv(HERE, f"g{gap}", model)
    if not os.path.isfile(path):
        return None
    nx = nx_of_layer(os.path.join(LAYOUT, f"thermal_g{gap}_thermalmap.json"))
    return {nx[int(r["layer"])]: (r["power_W"], r["dT_mean_K"], r["dT_max_K"])
            for r in testcase_tools.read_temperatures(path)}


def error(pred, ref):
    return 100.0 * (pred - ref) / ref


def table():
    corr = corrections()
    rows = []
    for gap in GAPS:
        for case in CASES:
            fine = device_temperatures(gap, case, "fine", H_FINE)
            if fine is None:
                continue
            for fp, h in COARSE:
                coarse = device_temperatures(gap, case, fp, h)
                for nx in DEVICES:
                    p, fine_mean, fine_peak = fine[nx]
                    row = {"gap_um": gap, "case": case, "nx": nx, "power_W": p, "variant": fp, "h_um": h,
                           "dT_fine_mean": fine_mean, "dT_fine_peak": fine_peak}
                    c = corr.get((nx, fp, h))
                    if coarse is None or c is None:      # coarse cluster or isolated calibration model did not mesh
                        row["missing"] = "cluster model not solved" if coarse is None else "no calibration value"
                        rows.append(row)
                        continue
                    dt_fp = coarse[nx][1]
                    row["dT_footprint"] = dt_fp
                    if p == 0:        # unheated: the footprint's hottest node, a bound for the peak of its bars
                        row["dT_footprint_max"] = coarse[nx][2]
                        row["err_fpmax_peak_pct"] = error(coarse[nx][2], fine_peak)
                    for kind, ref in (("mean", fine_mean), ("peak", fine_peak)):
                        add = dt_fp + p * float(c[f"r_corr_{kind}_0.0625"])
                        fac = dt_fp * float(c[f"f_{kind}_0.0625"])
                        row[f"dT_add_{kind}"] = add
                        row[f"dT_fac_{kind}"] = fac
                        row[f"err_add_{kind}_pct"] = error(add, ref)
                        row[f"err_fac_{kind}_pct"] = error(fac, ref)
                        row[f"err_raw_{kind}_pct"] = error(dt_fp, ref)
                    rows.append(row)
    return rows


def write_csv(rows):
    keys = ["gap_um", "case", "nx", "power_W", "variant", "h_um", "dT_fine_mean", "dT_fine_peak", "dT_footprint"]
    keys += [f"{x}_{kind}" for kind in ("mean", "peak") for x in ("dT_add", "dT_fac")]
    keys += [f"err_{m}_{kind}_pct" for kind in ("mean", "peak") for m in ("raw", "add", "fac")]
    keys += ["dT_footprint_max", "err_fpmax_peak_pct"]
    with open(os.path.join(HERE, "validation.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("# npn13G2 Nx = 1, 4, 10 in a row: fine model (heat bars, 0.0625 um) vs coarse model (footprints on "
                "Activ) with the corrections of the isolated transistor (../npn13G2_footprint/corrections.csv, "
                "_0.0625 columns).\n")
        f.write("# dT in K over the 298 K backside. raw: footprint mean alone; add: + P * R_corr; fac: * F. "
                "err_*: (prediction - fine) / fine in %. fpmax: the footprint's hottest node (unheated only). Empty: no calibration value (isolated model did not mesh).\n")
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in r.items()})


def style(ax):
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def fig_errors(rows, kind):
    """Error of the prediction per transistor, one column per gap and power case: + P * R_corr (top row, linear axis)
    and * F (bottom row, symmetric log axis)."""
    panels = [(gap, case) for case in CASES for gap in GAPS]
    fig, axes = plt.subplots(2, len(panels), figsize=(14, 7.5), sharey="row")
    offsets = {k: (i - (len(COARSE) - 1) / 2) * 0.15 for i, k in enumerate(COARSE)}
    for j, (gap, case) in enumerate(panels):
        for i, method in enumerate(("add", "fac")):
            ax = axes[i][j]
            ax.axhline(0, color=TEXT2, lw=0.8)
            for (fp, h) in COARSE:
                for k, nx in enumerate(DEVICES):
                    r = next((r for r in rows if r["gap_um"] == gap and r["case"] == case and r["nx"] == nx
                              and r["variant"] == fp and r["h_um"] == h), None)
                    if r is None or f"err_{method}_{kind}_pct" not in r:
                        continue
                    ax.plot(k + offsets[(fp, h)], r[f"err_{method}_{kind}_pct"], "o", ms=8, color=COLORS[(fp, h)],
                            mec="white", mew=1.5, label=f"{fp[2:]} µm footprint, h = {h:g} µm" if k == 0 else None)
            ax.set_xticks(range(len(DEVICES)))
            ax.set_xticklabels([f"Nx = {n}" + ("\n(unheated)" if case == "mid" and n != 4 else "") for n in DEVICES])
            ax.set_xlim(-0.5, len(DEVICES) - 0.5)
            if method == "fac":
                ax.set_yscale("symlog", linthresh=1)
            else:
                ax.set_title(f"gap {gap} µm\n" + ("all transistors heated" if case == "all" else "only Nx = 4 heated"),
                             fontsize=10)
            style(ax)
    axes[0][0].set_ylabel(f"ΔT_footprint + P · R_corr\nerror of the {kind} ΔT (%)")
    axes[1][0].set_ylabel(f"F · ΔT_footprint\nerror of the {kind} ΔT (%, log)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.suptitle(f"Coarse model vs fine model (heat bars, 0.0625 µm): {kind} temperature rise of each transistor",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(IMG, f"error_{kind}.png"), dpi=150)
    plt.close(fig)


def fig_rcorr(rows, limit=3.0):
    """The additive method alone: error of ΔT_footprint + P * R_corr per transistor, mean (top) and peak (bottom),
    linear axis with a ±1 % band. Points beyond ±limit are drawn at the edge as triangles, with their range."""
    panels = [(gap, case) for case in CASES for gap in GAPS]
    fig, axes = plt.subplots(2, len(panels), figsize=(14, 7.5), sharey=True)
    offsets = {k: (i - (len(COARSE) - 1) / 2) * 0.15 for i, k in enumerate(COARSE)}
    for j, (gap, case) in enumerate(panels):
        for i, kind in enumerate(("mean", "peak")):
            ax = axes[i][j]
            ax.axhspan(-1, 1, color="#f0f0f0", lw=0)
            ax.axhline(0, color=TEXT2, lw=0.8)
            for k, nx in enumerate(DEVICES):
                clipped = []
                for (fp, h) in COARSE:
                    r = next((r for r in rows if r["gap_um"] == gap and r["case"] == case and r["nx"] == nx
                              and r["variant"] == fp and r["h_um"] == h), None)
                    if r is None or f"err_add_{kind}_pct" not in r:
                        continue
                    e = r[f"err_add_{kind}_pct"]
                    label = f"{fp[2:]} µm footprint, h = {h:g} µm" if (i, j, k) == (0, 0, 0) else None
                    if abs(e) <= limit:
                        ax.plot(k + offsets[(fp, h)], e, "o", ms=8, color=COLORS[(fp, h)], mec="white", mew=1.5,
                                label=label)
                    else:
                        clipped.append(e)
                        ax.plot(k + offsets[(fp, h)], math.copysign(limit * 0.93, e), "v" if e < 0 else "^", ms=8,
                                color=COLORS[(fp, h)], mec="white", mew=1, label=label)
                if clipped:
                    ax.text(k, math.copysign(limit * 0.72, clipped[0]),
                            f"{min(clipped):+.0f} to {max(clipped):+.0f} %".replace("-", "−"),
                            ha="center", va="center", fontsize=9, color=TEXT)
            ax.set_xticks(range(len(DEVICES)))
            ax.set_xticklabels([f"Nx = {n}" + ("\n(unheated)" if case == "mid" and n != 4 else "") for n in DEVICES])
            ax.set_xlim(-0.5, len(DEVICES) - 0.5)
            ax.set_ylim(-limit, limit)
            if kind == "mean":
                ax.set_title(f"gap {gap} µm\n" + ("all transistors heated" if case == "all" else "only Nx = 4 heated"),
                             fontsize=10)
            style(ax)
        axes[0][0].set_ylabel("error of the mean ΔT (%)")
        axes[1][0].set_ylabel("error of the peak ΔT (%)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    handles.append(plt.Rectangle((0, 0), 1, 1, fc="#f0f0f0"))
    labels.append("±1 %")
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=9)
    fig.suptitle("Coarse model + P · R_corr vs fine model (heat bars, 0.0625 µm), every transistor", fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(IMG, "rcorr_error.png"), dpi=150)
    plt.close(fig)


def fig_layout(gap=10):
    """Top view of the row: the transistors' Activ, their heat bars and the 5 and 10 um footprints."""
    import gdstk
    from matplotlib.patches import Polygon, Rectangle

    def shapes(path, layers):
        cell = gdstk.read_gds(path).top_level()[0].copy("flat").flatten()
        return [p for p in cell.polygons if p.layer in layers]

    fine = os.path.join(LAYOUT, f"thermal_g{gap}.gds")
    nx = nx_of_layer(os.path.splitext(fine)[0] + "_thermalmap.json")
    fig, ax = plt.subplots(figsize=(12, 3.2))
    for p in shapes(fine, {1}):
        ax.add_patch(Polygon(p.points, closed=True, fc="#8fb3de", ec="none"))
    for p in shapes(fine, set(nx)):
        ax.add_patch(Polygon(p.points, closed=True, fc="#e8590c", ec="none"))
    for fp, color in (("fp5", COLORS[("fp5", 2.0)]), ("fp10", COLORS[("fp10", 2.0)])):
        for i, p in enumerate(shapes(os.path.join(LAYOUT, f"thermal_g{gap}_{fp}.gds"), set(nx))):
            (x0, y0), (x1, y1) = p.bounding_box()
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec=color, lw=2,
                                   label=f"footprint ≥ {fp[2:]} µm" if i == 0 else None))
    for layer, n in nx.items():
        (x0, _), (x1, y1) = gdstk.Polygon(np.vstack([p.points for p in shapes(fine, {layer})])).bounding_box()
        ax.text((x0 + x1) / 2, 6.2, f"Nx = {n}", ha="center", va="bottom", fontsize=10)
    ax.add_patch(Rectangle((0, 0), 0, 0, fc="#e8590c", label="heat bars"))
    ax.add_patch(Rectangle((0, 0), 0, 0, fc="#8fb3de", label="Activ"))
    ax.set_xlim(-5, 68)
    ax.set_ylim(-7, 8)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=9)
    ax.set_title(f"The row with {gap} µm gaps (centre of the 1 mm model)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, f"layout_g{gap}.png"), dpi=150)
    plt.close(fig)


def summary(rows):
    print(f"{'gap':>4} {'case':>4} {'Nx':>3} {'P mW':>5} {'model':>10}   {'dT fine':>8} {'fp':>8} {'+Rcorr':>8} "
          f"{'xF':>8}   {'err fp':>7} {'+Rcorr':>7} {'xF':>7}   (mean; peak err +Rcorr, xF)")
    for r in rows:
        head = f"{r['gap_um']:>4} {r['case']:>4} {r['nx']:>3} {1e3 * r['power_W']:>5.0f} " \
               f"{r['variant'] + '_h' + format(r['h_um'], 'g'):>10}   {r['dT_fine_mean']:8.3f}"
        if "dT_footprint" not in r:
            print(head + f"   ({r['missing']})")
            continue
        print(head + f" {r['dT_footprint']:8.3f} {r['dT_add_mean']:8.3f} {r['dT_fac_mean']:8.3f}   "
              f"{r['err_raw_mean_pct']:6.1f}% {r['err_add_mean_pct']:6.1f}% {r['err_fac_mean_pct']:6.1f}%   "
              f"{r['err_add_peak_pct']:6.1f}% {r['err_fac_peak_pct']:6.1f}%")
    ok = [r for r in rows if "err_add_mean_pct" in r]
    for case in CASES:
        for heated in (True, False):
            sel = [r for r in ok if r["case"] == case and (r["power_W"] > 0) == heated]
            if sel:
                worst = max(abs(r["err_add_mean_pct"]) for r in sel)
                worst_f = max(abs(r["err_fac_mean_pct"]) for r in sel)
                print(f"case {case}, {'heated' if heated else 'unheated'}: worst |error| of the mean, "
                      f"+R_corr {worst:.1f} %, xF {worst_f:.1f} %")
    print("unheated transistors, peak of the bars vs the footprint's hottest node:")
    for r in ok:
        if "err_fpmax_peak_pct" in r:
            print(f"  gap {r['gap_um']:>2} Nx = {r['nx']:>2} {r['variant']}_h{r['h_um']:g}: fine {r['dT_fine_peak']:.3f} K,"
                  f" footprint mean {r['err_raw_peak_pct']:+.1f} %, footprint max {r['err_fpmax_peak_pct']:+.1f} %")


if __name__ == "__main__":
    rows = table()
    write_csv(rows)
    if any("err_add_mean_pct" in r for r in rows):
        fig_errors(rows, "mean")
        fig_errors(rows, "peak")
    fig_layout()
    fig_rcorr(rows)
    summary(rows)
    if any(math.isnan(r.get("err_add_mean_pct", 0.0)) for r in rows):
        print("warning: NaN in the results")
