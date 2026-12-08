"""How coarse the mesh at a resistor can be: Rth from the coarse models (build_models.py --coarse, stackup fox, mesh
size at the body H_COARSE) and the fine ones (H_FINE), against the value extrapolated to h -> 0 (results.csv, from
make_figures.py). Writes coarse_mesh.csv (error per model and mesh size; mesh nodes where the mesh is there) and
prints the error at h = w/4 and w/8 per size, w the narrower side of the body. gds2palace's device data take
h = w/8 for resistors that stay detailed in a coarse model (thermal_data/ihp_sg13.json, detailed_mesh)."""
import csv
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_models import H_COARSE, H_FINE, POWER, SIZES, T_BACKSIDE, TYPES, VARIANTS, device_name, model_name  # noqa: E402

STACKUP = "fox"


def model_result(device, model):
    """(Rth mean in K/W, mesh nodes or None) of one model folder, or None if it has no result."""
    folder = os.path.join(HERE, "models", device, model)
    path = os.path.join(folder, model + "_temperatures.csv")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        row = next(csv.DictReader(line for line in f if not line.startswith("#")))
    header = glob.glob(os.path.join(folder, "elmer_model", "*", "mesh", "mesh.header"))
    nodes = int(open(header[0]).read().split()[0]) if header else None
    return (float(row["T_mean_K"]) - T_BACKSIDE) / POWER, nodes


def main():
    with open(os.path.join(HERE, "results.csv"), encoding="utf-8") as f:
        reference = {(r["type"], float(r["w_um"]), float(r["l_um"]), r["variant"]): float(r["rth_mean"])
                     for r in csv.DictReader(line for line in f if not line.startswith("#")) if r["stackup"] == STACKUP}
    rows, error = [], {}
    for pcell in TYPES:
        for w, l in SIZES:
            device = device_name(pcell, w, l)
            for variant in VARIANTS:
                ref = reference[(pcell, w, l, variant)]
                for h in sorted(H_COARSE + H_FINE, reverse=True):
                    result = model_result(device, model_name(device, variant, STACKUP, h))
                    if result is None:
                        continue
                    percent = 100 * (result[0] / ref - 1)
                    error[(pcell, w, l, variant, h)] = percent
                    rows.append([pcell, w, l, variant, h, round(result[0]), round(ref), round(percent, 2),
                                 "" if result[1] is None else result[1]])
    with open(os.path.join(HERE, "coarse_mesh.csv"), "w", newline="", encoding="utf-8") as f:
        f.write("# Rth mean (K/W) at mesh size h at the body against the value for h -> 0 (results.csv), stackup fox; "
                "nodes: the mesh's nodes where the mesh is there. coarse_mesh.py\n")
        writer = csv.writer(f)
        writer.writerow(["type", "w_um", "l_um", "variant", "h_um", "rth_mean", "rth_mean_h0", "error_percent", "nodes"])
        writer.writerows(rows)
    print("Rth error at h = w/4 and h = w/8 (all types and variants), in %:")
    for w, l in SIZES:
        for fraction in (4, 8):
            values = [error.get((p, w, l, v, min(w, l) / fraction)) for p in TYPES for v in VARIANTS]
            values = [v for v in values if v is not None]
            print(f"  {w:g} x {l:g} um, h = w/{fraction}: {min(values):6.1f} .. {max(values):6.1f}")


if __name__ == "__main__":
    main()
