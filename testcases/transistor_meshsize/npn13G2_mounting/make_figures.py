"""Results of the mounting test case: results.csv, img/mounting_error.png, and the tables for the README.

For every case (silicon thickness, die attach, pillar) and Nx:
  rth_fine          the heat bars (mean / peak temperature). The reference case si734 is extrapolated from
                    h = 0.125, 0.0625 and 0.03125 um. Every other case is the reference plus the difference of
                    the two at h = 0.03125 um: the mesh error at the heat bars is the same in both and cancels.
                    (Extrapolating each case alone fails where the far part of the mesh adds a few K/W of
                    scatter to the series; rth_fine_extrapolated in results.csv shows it.)
  rth_footprint     the TRANS footprint in the coarse model at h
  R_corr            of the reference case si734 (the transistor on thick silicon, backside at 298 K), at the same h:
                    rth_fine(si734) - rth_footprint(si734). It is used unchanged in every other case.
  err               (rth_footprint + R_corr) / rth_fine - 1: what the coarse-model method gets wrong when only the
                    mounting changes
  err_formula       the same with R_corr from testcase_tools.r_corr (formula and power law of npn13G2_coarse_model)
  r_corr_own        rth_fine - rth_footprint of the case itself: what R_corr would have to be

Run with the palace venv:  python make_figures.py
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import testcase_tools  # noqa: E402
from build_models import NX_LIST, H_FINE, H_TRANS, SILICON, ATTACH, EXPORTS, case_name  # noqa: E402
import top_models  # noqa: E402

IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)
HEAT_LAYER = 202
REFERENCE = case_name(SILICON[0])
STACK_REFERENCE = "pstack_bs"
CASES = ([(case_name(s), f"silicon {s:.0f} µm") for s in SILICON]
         + [(case_name(s, k), f"silicon {s:.0f} µm on 25 µm die attach, {k} W/(m K)") for s, k in ATTACH]
         + [("pon", "pillar on the emitter stack, backside not cooled"),
            ("pover", "pillar over the transistor, not connected, backside not cooled"),
            ("pside", "pillar 60 µm beside, not connected, backside not cooled"),
            ("pon_bs", "pillar on the emitter stack and backside at 298 K"),
            ("pstack_bs", "emitter stack and pad without a pillar, backside at 298 K")])

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
NX_COLORS = dict(zip(NX_LIST, ("#2370cd", "#00b894", "#f47230")))
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def rth(nx, case, variant, h):
    cell = f"npn13G2_Nx{nx}"
    path = testcase_tools.temperatures_csv(HERE, cell, f"{cell}_{case}_{variant}_h{h:g}")
    return testcase_tools.read_rth(path) if os.path.isfile(path) else None


def fine_extrapolated(nx, case):
    values = [rth(nx, case, "fine", h) for h in H_FINE]
    if None in values:
        return None
    return tuple(testcase_tools.extrapolate_geometric([v[i] for v in values]) for i in (0, 1))


def fine(nx, case):
    """The reference extrapolated, plus the case's difference to the reference at the finest mesh."""
    ref, mine, ref_h = fine_extrapolated(nx, REFERENCE), rth(nx, case, "fine", H_FINE[-1]), rth(nx, REFERENCE, "fine",
                                                                                                H_FINE[-1])
    if None in (ref, mine, ref_h):
        return None
    return tuple(ref[i] + mine[i] - ref_h[i] for i in (0, 1))


def results():
    rows = []
    for nx in NX_LIST:
        x1, y1, x2, y2 = testcase_tools.heat_bbox(os.path.join(EXPORTS, f"thermal_npn13G2_Nx{nx}_trans.gds"),
                                                  HEAT_LAYER)
        w, l = x2 - x1, y2 - y1
        ref_fine = fine(nx, REFERENCE)
        for case, label in CASES:
            f = fine(nx, case)
            if f is None:
                continue
            for h in H_TRANS:
                fp, ref_fp = rth(nx, case, "trans", h), rth(nx, REFERENCE, "trans", h)
                if fp is None:
                    continue
                r_mean, r_peak = ref_fine[0] - ref_fp[0], ref_fine[1] - ref_fp[0]
                formula = [testcase_tools.r_corr(testcase_tools.rth_npn13G2(nx, kind), w, l, h)
                           for kind in ("mean", "peak")]
                rows.append({
                    "case": case, "label": label, "nx": nx, "h_um": h,
                    "rth_fine_mean": f[0], "rth_fine_peak": f[1],
                    "rth_fine_extrapolated_mean": fine_extrapolated(nx, case)[0],
                    "rth_fine_extrapolated_peak": fine_extrapolated(nx, case)[1], "rth_footprint": fp[0],
                    "r_corr_ref_mean": r_mean, "r_corr_ref_peak": r_peak,
                    "r_corr_own_mean": f[0] - fp[0], "r_corr_own_peak": f[1] - fp[0],
                    "err_mean_pct": ((fp[0] + r_mean) / f[0] - 1) * 100,
                    "err_peak_pct": ((fp[0] + r_peak) / f[1] - 1) * 100,
                    "err_formula_mean_pct": ((fp[0] + formula[0]) / f[0] - 1) * 100,
                    "err_formula_peak_pct": ((fp[0] + formula[1]) / f[1] - 1) * 100,
                    "footprint_share_pct": fp[0] / f[0] * 100,
                })
                # the pillar cases again with R_corr of the transistor with its stack and pad (case pstack_bs)
                stack_fine, stack_fp = fine(nx, STACK_REFERENCE), rth(nx, STACK_REFERENCE, "trans", h)
                if case.startswith("pon") and stack_fine and stack_fp:
                    rows[-1]["err_stackref_mean_pct"] = ((fp[0] + stack_fine[0] - stack_fp[0]) / f[0] - 1) * 100
                    rows[-1]["err_stackref_peak_pct"] = ((fp[0] + stack_fine[1] - stack_fp[0]) / f[1] - 1) * 100
    return rows


def write_csv(rows):
    path = os.path.join(HERE, "results.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write("# npn13G2_mounting: the coarse-model method when only the mounting changes. Rth in K/W, 0.01 mW per "
                "emitter, 298 K at the fixed-temperature planes. rth_fine: heat bars (the reference extrapolated, plus the case's difference to it at h = 0.03125 um); rth_fine_extrapolated: the case extrapolated alone. rth_footprint: "
                "TRANS footprint at mesh size h.\n"
                f"# r_corr_ref: R_corr of the reference case {REFERENCE} at the same h, used in every case; "
                "err = (rth_footprint + r_corr_ref) / rth_fine - 1; err_formula: with R_corr from "
                "testcase_tools.r_corr; r_corr_own: rth_fine - rth_footprint of the case itself; err_stackref: cases pon and pon_bs with R_corr of case pstack_bs (the transistor with its stack and pad).\n")
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) + ["err_stackref_mean_pct", "err_stackref_peak_pct"],
                                restval="")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    print("written:", path)


def figure(rows, h=2.0):
    cases = [c for c in CASES if any(r["case"] == c[0] for r in rows)]
    y = np.arange(len(cases))[::-1]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.2), sharey=True, gridspec_kw={"width_ratios": [1, 1, 1]})
    panels = ((axes[0], "rth_fine_mean", "Rth of the fine model (K/W, mean)"),
              (axes[1], "err_mean_pct", "Error of footprint + R_corr, mean (%)"),
              (axes[2], "err_peak_pct", "Error of footprint + R_corr, peak (%)"))
    for ax, key, title in panels:
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        if key.startswith("err"):
            ax.axvspan(-1, 1, color="#f0f0f0", zorder=0)
            ax.axvline(0, color=TEXT2, linewidth=1)
        else:
            ax.set_xscale("log")
            ax.set_xticks([1000, 2000, 5000, 10000])
            ax.set_xticklabels(["1000", "2000", "5000", "10000"])
            ax.minorticks_off()
        for nx in NX_LIST:
            xs, ys = [], []
            for (case, _), yy in zip(cases, y):
                hit = [r for r in rows if r["case"] == case and r["nx"] == nx and r["h_um"] == h]
                if hit:
                    xs.append(hit[0][key])
                    ys.append(yy + (0.2 if nx == NX_LIST[0] else -0.2 if nx == NX_LIST[-1] else 0))
            ax.plot(xs, ys, "o", color=NX_COLORS[nx], markersize=7, markeredgecolor="white", markeredgewidth=1.2,
                    label=f"Nx = {nx}")
        ax.set_title(title, loc="left", fontsize=10.5)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([label for _, label in cases], fontsize=8.5)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=3, frameon=False)
    fig.suptitle(f"R_corr of the transistor on thick silicon, used unchanged (TRANS footprint, h = {h:g} µm; "
                 "grey band: ±1 %)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0.06, 1, 0.96))
    path = os.path.join(IMG, "mounting_error.png")
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print("written:", path)


def main():
    rows = results()
    write_csv(rows)
    print(f"{'case':10s} Nx  h   fine mean/peak  footprint  R_corr ref (own)   err mean / peak   formula mean / peak")
    for r in rows:
        print(f"{r['case']:10s} {r['nx']:2d} {r['h_um']:3g}  {r['rth_fine_mean']:6.0f} / {r['rth_fine_peak']:6.0f}  "
              f"{r['rth_footprint']:7.0f}   {r['r_corr_ref_mean']:6.0f} ({r['r_corr_own_mean']:6.0f})   "
              f"{r['err_mean_pct']:+6.2f} / {r['err_peak_pct']:+6.2f}    "
              f"{r['err_formula_mean_pct']:+6.2f} / {r['err_formula_peak_pct']:+6.2f}")
    for group, names in (("thickness", [case_name(s) for s in SILICON]),
                         ("attach", [case_name(s, k) for s, k in ATTACH]),
                         ("pillar", ["pon", "pover", "pside", "pon_bs", "pstack_bs"])):
        mine = [r for r in rows if r["case"] in names]
        if mine:
            print(f"{group}: worst mean {max(abs(r['err_mean_pct']) for r in mine):.2f} %, "
                  f"worst peak {max(abs(r['err_peak_pct']) for r in mine):.2f} %")
    for r in rows:
        if "err_stackref_mean_pct" in r:
            print(f"{r['case']:8s} Nx {r['nx']:2d} h {r['h_um']:g}: with R_corr of {STACK_REFERENCE} "
                  f"{r['err_stackref_mean_pct']:+.2f} % (mean), {r['err_stackref_peak_pct']:+.2f} % (peak)")
    figure(rows)


if __name__ == "__main__":
    main()
