"""Table and figure of the resistor check against the PDK's resistor model (results.csv, img/).

Run with the palace venv after the models are solved:  python make_figures.py

Per resistor, variant (a alone, s with Metal1 strips, t terminals at the backside temperature) and stackup (ox1, fox):
Rth from the mean and from the peak temperature of the heated body, extrapolated from h = 0.125, 0.0625 and
0.03125 um, and the ratio to the PDK model's Rth.

PDK: the resistors are r3_cmc models (resistors_mod.lib of IHP-Open-PDK) with gth0 = gthc = 1e-12, gtha = 6e-6 W/K
per um2 and gthp = 2e-6 W/K per um for rhigh, rppd and rsil alike: Rth = 1 / (gtha * w * l + gthp * 2 * (w + l)),
with the drawn w and l (the model's width offset xw of 0.006 to 0.04 um is left out).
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
from build_models import H_FINE, SIZES, STACKUPS, TYPES, VARIANTS, device_name, model_name  # noqa: E402

IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)
GTHA, GTHP = 6e-6, 2e-6            # W/K per um2, W/K per um

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"a": "#2370cd", "s": "#f47230", "t": "#1a9e77"}
LABELS = {"a": "alone", "s": "Metal1 strips, 8 × 50 µm", "t": "terminals at backside temperature"}
STACKUP_LABELS = {"ox1": "oxide 1.0 W/(m K) everywhere", "fox": "field oxide 1.4, oxide above 1.1 W/(m K)"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def pdk_rth(w, l):
    return 1.0 / (GTHA * w * l + GTHP * 2 * (w + l))


def results():
    rows = []
    for pcell in TYPES:
        for w, l in SIZES:
            device = device_name(pcell, w, l)
            for variant in VARIANTS:
                for stackup in STACKUPS:
                    vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(
                        HERE, device, model_name(device, variant, stackup, h))) for h in H_FINE]
                    mean = testcase_tools.extrapolate_geometric([v[0] for v in vals])
                    peak = testcase_tools.extrapolate_geometric([v[1] for v in vals])
                    rows.append({"type": pcell, "w_um": w, "l_um": l, "variant": variant, "stackup": stackup,
                                 "rth_pdk": pdk_rth(w, l),
                                 **{f"rth_mean_h{h:g}": v[0] for h, v in zip(H_FINE, vals)},
                                 "rth_mean": mean, "rth_peak": peak,
                                 "last_mesh_step_percent": 100 * (vals[2][0] / vals[1][0] - 1),
                                 "mean_over_pdk": mean / pdk_rth(w, l), "peak_over_pdk": peak / pdk_rth(w, l)})
    return rows


def write_csv(rows):
    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("# Rth in K/W from the mean and the peak temperature of the heated body, extrapolated from the three "
                "mesh sizes; rth_pdk: the PDK's r3_cmc model. make_figures.py\n")
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in row.items()})


def figure(rows):
    fig, axes = plt.subplots(1, len(TYPES), figsize=(11, 4.2), sharey=True)
    x = range(len(SIZES))
    for ax, pcell in zip(axes, TYPES):
        for variant in VARIANTS:
            for stackup, style in (("ox1", dict(linestyle="--", marker="o", markerfacecolor="white")),
                                   ("fox", dict(linestyle="-", marker="o"))):
                y = [next(r["mean_over_pdk"] for r in rows if (r["type"], r["w_um"], r["l_um"], r["variant"],
                                                              r["stackup"]) == (pcell, w, l, variant, stackup))
                     for w, l in SIZES]
                ax.plot(x, y, color=COLORS[variant], linewidth=2, markersize=6, **style,
                        label=f"{LABELS[variant]}; {STACKUP_LABELS[stackup]}")
        ax.axhline(1.0, color=TEXT2, linewidth=1)
        ax.set_title(pcell, loc="left", fontsize=11)
        ax.set_xticks(list(x), [f"{w:g} × {l:g}" for w, l in SIZES])
        ax.set_xlabel("w × l (µm)")
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylabel("Rth simulated / Rth of the PDK model")
    axes[0].set_ylim(0, None)
    axes[0].text(0.02, 1.03, "PDK model", color=TEXT2, fontsize=9, transform=axes[0].get_yaxis_transform())
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.suptitle("Resistors: simulated thermal resistance against the PDK model (mean temperature of the body)",
                 x=0.01, ha="left", fontsize=12)
    fig.tight_layout(rect=(0, 0.16, 1, 0.95))
    fig.savefig(os.path.join(IMG, "rth_vs_pdk.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    rows = results()
    write_csv(rows)
    figure(rows)
    print(f"{'resistor':17s} {'var':3s} {'PDK':>7s} | " + " | ".join(
        f"{s:>4s}: {'mean':>7s} {'peak':>7s} {'/PDK':>5s} {'step%':>5s}" for s in STACKUPS) + " | fox/ox1")
    for pcell in TYPES:
        for w, l in SIZES:
            for variant in VARIANTS:
                sel = {r["stackup"]: r for r in rows
                       if (r["type"], r["w_um"], r["l_um"], r["variant"]) == (pcell, w, l, variant)}
                print(f"{device_name(pcell, w, l):17s} {variant:3s} {pdk_rth(w, l):7.0f} | " + " | ".join(
                    f"{'':4s}  {sel[s]['rth_mean']:7.0f} {sel[s]['rth_peak']:7.0f} {sel[s]['mean_over_pdk']:5.2f} "
                    f"{sel[s]['last_mesh_step_percent']:5.1f}" for s in STACKUPS)
                    + f" | {sel['fox']['rth_mean'] / sel['ox1']['rth_mean']:.3f}")
