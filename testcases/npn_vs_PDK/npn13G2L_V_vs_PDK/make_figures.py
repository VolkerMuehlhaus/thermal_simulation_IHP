"""Figures and table of the npn13G2L / npn13G2V check against the PDK's Rth (img/, results.csv).

Run with the palace venv after the models are solved:  python make_figures.py
Needs the solved models of ../../transistor_meshsize/npn13G2_Rth_vs_T_and_P (part lowpower: the npn13G2 with the
standard stackup).

Per device: Rth from the mean and the peak temperature of the heat bars, extrapolated from h = 0.125, 0.0625 and
0.03125 um, with the standard stackup (ihp) and with 148 W/(m K) below the EPI (bulk148); the PDK model's Rth
(sg13g2_hbt_mod.lib); the measured Rth of the SG13S devices; and two half-space values with k = 83 W/(m K): of the
heat bars, and of their bounding box heated as a whole (the lowest Rth that any heat distribution inside the device
can have on such silicon, without the metal).
"""
import csv
import os
import sys

import gdstk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402
from build_models import DEVICES, H_FINE, SHORT, emitter_length, model_name  # noqa: E402

LOWPOWER = os.path.join(HERE, "..", "..", "transistor_meshsize", "npn13G2_Rth_vs_T_and_P")
LOWPOWER_MESHES = (0.125, 0.0625, 0.03125)
IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)
HEAT_LAYER = 202

# rth of sg13g2_hbt_mod.lib (IHP-Open-PDK), El = emitter length in um
PDK = {"npn13G2": lambda nx, el: 3260.0 * (4.0 / nx) ** 0.9,
       "npn13G2L": lambda nx, el: 1630.0 * (2.5 / el) ** 0.85 * (4.0 / nx) ** 0.8,
       "npn13G2V": lambda nx, el: 1550.0 * (2.5 / el) * (4.0 / nx) ** 0.88}
MEASURED = {"MFT1": 11500.0, "MFT2": 9040.0}      # K/W, centre emitter (see ../SG13S_HBT_paper_check)
TITLES = {"npn13G2": "npn13G2 (emitter 0.07 × 0.9 µm)", "npn13G2L": "npn13G2L (0.07 × 2.5 µm)",
          "npn13G2V": "npn13G2V (0.12 × 5 µm)"}

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COLORS = {"ihp": "#2370cd", "bulk148": "#f47230"}
LABELS = {"ihp": "simulation, 83 W/(m K) everywhere (the stackup)",
          "bulk148": "simulation, 148 W/(m K) below the EPI (test)"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def converged(testcase, cell, names):
    vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(testcase, cell, n)) for n in names]
    return tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1))


def results():
    rows = []
    for cell, (kind, nx, heated, gds, stackups) in DEVICES.items():
        bars = [(a[0], a[1], b[0], b[1]) for a, b in (p.bounding_box() for p in gdstk.read_gds(gds).top_level()[0].polygons
                                                      if p.layer == HEAT_LAYER)]
        box = (min(b[0] for b in bars), min(b[1] for b in bars), max(b[2] for b in bars), max(b[3] for b in bars))
        row = {"cell": cell, "type": kind, "nx": nx, "emitter_length_um": emitter_length(cell) or "",
               "heated_emitters": heated,
               "rth_reference": MEASURED[cell] if kind == "SG13S" else PDK[kind](nx, emitter_length(cell)),
               "reference": "measured" if kind == "SG13S" else "PDK",
               "halfspace_bars": testcase_tools.halfspace_rth(bars), "halfspace_box": testcase_tools.halfspace_rth([box])}
        for stackup in ("ihp", "bulk148"):
            if cell in SHORT and stackup == "bulk148":
                continue
            if stackup in stackups:
                mean, peak = converged(HERE, cell, [model_name(cell, stackup, h) for h in H_FINE])
            else:       # npn13G2 with the standard stackup
                mean, peak = converged(LOWPOWER, cell, [f"{cell}_fine_h{h:g}_T298_P0.01" for h in LOWPOWER_MESHES])
            row.update({f"rth_mean_{stackup}": mean, f"rth_peak_{stackup}": peak,
                        f"mean_vs_reference_{stackup}_pct": 100 * (mean / row["rth_reference"] - 1),
                        f"peak_vs_reference_{stackup}_pct": 100 * (peak / row["rth_reference"] - 1)})
        rows.append(row)
    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), restval="")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.5g}" if isinstance(v, float) else v for k, v in row.items()})
    return rows


def figure(rows):
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.3))
    for ax, kind in zip(axes, ("npn13G2", "npn13G2L", "npn13G2V")):
        mine = [r for r in rows if r["type"] == kind and r["cell"] not in SHORT]
        nxs = [r["nx"] for r in mine]
        ax.grid(True, which="both", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.plot(nxs, [r["rth_reference"] for r in mine], color=TEXT, linewidth=2, label="PDK model")
        ax.plot(nxs, [r["halfspace_box"] for r in mine], color=TEXT2, linewidth=1.2, linestyle=(0, (4, 3)),
                label="the box around all heat bars heated evenly, on a half-space of 83 W/(m K), no metal")
        for stackup in ("ihp", "bulk148"):
            ax.plot(nxs, [r[f"rth_mean_{stackup}"] for r in mine], "o-", color=COLORS[stackup], linewidth=1.5,
                    markersize=7, markeredgecolor="white", markeredgewidth=1.2, label=LABELS[stackup])
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(nxs)
        ax.set_xticklabels(["" if n == 9 else str(n) for n in nxs])
        ax.minorticks_off()
        lo, hi = ax.get_ylim()
        ticks = [v for v in (300, 500, 1000, 2000, 3000, 5000, 10000) if lo <= v <= hi]
        ax.set_yticks(ticks)
        ax.set_yticklabels([str(v) for v in ticks])
        ax.set_title(TITLES[kind], loc="left", fontsize=10.5)
        ax.set_xlabel("Number of emitters Nx")
    axes[0].set_ylabel("Rth from the mean temperature (K/W)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.14, 1, 1))
    fig.savefig(os.path.join(IMG, "rth_vs_pdk.png"), dpi=160)
    plt.close(fig)


def main():
    rows = results()
    print("Rth in K/W (mean / peak), difference to the PDK model or the measurement in %")
    print(f"  {'cell':22s} {'reference':>10s}   {'83 everywhere':>32s}   {'148 below the EPI':>32s}   half-space: bars, box")
    for r in rows:
        cols = "   ".join(f"{r[f'rth_mean_{s}']:6.0f} / {r[f'rth_peak_{s}']:6.0f} ({r[f'mean_vs_reference_{s}_pct']:+4.0f} / "
                          f"{r[f'peak_vs_reference_{s}_pct']:+4.0f})" if f"rth_mean_{s}" in r else " " * 28
                          for s in ("ihp", "bulk148"))
        print(f"  {r['cell']:22s} {r['rth_reference']:7.0f} {r['reference'][:3]}   {cols}   "
              f"{r['halfspace_bars']:6.0f}, {r['halfspace_box']:6.0f}")
    figure(rows)


if __name__ == "__main__":
    main()
