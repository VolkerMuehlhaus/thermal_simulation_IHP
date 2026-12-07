"""Build the models of the power and temperature test case: Rth and R_corr of the npn13G2 at small power, at real
power and on a warm backside.

The layouts are the committed thermal exports of ../npn13G2_coarse_model/layout (heat bars, TRANS footprint, 5 um
footprint), so this script needs neither KLayout nor the PDK. Settings as there: 1 mm region, 750 um silicon, vias
merged at 2 um with fill factor correction. Only the power per emitter and the backside temperature change.

Parts (models/<cell>/, model name <cell>_<variant>_h<h>_T<T>_P<P>: T the backside in K, rounded; P in mW per
emitter):
  lowpower  298 K, 0.01 mW per emitter, npn13G2 with Nx = 1, 2, 4, 6, 8, 9, 10: fine (heat bars) at h = 0.25, 0.125,
            0.0625, 0.03125 um; trans and fp5 (footprints on Activ) at h = 0.5, 1, 2, 5 um. The reference values of
            Rth_device and of the footprint's mesh factor, free of the silicon's temperature dependence.
  matrix    Nx = 1, 4, 10 at 298 K, 358.15 K (85 C) and 398.15 K (125 C), each with 0.01, 1 and 3 mW per emitter
            (298 K with 0.01 mW is part lowpower): fine at h = 0.125, 0.0625, 0.03125 um and trans at h = 2 um.
  clusters  row6 (six Nx = 1 at 11 um pitch) and pair (two Nx = 10 end to end), all heated with 3 mW per emitter on
            a 398.15 K backside: fine at h = 0.0625 um and trans at h = 2 um.
  share     the silicon share of other devices: npn13G2L (emitter 2.5 um, Nx = 1, 4; cells npn13G2L_Nx<N> here),
            npn13G2V (5 um, Nx = 1, 8; npn13G2V_Nx<N>), and
            the npn13G2 Nx = 10 of the 60 GHz PA in its 200 um cut-out, with the chip's wiring (mpa60_cutout) and
            with only the pcell's metal (mpa60_nowiring; other heat sources at 0 W, mesh 2 um at them). Backside at
            298, 358.15 and 398.15 K with 0.01 mW per emitter, and 398.15 K with 3 mW per emitter: fine at
            h = 0.125, 0.0625, 0.03125 um and trans at h = 2 um.

Run with the palace venv:  python build_models.py [--part lowpower matrix clusters share]
Needs setupEM 0.22.0 or newer.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
EXPORTS = os.path.join(HERE, "..", "npn13G2_coarse_model", "layout")     # committed thermal exports

NX_LIST = (1, 2, 4, 6, 8, 9, 10)
NX_MATRIX = (1, 4, 10)
H_FINE = (0.25, 0.125, 0.0625, 0.03125)      # um, extrapolated from the last three
H_FINE_MATRIX = H_FINE[1:]
H_FOOTPRINT = (0.5, 1.0, 2.0, 5.0)           # um, trans and fp5
H_COARSE = 2.0                               # um, the trans models of matrix and clusters
H_CLUSTER_FINE = 0.0625
FOOTPRINTS = ("trans", "fp5")
T_REF, P_LOW = 298.0, 0.01                   # K, mW per emitter: the reference
T_LIST = (298.0, 358.15, 398.15)             # K, backside
P_LIST = (0.01, 1.0, 3.0)                    # mW per emitter
CLUSTERS = {"row6": 1, "pair": 10}           # name: Nx of its transistors
T_CLUSTER, P_CLUSTER = 398.15, 3.0
# name here: cell of the export. Short names: with the cell names the paths of the mesh files pass 260 characters,
# which gmsh on Windows can't open.
SHARE_CELLS = {"npn13G2L_Nx1": "npn13G2L_le2.5_Nx1", "npn13G2L_Nx4": "npn13G2L_le2.5_Nx4",
               "npn13G2V_Nx1": "npn13G2V_le5_Nx1", "npn13G2V_Nx8": "npn13G2V_le5_Nx8",
               "mpa60_cutout": "mpa60_cutout", "mpa60_nowiring": "mpa60_nowiring"}
SHARE_CASES = [(t, P_LOW) for t in T_LIST] + [(T_CLUSTER, P_CLUSTER)]     # (backside K, mW per emitter)
H_UNHEATED = 2.0                             # um, mesh at the unheated heat sources of the cut-outs
TARGET = {"fine": "HEAT_TRANSISTOR", "trans": "Activ", "fp5": "Activ"}
SUFFIX = {"fine": "", "trans": "_trans", "fp5": "_fp5"}       # of the export's file name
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


def model_name(cell, variant, h, t, p):
    return f"{cell}_{variant}_h{h:g}_T{t:.0f}_P{p:g}"


def export_gds(cell, variant):
    """The committed thermal export of a cell: thermal_<cell>.gds, the cut-outs of the 60 GHz PA <cell>.gds."""
    prefix = "" if cell.startswith("mpa60") else "thermal_"
    return os.path.join(EXPORTS, f"{prefix}{cell}{SUFFIX[variant]}.gds")


def write(cell, variant, h, t, p):
    """One model folder: every npn of the cell heated with p mW per emitter, the backside at t K. Other heat sources
    (the resistor in the cut-outs) stay at 0 W on their own target layer, with a mesh of H_UNHEATED."""
    gds = export_gds(SHARE_CELLS.get(cell, cell), variant)
    config, sources = testcase_tools.thermalmap_config(gds, t)
    nx = {s["layer"]: int(s["params"]["Nx"]) for s in sources if s["pcell"].startswith("npn")}
    for r in config["thermal"]:
        if r["type"] == "source" and r["source_layernum"] in nx:
            r["power"] = nx[r["source_layernum"]] * p * 1e-3
            r["target_layername"] = TARGET[variant]
    values = dict(config["saved_values"])
    values.update(SETTINGS)
    values["refined_cellsize"] = h
    others = [s["layer"] for s in sources if s["layer"] not in nx]
    if others:
        values["refined_cellsize_override"] = [[f"source_{layer}", H_UNHEATED] for layer in others]
    model = model_name(cell, variant, h, t, p)
    testcase_tools.write_model(HERE, cell, model, config, values, gds, STACKUP)
    print(f"  models/{cell}/{model}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the models of the power and temperature test case")
    parts = ["lowpower", "matrix", "clusters", "share"]
    parser.add_argument("--part", nargs="+", choices=parts, default=parts)
    args = parser.parse_args()
    if "lowpower" in args.part:
        for nx in NX_LIST:
            for variant, h in [("fine", h) for h in H_FINE] + [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT]:
                write(f"npn13G2_Nx{nx}", variant, h, T_REF, P_LOW)
    if "matrix" in args.part:
        for nx in NX_MATRIX:
            for t in T_LIST:
                for p in P_LIST:
                    if (t, p) == (T_REF, P_LOW):
                        continue
                    for variant, h in [("fine", h) for h in H_FINE_MATRIX] + [("trans", H_COARSE)]:
                        write(f"npn13G2_Nx{nx}", variant, h, t, p)
    if "clusters" in args.part:
        for name in CLUSTERS:
            for variant, h in (("fine", H_CLUSTER_FINE), ("trans", H_COARSE)):
                write(name, variant, h, T_CLUSTER, P_CLUSTER)
    if "share" in args.part:
        for cell in SHARE_CELLS:
            for t, p in SHARE_CASES:
                for variant, h in [("fine", h) for h in H_FINE_MATRIX] + [("trans", H_COARSE)]:
                    write(cell, variant, h, t, p)
