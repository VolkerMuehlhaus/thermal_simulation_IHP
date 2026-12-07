"""Build the models of the footprint calibration: npn13G2 (Nx = 1, 4, 8, 10) on a coarse mesh.

Per Nx:
  1. klayout_em_export's thermal export (headless CLI) of the PDK pcell in layout/npn13G2_Nx<N>.gds over a
     1 mm x 1 mm region centred on the device: heat bars on layer 202 (HEAT_TRANSISTOR), emitter contacts, region
     outline on layer 201  ->  layout/thermal_Nx<N>.gds, _thermalmap.json
  2. footprint layouts (testcase_tools.write_footprints): the heat bars replaced by one rectangle, their bounding
     box grown to at least L um in x and y and centred on them  ->  layout/thermal_Nx<N>_fp<L>.gds (fpbox: the
     bounding box itself)
  3. one model folder per variant and mesh size (testcase_tools.write_model):
        bars          the PDK heat bars on HEAT_TRANSISTOR (HT), mesh h = 1, 2, 5 um (the error of a coarse mesh)
        fp<L>, fpbox  the footprint on Activ (0.4 um of silicon), h = 0.5, 1, 2, 5 um
     Model name: npn13G2_Nx<N>_<variant>_<target>_h<h>, e.g. npn13G2_Nx4_fp5_Activ_h2.
     A footprint goes on Activ, not on HEAT_TRANSISTOR: HEAT_TRANSISTOR is the top 40 nm of Activ, and a footprint
     larger than the drawn Activ would lie on the oxide (STI) next to it.

All other settings as in ../../npn_vs_PDK/npn13G2_Rth_vs_Nx (1 mm region, 750 um silicon, backside at 298 K, 1 mW
per emitter, vias merged at 2 um with fill factor correction), whose fine-mesh results are the reference.

Run with the palace venv:  python build_models.py [--nx 4] [--variants fp5] [--h 2]
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root), and setupEM 0.22.0
or newer. make_npn_cells.py (KLayout) makes the layout/npn13G2_Nx<N>.gds files.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py, testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
LAYOUT = testcase_tools.layout_dir(HERE)

NX_LIST = (1, 4, 8, 10)
FOOTPRINTS = {"fpbox": 0.0, "fp2": 2.0, "fp5": 5.0, "fp10": 10.0}    # name: minimum size in x and y, um
TARGETS = {"HT": "HEAT_TRANSISTOR", "Activ": "Activ"}               # name in the model name: stackup layer
FOOTPRINT_TARGET = "Activ"     # target of all footprints; the bars stay on HT
H_BARS = (1.0, 2.0, 5.0)              # um, refined_cellsize of the bars models
H_FOOTPRINT = (0.5, 1.0, 2.0, 5.0)    # um, refined_cellsize of the footprint models
POWER_PER_EMITTER = 1e-3      # W
T_BACKSIDE = 298.0            # K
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


def variants(names, hs):
    """(variant, target name, h) of the models to build, limited to names and hs if given."""
    out = [("bars", "HT", h) for h in H_BARS]
    out += [(fp, FOOTPRINT_TARGET, h) for fp in FOOTPRINTS for h in H_FOOTPRINT]
    return [v for v in out if (not names or v[0] in names) and (not hs or v[2] in hs)]


def build(nx, names=None, hs=None):
    cell = f"npn13G2_Nx{nx}"
    export = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUP,
                                           os.path.join(LAYOUT, f"thermal_Nx{nx}.gds"))
    print(export["report"])
    with open(export["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    os.remove(export["tsimcfg"])          # replaced by the <model>.tsimcfg files
    rows = config["thermal"]
    sources = [r for r in rows if r["type"] == "source"]
    outline = [r for r in rows if r["type"] == "constanttemp"]
    assert len(sources) == 1 and len(outline) == 1, rows
    sources[0]["power"] = nx * POWER_PER_EMITTER
    outline[0]["target_layername"] = "BACKSIDEGND"
    outline[0]["temp"] = T_BACKSIDE
    heat_layer = sources[0]["source_layernum"]

    gds = {"bars": export["gds"]}
    for fp, minimum in FOOTPRINTS.items():
        gds[fp] = os.path.join(LAYOUT, f"thermal_Nx{nx}_{fp}.gds")
        x1, y1, x2, y2 = testcase_tools.write_footprints(export["gds"], gds[fp], [heat_layer], minimum)[heat_layer]
        print(f"  {fp}: {x2 - x1:.2f} x {y2 - y1:.2f} um")

    for variant, target, h in variants(names, hs):
        model = f"npn13G2_Nx{nx}_{variant}_{target}_h{h:g}"
        cfg = json.loads(json.dumps(config))
        next(r for r in cfg["thermal"] if r["type"] == "source")["target_layername"] = TARGETS[target]
        values = dict(cfg["saved_values"])
        values.update(SETTINGS)
        values["refined_cellsize"] = h
        testcase_tools.write_model(HERE, f"Nx{nx}", model, cfg, values, gds[variant], STACKUP)
        print(f"  models/Nx{nx}/{model}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the npn13G2 footprint calibration models")
    parser.add_argument("--nx", type=int, nargs="+", default=list(NX_LIST), help="emitter counts (default 1 4 8 10)")
    parser.add_argument("--variants", nargs="+", help="only these variants (bars, fpbox, fp2, fp5, fp10)")
    parser.add_argument("--h", type=float, nargs="+", help="only these mesh sizes in um")
    args = parser.parse_args()
    for nx in args.nx:
        build(nx, args.variants, args.h)
