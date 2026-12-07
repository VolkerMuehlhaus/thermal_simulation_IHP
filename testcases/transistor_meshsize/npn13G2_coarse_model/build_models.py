"""Build the models of the npn13G2 coarse-model method: footprint on Activ plus R_corr.

Calibration, one transistor per model (layout/npn13G2_Nx<N>.gds, Nx = 1, 2, 4, 6, 8, 9, 10), in models/Nx<N>/:
  fine   the PDK heat bars on HEAT_TRANSISTOR at h = 0.25, 0.125, 0.0625, 0.03125 um, only for Nx = 2, 6, 9: the
         fine models of Nx = 1, 4, 8, 10 are those of ../../npn_vs_PDK/npn13G2_Rth_vs_Nx (same settings)
  trans  the heat bars replaced by the transistor's TRANS rectangle (26/0) on Activ, h = 0.5, 1, 2, 5 um: the method
  fp5    the heat bars replaced by their bounding box grown to at least 5 um in x and y, on Activ, h = 0.5, 1, 2, 5 um:
         the fallback for devices without a TRANS rectangle
  bars   the PDK heat bars on HEAT_TRANSISTOR at h = 1, 2, 5 um, only for Nx = 1, 4, 8, 10: what a coarse mesh does
         without the method
  Model name: npn13G2_Nx<N>_<variant>_h<h>.

Validation, several transistors per model, in models/<cluster>/:
  row6   six Nx = 1 in a row at 11 um pitch (as in an LO core); case "all": each 1 mW, case "one": only the third
  pair   two Nx = 10 end to end, heat bars 5.6 um apart (as in a 180 GHz PA); case "all": each 10 mW, case "one":
         only the left one
  variants fine (h = 0.0625 um), trans and fp5 (h = 2 and 5 um)
  Model name: <cluster>_<case>_<variant>_h<h>.

Check of the R_corr formula (testcase_tools.r_corr) on devices it was not fitted to (CHECK_DEVICES), in
models/<cell>/ for each layout/<cell>.gds:
  npn13G2L, emitter 0.07 x 2.5 um, Nx = 1, 2, 4: cells npn13G2L_le2.5_Nx<N>
  npn13G2V, emitter 0.12 x 5 um, Nx = 1, 2, 4, 8: cells npn13G2V_le5_Nx<N>
  fine at the four fine mesh sizes, trans and fp5 at h = 0.5, 1, 2, 5 um. Model name: <cell>_<variant>_h<h>.

The thermal export drops layer 26/0; the TRANS rectangles come from the layout the export was made from
(testcase_tools.trans_footprints). A footprint goes on Activ, not on HEAT_TRANSISTOR: HEAT_TRANSISTOR is the top
40 nm of Activ, and a footprint larger than the drawn Activ would lie on the oxide (STI) next to it.
Settings as in ../../npn_vs_PDK/npn13G2_Rth_vs_Nx: 1 mm region, 750 um silicon, backside at 298 K, 1 mW per emitter,
vias merged at 2 um with fill factor correction.

Run with the palace venv:  python build_models.py [--part calibration validation npn13G2L npn13G2V]
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root), and setupEM 0.22.0
or newer. make_cells.py (KLayout) makes the layouts.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py, testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
LAYOUT = testcase_tools.layout_dir(HERE)

NX_LIST = (1, 2, 4, 6, 8, 9, 10)
NX_FINE = (2, 6, 9)                          # the others: ../../npn_vs_PDK/npn13G2_Rth_vs_Nx
NX_BARS = (1, 4, 8, 10)
H_FINE = (0.25, 0.125, 0.0625, 0.03125)      # um, fine models, extrapolated as in npn13G2_Rth_vs_Nx
H_FOOTPRINT = (0.5, 1.0, 2.0, 5.0)           # um, trans and fp5
H_BARS = (1.0, 2.0, 5.0)                     # um, coarse heat bars
FOOTPRINTS = ("trans", "fp5")
FP_MINIMUM = 5.0                             # um, minimum size of the fp5 footprint in x and y
CLUSTERS = {"row6": {"nx": 1, "heated_one": 2}, "pair": {"nx": 10, "heated_one": 0}}   # see make_cells.py
CASES = ("all", "one")
H_CLUSTER_FINE = 0.0625
H_CLUSTER = (2.0, 5.0)
CHECK_DEVICES = {                            # part: (cell prefix, Nx), see make_cells.py
    "npn13G2L": ("npn13G2L_le2.5", (1, 2, 4)),
    "npn13G2V": ("npn13G2V_le5", (1, 2, 4, 8)),
}
TARGET = {"fine": "HEAT_TRANSISTOR", "bars": "HEAT_TRANSISTOR", "trans": "Activ", "fp5": "Activ"}
POWER_PER_EMITTER = 1e-3                     # W
T_BACKSIDE = 298.0                           # K
SETTINGS = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,                      # the region box is the model extent
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 750},
    "iterative": True,
}


def export(cell):
    """Thermal export of layout/<cell>.gds; returns (export result, .tsimcfg content with the backside set)."""
    result = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUP,
                                           os.path.join(LAYOUT, f"thermal_{cell}.gds"))
    print(result["report"])
    with open(result["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    os.remove(result["tsimcfg"])          # replaced by the <model>.tsimcfg files
    outline = next(r for r in config["thermal"] if r["type"] == "constanttemp")
    outline["target_layername"] = "BACKSIDEGND"
    outline["temp"] = T_BACKSIDE
    return result, config


def devices(thermal_gds):
    """Heat-source layers of an export, left to right, with their Nx: [(layer, nx), ...]."""
    with open(os.path.splitext(thermal_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    return [(s["layer"], int(s["params"]["Nx"])) for s in sorted(sources, key=lambda s: s["bbox_um"][0])]


def footprint_layouts(cell, result, layers):
    """layout/thermal_<cell>_trans.gds and _fp5.gds; returns {variant: gds}."""
    gds = {"fine": result["gds"], "bars": result["gds"]}
    rects = testcase_tools.trans_footprints(os.path.join(LAYOUT, cell + ".gds"), result["gds"], layers)
    gds["trans"] = os.path.join(LAYOUT, f"thermal_{cell}_trans.gds")
    testcase_tools.replace_heat_shapes(result["gds"], gds["trans"], rects)
    print("  trans: " + ", ".join(f"{r[2] - r[0]:.2f} x {r[3] - r[1]:.2f} um" for _, r in sorted(rects.items())))
    gds["fp5"] = os.path.join(LAYOUT, f"thermal_{cell}_fp5.gds")
    testcase_tools.write_footprints(result["gds"], gds["fp5"], layers, FP_MINIMUM)
    return gds


def write(device, model, config, gds, h, target, powers):
    """One model folder; powers = {layer: W}."""
    cfg = json.loads(json.dumps(config))
    for r in cfg["thermal"]:
        if r["type"] == "source":
            r["power"] = powers[r["source_layernum"]]
            r["target_layername"] = target
    values = dict(cfg["saved_values"])
    values.update(SETTINGS)
    values["refined_cellsize"] = h
    testcase_tools.write_model(HERE, device, model, cfg, values, gds, STACKUP)
    print(f"  models/{device}/{model}")


def single_runs(nx):
    """(variant, h) of the models of one transistor."""
    runs = [("fine", h) for h in H_FINE] if nx in NX_FINE else []
    runs += [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT]
    runs += [("bars", h) for h in H_BARS] if nx in NX_BARS else []
    return runs


def build_single(cell, device, runs):
    result, config = export(cell)
    (layer, nx), = devices(result["gds"])
    gds = footprint_layouts(cell, result, [layer])
    for variant, h in runs:
        write(device, f"{cell}_{variant}_h{h:g}", config, gds[variant], h, TARGET[variant],
              {layer: nx * POWER_PER_EMITTER})


def build_cluster(name):
    result, config = export(name)
    devs = devices(result["gds"])
    assert all(nx == CLUSTERS[name]["nx"] for _, nx in devs), devs
    gds = footprint_layouts(name, result, [layer for layer, _ in devs])
    runs = [("fine", H_CLUSTER_FINE)] + [(v, h) for v in FOOTPRINTS for h in H_CLUSTER]
    for case in CASES:
        powers = {layer: nx * POWER_PER_EMITTER if case == "all" or i == CLUSTERS[name]["heated_one"] else 0.0
                  for i, (layer, nx) in enumerate(devs)}
        for variant, h in runs:
            write(name, f"{name}_{case}_{variant}_h{h:g}", config, gds[variant], h, TARGET[variant], powers)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the npn13G2 coarse-model models")
    parts = ["calibration", "validation"] + list(CHECK_DEVICES)
    parser.add_argument("--part", nargs="+", choices=parts, default=parts)
    args = parser.parse_args()
    if "calibration" in args.part:
        for nx in NX_LIST:
            build_single(f"npn13G2_Nx{nx}", f"Nx{nx}", single_runs(nx))
    if "validation" in args.part:
        for name in CLUSTERS:
            build_cluster(name)
    for part, (prefix, nxs) in CHECK_DEVICES.items():
        if part in args.part:
            for nx in nxs:
                build_single(f"{prefix}_Nx{nx}", f"{prefix}_Nx{nx}",
                             [("fine", h) for h in H_FINE] + [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT])
