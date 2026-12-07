"""Build the models of the mounting test case: does the coarse-model method (TRANS footprint plus P * R_corr, with
R_corr of the isolated transistor on thick silicon) still hold on a thinned die, on a die attach, and with cooling
from the top?

The layouts are the committed thermal exports of ../npn13G2_coarse_model/layout (heat bars and TRANS footprint), so
parts thickness and attach need neither KLayout nor the PDK. Settings as there: 1 mm region, vias merged at 2 um with
fill factor correction, 0.01 mW per emitter, 298 K at the fixed-temperature plane. Each case has fine models (heat
bars, h = 0.125, 0.0625, 0.03125 um, extrapolated) and trans models (TRANS footprint on Activ, h = 1 and 2 um), for
npn13G2 with Nx = 1, 4 and 10.

Parts (models/<cell>/, model name <cell>_<case>_<variant>_h<h>):
  thickness  silicon (substrate and EPI) of 734 um (the reference, total_thickness 750), 200, 50 and 20 um, with the
             backside at 298 K. Cases si734, si200, si50, si20.
  attach     a die attach of 25 um between the silicon and the 298 K plane, with 1 W/(m K) (epoxy) and 50 W/(m K)
             (solder), under 734 um and under 50 um of silicon. Cases si734_a1, si734_a50, si50_a1, si50_a50.
             Stackups SG13G2_FEM_attach1.xml and SG13G2_FEM_attach50.xml.
  top        cooling from the top through a copper pillar on a TopMetal2 pad, see TOP_CASES. Layouts from
             make_top_layouts (this script, gdstk), stackup SG13G2_FEM_pillar.xml.

Run with the palace venv:  python build_models.py [--part thickness attach top]
Needs setupEM 0.22.0 or newer.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
STACKUP_ATTACH = {1: os.path.join(HERE, "SG13G2_FEM_attach1.xml"), 50: os.path.join(HERE, "SG13G2_FEM_attach50.xml")}
EXPORTS = os.path.join(HERE, "..", "npn13G2_coarse_model", "layout")     # committed thermal exports

NX_LIST = (1, 4, 10)
H_FINE = (0.125, 0.0625, 0.03125)            # um, extrapolated as a geometric series
H_TRANS = (1.0, 2.0)                         # um
P_EMITTER = 0.01                             # mW per emitter: small power, no k(T) effect
T_SINK = 298.0                               # K
BEOL = 16.13                                 # um, total_thickness minus the silicon (substrate and EPI)
SILICON = (733.87, 200.0, 50.0, 20.0)        # um; 733.87 is total_thickness 750, the reference
ATTACH = ((733.87, 1), (733.87, 50), (50.0, 1), (50.0, 50))     # (silicon um, die attach W/(m K)), 25 um thick
TARGET = {"fine": "HEAT_TRANSISTOR", "trans": "Activ"}
SUFFIX = {"fine": "", "trans": "_trans"}     # of the export's file name
SETTINGS = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,                      # the region box is the model extent
    "meshsize_max": 100.0,
    "iterative": True,
}


def case_name(silicon, attach=None):
    name = f"si{silicon:.0f}"
    return name if attach is None else f"{name}_a{attach}"


def variants():
    return [("fine", h) for h in H_FINE] + [("trans", h) for h in H_TRANS]


def write(nx, case, variant, h, silicon, stackup, sink_layer="BACKSIDEGND", gds=None, extra=None):
    """One model folder: the transistor heated with P_EMITTER per emitter, sink_layer at T_SINK under the region
    outline. extra(config, values) changes the configuration further (part top)."""
    cell = f"npn13G2_Nx{nx}"
    if gds is None:
        gds = os.path.join(EXPORTS, f"thermal_{cell}{SUFFIX[variant]}.gds")
    config, sources = testcase_tools.thermalmap_config(gds, T_SINK)
    for r in config["thermal"]:
        if r["type"] == "source":
            r["power"] = nx * P_EMITTER * 1e-3
            r["target_layername"] = TARGET[variant]
        else:
            r["target_layername"] = sink_layer
    values = dict(config["saved_values"])
    values.update(SETTINGS)
    values["variable_overrides"] = {"total_thickness": round(silicon + BEOL, 2)}
    values["refined_cellsize"] = h
    if extra:
        extra(config, values)
    model = f"{cell}_{case}_{variant}_h{h:g}"
    testcase_tools.write_model(HERE, cell, model, config, values, gds, stackup)
    print(f"  models/{cell}/{model}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the models of the mounting test case")
    parts = ["thickness", "attach", "top"]
    parser.add_argument("--part", nargs="+", choices=parts, default=parts)
    args = parser.parse_args()
    if "thickness" in args.part:
        for nx in NX_LIST:
            for silicon in SILICON:
                for variant, h in variants():
                    write(nx, case_name(silicon), variant, h, silicon, STACKUP)
    if "attach" in args.part:
        for nx in NX_LIST:
            for silicon, k in ATTACH:
                for variant, h in variants():
                    write(nx, case_name(silicon, k), variant, h, silicon, STACKUP_ATTACH[k], sink_layer="ATTACHGND")
    if "top" in args.part:
        import top_models
        top_models.build(write)
