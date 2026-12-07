"""Build the models of the cluster validation: three npn13G2 (Nx = 1, 4, 10) in a row, fine and coarse.

Per gap (10 um, 30 um between the transistor outlines; layout/cluster_g<gap>.gds from make_cells.py):
  1. klayout_em_export's thermal export over a 1 mm x 1 mm region centred on the row: one heat-source layer per
     transistor (202, 203, 204), region outline on 201  ->  layout/thermal_g<gap>.gds, _thermalmap.json
  2. footprint layouts: each transistor's heat bars replaced by its own footprint rectangle (testcase_tools
     .write_footprints, the rule calibrated in ../npn13G2_footprint)  ->  layout/thermal_g<gap>_fp<L>.gds
  3. one model folder per power case, variant and mesh size (testcase_tools.write_model):
        cases     all: each transistor 1 mW per emitter;  mid: only the middle one (Nx = 4, 4 mW), the others 0 W
        fine      the PDK heat bars on HEAT_TRANSISTOR at 0.0625 um (the reference)
        fp<L>     the footprints on Activ at h = 2 and 5 um
     Model name: cluster_g<gap>_<case>_<variant>_h<h>, in models/g<gap>/.

All other settings as in ../npn13G2_footprint (1 mm region, 750 um silicon, backside at 298 K, vias merged at 2 um
with fill factor correction).

Run with the palace venv:  python build_models.py
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root), and setupEM 0.22.0
or newer.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py, testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
LAYOUT = testcase_tools.layout_dir(HERE)

GAPS = (10, 30)                       # um, see make_cells.py
CASES = ("all", "mid")
MID_NX = 4                            # the transistor heated in case "mid"
H_FINE = 0.0625                       # um, heat bars (the reference)
FOOTPRINTS = {"fp5": 5.0, "fp10": 10.0}     # name: minimum size in x and y, um (rule from ../npn13G2_footprint)
H_COARSE = (2.0, 5.0)                 # um, footprints
POWER_PER_EMITTER = 1e-3              # W
T_BACKSIDE = 298.0                    # K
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


def nx_of_layer(thermal_map):
    """{heat-source layer: Nx} from the export's thermal map."""
    with open(thermal_map, encoding="utf-8") as f:
        return {s["layer"]: int(s["params"]["Nx"]) for s in json.load(f)["sources"]}


def build(gap):
    cell = f"cluster_g{gap}"
    export = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUP,
                                           os.path.join(LAYOUT, f"thermal_g{gap}.gds"))
    print(export["report"])
    with open(export["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    os.remove(export["tsimcfg"])          # replaced by the <model>.tsimcfg files
    outline = next(r for r in config["thermal"] if r["type"] == "constanttemp")
    outline["target_layername"] = "BACKSIDEGND"
    outline["temp"] = T_BACKSIDE
    nx = nx_of_layer(os.path.splitext(export["gds"])[0] + "_thermalmap.json")
    assert sorted(nx.values()) == [1, 4, 10], nx

    gds = {"fine": export["gds"]}
    for fp, minimum in FOOTPRINTS.items():
        gds[fp] = os.path.join(LAYOUT, f"thermal_g{gap}_{fp}.gds")
        rects = testcase_tools.write_footprints(export["gds"], gds[fp], sorted(nx), minimum)
        print(f"  {fp}: " + ", ".join(f"Nx={nx[l]} {r[2] - r[0]:.2f} x {r[3] - r[1]:.2f} um"
                                      for l, r in sorted(rects.items())))

    runs = [("fine", "HEAT_TRANSISTOR", H_FINE)]
    runs += [(fp, "Activ", h) for fp in FOOTPRINTS for h in H_COARSE]
    for case in CASES:
        for variant, target, h in runs:
            cfg = json.loads(json.dumps(config))
            for r in cfg["thermal"]:
                if r["type"] == "source":
                    n = nx[r["source_layernum"]]
                    r["power"] = n * POWER_PER_EMITTER if case == "all" or n == MID_NX else 0.0
                    r["target_layername"] = target
            values = dict(cfg["saved_values"])
            values.update(SETTINGS)
            values["refined_cellsize"] = h
            model = f"cluster_g{gap}_{case}_{variant}_h{h:g}"
            testcase_tools.write_model(HERE, f"g{gap}", model, cfg, values, gds[variant], STACKUP)
            print(f"  models/g{gap}/{model}")


if __name__ == "__main__":
    for gap in GAPS:
        build(gap)
