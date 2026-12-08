"""Build the fine models of npn13G2L and npn13G2V over the whole pcell range (grid.py), for Rth_device of the coarse
device models (setupThermal_integration_plan.md in the repo root, decision 11).

Layouts are layout/<cell>.gds of make_cells.py; --export makes their thermal exports layout/thermal_<cell>.gds (needs
KLayout with the klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root). Without --export the script
uses the committed exports and needs neither.

All models are fine models (the PDK's heat bars on HEAT_TRANSISTOR) at h = 0.125, 0.0625 and 0.03125 um, with
0.01 mW per emitter, as in ../npn13G2L_V_vs_PDK: SG13G2_FEM_200um.xml (IHP's fitted silicon), 1 mm region, 750 um
silicon, backside at 298 K, vias merged at 2 um with fill factor correction. Model name <cell>_h<h>, in
models/<cell>/.

Run with the palace venv:  python build_models.py [--export]
Needs setupEM 0.22.0 or newer.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
sys.path.insert(0, HERE)
import testcase_tools  # noqa: E402
import grid  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")
H_FINE = (0.125, 0.0625, 0.03125)            # um, extrapolated from these three
POWER_PER_EMITTER = 1e-5                     # W
T_BACKSIDE = 298.0                           # K
LAYOUT = testcase_tools.layout_dir(HERE)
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


def model_name(cell, h):
    return f"{cell}_h{h:g}"


def thermal_gds(cell):
    return os.path.join(LAYOUT, f"thermal_{cell}.gds")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the models of the npn13G2L / npn13G2V Rth grid")
    parser.add_argument("--export", action="store_true",
                        help="make the thermal exports again (KLayout, PDK)")
    if parser.parse_args().export:
        for cell in grid.CELLS:
            result = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUP,
                                                   thermal_gds(cell))
            print(result["report"])
            os.remove(result["tsimcfg"])          # replaced by the <model>.tsimcfg files
    for cell, (_, _, nx) in grid.CELLS.items():
        for h in H_FINE:
            config, _ = testcase_tools.thermalmap_config(thermal_gds(cell), T_BACKSIDE)
            source, = [r for r in config["thermal"] if r["type"] == "source"]
            source["power"] = nx * POWER_PER_EMITTER
            values = dict(config["saved_values"])
            values.update(SETTINGS)
            values["refined_cellsize"] = h
            model = model_name(cell, h)
            testcase_tools.write_model(HERE, cell, model, config, values, thermal_gds(cell), STACKUP)
            print(f"  models/{cell}/{model}")
