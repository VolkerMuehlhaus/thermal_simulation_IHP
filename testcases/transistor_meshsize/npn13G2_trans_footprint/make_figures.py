"""Figures and tables of the TRANS footprint study (written to img/, trans_corrections.csv and validation.csv).

Run with the palace venv after the models are solved:  python make_figures.py
Needs the solved models of ../../npn_vs_PDK/npn13G2_Rth_vs_Nx (fine reference for Nx = 1, 4, 8, 10) and
../npn13G2_footprint/corrections.csv (R_corr of the 5 um footprint, for the comparison).

Calibration: R_corr = Rth_fine - Rth_coarse and F = Rth_fine / Rth_coarse per Nx and mesh size, with Rth_coarse from
the mean temperature of the TRANS footprint and Rth_fine from the mean or the peak temperature of the heat bars, either
converged (extrapolated from 4 mesh sizes) or at 0.0625 um.
Validation: each transistor of the clusters, dT_footprint + P * R_corr against the fine model at 0.0625 um, with
R_corr against the single transistor at 0.0625 um (so the fine mesh's own error cancels).
"""
import csv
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
from build_models import (NX_LIST, NX_FINE, H_FINE, H_TRANS, CLUSTERS, CASES, H_CLUSTER_FINE, H_CLUSTER,  # noqa: E402
                          LAYOUT, devices)

REFERENCE = os.path.join(HERE, "..", "..", "npn_vs_PDK", "npn13G2_Rth_vs_Nx")
REF_MESHES = ("_mesh0.25", "", "_mesh0.0625", "_mesh0.03125")      # 0.25, 0.125, 0.0625, 0.03125 um
FP5_CORRECTIONS = os.path.join(HERE, "..", "npn13G2_footprint", "corrections.csv")
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
H_COLORS = dict(zip(H_TRANS, ("#9dc8f7", "#519ced", "#2370cd", "#0f4a96")))     # sequential: mesh size
VARIANTS = [("trans", 2.0), ("trans", 5.0), ("fp5", 2.0), ("fp5", 5.0)]
V_STYLE = {("trans", 2.0): ("#6a4ce2", "s"), ("trans", 5.0): ("#ee7fac", "s"),
           ("fp5", 2.0): ("#00b894", "o"), ("fp5", 5.0): ("#257de0", "o")}
V_LABEL = {"trans": "TRANS footprint", "fp5": "footprint ≥ 5 µm"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def csv_path(testcase, device, model):
    path = testcase_tools.temperatures_csv(testcase, device, model)
    return path if os.path.isfile(path) else None


def fine(nx):
    """{'converged': (mean, peak), '0.0625': (mean, peak)} Rth in K/W of the single transistor's fine models."""
    if nx in NX_FINE:
        paths = [csv_path(HERE, f"Nx{nx}", f"npn13G2_Nx{nx}_fine_h{h:g}") for h in H_FINE]
    else:
        paths = [csv_path(REFERENCE, f"Nx{nx}", f"npn13G2_Nx{nx}_thermal{s}") for s in REF_MESHES]
    if None in paths:
        return None
    vals = [testcase_tools.read_rth(p) for p in paths]
    return {"converged": tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1)),
            "0.0625": vals[2], "meshes": vals}


def calibration():
    rows = []
    for nx in NX_LIST:
        ref = fine(nx)
        if ref is None:
            continue
        for h in H_TRANS:
            p = csv_path(HERE, f"Nx{nx}", f"npn13G2_Nx{nx}_trans_h{h:g}")
            if p is None:
                continue
            coarse = testcase_tools.read_rth(p)[0]
            row = {"nx": nx, "h_um": h, "rth_coarse": coarse}
            for key, suffix in (("converged", ""), ("0.0625", "_0.0625")):
                for i, kind in enumerate(("mean", "peak")):
                    row[f"rth_fine_{kind}{suffix}"] = ref[key][i]
                    row[f"r_corr_{kind}{suffix}"] = ref[key][i] - coarse
                    row[f"f_{kind}{suffix}"] = ref[key][i] / coarse
            rows.append(row)
    return rows


def write_calibration(rows):
    keys = ["nx", "h_um", "rth_coarse"]
    for suffix in ("", "_0.0625"):
        keys += [f"{x}_{kind}{suffix}" for x in ("rth_fine", "r_corr", "f") for kind in ("mean", "peak")]
    path = os.path.join(HERE, "trans_corrections.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# npn13G2 with its TRANS (26/0) rectangle as the footprint, on Activ: correction from the footprint's "
                "mean temperature in the coarse model to the device temperature of the fine model.\n")
        f.write("# rth_coarse: K/W, mean temperature of the footprint. rth_fine_*: fine model, extrapolated (no suffix) "
                "or at 0.0625 um (_0.0625). r_corr = rth_fine - rth_coarse (K/W, added), f = rth_fine / rth_coarse.\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def fp5_corrections():
    """{(nx, h): row} of the 5 um footprint on Activ, from part 1."""
    with open(FP5_CORRECTIONS, encoding="utf-8") as f:
        rows = csv.DictReader(line for line in f if not line.startswith("#"))
        return {(int(r["nx"]), float(r["h_um"])): {k: float(v) for k, v in r.items() if k.startswith(("r_corr", "f_"))}
                for r in rows if r["target"] == "Activ" and r["variant"] == "fp5"}


def cluster_temperatures(name, case, variant, h):
    """[(power W, dT_mean, dT_max), ...] per transistor, left to right; None if not solved."""
    p = csv_path(HERE, name, f"{name}_{case}_{variant}_h{h:g}")
    if p is None:
        return None
    order = [layer for layer, _ in devices(os.path.join(LAYOUT, f"thermal_{name}.gds"))]
    by_layer = {int(r["layer"]): (r["power_W"], r["dT_mean_K"], r["dT_max_K"]) for r in testcase_tools.read_temperatures(p)}
    return [by_layer[layer] for layer in order]


def validation(cal):
    trans = {(r["nx"], r["h_um"]): r for r in cal}
    fp5 = fp5_corrections()
    rows = []
    for name, spec in CLUSTERS.items():
        nx = spec["nx"]
        for case in CASES:
            ref = cluster_temperatures(name, case, "fine", H_CLUSTER_FINE)
            if ref is None:
                continue
            for variant, h in VARIANTS:
                got = cluster_temperatures(name, case, variant, h)
                corr = (trans if variant == "trans" else fp5).get((nx, h))
                for i, (p, fine_mean, fine_peak) in enumerate(ref):
                    row = {"cluster": name, "case": case, "device": i + 1, "nx": nx, "power_W": p, "variant": variant,
                           "h_um": h, "dT_fine_mean": fine_mean, "dT_fine_peak": fine_peak}
                    if got is not None and corr is not None:
                        _, fp_mean, fp_max = got[i]
                        row["dT_footprint"] = fp_mean
                        for kind, ref_t in (("mean", fine_mean), ("peak", fine_peak)):
                            add = fp_mean + p * corr[f"r_corr_{kind}_0.0625"]
                            row[f"dT_add_{kind}"] = add
                            row[f"err_add_{kind}_pct"] = 100 * (add / ref_t - 1)
                        if p == 0:
                            row["dT_footprint_max"] = fp_max
                            row["err_fpmax_peak_pct"] = 100 * (fp_max / fine_peak - 1)
                    rows.append(row)
    return rows


def write_validation(rows):
    keys = ["cluster", "case", "device", "nx", "power_W", "variant", "h_um", "dT_fine_mean", "dT_fine_peak",
            "dT_footprint", "dT_add_mean", "err_add_mean_pct", "dT_add_peak", "err_add_peak_pct", "dT_footprint_max",
            "err_fpmax_peak_pct"]
    path = os.path.join(HERE, "validation.csv")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# row6: six npn13G2 Nx = 1 at 11 um pitch; pair: two Nx = 10 end to end, heat bars 5.6 um apart. "
                "case all: every transistor 1 mW per emitter; one: only one (row6: the third, pair: the left one).\n")
        f.write("# fine: heat bars, 0.0625 um. trans / fp5: footprints on Activ; add = dT_footprint + P * R_corr "
                "(R_corr against the single transistor at 0.0625 um); err in % of the fine model. dT in K. "
                "footprint_max: the footprint's hottest node (unheated transistors).\n")
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path


def style(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def fig_calibration(rows):
    """Left: Rth of the fine model and of the TRANS footprint vs Nx. Right: R_corr vs Nx, per mesh size."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    nxs = sorted({r["nx"] for r in rows})
    for ax, key, ylabel in ((axes[0], "rth_coarse", "Rth (K/W), mean temperature"),
                            (axes[1], "r_corr_mean", "R_corr = Rth_fine − Rth_coarse (K/W)")):
        if key == "rth_coarse":
            ax.plot(nxs, [next(r["rth_fine_mean"] for r in rows if r["nx"] == n) for n in nxs], color=TEXT, lw=2,
                    ls="--", marker="D", ms=5, label="fine model, converged")
        for h in H_TRANS:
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
                    label = f"{V_LABEL[v[0]]}, h = {v[1]:g} µm" if (i, j, r["device"]) == (0, 0, 1) else None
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


def fig_layouts():
    """Top view of the two clusters: Activ, heat bars, TRANS and 5 um footprints."""
    import gdstk
    from matplotlib.patches import Polygon, Rectangle

    def shapes(path, keep):
        cell = gdstk.read_gds(path).top_level()[0].copy("flat").flatten()
        return [p for p in cell.polygons if keep(p)]

    fig, axes = plt.subplots(1, 2, figsize=(15, 3.4), gridspec_kw={"width_ratios": [62, 46]})
    for ax, name in zip(axes, CLUSTERS):
        layers = {layer for layer, _ in devices(os.path.join(LAYOUT, f"thermal_{name}.gds"))}
        fine_gds = os.path.join(LAYOUT, f"thermal_{name}.gds")
        for p in shapes(fine_gds, lambda p: p.layer == 1 and p.datatype in (0, 20)):
            ax.add_patch(Polygon(p.points, fc="#8fb3de", ec="none"))
        for p in shapes(fine_gds, lambda p: p.layer in layers):
            ax.add_patch(Polygon(p.points, fc="#e8590c", ec="none"))
        for variant, color, ls in (("trans", "#6a4ce2", "-"), ("fp5", "#00b894", "--")):
            for k, p in enumerate(shapes(os.path.join(LAYOUT, f"thermal_{name}_{variant}.gds"),
                                         lambda p: p.layer in layers)):
                (x1, y1), (x2, y2) = p.bounding_box()
                ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc="none", ec=color, lw=1.8, ls=ls,
                                       label=V_LABEL[variant] if k == 0 else None))
        ax.add_patch(Rectangle((0, 0), 0, 0, fc="#8fb3de", label="Activ"))
        ax.add_patch(Rectangle((0, 0), 0, 0, fc="#e8590c", label="heat bars"))
        (x1, y1), (x2, y2) = next(c for c in gdstk.read_gds(os.path.join(LAYOUT, name + ".gds")).top_level()
                                  if c.name == name).bounding_box()
        ax.set_xlim(x1 - 1.5, x2 + 1.5)
        ax.set_ylim(y1 - 1.5, y2 + 1.5)
        ax.set_aspect("equal")
        ax.set_xlabel("x (µm)")
        ax.set_title("six Nx = 1 at 11 µm pitch (as in the LO core)" if name == "row6"
                     else "two Nx = 10 end to end (as in the 180 GHz PA)", fontsize=10)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("y (µm)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(IMG, "clusters.png"), dpi=150)
    plt.close(fig)


def interpolation(rows, h):
    """R_corr (converged mean) of Nx = 2, 6, 9 from the others: linear interpolation in log(Nx), log(R_corr)."""
    known = sorted((r["nx"], r["r_corr_mean"]) for r in rows if r["h_um"] == h and r["nx"] not in NX_FINE)
    out = []
    for r in rows:
        if r["h_um"] == h and r["nx"] in NX_FINE and len(known) >= 2:
            x, y = np.log([k[0] for k in known]), np.log([k[1] for k in known])
            est = math.exp(np.interp(math.log(r["nx"]), x, y))
            out.append((r["nx"], r["r_corr_mean"], est, 100 * (est / r["r_corr_mean"] - 1)))
    return out


def summary(cal, val):
    print("Calibration (TRANS footprint on Activ): Rth_coarse | R_corr mean / peak (K/W, converged fine) | F mean")
    for nx in sorted({r["nx"] for r in cal}):
        sub = sorted((r for r in cal if r["nx"] == nx), key=lambda r: r["h_um"])
        print(f"  Nx = {nx:2d}: fine {sub[0]['rth_fine_mean']:.0f} / {sub[0]['rth_fine_peak']:.0f}   " + "   ".join(
            f"h{r['h_um']:g}: {r['rth_coarse']:.0f} | {r['r_corr_mean']:.0f} / {r['r_corr_peak']:.0f} | "
            f"{r['f_mean']:.2f}" for r in sub))
    for h in H_TRANS:
        for nx, real, est, err in interpolation(cal, h):
            print(f"  h = {h:g}: R_corr of Nx = {nx} interpolated from Nx = 1, 4, 8, 10: {est:.0f} vs {real:.0f} K/W "
                  f"({err:+.1f} %)")
    print("\nValidation: error of dT_footprint + P * R_corr vs fine (mean; peak), per transistor")
    for name in CLUSTERS:
        for case in CASES:
            for v in VARIANTS:
                sel = [r for r in val if (r["cluster"], r["case"], r["variant"], r["h_um"]) == (name, case, *v)]
                if not sel:
                    continue
                cells = []
                for r in sel:
                    if "err_add_mean_pct" in r:
                        cells.append(f"{r['err_add_mean_pct']:+.1f};{r['err_add_peak_pct']:+.1f}"
                                     + ("*" if r["power_W"] == 0 else ""))
                    else:
                        cells.append("n/a")
                print(f"  {name:4s} {case:3s} {v[0]:5s} h{v[1]:g}: " + "  ".join(cells))
    print("  (* unheated)")
    for v in VARIANTS:
        for heated in (True, False):
            sel = [r for r in val if (r["variant"], r["h_um"]) == v and (r["power_W"] > 0) == heated
                   and "err_add_mean_pct" in r]
            if sel:
                print(f"  {v[0]:5s} h{v[1]:g} {'heated  ' if heated else 'unheated'}: worst mean "
                      f"{max(abs(r['err_add_mean_pct']) for r in sel):.1f} %, worst peak "
                      f"{max(abs(r['err_add_peak_pct']) for r in sel):.1f} %")


if __name__ == "__main__":
    cal = calibration()
    print("written:", write_calibration(cal))
    val = validation(cal)
    print("written:", write_validation(val))
    if cal:
        fig_calibration(cal)
    if any("err_add_mean_pct" in r for r in val):
        fig_validation(val)
    fig_layouts()
    summary(cal, val)
