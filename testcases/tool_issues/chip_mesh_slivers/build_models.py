"""Reproducer for the tool issues found while meshing a whole chip (see README.md): a 300 um cut-out of the 60 GHz
PA's thermal export around an octagonal metal structure, where the whole-chip mesh had zero-volume elements.

Two layouts, both 300 x 300 um around (-62, 317.6) um, with the chip's metal and vias as exported (no fill):
  raw     the export as it is (layout/octagon300_raw.gds)
  filled  the export after simplify_layout with fill_ground_holes (1721 repeated openings of the Metal2 and Metal3
          ground planes filled; layout/octagon300_filled.gds)
Each has one dummy heat source, 5 x 5 um on layer 210 (on Activ, 1 mW), in the cut-out's lower left corner, away
from the octagon: the model needs a heat source, and its fine mesh must not reach the octagon (in the chip, the
nearest heat source is 240 um away). The other heat-source layers of the export (202, a resistor) are not used.

Model settings as in ../../transistor_meshsize/npn13G2_coarse_model (vias merged at 2 um with fill factor
correction, coarsest mesh 100 um, 750 um silicon, backside at 298 K), mesh size 2 um at the heat source.
Model names: octagon300_<layout>_h2 in models/octagon300/.

  python build_models.py                 the model folders, from the committed layouts
  python build_models.py --part cutout   the two layouts again, from the whole-chip exports of the 60 GHz PA (not in
                                         the repo: build_models.py --part mpa60 in npn13G2_coarse_model, then
                                         simplify_layout with fill_ground_holes for the filled one)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")
LAYOUT = testcase_tools.layout_dir(HERE)
CHIP = os.path.join(HERE, "..", "..", "transistor_meshsize", "npn13G2_coarse_model", "layout")
SOURCES = {"raw": "thermal_mpa60_trans.gds", "filled": "thermal_mpa60_trans_filled.gds"}
CENTER, SIZE = (-62.0, 317.6), 300.0
DUMMY_LAYER, DUMMY_SIZE, DUMMY_POWER = 210, 5.0, 1e-3
H = 2.0
T_BACKSIDE = 298.0
SETTINGS = {
    "unit": 1e-6,
    "purpose": [0, 20],
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 750},
    "iterative": True,
}


def layout_path(variant):
    return os.path.join(LAYOUT, f"octagon300_{variant}.gds")


def write_cutout(variant):
    """The shapes of the chip export within the SIZE x SIZE window around CENTER, clipped to it, plus the dummy
    heat source; datatypes kept, heat-source layers 202-299 of the export left out."""
    import gdstk
    cx, cy = CENTER
    window = gdstk.rectangle((cx - SIZE / 2, cy - SIZE / 2), (cx + SIZE / 2, cy + SIZE / 2))
    (wx1, wy1), (wx2, wy2) = window.bounding_box()
    cell = gdstk.read_gds(os.path.join(CHIP, SOURCES[variant])).top_level()[0]
    lib = gdstk.Library(unit=1e-6, precision=1e-9)
    cut = lib.new_cell("octagon300")
    for p in cell.copy("flat").flatten().polygons:
        (a, b), (c, d) = p.bounding_box()
        if c <= wx1 or a >= wx2 or d <= wy1 or b >= wy2 or 202 <= p.layer <= 299:
            continue
        cut.add(*gdstk.boolean(p, window, "and", layer=p.layer, datatype=p.datatype))
    x0, y0 = wx1 + 5, wy1 + 5
    cut.add(gdstk.rectangle((x0, y0), (x0 + DUMMY_SIZE, y0 + DUMMY_SIZE), layer=DUMMY_LAYER))
    lib.write_gds(layout_path(variant))
    print(f"  {layout_path(variant)}: {len(cut.polygons)} shapes")


def write_models():
    config = {"application": "setupThermal", "data_format": "1.0",
              "thermal": [{"source_layernum": DUMMY_LAYER, "target_layername": "Activ", "type": "source",
                           "power": DUMMY_POWER},
                          {"source_layernum": 201, "target_layername": "BACKSIDEGND", "type": "constanttemp",
                           "temp": T_BACKSIDE}]}
    for variant in SOURCES:
        values = dict(SETTINGS, cellname="octagon300", refined_cellsize=H)
        model = f"octagon300_{variant}_h{H:g}"
        testcase_tools.write_model(HERE, "octagon300", model, config, values, layout_path(variant), STACKUP)
        print(f"  models/octagon300/{model}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the chip mesh sliver reproducer")
    parser.add_argument("--part", choices=["cutout", "models"], default="models")
    args = parser.parse_args()
    if args.part == "cutout":
        for variant in SOURCES:
            write_cutout(variant)
    write_models()
