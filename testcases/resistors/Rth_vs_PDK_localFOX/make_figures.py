"""Table and figure of the local field oxide check (results.csv, img/).

Run with the palace venv after the models are solved:  python make_figures.py

Per resistor and variant: Rth from the mean and the peak temperature of the heated body with stackup lfox (field
oxide only under the resistors), extrapolated from the three mesh sizes as in ../Rth_vs_PDK, and its difference to
stackup fox (field oxide everywhere) from ../Rth_vs_PDK/results.csv. The difference is also given at each mesh size
(both stackups solved with the same h): the extrapolation amplifies mesh noise, the comparison at one mesh size does
not. The figure shows the difference at the finest mesh size.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "Rth_vs_PDK")
sys.path.insert(0, BASE)
import build_models as base  # noqa: E402
from build_models import testcase_tools  # noqa: E402
from make_figures import pdk_rth  # noqa: E402

STACKUP = "lfox"
FINEST = f"mean_vs_fox_percent_h{base.H_FINE[-1]:g}"
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"a": "#2370cd", "s": "#f47230", "t": "#1a9e77"}
LABELS = {"a": "alone", "s": "Metal1 strips, 8 × 50 µm", "t": "terminals at backside temperature"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def base_results():
    """{(type, w, l, variant, stackup): row} of ../Rth_vs_PDK/results.csv"""
    with open(os.path.join(BASE, "results.csv"), encoding="utf-8") as f:
        rows = csv.DictReader(line for line in f if not line.startswith("#"))
        return {(r["type"], float(r["w_um"]), float(r["l_um"]), r["variant"], r["stackup"]): r for r in rows}


def results():
    reference = base_results()
    rows = []
    for pcell in base.TYPES:
        for w, l in base.SIZES:
            device = base.device_name(pcell, w, l)
            for variant in base.VARIANTS:
                vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(
                    HERE, device, base.model_name(device, variant, STACKUP, h))) for h in base.H_FINE]
                mean = testcase_tools.extrapolate_geometric([v[0] for v in vals])
                peak = testcase_tools.extrapolate_geometric([v[1] for v in vals])
                fox_vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(
                    BASE, device, base.model_name(device, variant, "fox", h))) for h in base.H_FINE]
                fox = reference[(pcell, w, l, variant, "fox")]
                ox1 = reference[(pcell, w, l, variant, "ox1")]
                rows.append({"type": pcell, "w_um": w, "l_um": l, "variant": variant, "stackup": STACKUP,
                             "rth_pdk": pdk_rth(w, l),
                             **{f"rth_mean_h{h:g}": v[0] for h, v in zip(base.H_FINE, vals)},
                             "rth_mean": mean, "rth_peak": peak,
                             "last_mesh_step_percent": 100 * (vals[2][0] / vals[1][0] - 1),
                             "mean_over_pdk": mean / pdk_rth(w, l), "peak_over_pdk": peak / pdk_rth(w, l),
                             "rth_mean_fox": float(fox["rth_mean"]), "rth_peak_fox": float(fox["rth_peak"]),
                             "rth_mean_ox1": float(ox1["rth_mean"]),
                             **{f"mean_vs_fox_percent_h{h:g}": 100 * (v[0] / f[0] - 1)
                                for h, v, f in zip(base.H_FINE, vals, fox_vals)},
                             **{f"peak_vs_fox_percent_h{h:g}": 100 * (v[1] / f[1] - 1)
                                for h, v, f in zip(base.H_FINE, vals, fox_vals)},
                             "mean_vs_fox_percent": 100 * (mean / float(fox["rth_mean"]) - 1),
                             "peak_vs_fox_percent": 100 * (peak / float(fox["rth_peak"]) - 1),
                             # the share of the fox effect (fox against ox1) that the local field oxide keeps
                             "fox_effect_kept_percent": 100 * (float(ox1["rth_mean"]) - mean)
                             / (float(ox1["rth_mean"]) - float(fox["rth_mean"]))})
    return rows


def write_csv(rows):
    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("# Rth in K/W from the mean and the peak temperature of the heated body with stackup lfox (field oxide "
                "only under the resistors), extrapolated from the three mesh sizes; *_fox and *_ox1 from "
                "../Rth_vs_PDK/results.csv; make_figures.py\n")
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in row.items()})


def figure(rows):
    fig, axes = plt.subplots(1, len(base.TYPES), figsize=(11, 4.0), sharey=True)
    x = range(len(base.SIZES))
    for ax, pcell in zip(axes, base.TYPES):
        for variant in base.VARIANTS:
            y = [next(r[FINEST] for r in rows
                      if (r["type"], r["w_um"], r["l_um"], r["variant"]) == (pcell, w, l, variant))
                 for w, l in base.SIZES]
            ax.plot(x, y, color=COLORS[variant], linewidth=2, marker="o", markersize=6, label=LABELS[variant])
        ax.axhline(0.0, color=TEXT2, linewidth=1)
        ax.set_title(pcell, loc="left", fontsize=11)
        ax.set_xticks(list(x), [f"{w:g} × {l:g}" for w, l in base.SIZES])
        ax.set_xlabel("w × l (µm)")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel(f"Rth, local field oxide against\nfield oxide everywhere (%), h = {base.H_FINE[-1]:g} µm")
    axes[0].set_ylim(-1, 1)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9)
    fig.suptitle("Resistors: field oxide only under the resistor (+2 µm) instead of everywhere "
                 "(mean temperature of the body)", x=0.01, ha="left", fontsize=12)
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    fig.savefig(os.path.join(IMG, "localfox_vs_fox.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    rows = results()
    write_csv(rows)
    figure(rows)
    print(f"{'resistor':17s} {'var':3s} {'lfox':>7s} {'fox':>7s} {'mean%':>6s} {'peak%':>6s} {'kept%':>6s} "
          f"{'/PDK':>5s} {'step%':>5s} | at h: mean% / peak%")
    for r in rows:
        print(f"{base.device_name(r['type'], r['w_um'], r['l_um']):17s} {r['variant']:3s} {r['rth_mean']:7.0f} "
              f"{r['rth_mean_fox']:7.0f} {r['mean_vs_fox_percent']:6.2f} {r['peak_vs_fox_percent']:6.2f} "
              f"{r['fox_effect_kept_percent']:6.1f} {r['mean_over_pdk']:5.2f} {r['last_mesh_step_percent']:5.1f} | "
              + "  ".join(f"{r[f'mean_vs_fox_percent_h{h:g}']:+.2f}/{r[f'peak_vs_fox_percent_h{h:g}']:+.2f}"
                          for h in base.H_FINE))
