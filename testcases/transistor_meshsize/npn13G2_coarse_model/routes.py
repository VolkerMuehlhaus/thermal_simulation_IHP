"""The tools' route against this test case's fine models (work package 6 of setupThermal_integration_plan.md).

The route models (build_models.py --part routes, models/routes/) are fresh thermal exports with footprints in the
map, modelled with device_heat_sources = 'coarse' at h = 2 um; gds2palace's device temperature is in each model's
<model>_temperatures.csv (written by setupEM's thermal_results, which calls gds2palace). The references:

  npn13G2_Nx4    the fine model extrapolated to h -> 0 (formula.csv, rth_fine_mean / _peak)
  row6, array30  the fine model at h = 0.0625 um (validation.csv, array.csv), plus power times the single
                 transistor's gap between converged and 0.0625 um Rth for its Nx (corrections.csv): gds2palace's
                 device data are converged. The gap is added, not scaled: it belongs to the device's own heat
                 source; the heat of its neighbours is converged at 0.0625 um already.
  mpa60_cutout   the fine model in the same cut-out, extrapolated (mpa60.csv, rth_mean_fine / rth_peak_fine)
  mpa60_chip     the whole chip, openings filled, the transistor alone heated (route_mpa60_chip_one_h2, local only):
                 the fine models of the whole chip, converged (DETAILS.md, "The fine reference of the whole chip":
                 1256 / 1390 K/W; expected error +5.9 / +6.9 %). route_mpa60_chip_all_h2 (all four heat sources) has
                 no fine reference: its device table is printed.

Writes routes.csv and prints the largest errors. For the cut-out the expected error is the method's own (mpa60.csv,
err_mean_formula_pct and err_peak_formula_pct at h = 2 um): the wiring of the chip, which the correction leaves out.
"""
import csv
import glob
import os

CHIP_FINE = (1256.0, 1390.0)                  # K/W, mean / peak, DETAILS.md
CHIP_EXPECTED = (5.9, 6.9)                    # %, the method's own error on the chip, DETAILS.md
HERE = os.path.dirname(os.path.abspath(__file__))
H = 2.0


def table(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def route_rows(model):
    path, = glob.glob(os.path.join(HERE, "models", "routes", model, model + "_temperatures.csv"))
    rows = table(os.path.relpath(path, HERE))
    return {int(r["layer"]): r for r in rows}


def convergence():
    """{nx: (mean, peak)}: converged minus 0.0625 um Rth of the single transistor, K/W."""
    out = {}
    for r in table("corrections.csv"):
        if r["variant"] == "trans" and float(r["h_um"]) == H:
            out[int(r["nx"])] = (float(r["rth_fine_mean"]) - float(r["rth_fine_mean_0.0625"]),
                                 float(r["rth_fine_peak"]) - float(r["rth_fine_peak_0.0625"]))
    return out


def main():
    conv = convergence()
    rows = []

    def add(route, layer, nx, power, route_row, ref_mean, ref_peak, expected=("", "")):
        if power == 0:
            return
        mean = float(route_row["dT_device_mean_K"]) / power
        peak = float(route_row["dT_device_max_K"]) / power
        rows.append([route, layer, nx, power, round(mean, 1), round(peak, 1), round(ref_mean, 1), round(ref_peak, 1),
                     round(100 * (mean / ref_mean - 1), 3), round(100 * (peak / ref_peak - 1), 3), *expected])

    r = route_rows("route_npn13G2_Nx4_h2")
    ref = next(x for x in table("formula.csv") if x["variant"] == "trans" and x["nx"] == "4" and float(x["h_um"]) == H)
    (layer, row), = r.items()
    add("npn13G2_Nx4", layer, 4, float(row["power_W"]), row, float(ref["rth_fine_mean"]), float(ref["rth_fine_peak"]))

    for case in ("all", "one"):
        r = route_rows(f"route_row6_{case}_h2")
        fine = [x for x in table("validation.csv") if x["cluster"] == "row6" and x["case"] == case
                and x["variant"] == "trans" and float(x["h_um"]) == H]
        for layer, x in zip(sorted(r), sorted(fine, key=lambda x: int(x["device"]))):
            p = float(x["power_W"])
            nx = int(x["nx"])
            if p:
                add(f"row6_{case}", layer, nx, p, r[layer], float(x["dT_fine_mean"]) / p + conv[nx][0],
                    float(x["dT_fine_peak"]) / p + conv[nx][1])

    for case in ("all", "mixed"):
        r = route_rows(f"route_array30_{case}_h2")
        for x in table("array.csv"):
            if x["case"] == case and x["variant"] == "trans" and float(x["h_um"]) == H:
                p, nx, layer = float(x["power_W"]), int(x["nx"]), int(x["layer"])
                add(f"array30_{case}", layer, nx, p, r[layer], float(x["dT_fine_mean"]) / p + conv[nx][0],
                    float(x["dT_fine_peak"]) / p + conv[nx][1])

    r = route_rows("route_mpa60_cutout_h2")
    ref = next(x for x in table("mpa60.csv") if x["model"] == "mpa60_cutout" and float(x["h_um"]) == H)
    layer, row = next((l, x) for l, x in r.items() if float(x["power_W"]) > 0)
    add("mpa60_cutout", layer, 10, float(row["power_W"]), row, float(ref["rth_mean_fine"]), float(ref["rth_peak_fine"]),
        (float(ref["err_mean_formula_pct"]), float(ref["err_peak_formula_pct"])))

    if os.path.isdir(os.path.join(HERE, "models", "routes", "route_mpa60_chip_one_h2")):
        r = route_rows("route_mpa60_chip_one_h2")
        layer, row = next((l, x) for l, x in r.items() if float(x["power_W"]) > 0)
        add("mpa60_chip", layer, 10, float(row["power_W"]), row, *CHIP_FINE, CHIP_EXPECTED)
        print("whole chip, all heat sources heated (route_mpa60_chip_all_h2):")
        for layer, x in sorted(route_rows("route_mpa60_chip_all_h2").items()):
            print(f"  {layer} {x['pcell']:8s} {x['method']:9s} {float(x['power_W']) * 1e3:.2f} mW  "
                  f"dT mean {float(x['dT_device_mean_K']):.4f} K, max {float(x['dT_device_max_K']):.4f} K")

    with open(os.path.join(HERE, "routes.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("# The tools' route (device_heat_sources = 'coarse', h = 2 um) against the fine models; Rth in K/W of "
                "the device temperature; err in %; expected: the method's own error (cut-out). routes.py\n")
        w = csv.writer(f)
        w.writerow(["route", "layer", "nx", "power_W", "rth_mean", "rth_peak", "rth_mean_fine", "rth_peak_fine",
                    "err_mean_pct", "err_peak_pct", "expected_mean_pct", "expected_peak_pct"])
        w.writerows(rows)
    for route in dict.fromkeys(x[0] for x in rows):
        sel = [x for x in rows if x[0] == route]
        mean = max((x[8] for x in sel), key=abs)
        peak = max((x[9] for x in sel), key=abs)
        expected = f"  (expected {sel[0][10]:+.2f} / {sel[0][11]:+.2f} %)" if sel[0][10] != "" else ""
        print(f"{route:14s} {len(sel):2d} devices  largest error mean {mean:+.2f} %, peak {peak:+.2f} %{expected}")


if __name__ == "__main__":
    main()
