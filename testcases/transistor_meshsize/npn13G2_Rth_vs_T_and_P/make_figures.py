"""Figures and tables of the power and temperature test case (img/, reference.csv, matrix.csv, clusters.csv).

Run with the palace venv after the models are solved:  python make_figures.py

Reference (part lowpower: 298 K, 0.01 mW per emitter): Rth_device of the npn13G2 from the fine models (extrapolated
from the last three of four mesh sizes) and its power law; the footprint's Rth over the half-space value, and the
mesh factor fitted to it; R_corr = Rth_device - Rth_footprint per Nx and h.
Matrix (Nx = 1, 4, 10; backside 298, 358.15, 398.15 K; 0.01, 1, 3 mW per emitter): the fine model against
  - the reference Rth times the power (no temperature correction),
  - the Kirchhoff transform of that rise from the backside temperature (testcase_tools.kirchhoff_rise),
  - the same with the silicon share (k(T)^share instead of k(T)),
and the coarse method (TRANS footprint at h = 2 um in a model with the same backside and power) against the fine model:
  - footprint + P * R_corr with the reference R_corr (no temperature correction),
  - footprint + the Kirchhoff transform of P * R_corr from the footprint's temperature,
  - the same with the silicon share. The share is fitted here to the mean temperatures of the matrix (coarse method).
  - the same with R_corr from the formula instead of the FEM models (testcase_tools.r_corr and device_rise).
Share (shares.csv): the silicon share of each device by itself, for the npn13G2 of the matrix and for the devices
of part share (npn13G2L, npn13G2V, the npn13G2 Nx = 10 of the 60 GHz PA with and without the chip's wiring): fitted
to the mean and to the peak temperature at 358.15 and 398.15 K with 0.01 mW per emitter, for the whole device (over
the backside) and for the coarse method (over the footprint); and the error of the coarse method with the npn13G2's
share and with the device's own, at 358.15 and 398.15 K with 0.01 mW and at 398.15 K with 3 mW per emitter.
Clusters (row6, pair; all heated with 3 mW per emitter on 398.15 K): the same per transistor, fine model at
0.0625 um, with R_corr against the single transistor's reference at 0.0625 um (so the fine mesh's own error cancels).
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
from build_models import (NX_LIST, NX_MATRIX, H_FINE, H_FINE_MATRIX, H_FOOTPRINT, H_COARSE, H_CLUSTER_FINE,  # noqa: E402
                          FOOTPRINTS, T_REF, P_LOW, T_LIST, P_LIST, CLUSTERS, T_CLUSTER, P_CLUSTER, EXPORTS, SUFFIX,
                          STACKUP, SHARE_CELLS, SHARE_CASES, model_name)

IMG = os.path.join(HERE, "img")
os.makedirs(IMG, exist_ok=True)
SILICON = testcase_tools.stackup_table(STACKUP, "Si_vs_T_IHP")
HEAT_LAYER = 202

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
T_COLORS = dict(zip(T_LIST, ("#2370cd", "#00b894", "#f47230")))
T_LABELS = {298.0: "298 K (25 °C)", 358.15: "358 K (85 °C)", 398.15: "398 K (125 °C)"}
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.edgecolor": TEXT2})


def rows_of(cell, variant, h, t, p):
    return testcase_tools.read_temperatures(testcase_tools.temperatures_csv(HERE, cell, model_name(cell, variant, h, t, p)))


def rth(cell, variant, h, t, p):
    """(mean, peak) Rth in K/W of a single transistor's model."""
    row, = [r for r in rows_of(cell, variant, h, t, p) if str(r["pcell"]).startswith("npn")]
    return row["dT_mean_K"] / row["power_W"], row["dT_max_K"] / row["power_W"]


def fine(nx, t, p, meshes):
    """Converged (mean, peak) Rth of the fine models, extrapolated from the last three mesh sizes."""
    return fine_cell(f"npn13G2_Nx{nx}", t, p, meshes)


def fine_cell(cell, t, p, meshes):
    vals = [rth(cell, "fine", h, t, p) for h in meshes]
    return tuple(testcase_tools.extrapolate_geometric([v[i] for v in vals]) for i in (0, 1))


def write_csv(name, rows):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.5g}" if isinstance(v, float) else v for k, v in row.items()})


def power_law(nxs, values):
    p, c = np.polyfit(np.log(nxs), np.log(values), 1)
    return math.exp(c), p


def reference():
    """Rth_device, the footprints and R_corr at 298 K and 0.01 mW per emitter."""
    ref = {nx: fine(nx, T_REF, P_LOW, H_FINE) for nx in NX_LIST}
    fits = {kind: power_law(NX_LIST, [ref[nx][i] for nx in NX_LIST]) for i, kind in enumerate(("mean", "peak"))}
    rows, x, y = [], [], []
    for nx in NX_LIST:
        cell = f"npn13G2_Nx{nx}"
        for variant in FOOTPRINTS:
            x1, y1, x2, y2 = testcase_tools.heat_bbox(os.path.join(EXPORTS, f"thermal_{cell}{SUFFIX[variant]}.gds"),
                                                      HEAT_LAYER)
            w, l = x2 - x1, y2 - y1
            half = testcase_tools.halfspace_rth([(0.0, 0.0, w, l)])
            for h in H_FOOTPRINT:
                try:
                    coarse = rth(cell, variant, h, T_REF, P_LOW)[0]
                except FileNotFoundError:
                    continue
                x.append(h / math.sqrt(w * l))
                y.append(coarse / half)
                rows.append({"nx": nx, "variant": variant, "w_um": w, "l_um": l, "h_um": h,
                             "rth_fine_mean": ref[nx][0], "rth_fine_peak": ref[nx][1], "rth_footprint": coarse,
                             "rth_halfspace": half, "ratio": coarse / half,
                             "r_corr_mean": ref[nx][0] - coarse, "r_corr_peak": ref[nx][1] - coarse})
    slope, intercept = np.polyfit(x, y, 1)
    for row in rows:
        formula = row["rth_halfspace"] * (intercept + slope * row["h_um"] / math.sqrt(row["w_um"] * row["l_um"]))
        row["rth_footprint_formula"] = formula
        row["err_dT_mean_pct"] = 100 * (row["rth_footprint"] - formula) / row["rth_fine_mean"]
    write_csv("reference.csv", rows)
    return ref, fits, (intercept, -slope), rows


def fit_share(ref, ref_rows):
    """The silicon share that makes the coarse method (mean temperature) fit the fine models of the matrix best."""
    fp0 = {r["nx"]: r["rth_footprint"] for r in ref_rows if r["variant"] == "trans" and r["h_um"] == H_COARSE}
    cases = []
    for nx in NX_MATRIX:
        for t in T_LIST:
            for p in P_LIST:
                if (t, p) == (T_REF, P_LOW):
                    continue
                power = nx * p * 1e-3
                cases.append((t, power, power * (ref[nx][0] - fp0[nx]), fine(nx, t, p, H_FINE_MATRIX)[0] * power,
                              rth(f"npn13G2_Nx{nx}", "trans", H_COARSE, t, p)[0] * power))

    def cost(share):
        return sum((((d_fp + testcase_tools.kirchhoff_rise(rise, t + d_fp, SILICON, T_REF, share)) / d_fine - 1) ** 2
                    for t, power, rise, d_fine, d_fp in cases))

    shares = np.arange(0.70, 1.0001, 0.005)
    return float(shares[int(np.argmin([cost(x) for x in shares]))])


def matrix(ref, ref_rows, share):
    """One row per Nx, backside temperature and power: fine model against the predictions."""
    fp0 = {r["nx"]: r["rth_footprint"] for r in ref_rows if r["variant"] == "trans" and r["h_um"] == H_COARSE}
    size = {r["nx"]: (r["w_um"], r["l_um"]) for r in ref_rows if r["variant"] == "trans"}
    rows = []
    for nx in NX_MATRIX:
        r_corr0 = (ref[nx][0] - fp0[nx], ref[nx][1] - fp0[nx])
        for t in T_LIST:
            for p in P_LIST:
                power = nx * p * 1e-3
                fine_tp = ref[nx] if (t, p) == (T_REF, P_LOW) else fine(nx, t, p, H_FINE_MATRIX)
                d_fp = rth(f"npn13G2_Nx{nx}", "trans", H_COARSE, t, p)[0] * power
                row = {"nx": nx, "t_backside_K": t, "p_emitter_mW": p, "power_W": power, "dT_footprint_K": d_fp}
                for i, kind in enumerate(("mean", "peak")):
                    d_fine = fine_tp[i] * power
                    d_ref = ref[nx][i] * power
                    d_kirch = testcase_tools.kirchhoff_rise(d_ref, t, SILICON, T_REF)
                    d_plain = d_fp + power * r_corr0[i]
                    d_rule = d_fp + testcase_tools.kirchhoff_rise(power * r_corr0[i], t + d_fp, SILICON, T_REF)
                    d_kirch_s = testcase_tools.kirchhoff_rise(d_ref, t, SILICON, T_REF, share)
                    d_rule_s = d_fp + testcase_tools.kirchhoff_rise(power * r_corr0[i], t + d_fp, SILICON, T_REF,
                                                                    share)
                    formula = testcase_tools.r_corr(testcase_tools.rth_npn13G2(nx, kind, reference=True), *size[nx],
                                                    H_COARSE, reference=True)
                    d_formula = testcase_tools.device_rise(d_fp, t + d_fp, power, formula, SILICON, share)
                    row.update({f"rth_fine_{kind}": fine_tp[i], f"dT_fine_{kind}_K": d_fine,
                                f"err_coarse_formula_{kind}_pct": 100 * (d_formula / d_fine - 1),
                                f"err_device_share_{kind}_pct": 100 * (d_kirch_s / d_fine - 1),
                                f"err_coarse_share_{kind}_pct": 100 * (d_rule_s / d_fine - 1),
                                f"err_device_plain_{kind}_pct": 100 * (d_ref / d_fine - 1),
                                f"err_device_kirchhoff_{kind}_pct": 100 * (d_kirch / d_fine - 1),
                                f"err_coarse_plain_{kind}_pct": 100 * (d_plain / d_fine - 1),
                                f"err_coarse_kirchhoff_{kind}_pct": 100 * (d_rule / d_fine - 1)})
                rows.append(row)
    write_csv("matrix.csv", rows)
    return rows


def clusters(ref_rows, share):
    """One row per transistor of the clusters."""
    fp0 = {r["nx"]: r["rth_footprint"] for r in ref_rows if r["variant"] == "trans" and r["h_um"] == H_COARSE}
    rows = []
    for name, nx in CLUSTERS.items():
        ref = rth(f"npn13G2_Nx{nx}", "fine", H_CLUSTER_FINE, T_REF, P_LOW)
        fine_rows = {r["layer"]: r for r in rows_of(name, "fine", H_CLUSTER_FINE, T_CLUSTER, P_CLUSTER)}
        for coarse in rows_of(name, "trans", H_COARSE, T_CLUSTER, P_CLUSTER):
            f = fine_rows[coarse["layer"]]
            power, d_fp = coarse["power_W"], coarse["dT_mean_K"]
            row = {"cluster": name, "layer": int(coarse["layer"]), "nx": nx, "power_W": power,
                   "dT_footprint_K": d_fp}
            for i, (kind, col) in enumerate((("mean", "dT_mean_K"), ("peak", "dT_max_K"))):
                r_corr0 = ref[i] - fp0[nx]
                d_plain = d_fp + power * r_corr0
                d_rule = d_fp + testcase_tools.kirchhoff_rise(power * r_corr0, T_CLUSTER + d_fp, SILICON, T_REF)
                d_rule_s = d_fp + testcase_tools.kirchhoff_rise(power * r_corr0, T_CLUSTER + d_fp, SILICON, T_REF,
                                                                share)
                row.update({f"dT_fine_{kind}_K": f[col], f"err_coarse_plain_{kind}_pct": 100 * (d_plain / f[col] - 1),
                            f"err_coarse_share_{kind}_pct": 100 * (d_rule_s / f[col] - 1),
                            f"err_coarse_kirchhoff_{kind}_pct": 100 * (d_rule / f[col] - 1)})
            rows.append(row)
    write_csv("clusters.csv", rows)
    return rows


def best_share(cases):
    """The share that fits cases best: [(base temperature K, reference rise K, rise to match K, offset K)], where
    offset + kirchhoff_rise(reference rise, base) should give the rise to match."""
    shares = np.arange(0.60, 1.0501, 0.005)
    cost = [sum(((offset + testcase_tools.kirchhoff_rise(rise, base, SILICON, T_REF, x)) / target - 1) ** 2
                for base, rise, target, offset in cases) for x in shares]
    return float(shares[int(np.argmin(cost))])


def shares(common):
    """One row per device: its own silicon shares, and the coarse method's error with the common and its own share."""
    rows = []
    cells = [(f"npn13G2_Nx{nx}", [(t, p) for t in T_LIST for p in P_LIST]) for nx in NX_MATRIX]
    cells += [(cell, SHARE_CASES) for cell in SHARE_CELLS]
    for cell, cases in cells:
        try:
            ref = fine_cell(cell, T_REF, P_LOW, H_FINE_MATRIX)
            fp0 = rth(cell, "trans", H_COARSE, T_REF, P_LOW)[0]
            row, = [r for r in rows_of(cell, "fine", H_FINE_MATRIX[0], T_REF, P_LOW)
                    if str(r["pcell"]).startswith("npn")]
            per_mw = row["power_W"] / P_LOW          # W per (mW per emitter)
            data = {}
            for t, p in cases:
                if (t, p) == (T_REF, P_LOW):
                    continue
                power = per_mw * p
                data[(t, p)] = (power, [v * power for v in fine_cell(cell, t, p, H_FINE_MATRIX)],
                                rth(cell, "trans", H_COARSE, t, p)[0] * power)
        except FileNotFoundError as e:
            print(f"  {cell}: skipped, {os.path.basename(str(e.filename))} is missing")
            continue
        out = {"cell": cell, "rth_ref_mean": ref[0], "rth_ref_peak": ref[1], "rth_footprint_ref": fp0}
        fit = [k for k in data if k[1] == P_LOW]
        for i, kind in enumerate(("mean", "peak")):
            r_corr0 = ref[i] - fp0
            out[f"share_device_{kind}"] = best_share([(t, data[(t, p)][0] * ref[i], data[(t, p)][1][i], 0.0)
                                                      for t, p in fit])
            own = best_share([(t + data[(t, p)][2], data[(t, p)][0] * r_corr0, data[(t, p)][1][i], data[(t, p)][2])
                              for t, p in fit])
            out[f"share_coarse_{kind}"] = own
            for label, share in (("common", common), ("own", own)):
                errs = [100 * ((d_fp + testcase_tools.kirchhoff_rise(power * r_corr0, t + d_fp, SILICON, T_REF, share))
                               / d_fine[i] - 1) for (t, p), (power, d_fine, d_fp) in data.items() if t > T_REF]
                out[f"err_{label}_{kind}_min_pct"], out[f"err_{label}_{kind}_max_pct"] = min(errs), max(errs)
        rows.append(out)
    write_csv("shares.csv", rows)
    return rows


def style(ax):
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def fig_rth(rows, ref, share):
    """Rth (mean) of the fine model over the power per emitter, per backside temperature, with the Kirchhoff curve."""
    fig, axes = plt.subplots(1, len(NX_MATRIX), figsize=(11, 3.8))
    for ax, nx in zip(axes, NX_MATRIX):
        style(ax)
        powers = np.linspace(0.0, 3.2, 40)
        for t in T_LIST:
            curve = [testcase_tools.kirchhoff_rise(ref[nx][0] * nx * p * 1e-3, t, SILICON, T_REF, share) / (nx * p * 1e-3)
                     if p else ref[nx][0] * (testcase_tools.table_value(SILICON, T_REF)
                                             / testcase_tools.table_value(SILICON, t)) ** share
                     for p in powers]
            ax.plot(powers, curve, color=T_COLORS[t], linewidth=1.5)
            pts = [r for r in rows if r["nx"] == nx and r["t_backside_K"] == t]
            ax.plot([r["p_emitter_mW"] for r in pts], [r["rth_fine_mean"] for r in pts], "o", color=T_COLORS[t],
                    markersize=7, markeredgecolor="white", markeredgewidth=1.2, label=T_LABELS[t])
        ax.axhline(ref[nx][0], color=TEXT2, linewidth=1, linestyle=(0, (4, 3)))
        ax.set_title(f"Nx = {nx}", loc="left", fontsize=10.5)
        ax.set_xlabel("Power per emitter (mW)")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Rth from the mean temperature (K/W)")
    axes[0].annotate("reference: 298 K, small power", (3.2, ref[NX_MATRIX[0]][0]), xytext=(0, -12),
                     textcoords="offset points", ha="right", color=TEXT2, fontsize=8.5)
    handles, labels = axes[0].get_legend_handles_labels()
    handles.append(plt.Line2D([], [], color=TEXT2, linewidth=1.5))
    labels.append(f"reference through the Kirchhoff transform, silicon share {share:g}")
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False, title="Backside (points: fine FEM models)")
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(os.path.join(IMG, "rth_vs_power.png"), dpi=160)
    plt.close(fig)


def fig_coarse(rows, cluster_rows, share):
    """Error of the coarse method against the fine model, with the reference R_corr and with the Kirchhoff transform."""
    fig, axes = plt.subplots(1, 3, figsize=(13, 6.2), sharey=True)
    labels = [f"Nx = {r['nx']}, {r['t_backside_K']:.0f} K, {r['p_emitter_mW']:g} mW" for r in rows]
    for name in CLUSTERS:
        mine = [r for r in cluster_rows if r["cluster"] == name]
        labels += [f"{name}, transistor {i + 1}, {T_CLUSTER:.0f} K, {P_CLUSTER:g} mW" for i in range(len(mine))]
    everything = rows + cluster_rows
    y = np.arange(len(everything))[::-1]
    for ax, key, title in ((axes[0], "err_coarse_plain", "R_corr as it is (298 K, small power)"),
                           (axes[1], "err_coarse_kirchhoff", "Kirchhoff transform, all silicon"),
                           (axes[2], "err_coarse_share", f"Kirchhoff transform, silicon share {share:g}")):
        style(ax)
        ax.axvspan(-1, 1, color="#f0f0f0", zorder=0)
        ax.axvline(0, color=TEXT2, linewidth=1)
        ax.plot([r[key + "_mean_pct"] for r in everything], y, "o", color="#6a4ce2", markersize=6.5,
                markeredgecolor="white", markeredgewidth=1, label="mean temperature")
        ax.plot([r[key + "_peak_pct"] for r in everything], y, "D", color="#f47230", markersize=5.5,
                markeredgecolor="white", markeredgewidth=1, label="peak temperature")
        ax.set_title(title, loc="left", fontsize=10.5)
        ax.set_xlabel("Error against the fine model (%)")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels, fontsize=7.5)
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(IMG, "coarse_error.png"), dpi=160)
    plt.close(fig)


def main():
    ref, fits, mesh, ref_rows = reference()
    print("Reference (298 K, 0.01 mW per emitter), Rth in K/W, mean / peak:")
    for nx in NX_LIST:
        print(f"  Nx = {nx:2d}: {ref[nx][0]:7.0f} / {ref[nx][1]:7.0f}")
    for kind in ("mean", "peak"):
        c, p = fits[kind]
        worst = max(abs(c * nx ** p / ref[nx][i] - 1) for nx in NX_LIST for i in [("mean", "peak").index(kind)])
        print(f"  power law ({kind}): {c:.0f} K/W * Nx^{p:.3f}, within {100 * worst:.1f} %")
    print(f"  mesh factor of the footprint: {mesh[0]:.3f} - {mesh[1]:.3f} * h / sqrt(W L); "
          f"worst error of the device temperature "
          f"{max(abs(r['err_dT_mean_pct']) for r in ref_rows if r['variant'] == 'trans'):.2f} % (trans), "
          f"{max(abs(r['err_dT_mean_pct']) for r in ref_rows if r['variant'] == 'fp5'):.2f} % (fp5)")
    print("  R_corr (mean), trans, K/W:")
    for nx in NX_LIST:
        print(f"    Nx = {nx:2d}: " + "  ".join(f"h={r['h_um']:g}: {r['r_corr_mean']:.0f}" for r in ref_rows
                                               if r["nx"] == nx and r["variant"] == "trans"))
    share = fit_share(ref, ref_rows)
    print(f"\nSilicon share fitted to the coarse method (mean): {share:g}")
    rows = matrix(ref, ref_rows, share)
    print("\nMatrix: fine model, and errors in % of its temperature rise (mean / peak)")
    print("  Nx  T_back  P/em   Rth fine (mean/peak)   device: plain    Kirchhoff    share        coarse: plain    Kirchhoff    share")
    for r in rows:
        print(f"  {r['nx']:2d}  {r['t_backside_K']:6.2f}  {r['p_emitter_mW']:4g}   {r['rth_fine_mean']:7.0f} / {r['rth_fine_peak']:7.0f}   "
              + "   ".join(f"{r[k + '_mean_pct']:+5.1f} / {r[k + '_peak_pct']:+5.1f}" for k in
                           ("err_device_plain", "err_device_kirchhoff", "err_device_share", "err_coarse_plain",
                            "err_coarse_kirchhoff", "err_coarse_share")))
    print("  coarse method with R_corr from the formula (testcase_tools.r_corr, reference=True) and device_rise: "
          f"{min(r['err_coarse_formula_mean_pct'] for r in rows):+.1f} to "
          f"{max(r['err_coarse_formula_mean_pct'] for r in rows):+.1f} % (mean), "
          f"{min(r['err_coarse_formula_peak_pct'] for r in rows):+.1f} to "
          f"{max(r['err_coarse_formula_peak_pct'] for r in rows):+.1f} % (peak)")
    cluster_rows = clusters(ref_rows, share)
    print(f"\nClusters ({T_CLUSTER} K, {P_CLUSTER:g} mW per emitter): coarse errors in %, plain, Kirchhoff, share (mean / peak)")
    for r in cluster_rows:
        print(f"  {r['cluster']:5s} {r['layer']}  dT fine {r['dT_fine_mean_K']:6.2f} / {r['dT_fine_peak_K']:6.2f} K, "
              f"footprint {r['dT_footprint_K']:6.2f} K   "
              + "   ".join(f"{r[k + '_mean_pct']:+5.1f} / {r[k + '_peak_pct']:+5.1f}" for k in
                           ("err_coarse_plain", "err_coarse_kirchhoff", "err_coarse_share")))
    print(f"\nSilicon share per device (fitted at 358 and 398 K, 0.01 mW per emitter), and the coarse method's error "
          f"at 358 and 398 K with the common share {share:g} and with the device's own (mean / peak)")
    print(f"  {'cell':20s} device: mean  peak   coarse: mean  peak    error with {share:g}: mean, peak          with its own: mean, peak")
    for r in shares(share):
        print(f"  {r['cell']:20s}        {r['share_device_mean']:.3f} {r['share_device_peak']:.3f}"
              f"          {r['share_coarse_mean']:.3f} {r['share_coarse_peak']:.3f}    "
              + "    ".join(f"{r[f'err_{k}_mean_min_pct']:+.1f}..{r[f'err_{k}_mean_max_pct']:+.1f}, "
                            f"{r[f'err_{k}_peak_min_pct']:+.1f}..{r[f'err_{k}_peak_max_pct']:+.1f}"
                            for k in ("common", "own")))
    fig_rth(rows, ref, share)
    fig_coarse(rows, cluster_rows, share)


if __name__ == "__main__":
    main()
