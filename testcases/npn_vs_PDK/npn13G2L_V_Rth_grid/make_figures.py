"""Results of the npn13G2L / npn13G2V Rth grid (results.csv, img/, the tables printed).

Run with the palace venv after the models are solved:  python make_figures.py

Per cell: Rth from the mean and the peak temperature of the heat bars, extrapolated from h = 0.125, 0.0625 and
0.03125 um (testcase_tools.extrapolate_geometric). Then:
  1. per pcell and emitter length a power law Rth = a * Nx^p (mean and peak), and how far the cells lie from it;
     (power_laws.csv: the coefficients, for the device data);
  2. whether a length between two simulated lengths can be interpolated: each inner length is left out and predicted
     from its two neighbours, linear over log(length): the cells' log(Rth) at the same Nx, and (2b) the power laws'
     log(a) and p;
  3. the cells that ../npn13G2L_V_vs_PDK also simulated, against its results.csv (same models, built again).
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
sys.path.insert(0, HERE)
import testcase_tools  # noqa: E402
import grid  # noqa: E402
from build_models import H_FINE, model_name  # noqa: E402

EARLIER = os.path.join(HERE, "..", "npn13G2L_V_vs_PDK", "results.csv")
IMG = os.path.join(HERE, "img")
KINDS = ("mean", "peak")

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def converged(cell):
    """{'mean': Rth, 'peak': Rth} in K/W, extrapolated; and the ratio of the last two mesh steps (mean)."""
    vals = [testcase_tools.read_rth(testcase_tools.temperatures_csv(HERE, cell, model_name(cell, h))) for h in H_FINE]
    out = {k: testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i, k in enumerate(KINDS)}
    means = [v[0] for v in vals]
    ratio = (means[2] - means[1]) / (means[1] - means[0])
    return out, ratio, means[-1]


def power_law(nx, rth):
    """a, p of rth = a * nx^p (least squares in log-log)."""
    p, log_a = np.polyfit(np.log(nx), np.log(rth), 1)
    return math.exp(log_a), p


def main():
    os.makedirs(IMG, exist_ok=True)
    rth, rows = {}, []
    for cell, (pcell, le, nx) in grid.CELLS.items():
        values, ratio, finest = converged(cell)
        rth[cell] = values
        rows.append({"cell": cell, "pcell": pcell, "emitter_length_um": le, "nx": nx,
                     "rth_mean": f"{values['mean']:.5g}", "rth_peak": f"{values['peak']:.5g}",
                     "mesh_step_ratio": f"{ratio:.3f}",
                     "finest_vs_converged_mean_pct": f"{100 * (finest / values['mean'] - 1):.3g}"})
        if not 0 < ratio < 1:
            print(f"WARNING {cell}: mesh steps don't shrink (ratio {ratio:.3f}), extrapolation not valid")
    with open(os.path.join(HERE, "results.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"results.csv: {len(rows)} cells; mesh step ratio "
          f"{min(float(r['mesh_step_ratio']) for r in rows):.2f} to {max(float(r['mesh_step_ratio']) for r in rows):.2f}; "
          f"finest mesh vs converged (mean) {min(float(r['finest_vs_converged_mean_pct']) for r in rows):.2f} to "
          f"{max(float(r['finest_vs_converged_mean_pct']) for r in rows):.2f} %")

    # 1. power law in Nx per pcell and length
    laws = {}
    print("\n1. Power law in Nx per emitter length: Rth = a * Nx^p, largest deviation of a cell from it")
    print(f"{'pcell':9} {'le/um':>5}  {'a_mean':>7} {'p_mean':>7} {'dev_mean':>8}  {'a_peak':>7} {'p_peak':>7} {'dev_peak':>8}")
    for pcell, lengths in grid.LENGTHS.items():
        for le in lengths:
            cells = [c for c, (pc, l_, _) in grid.CELLS.items() if pc == pcell and l_ == le]
            nx = np.array([grid.CELLS[c][2] for c in cells], float)
            line = f"{pcell:9} {le:5.1f}"
            for kind in KINDS:
                values = np.array([rth[c][kind] for c in cells])
                a, p = power_law(nx, values)
                laws[pcell, le, kind] = (a, p)
                dev = np.max(np.abs(a * nx ** p / values - 1)) * 100
                line += f"  {a:7.0f} {p:7.3f} {dev:7.2f}%"
            print(line)
    with open(os.path.join(HERE, "power_laws.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("# Rth = a * Nx^p in K/W per pcell and emitter length, least squares in log-log over Nx; mean and peak "
                "temperature of the heat bars; 0.01 mW per emitter, 298 K backside, SG13G2_FEM_200um.xml\n")
        writer = csv.writer(f)
        writer.writerow(["pcell", "emitter_length_um", "a_mean", "p_mean", "a_peak", "p_peak"])
        for pcell, lengths in grid.LENGTHS.items():
            for le in lengths:
                (am, pm), (ap, pp) = laws[pcell, le, "mean"], laws[pcell, le, "peak"]
                writer.writerow([pcell, le, f"{am:.5g}", f"{pm:.5g}", f"{ap:.5g}", f"{pp:.5g}"])

    # 2. interpolation in the length, leave one out
    print("\n2. Cells interpolated in the emitter length (log-log, from the two neighbouring lengths, same Nx; each")
    print("   inner length left out, so the neighbours are twice the grid step apart):")
    for pcell, lengths in grid.LENGTHS.items():
        worst = {k: (0.0, "") for k in KINDS}
        for i in range(1, len(lengths) - 1):
            lo, le, hi = lengths[i - 1], lengths[i], lengths[i + 1]
            w = math.log(le / lo) / math.log(hi / lo)
            for nx in range(1, grid.NX_MAX[pcell] + 1):
                name = lambda l_: f"{pcell}_le{l_:g}_Nx{nx}"   # noqa: E731
                for kind in KINDS:
                    pred = math.exp((1 - w) * math.log(rth[name(lo)][kind]) + w * math.log(rth[name(hi)][kind]))
                    err = 100 * (pred / rth[name(le)][kind] - 1)
                    if abs(err) > abs(worst[kind][0]):
                        worst[kind] = (err, name(le))
        for kind in KINDS:
            print(f"   {pcell} {kind}: largest error {worst[kind][0]:+.2f} % ({worst[kind][1]})")

    # 2b. the power laws interpolated in the length, leave one out: log(a) and p linear over log(length)
    print("\n2b. Power laws interpolated in the emitter length (log(a) and p linear over log(length), from the two")
    print("    neighbouring lengths' laws), against the cells of the left-out length, all Nx:")
    for pcell, lengths in grid.LENGTHS.items():
        worst = {k: (0.0, "") for k in KINDS}
        for i in range(1, len(lengths) - 1):
            lo, le, hi = lengths[i - 1], lengths[i], lengths[i + 1]
            w = math.log(le / lo) / math.log(hi / lo)
            for kind in KINDS:
                (a0, p0), (a1, p1) = laws[pcell, lo, kind], laws[pcell, hi, kind]
                a, p = math.exp((1 - w) * math.log(a0) + w * math.log(a1)), (1 - w) * p0 + w * p1
                for nx in range(1, grid.NX_MAX[pcell] + 1):
                    cell = f"{pcell}_le{le:g}_Nx{nx}"
                    err = 100 * (a * nx ** p / rth[cell][kind] - 1)
                    if abs(err) > abs(worst[kind][0]):
                        worst[kind] = (err, cell)
        for kind in KINDS:
            print(f"   {pcell} {kind}: largest error {worst[kind][0]:+.2f} % ({worst[kind][1]})")

    # 3. against the earlier test case
    print("\n3. Against ../npn13G2L_V_vs_PDK (results.csv, stackup ihp):")
    with open(EARLIER, encoding="utf-8") as f:
        earlier = {r["cell"]: r for r in csv.DictReader(f)}
    for cell in grid.CELLS:
        r = earlier.get(cell)
        if r and r.get("rth_mean_ihp"):
            print(f"   {cell:20} mean {rth[cell]['mean']:8.1f} vs {float(r['rth_mean_ihp']):8.1f}"
                  f"   peak {rth[cell]['peak']:8.1f} vs {float(r['rth_peak_ihp']):8.1f}")

    # figure: Rth over Nx, one line per emitter length
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, (pcell, lengths) in zip(axes, grid.LENGTHS.items()):
        cmap = plt.get_cmap("viridis")
        for j, le in enumerate(lengths):
            color = cmap(j / max(1, len(lengths) - 1) * 0.9)
            nx = np.arange(1, grid.NX_MAX[pcell] + 1)
            ax.plot(nx, [rth[f"{pcell}_le{le:g}_Nx{n}"]["mean"] for n in nx], "o", color=color, ms=4,
                    label=f"{le:g} µm")
            a, p = laws[pcell, le, "mean"]
            ax.plot(nx, a * nx.astype(float) ** p, "-", color=color, lw=1)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(nx, [str(n) for n in nx])
        ax.set_xlabel("Number of emitters Nx")
        ax.set_title(pcell, fontsize=10)
        ax.grid(True, which="both", color=GRID, lw=0.6)
        ax.legend(title="emitter length", fontsize=8, title_fontsize=8, frameon=False)
    axes[0].set_ylabel("Rth from the mean temperature (K/W)")
    ticks = [700, 1000, 1500, 2000, 3000, 5000, 8000]
    axes[0].set_yticks(ticks, [str(t) for t in ticks])
    axes[0].minorticks_off()
    axes[1].minorticks_off()
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, "rth_vs_nx.png"), dpi=150)
    print("\nimg/rth_vs_nx.png")


if __name__ == "__main__":
    main()
