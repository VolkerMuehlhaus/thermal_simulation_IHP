"""Figures and tables of the npn13G2 coarse-model method (written to img/, corrections.csv and validation.csv).

Run with the palace venv after the models are solved:  python make_figures.py

Calibration: R_corr = Rth_fine - Rth_coarse and F = Rth_fine / Rth_coarse per footprint, Nx and mesh size, with
Rth_coarse from the mean temperature of the footprint and Rth_fine from the mean or the peak temperature of the heat
bars, either converged (extrapolated from 4 mesh sizes) or at 0.0625 um.
Validation: each transistor of the clusters, dT_footprint + P * R_corr against the fine model at 0.0625 um, with
R_corr against the single transistor at 0.0625 um (so the fine mesh's own error cancels). For comparison also
F * dT_footprint, the factor that the method does not use.
60 GHz MPA (mpa60.csv): its npn13G2 Nx = 10 as heat bars (fine, extrapolated) against its TRANS footprint in the
coarse model plus P * R_corr, R_corr from the formula and from the isolated transistor's FEM (table); in the 200 um
cut-out (models/mpa60_cutout/), in the cut-out with the pcell's own metal instead of the chip's wiring
(models/mpa60_nowiring/). The whole chip is in routes.py (its fine reference in DETAILS.md).
R_corr by calculation (formula.csv, img/rcorr_formula.png): R_corr = Rth_device - Rth_footprint(h), with
Rth_footprint from the half-space solution of the footprint rectangle times a mesh factor (testcase_tools.r_corr).
The mesh factor and the npn13G2 power law are fitted here to the npn13G2 models; the npn13G2L (emitter 0.07 x
2.5 um) and npn13G2V (0.12 x 5 um) models check the formula on devices it was not fitted to, with Rth_device from
their own fine models.
"""
import csv
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402
from build_models import (NX_LIST, NX_BARS, H_FINE, H_FOOTPRINT, H_BARS, FOOTPRINTS, CLUSTERS,  # noqa: E402
                          CASES, H_CLUSTER_FINE, LAYOUT, CHECK_DEVICES, MPA60, CUTOUT_GDS, NOWIRING_GDS,
                          devices, ARRAY, ARRAY_CASES, ARRAY_RUNS, array_sources)

NX_INTERPOLATED = (2, 6, 9)       # sizes whose R_corr is also estimated from the others (interpolation)
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
H_COLORS = dict(zip(H_FOOTPRINT, ("#9dc8f7", "#519ced", "#2370cd", "#0f4a96")))     # sequential: mesh size
COLORS = {"trans": "#6a4ce2", "fp5": "#00b894", "bars": "#f47230"}
LABELS = {"trans": "TRANS footprint", "fp5": "footprint ≥ 5 µm", "bars": "heat bars, no footprint"}
VARIANTS = [("trans", 2.0), ("trans", 5.0), ("fp5", 2.0), ("fp5", 5.0)]
V_STYLE = {("trans", 2.0): ("#6a4ce2", "s"), ("trans", 5.0): ("#ee7fac", "s"),
           ("fp5", 2.0): ("#00b894", "o"), ("fp5", 5.0): ("#257de0", "o")}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def csv_path(testcase, device, model):
    path = testcase_tools.temperatures_csv(testcase, device, model)
    return path if os.path.isfile(path) else None


def fine(nx):
    """{'converged': (mean, peak), '0.0625': (mean, peak)} Rth in K/W of the single transistor's fine models."""
    paths = [csv_path(HERE, f"Nx{nx}", f"npn13G2_Nx{nx}_fine_h{h:g}") for h in H_FINE]
    if None in paths:
        return None
    vals = [testcase_tools.read_rth(p) for p in paths]
    return {"converged": tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1)),
            "0.0625": vals[2]}


def calibration():
    """One row per footprint, Nx and h (and the coarse heat bars), with Rth_coarse, R_corr and F."""
    rows = []
    for nx in NX_LIST:
        ref = fine(nx)
        if ref is None:
            continue
        runs = [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT]
        runs += [("bars", h) for h in H_BARS] if nx in NX_BARS else []
        for variant, h in runs:
            p = csv_path(HERE, f"Nx{nx}", f"npn13G2_Nx{nx}_{variant}_h{h:g}")
            if p is None:
                continue
            coarse = testcase_tools.read_rth(p)[0]
            row = {"variant": variant, "nx": nx, "h_um": h, "rth_coarse": coarse}
            for key, suffix in (("converged", ""), ("0.0625", "_0.0625")):
                for i, kind in enumerate(("mean", "peak")):
                    row[f"rth_fine_{kind}{suffix}"] = ref[key][i]
                    row[f"r_corr_{kind}{suffix}"] = ref[key][i] - coarse
                    row[f"f_{kind}{suffix}"] = ref[key][i] / coarse
            rows.append(row)
    return rows


def write_calibration(rows):
    keys = ["variant", "nx", "h_um", "rth_coarse"]
    for suffix in ("", "_0.0625"):
        keys += [f"{x}_{kind}{suffix}" for x in ("rth_fine", "r_corr", "f") for kind in ("mean", "peak")]
    path = os.path.join(HERE, "corrections.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# npn13G2 in a coarse model: correction from the footprint's mean temperature in the coarse model to "
                "the device temperature of the fine model. variant trans: the TRANS (26/0) rectangle, fp5: the heat "
                "bars' box grown to at least 5 um; both on Activ.\n")
        f.write("# rth_coarse: K/W, mean temperature of the footprint. rth_fine_*: fine model, extrapolated (no suffix) "
                "or at 0.0625 um (_0.0625). r_corr = rth_fine - rth_coarse (K/W, added), f = rth_fine / rth_coarse "
                "(factor, not to be used).\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            if r["variant"] in FOOTPRINTS:
                w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def cluster_temperatures(name, case, variant, h):
    """[(power W, dT_mean, dT_max), ...] per transistor, left to right; None if not solved."""
    p = csv_path(HERE, name, f"{name}_{case}_{variant}_h{h:g}")
    if p is None:
        return None
    order = [layer for layer, _ in devices(os.path.join(LAYOUT, f"thermal_{name}.gds"))]
    by_layer = {int(r["layer"]): (r["power_W"], r["dT_mean_K"], r["dT_max_K"]) for r in testcase_tools.read_temperatures(p)}
    return [by_layer[layer] for layer in order]


def validation(cal):
    corr = {(r["variant"], r["nx"], r["h_um"]): r for r in cal}
    rows = []
    for name, spec in CLUSTERS.items():
        nx = spec["nx"]
        for case in CASES:
            ref = cluster_temperatures(name, case, "fine", H_CLUSTER_FINE)
            if ref is None:
                continue
            for variant, h in VARIANTS:
                got = cluster_temperatures(name, case, variant, h)
                c = corr.get((variant, nx, h))
                for i, (p, fine_mean, fine_peak) in enumerate(ref):
                    row = {"cluster": name, "case": case, "device": i + 1, "nx": nx, "power_W": p, "variant": variant,
                           "h_um": h, "dT_fine_mean": fine_mean, "dT_fine_peak": fine_peak}
                    if got is not None and c is not None:
                        _, fp_mean, fp_max = got[i]
                        row["dT_footprint"] = fp_mean
                        for kind, ref_t in (("mean", fine_mean), ("peak", fine_peak)):
                            add = fp_mean + p * c[f"r_corr_{kind}_0.0625"]
                            row[f"dT_add_{kind}"] = add
                            row[f"err_add_{kind}_pct"] = 100 * (add / ref_t - 1)
                        fac = fp_mean * c["f_mean_0.0625"]
                        row["dT_fac_mean"] = fac
                        row["err_fac_mean_pct"] = 100 * (fac / fine_mean - 1)
                        if p == 0 and isinstance(fp_max, float):   # the results leave an unheated peak empty
                            row["dT_footprint_max"] = fp_max
                            row["err_fpmax_peak_pct"] = 100 * (fp_max / fine_peak - 1)
                    rows.append(row)
    return rows


def write_validation(rows):
    keys = ["cluster", "case", "device", "nx", "power_W", "variant", "h_um", "dT_fine_mean", "dT_fine_peak",
            "dT_footprint", "dT_add_mean", "err_add_mean_pct", "dT_add_peak", "err_add_peak_pct", "dT_fac_mean",
            "err_fac_mean_pct", "dT_footprint_max", "err_fpmax_peak_pct"]
    path = os.path.join(HERE, "validation.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# row6: six npn13G2 Nx = 1 at 11 um pitch; pair: two Nx = 10 end to end, heat bars 5.6 um apart. "
                "case all: every transistor 0.01 mW per emitter; one: only one (row6: the third, pair: the left one).\n")
        f.write("# fine: heat bars, 0.0625 um. trans / fp5: footprints on Activ; add = dT_footprint + P * R_corr "
                "(R_corr against the single transistor at 0.0625 um); fac = F * dT_footprint (the factor, for "
                "comparison); err in % of the fine model. dT in K. footprint_max: the footprint's hottest node "
                "(unheated transistors).\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def array_rows(cal):
    """Per transistor of the array, case and footprint mesh: fine (heat bars, 0.0625 um) against footprint + P * R_corr
    (R_corr of the single transistor of that Nx at 0.0625 um, as in the validation)."""
    corr = {(r["variant"], r["nx"], r["h_um"]): r for r in cal}
    nx_of = dict(array_sources(os.path.join(LAYOUT, f"thermal_{ARRAY}.gds")))
    fine_h = next(h for v, h in ARRAY_RUNS if v == "fine")

    def temperatures(case, variant, h):
        p = csv_path(HERE, ARRAY, f"{ARRAY}_{case}_{variant}_h{h:g}")
        return None if p is None else {int(r["layer"]): r for r in testcase_tools.read_temperatures(p)}

    rows = []
    for case in ARRAY_CASES:
        ref = temperatures(case, "fine", fine_h)
        if ref is None:
            continue
        for variant, h in ARRAY_RUNS:
            got = temperatures(case, variant, h) if variant != "fine" else None
            if got is None:
                continue
            for i, (layer, nx) in enumerate(nx_of.items()):
                c = corr.get((variant, nx, h))
                power = ref[layer]["power_W"]
                row = {"case": case, "device": i + 1, "layer": layer, "nx": nx, "power_W": power, "variant": variant,
                       "h_um": h, "dT_fine_mean": ref[layer]["dT_mean_K"], "dT_fine_peak": ref[layer]["dT_max_K"],
                       "dT_footprint": got[layer]["dT_mean_K"]}
                if c is not None:
                    for kind, key in (("mean", "dT_mean_K"), ("peak", "dT_max_K")):
                        add = row["dT_footprint"] + power * c[f"r_corr_{kind}_0.0625"]
                        row[f"dT_add_{kind}"] = add
                        row[f"err_add_{kind}_pct"] = 100 * (add / ref[layer][key] - 1)
                rows.append(row)
    return rows


def write_array(rows):
    keys = ["case", "device", "layer", "nx", "power_W", "variant", "h_um", "dT_fine_mean", "dT_fine_peak",
            "dT_footprint", "dT_add_mean", "err_add_mean_pct", "dT_add_peak", "err_add_peak_pct"]
    path = os.path.join(HERE, "array.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# array30: 30 npn13G2, Nx = 1, 2, 4, 6, 8, 10 mixed, 6 columns at 26 um, 5 rows at 10 um. case all: "
                "every transistor 0.01 mW per emitter; mixed: 0.25 to 2 times that. device: number in the thermal "
                "map.\n")
        f.write("# fine: heat bars, 0.0625 um. trans: TRANS footprints on Activ; add = dT_footprint + P * R_corr "
                "(R_corr against the single transistor at 0.0625 um); err in % of the fine model. dT in K.\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def fig_array(rows):
    """Error of footprint + P * R_corr per transistor of the array, against Nx, for both cases."""
    fig, axes = plt.subplots(1, len(ARRAY_CASES), figsize=(11, 4), sharey=True)
    colors = {1.0: "#2370cd", 2.0: "#6a4ce2"}
    for ax, case in zip(axes, ARRAY_CASES):
        for variant, h in ARRAY_RUNS:
            sel = [r for r in rows if (r["case"], r["variant"], r["h_um"]) == (case, variant, h)
                   and "err_add_mean_pct" in r]
            if not sel:
                continue
            shift = -0.15 if h == 1.0 else 0.15
            ax.scatter([r["nx"] + shift for r in sel], [r["err_add_mean_pct"] for r in sel], color=colors[h], s=22,
                       label=f"mean, h = {h:g} µm")
            ax.scatter([r["nx"] + shift for r in sel], [r["err_add_peak_pct"] for r in sel], facecolors="none",
                       edgecolors=colors[h], s=22, label=f"peak, h = {h:g} µm")
        ax.axhline(0, color=TEXT2, lw=0.8)
        ax.set_xticks(sorted({r["nx"] for r in rows}))
        ax.set_xlabel("Nx of the transistor")
        ax.set_title("all at 0.01 mW per emitter" if case == "all" else "mixed powers (0.25 to 2 times)", fontsize=10)
        style(ax)
    axes[0].set_ylabel("error of footprint + P · R_corr (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.suptitle("30 transistors in one model: each transistor against the fine model", fontsize=11)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(os.path.join(IMG, "array_error.png"), dpi=150)
    plt.close(fig)


def array_summary(rows):
    print("\nArray (30 transistors): error of dT_footprint + P * R_corr vs fine, worst over the transistors")
    for case in ARRAY_CASES:
        for variant, h in ARRAY_RUNS:
            sel = [r for r in rows if (r["case"], r["variant"], r["h_um"]) == (case, variant, h)
                   and "err_add_mean_pct" in r]
            if sel:
                m = [r["err_add_mean_pct"] for r in sel]
                p = [r["err_add_peak_pct"] for r in sel]
                print(f"  {case:5s} {variant} h{h:g}: mean {min(m):+.2f} to {max(m):+.2f} %, peak {min(p):+.2f} to "
                      f"{max(p):+.2f} % ({len(sel)} transistors)")


def style(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def fig_coarse(rows):
    """Rth of the coarse heat source vs mesh size: heat bars, 5 um footprint and TRANS footprint, against the fine
    reference (Nx = 1, 4, 8, 10)."""
    fig, axes = plt.subplots(1, len(NX_BARS), figsize=(13, 4), sharex=True)
    for ax, nx in zip(axes, NX_BARS):
        sub = [r for r in rows if r["nx"] == nx]
        if not sub:
            continue
        for variant in ("bars", "fp5", "trans"):
            hs = H_BARS if variant == "bars" else H_FOOTPRINT
            got = {r["h_um"]: r["rth_coarse"] for r in sub if r["variant"] == variant}
            ax.plot(hs, [got.get(h, float("nan")) for h in hs], color=COLORS[variant], lw=2, marker="o", ms=5,
                    label=LABELS[variant])
        mean = sub[0]["rth_fine_mean"]
        ax.axhline(mean, color=TEXT, lw=1.2, ls="--")
        ax.text(5.2, mean, "fine,\nconverged", fontsize=8, color=TEXT2, va="center")
        ax.set_title(f"Nx = {nx}", fontsize=10)
        ax.set_ylim(0, None)
        ax.set_xscale("log")
        ax.set_xticks([0.5, 1, 2, 5])
        ax.set_xticklabels(["0.5", "1", "2", "5"])
        ax.minorticks_off()
        ax.set_xlabel("mesh size at the heat source h (µm)")
        style(ax, "both")
    axes[0].set_ylabel("Rth from mean temperature (K/W)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9)
    fig.suptitle("Coarse model: heat bars and footprints on Activ, vs. the fine reference", fontsize=11)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(IMG, "coarse_vs_h.png"), dpi=150)
    plt.close(fig)


def fig_calibration(rows):
    """Left: Rth of the fine model and of the TRANS footprint vs Nx. Right: R_corr vs Nx, per mesh size."""
    rows = [r for r in rows if r["variant"] == "trans"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    nxs = sorted({r["nx"] for r in rows})
    for ax, key, ylabel in ((axes[0], "rth_coarse", "Rth (K/W), mean temperature"),
                            (axes[1], "r_corr_mean", "R_corr = Rth_fine − Rth_coarse (K/W)")):
        if key == "rth_coarse":
            ax.plot(nxs, [next(r["rth_fine_mean"] for r in rows if r["nx"] == n) for n in nxs], color=TEXT, lw=2,
                    ls="--", marker="D", ms=5, label="fine model, converged")
        for h in H_FOOTPRINT:
            pts = sorted((r["nx"], r[key]) for r in rows if r["h_um"] == h)
            ax.plot(*zip(*pts), color=H_COLORS[h], lw=2, marker="o", ms=5,
                    label=f"TRANS footprint, h = {h:g} µm" if key == "rth_coarse" else f"h = {h:g} µm")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(nxs)
        ax.set_xticklabels([str(n) for n in nxs])
        ax.minorticks_off()
        ax.set_xlabel("number of emitters Nx")
        ax.set_ylabel(ylabel)
        style(ax, "both")
        ax.legend(frameon=False, fontsize=8, loc="upper right")
    axes[0].set_title("Rth of the transistor (fine) and of its TRANS footprint (coarse)", fontsize=10)
    axes[1].set_title("The correction, from the mean temperature", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "calibration.png"), dpi=150)
    plt.close(fig)


def fig_validation(rows, limit=5.0):
    """Error per transistor: TRANS (squares) and 5 um footprint (circles), mean (top) and peak (bottom). Points beyond
    ±limit are drawn as triangles at the edge, with the range of their values per transistor."""
    panels = [(name, case) for name in CLUSTERS for case in CASES]
    fig, axes = plt.subplots(2, len(panels), figsize=(15, 7.5), sharey=True,
                             gridspec_kw={"width_ratios": [6 if n == "row6" else 2.6 for n, _ in panels]})
    offsets = {v: (i - 1.5) * 0.14 for i, v in enumerate(VARIANTS)}
    for j, (name, case) in enumerate(panels):
        n_dev = 6 if name == "row6" else 2
        heated = CLUSTERS[name]["heated_one"]
        for i, kind in enumerate(("mean", "peak")):
            ax = axes[i][j]
            ax.axhspan(-1, 1, color="#f0f0f0", lw=0)
            ax.axhline(0, color=TEXT2, lw=0.8)
            clipped = {}
            for v in VARIANTS:
                color, marker = V_STYLE[v]
                for r in rows:
                    if (r["cluster"], r["case"], r["variant"], r["h_um"]) != (name, case, *v) or \
                            f"err_add_{kind}_pct" not in r:
                        continue
                    e, x = r[f"err_add_{kind}_pct"], r["device"] - 1 + offsets[v]
                    label = f"{LABELS[v[0]]}, h = {v[1]:g} µm" if (i, j, r["device"]) == (0, 0, 1) else None
                    if abs(e) <= limit:
                        ax.plot(x, e, marker, ms=8, color=color, mec="white", mew=1.2, label=label)
                    else:
                        ax.plot(x, math.copysign(limit * 0.93, e), "v" if e < 0 else "^", ms=8, color=color,
                                mec="white", mew=1, label=label)
                        clipped.setdefault(r["device"] - 1, []).append(e)
            for d, es in clipped.items():
                text = (f"{min(es):+.0f} to {max(es):+.0f} %" if round(min(es)) != round(max(es))
                        else f"{es[0]:+.0f} %").replace("-", "−")
                ax.text(d, math.copysign(limit * 0.72, es[0]), text, ha="center", va="center", fontsize=9, color=TEXT)
            ax.set_xticks(range(n_dev))
            ax.set_xticklabels([f"{d + 1}" + ("\n(off)" if case == "one" and d != heated else "")
                                for d in range(n_dev)])
            ax.set_xlim(-0.6, n_dev - 0.4)
            ax.set_ylim(-limit, limit)
            if i == 0:
                what = "six Nx = 1, 11 µm pitch" if name == "row6" else "two Nx = 10, end to end"
                heat = "all heated" if case == "all" else ("only no. 3 heated" if name == "row6" else "only no. 1 heated")
                ax.set_title(f"{what}\n{heat}", fontsize=10)
            else:
                ax.set_xlabel("transistor, left to right")
            style(ax)
    axes[0][0].set_ylabel("error of the mean ΔT (%)")
    axes[1][0].set_ylabel("error of the peak ΔT (%)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    handles.append(plt.Rectangle((0, 0), 1, 1, fc="#f0f0f0"))
    labels.append("±1 %")
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=9)
    fig.suptitle("Coarse model + P · R_corr vs fine model (heat bars, 0.0625 µm): TRANS footprint and 5 µm footprint",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(IMG, "validation_error.png"), dpi=150)
    plt.close(fig)


def flat_polygons(path, keep):
    """Polygons of the top cell of a GDS file (by name: the file's own cell, not $$$CONTEXT_INFO$$$), flattened."""
    import gdstk
    lib = gdstk.read_gds(path)
    name = os.path.splitext(os.path.basename(path))[0].replace("thermal_", "")
    for suffix in ("_trans", "_fp5"):
        name = name.replace(suffix, "")
    tops = lib.top_level()
    cell = next((c for c in tops if c.name == name), next(c for c in tops if not c.name.startswith("$$$")))
    return [p for p in cell.copy("flat").flatten().polygons if keep(p)]


def fig_layouts():
    """Top view of the two clusters: Activ, heat bars, TRANS and 5 um footprints."""
    from matplotlib.patches import Polygon, Rectangle
    fig, axes = plt.subplots(1, 2, figsize=(15, 3.4), gridspec_kw={"width_ratios": [62, 46]})
    for ax, name in zip(axes, CLUSTERS):
        fine_gds = os.path.join(LAYOUT, f"thermal_{name}.gds")
        layers = {layer for layer, _ in devices(fine_gds)}
        activ = flat_polygons(fine_gds, lambda p: p.layer == 1 and p.datatype in (0, 20))
        for p in activ:
            ax.add_patch(Polygon(p.points, fc="#8fb3de", ec="none"))
        for p in flat_polygons(fine_gds, lambda p: p.layer in layers):
            ax.add_patch(Polygon(p.points, fc="#e8590c", ec="none"))
        for variant, ls in (("trans", "-"), ("fp5", "--")):
            for k, p in enumerate(flat_polygons(os.path.join(LAYOUT, f"thermal_{name}_{variant}.gds"),
                                                lambda p: p.layer in layers)):
                (x1, y1), (x2, y2) = p.bounding_box()
                ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc="none", ec=COLORS[variant], lw=1.8, ls=ls,
                                       label=LABELS[variant] if k == 0 else None))
        ax.add_patch(Rectangle((0, 0), 0, 0, fc="#8fb3de", label="Activ"))
        ax.add_patch(Rectangle((0, 0), 0, 0, fc="#e8590c", label="heat bars"))
        xs = [x for p in activ for x in p.points[:, 0]]
        ys = [y for p in activ for y in p.points[:, 1]]
        ax.set_xlim(min(xs) - 1.5, max(xs) + 1.5)
        ax.set_ylim(min(ys) - 1.5, max(ys) + 1.5)
        ax.set_aspect("equal")
        ax.set_yticks([-4, 0, 4])
        ax.set_xlabel("x (µm)")
        ax.set_title("six Nx = 1 at 11 µm pitch (as in the LO core)" if name == "row6"
                     else "two Nx = 10 end to end (as in the 180 GHz PA)", fontsize=10)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("y (µm)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0.01, 0.1, 1, 1))
    fig.savefig(os.path.join(IMG, "clusters.png"), dpi=150)
    plt.close(fig)


# Sketch of the transistor and its heat sources (fig_sketch). Heights in um above the top of the EPI, from
# SG13G2_FEM_200um.xml: Activ 0-0.4 (in the bottom of the SiO2), HEAT_TRANSISTOR the top 40 nm of Activ, Cont (with the
# emitter windows) 0.64 on top of Activ, Metal1 0.42 on top of Cont. gds2palace reads datatypes 0 and 20
# (settings['purpose']): the Activ under the emitters is on 1/20.
SKETCH_NX = 4
Z_ACTIV, Z_HT, Z_CONT, Z_M1 = (0.0, 0.4), (0.36, 0.4), (0.4, 1.04), (1.04, 1.46)
SKETCH_LAYERS = {"Activ": [(1, 0), (1, 20)], "Cont": [(6, 0)], "Metal1": [(8, 0)], "heat": [(202, 0)]}
FILL = {"EPI": "#c6d8ee", "Activ": "#8fb3de", "SiO2": "#fbf3d5", "Cont": "#6f6f6f", "Metal1": "#b4b4b4",
        "heat": "#e8590c"}
BLOCK_FILL = {"Cont": "#bdbdbd", "Metal1": "#dcdcdc"}      # device blocks of the coarse model: lighter, hatched


def fig_sketch():
    """Top view of the npn13G2 (Nx = 4) with its heat bars and both footprints, and two cuts along y through one
    emitter: the PDK heat bars (fine model) and the TRANS footprint on Activ (coarse model). The coarse cut shows
    the device blocks of the stored coarse model (thermal_sources.json): contacts and Metal1 as one block each."""
    import gdstk
    from matplotlib.patches import Polygon, Rectangle

    def cut(polys, x0):
        """(y1, y2) intervals where polys cross the line x = x0."""
        strip = gdstk.rectangle((x0 - 0.005, -1e3), (x0 + 0.005, 1e3))   # gdstk boolean: 1 nm precision
        boxes = [q.bounding_box() for q in gdstk.boolean(polys, strip, "and")] if polys else []
        return sorted((b[0][1], b[1][1]) for b in boxes)

    bars_gds = os.path.join(LAYOUT, f"thermal_npn13G2_Nx{SKETCH_NX}.gds")
    shapes = {k: flat_polygons(bars_gds, lambda p, s=set(v): (p.layer, p.datatype) in s)
              for k, v in SKETCH_LAYERS.items()}
    footprints = {fp: flat_polygons(bars_gds.replace(".gds", f"_{fp}.gds"),
                                    lambda p: (p.layer, p.datatype) == (202, 0))[0].bounding_box()
                  for fp in FOOTPRINTS}
    x_cut = sorted((p.bounding_box()[0][0] + p.bounding_box()[1][0]) / 2 for p in shapes["heat"])[1]   # 2nd emitter
    xs = [x for p in shapes["Activ"] for x in p.points[:, 0]]
    ys = [y for p in shapes["Activ"] for y in p.points[:, 1]]
    y_mid = (min(ys) + max(ys)) / 2

    fig = plt.figure(figsize=(15, 6.8))
    grid = fig.add_gridspec(2, 2, width_ratios=(1, 2.1), hspace=0.55, wspace=0.12)

    # top view
    ax = fig.add_subplot(grid[:, 0])
    for p in shapes["Activ"]:
        ax.add_patch(Polygon(p.points, fc=FILL["Activ"], ec="none"))
    for p in shapes["heat"]:
        ax.add_patch(Polygon(p.points, fc=FILL["heat"], ec="none"))
    for fp, ls in (("trans", "-"), ("fp5", "--")):
        (x1, y1), (x2, y2) = footprints[fp]
        ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc="none", ec=COLORS[fp], lw=2.2, ls=ls, label=LABELS[fp]))
    y_top = max(ys) + 1.2
    ax.plot([x_cut, x_cut], [min(ys) - 1.2, y_top], color=TEXT, lw=1, ls="--")
    ax.text(x_cut, y_top + 0.1, "cut", ha="center", va="bottom", fontsize=9)
    ax.add_patch(Rectangle((0, 0), 0, 0, fc=FILL["Activ"], label="Activ (silicon)"))
    ax.add_patch(Rectangle((0, 0), 0, 0, fc=FILL["heat"], label="PDK heat bars (0.17 × 1.0 µm)"))
    ax.set_xlim(min(xs) - 1, max(xs) + 1)
    ax.set_ylim(min(ys) - 1.5, max(ys) + 2)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.set_title(f"npn13G2, Nx = {SKETCH_NX}: top view", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False, fontsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)

    # cuts
    (_, fy1), (_, fy2) = footprints["trans"]
    cases = [("Fine model: the PDK heat bars on HEAT_TRANSISTOR (top 40 nm of Activ)", False),
             ("Coarse model: the TRANS footprint on Activ, 0.4 µm of heated silicon down to the EPI; "
              "contacts and Metal1 as one block each", True)]
    with open(os.path.join(HERE, "models", f"Nx{SKETCH_NX}", f"npn13G2_Nx{SKETCH_NX}_trans_h2", "elmer_model",
                           f"npn13G2_Nx{SKETCH_NX}_trans_h2_data", "thermal_sources.json")) as f:
        blocks = json.load(f)["sources"][0]["blocks"]
    y_lim, z_lim = (y_mid - 4.5, y_mid + 4.5), (-0.45, 1.65)
    for i, (title, footprint) in enumerate(cases):
        ax = fig.add_subplot(grid[i, 1])
        ax.add_patch(Rectangle((y_lim[0], 0), y_lim[1] - y_lim[0], z_lim[1], fc=FILL["SiO2"], ec="none"))
        ax.add_patch(Rectangle((y_lim[0], z_lim[0]), y_lim[1] - y_lim[0], -z_lim[0], fc=FILL["EPI"], ec="none"))
        for layer, (z1, z2) in (("Activ", Z_ACTIV), ("Cont", Z_CONT), ("Metal1", Z_M1)):
            if footprint and layer in blocks:
                # the block: the bounding box of the layer's shapes at the transistor, as a diluted material
                _, y1, _, y2 = blocks[layer]["rect_um"]
                ax.add_patch(Rectangle((y1, z1), y2 - y1, z2 - z1, fc=BLOCK_FILL[layer], ec=FILL[layer], lw=0.8,
                                       hatch="////"))
                ax.text((y1 + y2) / 2, (z1 + z2) / 2,
                        f"{layer} block, {blocks[layer]['fill_factor'] * 100:.0f} % filled", ha="center",
                        va="center", fontsize=8.5, color=TEXT,
                        bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.85})
                continue
            for y1, y2 in cut(shapes[layer], x_cut):
                ax.add_patch(Rectangle((y1, z1), y2 - y1, z2 - z1, fc=FILL[layer], ec="none"))
        if not footprint:
            for y1, y2 in cut(shapes["heat"], x_cut):
                ax.add_patch(Rectangle((y1, Z_HT[0]), y2 - y1, Z_HT[1] - Z_HT[0], fc=FILL["heat"], ec="none"))
                ax.annotate("heat bar, 40 nm", xy=(y2 - 0.2, 0.4), xytext=(y2 + 1.5, 1.3), fontsize=9,
                            arrowprops={"arrowstyle": "-", "color": TEXT2, "lw": 0.8})
        else:
            ax.add_patch(Rectangle((fy1, Z_ACTIV[0]), fy2 - fy1, Z_ACTIV[1] - Z_ACTIV[0], fc=FILL["heat"], ec=TEXT,
                                   lw=0.6))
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
    handles.append(Rectangle((0, 0), 1, 1, fc=BLOCK_FILL["Cont"], ec=FILL["Cont"], lw=0.8, hatch="////"))
    fig.legend(handles, ["Activ (silicon)", "Cont, emitter contact (W)", "Metal1", "heat source",
                         "device block (coarse model)"],
               loc="lower right", bbox_to_anchor=(0.98, 0.0), ncol=5, frameon=False, fontsize=9)
    fig.suptitle("Where the heat goes in: heat bars vs footprint (cuts about to scale)", fontsize=11)
    fig.subplots_adjust(left=0.05, right=0.98, top=0.88, bottom=0.2)
    fig.savefig(os.path.join(IMG, "footprint_sketch.png"), dpi=150)
    plt.close(fig)


def footprint_size(cell, variant):
    """(W, L) in um of the footprint of a single transistor's model."""
    gds = os.path.join(LAYOUT, f"thermal_{cell}_{variant}.gds")
    (layer, _), = devices(gds)
    x1, y1, x2, y2 = testcase_tools.heat_bbox(gds, layer)
    return x2 - x1, y2 - y1


def bar_rects(cell):
    """The heat bars of a single transistor's export, as rectangles (x1, y1, x2, y2) in um."""
    import gdstk
    gds = os.path.join(LAYOUT, f"thermal_{cell}.gds")
    (layer, _), = devices(gds)
    return [tuple(float(v) for v in np.ravel(p.bounding_box()))
            for p in gdstk.read_gds(gds).top_level()[0].polygons if p.layer == layer]


def fit_mesh_factor(cal):
    """(a, b) of Rth_coarse / R_halfspace = a - b * h / sqrt(W L), least squares over the npn13G2 footprints."""
    x, y = [], []
    for r in cal:
        if r["variant"] in FOOTPRINTS:
            w, l = footprint_size(f"npn13G2_Nx{r['nx']}", r["variant"])
            x.append(r["h_um"] / math.sqrt(w * l))
            y.append(r["rth_coarse"] / testcase_tools.halfspace_rth([(0.0, 0.0, w, l)]))
    slope, a = np.polyfit(x, y, 1)
    return a, -slope


def fit_device(cal):
    """{kind: (c, p)}: Rth = c * Nx^p of the npn13G2 fine models (converged)."""
    out = {}
    for kind in ("mean", "peak"):
        pts = sorted({(r["nx"], r[f"rth_fine_{kind}"]) for r in cal})
        p, logc = np.polyfit(np.log([q[0] for q in pts]), np.log([q[1] for q in pts]), 1)
        out[kind] = (math.exp(logc), p)
    return out


DEVICE_LABELS = {"npn13G2": "npn13G2, 0.07 × 0.9 µm (fit)", "npn13G2L_le2.5": "npn13G2L, 0.07 × 2.5 µm (check)",
                 "npn13G2V_le5": "npn13G2V, 0.12 × 5 µm (check)"}
DEVICE_MARKERS = {"npn13G2": "o", "npn13G2L_le2.5": "D", "npn13G2V_le5": "^"}
DEVICES = ["npn13G2"] + [prefix for prefix, _ in CHECK_DEVICES.values()]


def check_fine(cell):
    """(mean, peak) Rth in K/W of a check device's fine models, converged; None if not solved."""
    paths = [csv_path(HERE, cell, f"{cell}_fine_h{h:g}") for h in H_FINE]
    if None in paths:
        return None
    vals = [testcase_tools.read_rth(p) for p in paths]
    return tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1))


def formula_rows():
    """One row per device, Nx, footprint and h: the footprint's Rth and R_corr from the FEM models and from the
    formula (testcase_tools.r_corr). Rth_device: the power-law fit for npn13G2, their own fine models for the check
    devices. err_dT: error of the device temperature rise of the isolated transistor, (R_corr formula - R_corr FEM)
    / Rth_fine."""
    rows = []
    cells = [("npn13G2", nx, f"npn13G2_Nx{nx}", f"Nx{nx}") for nx in NX_LIST]
    cells += [(prefix, nx, f"{prefix}_Nx{nx}", f"{prefix}_Nx{nx}") for prefix, nxs in CHECK_DEVICES.values()
              for nx in nxs]
    for device, nx, cell, folder in cells:
        if device == "npn13G2":
            ref = fine(nx)
            rth_fine = ref and ref["converged"]
            rth_device = (testcase_tools.rth_npn13G2(nx, "mean"), testcase_tools.rth_npn13G2(nx, "peak"))
        else:
            rth_fine = rth_device = check_fine(cell)
        if rth_fine is None:
            continue
        hs_bars = testcase_tools.halfspace_rth(bar_rects(cell))
        for variant in FOOTPRINTS:
            w, l = footprint_size(cell, variant)
            for h in H_FOOTPRINT:
                p = csv_path(HERE, folder, f"{cell}_{variant}_h{h:g}")
                if p is None:
                    continue
                coarse = testcase_tools.read_rth(p)[0]
                fp = testcase_tools.footprint_rth(w, l, h)
                row = {"device": device, "nx": nx, "variant": variant, "w_um": w, "l_um": l, "h_um": h,
                       "rth_halfspace_footprint": testcase_tools.halfspace_rth([(0.0, 0.0, w, l)]),
                       "rth_footprint_fem": coarse, "rth_footprint_formula": fp,
                       "err_footprint_pct": 100 * (fp / coarse - 1), "rth_halfspace_bars": hs_bars}
                for i, kind in enumerate(("mean", "peak")):
                    fem = rth_fine[i] - coarse
                    formula = testcase_tools.r_corr(rth_device[i], w, l, h)
                    row[f"rth_fine_{kind}"] = rth_fine[i]
                    row[f"r_corr_{kind}_fem"] = fem
                    row[f"r_corr_{kind}_formula"] = formula
                    row[f"err_dT_{kind}_pct"] = 100 * (formula - fem) / rth_fine[i]
                rows.append(row)
    return rows


def write_formula(rows):
    keys = ["device", "nx", "variant", "w_um", "l_um", "h_um", "rth_halfspace_footprint", "rth_footprint_fem",
            "rth_footprint_formula", "err_footprint_pct", "rth_halfspace_bars", "rth_fine_mean", "r_corr_mean_fem",
            "r_corr_mean_formula", "err_dT_mean_pct", "rth_fine_peak", "r_corr_peak_fem", "r_corr_peak_formula",
            "err_dT_peak_pct"]
    path = os.path.join(HERE, "formula.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# R_corr by calculation: R_corr = Rth_device - Rth_footprint(h), Rth_footprint = R_halfspace(W, L) * "
                f"({testcase_tools.FOOTPRINT_MESH[0]} - {testcase_tools.FOOTPRINT_MESH[1]} * h / sqrt(W L)) "
                "(testcase_tools.r_corr). Rth in K/W, sizes in um.\n")
        f.write("# Rth_device: npn13G2 the power law testcase_tools.rth_npn13G2; the check devices, not used in the "
                "fit (npn13G2L emitter 0.07 x 2.5 um, npn13G2V 0.12 x 5 um), their own fine models. err_dT: error of "
                "the isolated transistor's temperature rise, (R_corr formula - R_corr FEM) / rth_fine, in %.\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def fig_formula(rows):
    """Left: the FEM footprint's Rth over the half-space value vs h / sqrt(W L), with the fitted line. Right: error
    of the device temperature with R_corr from the formula, TRANS and 5 um footprints, vs h. Colour: footprint;
    marker: device (filled: the device of the fit, open: the checks)."""
    from matplotlib.patches import Patch
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0))
    devices = [d for d in DEVICES if any(r["device"] == d for r in rows)]
    spread = {d: 1 + 0.035 * (i - (len(devices) - 1) / 2) for i, d in enumerate(devices)}
    for device in devices:
        filled = device == "npn13G2"
        for variant in FOOTPRINTS:
            sel = [r for r in rows if r["device"] == device and r["variant"] == variant]
            kw = dict(ls="", marker=DEVICE_MARKERS[device], ms=6.5, color=COLORS[variant],
                      mfc=COLORS[variant] if filled else "white", mew=1.4)
            axes[0].plot([r["h_um"] / math.sqrt(r["w_um"] * r["l_um"]) for r in sel],
                         [r["rth_footprint_fem"] / r["rth_halfspace_footprint"] for r in sel], **kw)
            jitter = 0.988 if variant == "trans" else 1.012
            axes[1].plot([r["h_um"] * spread[device] * jitter for r in sel], [r["err_dT_mean_pct"] for r in sel], **kw)

    ax = axes[0]
    a, b = testcase_tools.FOOTPRINT_MESH
    x = np.linspace(0, 1.05, 2)
    ax.plot(x, a - b * x, color=TEXT, lw=1.2, ls="--")
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("h / √(W·L)")
    ax.set_ylabel("Rth of the footprint: FEM / half-space")
    ax.set_title("The footprint alone in the coarse model", fontsize=10)
    style(ax, "both")

    ax = axes[1]
    ax.axhspan(-1, 1, color="#f0f0f0", lw=0, zorder=0)
    ax.axhline(0, color=TEXT2, lw=0.8, zorder=0)
    ax.set_xscale("log")
    ax.set_xticks(H_FOOTPRINT)
    ax.set_xticklabels([f"{h:g}" for h in H_FOOTPRINT])
    ax.minorticks_off()
    ax.set_xlabel("mesh size at the heat source h (µm)")
    ax.set_ylabel("error of the device's mean ΔT (%)")
    ax.set_title("R_corr from the formula instead of the FEM (one point per Nx)", fontsize=10)
    low = min(r["err_dT_mean_pct"] for r in rows)
    high = max(r["err_dT_mean_pct"] for r in rows)
    ax.set_ylim(min(-1.2, low - 0.2), max(1.2, high + 0.2))
    style(ax)

    handles = [Patch(fc=COLORS[v], label=LABELS[v]) for v in FOOTPRINTS]
    handles += [plt.Line2D([], [], ls="", marker=DEVICE_MARKERS[d], ms=6.5, color=TEXT2,
                           mfc=TEXT2 if d == "npn13G2" else "white", mew=1.4, label=DEVICE_LABELS[d]) for d in devices]
    handles += [plt.Line2D([], [], color=TEXT, lw=1.2, ls="--", label=f"fit: {a:.3f} − {b:.3f} · h / √(W·L)"),
                Patch(fc="#f0f0f0", label="±1 %")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(os.path.join(IMG, "rcorr_formula.png"), dpi=150)
    plt.close(fig)


def formula_summary(cal, rows):
    a, b = fit_mesh_factor(cal)
    print(f"\nR_corr by calculation\n  mesh factor fit: {a:.3f} - {b:.3f} * h/sqrt(WL)   (testcase_tools: "
          f"{testcase_tools.FOOTPRINT_MESH})")
    for kind, (c, p) in fit_device(cal).items():
        print(f"  npn13G2 fine {kind}: {c:.0f} * Nx^{p:.3f}   (testcase_tools: {testcase_tools.RTH_NPN13G2[kind]})")
    for device in DEVICES:
        for variant in FOOTPRINTS:
            for hs in ((0.5, 1.0, 2.0), (5.0,)):
                sel = [r for r in rows if r["device"] == device and r["variant"] == variant and r["h_um"] in hs]
                if sel:
                    print(f"  {device:14s} {variant:5s} h {'<= 2' if len(hs) > 1 else '= 5'}: footprint Rth within "
                          f"{max(abs(r['err_footprint_pct']) for r in sel):.1f} %, device dT within "
                          f"{max(abs(r['err_dT_mean_pct']) for r in sel):.2f} % (mean) / "
                          f"{max(abs(r['err_dT_peak_pct']) for r in sel):.2f} % (peak)  [{len(sel)} models]")
    ratio = {r["nx"]: r["rth_fine_mean"] / r["rth_halfspace_bars"] for r in rows if r["device"] == "npn13G2"}
    print("  per transistor (TRANS): Nx, W x L, fine mean / peak, half-space bars (fine / half-space; Rth_device "
          "from npn13G2's ratio), R_corr mean FEM vs formula per h")
    for device in DEVICES:
        for nx in sorted({r["nx"] for r in rows if r["device"] == device}):
            sel = sorted((r for r in rows if (r["device"], r["nx"], r["variant"]) == (device, nx, "trans")),
                         key=lambda r: r["h_um"])
            if sel:
                r0 = sel[0]
                est = r0["rth_halfspace_bars"] * ratio[nx] if nx in ratio else float("nan")
                print(f"  {device:14s} Nx {nx:2d}: {r0['w_um']:.2f} x {r0['l_um']:.2f}, fine {r0['rth_fine_mean']:.0f}"
                      f" / {r0['rth_fine_peak']:.0f}, half-space bars {r0['rth_halfspace_bars']:.0f} "
                      f"({r0['rth_fine_mean'] / r0['rth_halfspace_bars']:.3f}; {100 * (est / r0['rth_fine_mean'] - 1):+.1f} %)  "
                      + "  ".join(f"h{r['h_um']:g}: {r['r_corr_mean_fem']:.0f} vs {r['r_corr_mean_formula']:.0f}"
                                  for r in sel))


# Top views of the layouts behind each comparison (fig_overview, fig_mpa60). Metal in three groups, drawn
# translucent so that stacked metal shows darker; vias and contacts are left out.
METAL_GROUPS = (("Metal1, Metal2", (8, 10), "#c9c9c9"), ("Metal3 to Metal5", (30, 50, 67), "#8f8f8f"),
                ("TopMetal1, TopMetal2", (126, 134), "#3f4a55"))


def npn_layers(gds):
    """Heat-source layers of the npn transistors in an export (from its thermal map)."""
    with open(os.path.splitext(gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        return {s["layer"] for s in json.load(f)["sources"] if s["pcell"].startswith("npn")}


def draw_top(ax, fine_gds, trans_gds, window, title, metal=True, others=()):
    """Top view of window (x1, y1, x2, y2): Activ, metal, the npn heat bars of fine_gds, the TRANS footprints of
    trans_gds (outlined), and the heat sources on the layers in others (hatched)."""
    from matplotlib.patches import Polygon, Rectangle
    import gdstk
    x1, y1, x2, y2 = window
    box = gdstk.rectangle((x1, y1), (x2, y2))
    def inside(p):
        (a, b), (c, d) = p.bounding_box()
        return a < x2 and c > x1 and b < y2 and d > y1
    layers = npn_layers(fine_gds)
    shapes = flat_polygons(fine_gds, inside)
    def draw(polys, **kw):
        for q in gdstk.boolean(polys, box, "and") if polys else []:
            ax.add_patch(Polygon(q.points, **kw))
    draw([p for p in shapes if p.layer == 1 and p.datatype in (0, 20)], fc=FILL["Activ"], ec="none")
    if metal:
        for _, group, colour in METAL_GROUPS:
            draw([p for p in shapes if p.layer in group and p.datatype == 0], fc=colour, ec="none", alpha=0.45)
    draw([p for p in shapes if p.layer in others], fc="none", ec=FILL["heat"], hatch="////", lw=0.8)
    draw([p for p in shapes if p.layer in layers], fc=FILL["heat"], ec="none")
    for p in flat_polygons(trans_gds, lambda p: p.layer in layers):
        (a, b), (c, d) = p.bounding_box()
        ax.add_patch(Rectangle((a, b), c - a, d - b, fc="none", ec=COLORS["trans"], lw=1.8))
    ax.set_xlim(x1, x2)
    ax.set_ylim(y1, y2)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9.5, loc="left")
    ax.tick_params(labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def around(gds, margin, nx=None, ny=None):
    """Window around the TRANS footprints of gds (a _trans export), grown by margin, or to nx x ny um."""
    rects = [p.bounding_box() for p in flat_polygons(gds, lambda p: p.layer in npn_layers(gds))]
    x1, y1 = min(r[0][0] for r in rects), min(r[0][1] for r in rects)
    x2, y2 = max(r[1][0] for r in rects), max(r[1][1] for r in rects)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    w, h = (nx or x2 - x1 + 2 * margin), (ny or y2 - y1 + 2 * margin)
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def layout_legend(fig, metal=True, others=False, **kw):
    from matplotlib.patches import Rectangle
    handles = [Rectangle((0, 0), 1, 1, fc=FILL["Activ"]), Rectangle((0, 0), 1, 1, fc=FILL["heat"]),
               Rectangle((0, 0), 1, 1, fc="none", ec=COLORS["trans"], lw=1.8)]
    labels = ["Activ", "heat bars (fine model)", "TRANS footprint (coarse model)"]
    if others:
        handles.append(Rectangle((0, 0), 1, 1, fc="none", ec=FILL["heat"], hatch="////"))
        labels.append("resistor (0 W)")
    if metal:
        handles += [Rectangle((0, 0), 1, 1, fc=c, alpha=0.45) for _, _, c in METAL_GROUPS]
        labels += [name for name, _, _ in METAL_GROUPS]
    fig.legend(handles, labels, frameon=False, fontsize=9, **kw)


def fig_overview():
    """The layouts of every comparison in the README's check table, top views with their metal."""
    lay = lambda name: os.path.join(LAYOUT, name)
    panels = [
        ("thermal_npn13G2_Nx4", "(a) Calibration: one npn13G2 alone\n(Nx = 1 to 10; Nx = 4 shown)", 1.5),
        ("thermal_npn13G2L_le2.5_Nx2", "(b) npn13G2L, emitter 0.07 × 2.5 µm\n(Nx = 1, 2, 4; Nx = 2 shown)", 1.5),
        ("thermal_npn13G2V_le5_Nx4", "(c) npn13G2V, emitter 0.12 × 5 µm\n(Nx = 1 to 8; Nx = 4 shown)", 1.5),
    ]
    fig = plt.figure(figsize=(15, 7.2))
    grid = fig.add_gridspec(2, 4, height_ratios=(3.2, 1.3), hspace=0.45, wspace=0.3)
    for i, (name, title, margin) in enumerate(panels):
        ax = fig.add_subplot(grid[0, i])
        draw_top(ax, lay(name + ".gds"), lay(name + "_trans.gds"), around(lay(name + "_trans.gds"), margin), title)
        if i == 0:
            ax.set_ylabel("y (µm)", fontsize=9)
    ax = fig.add_subplot(grid[0, 3])
    draw_top(ax, CUTOUT_GDS["fine"], CUTOUT_GDS["trans"], around(CUTOUT_GDS["trans"], 0, 30, 30),
             "(d) Real design: Nx = 10 in a 60 GHz PA,\nwith its wiring (30 µm of the cut-out)")
    for j, (name, title) in enumerate((("row6", "(e) Validation: six Nx = 1 at 11 µm pitch (LO core)"),
                                       ("pair", "(f) Validation: two Nx = 10 end to end (180 GHz PA)"))):
        ax = fig.add_subplot(grid[1, 2 * j:2 * j + 2])
        draw_top(ax, lay(f"thermal_{name}.gds"), lay(f"thermal_{name}_trans.gds"),
                 around(lay(f"thermal_{name}_trans.gds"), 1.5), title)
        ax.set_xlabel("x (µm)", fontsize=9)
        if j == 0:
            ax.set_ylabel("y (µm)", fontsize=9)
    layout_legend(fig, loc="lower center", ncol=6, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("The layouts behind each check: the fine model has the heat bars, the coarse model the TRANS "
                 "footprint instead; everything else is the same", fontsize=11)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.87, bottom=0.12)
    fig.savefig(os.path.join(IMG, "checks_layouts.png"), dpi=150)
    plt.close(fig)


def fig_mpa60():
    """The 60 GHz PA's cut-out: the whole 200 um, and the transistor with the chip's wiring and with only the
    pcell's own metal (the wiring check)."""
    from matplotlib.patches import Rectangle
    if not all(os.path.isfile(g) for g in list(CUTOUT_GDS.values()) + list(NOWIRING_GDS.values())):
        return
    with open(os.path.splitext(CUTOUT_GDS["fine"])[0] + "_thermalmap.json", encoding="utf-8") as f:
        others = {s["layer"] for s in json.load(f)["sources"] if not s["pcell"].startswith("npn")}
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), gridspec_kw={"width_ratios": (1, 1, 1)})
    (cx1, cy1), (cx2, cy2) = flat_polygons(CUTOUT_GDS["fine"], lambda p: p.layer == 201)[0].bounding_box()
    draw_top(axes[0], CUTOUT_GDS["fine"], CUTOUT_GDS["trans"], (cx1, cy1, cx2, cy2),
             "(a) the 200 µm cut-out, with the chip's wiring", others=others)
    zoom = around(CUTOUT_GDS["trans"], 0, 30, 30)
    axes[0].add_patch(Rectangle(zoom[:2], zoom[2] - zoom[0], zoom[3] - zoom[1], fc="none", ec=TEXT, lw=1, ls="--"))
    draw_top(axes[1], CUTOUT_GDS["fine"], CUTOUT_GDS["trans"], zoom, "(b) the transistor with the chip's wiring",
             others=others)
    draw_top(axes[2], NOWIRING_GDS["fine"], NOWIRING_GDS["trans"], zoom,
             "(c) wiring check: only the pcell's own metal", others=others)
    for ax in axes:
        ax.set_xlabel("x (µm)", fontsize=9)
    axes[0].set_ylabel("y (µm)", fontsize=9)
    layout_legend(fig, others=True, loc="lower center", ncol=7, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(left=0.05, right=0.99, top=0.93, bottom=0.17, wspace=0.18)
    fig.savefig(os.path.join(IMG, "mpa60_layouts.png"), dpi=150)
    plt.close(fig)


def mpa60_rows(cal, device):
    """Rows of the 60 GHz MPA in models/<device>/ (mpa60_cutout: the 200 um cut-out; mpa60_nowiring: the same
    with the pcell's own metal): per footprint mesh size h, the transistor's temperature rise per watt (K/W) from the coarse model plus
    R_corr (formula and table), against the fine model of the same layout (converged). [] if nothing is solved."""
    def thermal_map(model):
        folder = testcase_tools.model_dir(HERE, device, model)
        name, = [f for f in os.listdir(folder) if f.endswith("_thermalmap.json")]
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            npn, = [s for s in json.load(f)["sources"] if s["pcell"] == MPA60["pcell"]]
        return folder, os.path.join(folder, name.replace("_thermalmap.json", ".gds")), npn["layer"]

    def rth(model):
        """(mean, peak) K/W of the transistor in one model, or None if not solved."""
        p = csv_path(HERE, device, model)
        if p is None:
            return None
        layer = thermal_map(model)[2]
        row, = [r for r in testcase_tools.read_temperatures(p) if int(r["layer"]) == layer]
        return row["dT_mean_K"] / row["power_W"], row["dT_max_K"] / row["power_W"]

    fines = [rth(f"{device}_fine_h{h:g}") for h in H_FINE]
    converged = None if None in fines else tuple(
        testcase_tools.extrapolate_geometric([v[i] for v in fines]) for i in (0, 1))
    if converged:
        print(f"{device} fine: mean " + ", ".join(f"{v[0]:.0f}" for v in fines) + f" -> {converged[0]:.0f} K/W, "
              f"peak -> {converged[1]:.0f} K/W")
    iso = {r["h_um"]: r for r in cal if (r["variant"], r["nx"]) == ("trans", MPA60["nx"])}
    rows = []
    for h in H_FOOTPRINT:
        model = f"{device}_trans_h{h:g}"
        got = rth(model)
        if got is None:
            continue
        _, gds, layer = thermal_map(model)
        x1, y1, x2, y2 = testcase_tools.heat_bbox(gds, layer)
        w, l = x2 - x1, y2 - y1
        nan = float("nan")
        row = {"model": device, "h_um": h, "w_um": w, "l_um": l, "rth_footprint": got[0],
               "rth_footprint_isolated": iso[h]["rth_coarse"] if h in iso else nan}
        for i, kind in enumerate(("mean", "peak")):
            formula = testcase_tools.r_corr(testcase_tools.rth_npn13G2(MPA60["nx"], kind), w, l, h)
            table = iso[h][f"r_corr_{kind}"] if h in iso else nan
            fine_ref = converged[i] if converged else nan
            row.update({f"r_corr_{kind}_formula": formula, f"r_corr_{kind}_table": table,
                        f"rth_{kind}_formula": got[0] + formula, f"rth_{kind}_table": got[0] + table,
                        f"rth_{kind}_fine": fine_ref,
                        f"rth_{kind}_fine_isolated": iso[h][f"rth_fine_{kind}"] if h in iso else nan,
                        f"err_{kind}_formula_pct": 100 * ((got[0] + formula) / fine_ref - 1),
                        f"err_{kind}_table_pct": 100 * ((got[0] + table) / fine_ref - 1)})
        rows.append(row)
    return rows


def write_mpa60(rows):
    keys = ["model", "h_um", "w_um", "l_um", "rth_footprint", "rth_footprint_isolated"]
    for kind in ("mean", "peak"):
        keys += [f"r_corr_{kind}_formula", f"r_corr_{kind}_table", f"rth_{kind}_formula", f"rth_{kind}_table",
                 f"rth_{kind}_fine", f"rth_{kind}_fine_isolated", f"err_{kind}_formula_pct", f"err_{kind}_table_pct"]
    path = os.path.join(HERE, "mpa60.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# 60 GHz MPA (partner design, without fill): its npn13G2 Nx = 10 at 0.1 mW, the other heat sources at "
                "0 W. model: mpa60_cutout (200 um around the transistor), mpa60_nowiring (the same with the isolated "
                "pcell's metal instead of the chip's wiring). rth_footprint: the TRANS "
                "footprint (w x l um) in the coarse model at mesh size h; _isolated: the transistor alone "
                "(calibration). rth_*_formula / _table: footprint + R_corr (formula; or from the isolated transistor's "
                "FEM models). rth_*_fine: the heat bars in the same layout, converged; _fine_isolated: the transistor "
                "alone. err in % of rth_*_fine. K/W." + chr(10))
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def interpolation(rows, variant, h):
    """R_corr (converged mean) of Nx = 2, 6, 9 from the others: linear interpolation in log(Nx), log(R_corr)."""
    sel = [r for r in rows if r["variant"] == variant and r["h_um"] == h]
    known = sorted((r["nx"], r["r_corr_mean"]) for r in sel if r["nx"] not in NX_INTERPOLATED)
    out = []
    for r in sel:
        if r["nx"] in NX_INTERPOLATED and len(known) >= 2:
            x, y = np.log([k[0] for k in known]), np.log([k[1] for k in known])
            est = math.exp(np.interp(math.log(r["nx"]), x, y))
            out.append((r["nx"], r["r_corr_mean"], est, 100 * (est / r["r_corr_mean"] - 1)))
    return out


def summary(cal, val):
    print("Calibration: Rth_coarse | R_corr mean / peak (K/W, converged fine) | F mean")
    for variant in ("trans", "fp5", "bars"):
        print(f" {variant}")
        for nx in NX_LIST:
            sub = sorted((r for r in cal if r["nx"] == nx and r["variant"] == variant), key=lambda r: r["h_um"])
            if sub:
                print(f"  Nx = {nx:2d}: fine {sub[0]['rth_fine_mean']:.0f} / {sub[0]['rth_fine_peak']:.0f}   "
                      + "   ".join(f"h{r['h_um']:g}: {r['rth_coarse']:.0f} | {r['r_corr_mean']:.0f} / "
                                   f"{r['r_corr_peak']:.0f} | {r['f_mean']:.2f}" for r in sub))
    for variant in FOOTPRINTS:
        for h in H_FOOTPRINT:
            for nx, real, est, err in interpolation(cal, variant, h):
                print(f"  {variant} h = {h:g}: R_corr of Nx = {nx} interpolated from Nx = 1, 4, 8, 10: {est:.0f} vs "
                      f"{real:.0f} K/W ({err:+.1f} %)")
    print("\nValidation: error of dT_footprint + P * R_corr vs fine (mean; peak), per transistor")
    for name in CLUSTERS:
        for case in CASES:
            for v in VARIANTS:
                sel = [r for r in val if (r["cluster"], r["case"], r["variant"], r["h_um"]) == (name, case, *v)]
                cells = [(f"{r['err_add_mean_pct']:+.1f};{r['err_add_peak_pct']:+.1f}" if "err_add_mean_pct" in r
                          else "n/a") + ("*" if r["power_W"] == 0 else "") for r in sel]
                if sel:
                    print(f"  {name:4s} {case:3s} {v[0]:5s} h{v[1]:g}: " + "  ".join(cells))
    print("  (* unheated)")
    for v in VARIANTS:
        for heated in (True, False):
            sel = [r for r in val if (r["variant"], r["h_um"]) == v and (r["power_W"] > 0) == heated
                   and "err_add_mean_pct" in r]
            if sel:
                print(f"  {v[0]:5s} h{v[1]:g} {'heated  ' if heated else 'unheated'}: worst mean "
                      f"{max(abs(r['err_add_mean_pct']) for r in sel):.1f} %, worst peak "
                      f"{max(abs(r['err_add_peak_pct']) for r in sel):.1f} %; factor F instead: "
                      f"{min(r['err_fac_mean_pct'] for r in sel):+.0f} to {max(r['err_fac_mean_pct'] for r in sel):+.0f} %")


if __name__ == "__main__":
    cal = calibration()
    print("written:", write_calibration(cal))
    val = validation(cal)
    print("written:", write_validation(val))
    if cal:
        fig_coarse(cal)
        fig_calibration(cal)
    if any("err_add_mean_pct" in r for r in val):
        fig_validation(val)
    fig_layouts()
    fig_sketch()
    fig_overview()
    fig_mpa60()
    summary(cal, val)
    mpa = mpa60_rows(cal, "mpa60_cutout") + mpa60_rows(cal, "mpa60_nowiring")
    if mpa:
        print("written:", write_mpa60(mpa))
        for r in mpa:
            print(f"  {r['model']} h{r['h_um']:g}: footprint {r['rth_footprint']:.0f} (isolated "
                  f"{r['rth_footprint_isolated']:.0f}) + R_corr formula {r['r_corr_mean_formula']:.0f} = "
                  f"{r['rth_mean_formula']:.0f}, table {r['rth_mean_table']:.0f}; fine {r['rth_mean_fine']:.0f} "
                  f"(isolated {r['rth_mean_fine_isolated']:.0f}); err formula {r['err_mean_formula_pct']:+.2f} % / "
                  f"table {r['err_mean_table_pct']:+.2f} % (mean), {r['err_peak_formula_pct']:+.2f} % / "
                  f"{r['err_peak_table_pct']:+.2f} % (peak)")
    arr = array_rows(cal)
    if arr:
        print("written:", write_array(arr))
        fig_array(arr)
        array_summary(arr)
    form = formula_rows()
    print("written:", write_formula(form))
    if form:
        fig_formula(form)
        formula_summary(cal, form)
