"""Build the setupThermal models of the SG13S paper check (five-finger HBT, only the centre emitter heated).

Per device (MFT1: emitter 0.12 x 0.48 um, MFT2: 0.12 x 0.84 um, made by make_cells.py):
  1. klayout_em_export's thermal export (headless CLI) of layout/<dev>.gds over a 1 mm x 1 mm region centred on
     the device  ->  layout/thermal_<dev>.gds, _thermalmap.json
  2. only the centre emitter keeps its heat source: layout/thermal_<dev>_centre.gds (the other four heat rectangles
     are removed from the heat source marker layer; their silicon, contacts and metal stay)
  3. per variant, the model folder models/<dev>/<model>/ (testcase_tools.write_model): copies of the layout and
     its thermal map, the test case settings as setupThermal would save them (<model>.tsimcfg) and the
     model script <model>.py written by setupThermal's own script writer

Run with the palace venv:  python build_models.py
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root).

The model files hold no absolute paths: each model folder has its own copy of the layout, and all models use the
stackup of this test case, SG13G2_FEM_200um.xml in this folder (a copy of the gds2palace stackup, see README), as
../../../SG13G2_FEM_200um.xml. sim_path is empty (setupThermal then uses the folder of the GDS file, i.e. the model
folder). Needs setupEM 0.22.0 or newer, which takes these paths from the folder of the .tsimcfg (checked by
testcase_tools.write_model).
"""
import json
import os
import shutil
import subprocess
import sys

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py
import tools_env  # noqa: E402
import testcase_tools  # noqa: E402

EM_CLI = tools_env.em_cli()          # klayout_em_export (KLAYOUT_EM_EXPORT); it finds KLayout itself
PDK = tools_env.pdk_sg13g2()         # PDK_ROOT/ihp-sg13g2
STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
LAYOUT = testcase_tools.layout_dir(HERE)

DEVICES = ("MFT1", "MFT2")
POWER = 1e-3                  # W, centre emitter only
T_BACKSIDE = 298.0            # K
REGION_SIZE = 1000.0          # um, square region (model extent) centred on the device
BASE = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,
    "refined_cellsize": 0.125,
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 750},
    "iterative": True,
}
VARIANTS = {   # name: changes to BASE
    "base": {},
    "mesh0.25": {"refined_cellsize": 0.25},
    "mesh0.0625": {"refined_cellsize": 0.0625},
    "mesh0.03125": {"refined_cellsize": 0.03125},
    "sub200": {"variable_overrides": {"total_thickness": 200}},
}


def device_center(gds_path):
    (x1, y1), (x2, y2) = gdstk.read_gds(gds_path).top_level()[0].bounding_box()
    return (x1 + x2) / 2, (y1 + y2) / 2


def export_thermal(dev):
    src = os.path.join(LAYOUT, f"{dev}.gds")
    cx, cy = device_center(src)
    h = REGION_SIZE / 2
    box = [round(cx - h, 3), round(cy - h, 3), round(cx + h, 3), round(cy + h, 3)]
    request = {"command": "export_thermal", "gds": src, "cell": dev, "stackup": STACKUP, "pdk": PDK, "box": box,
               "out": os.path.join(LAYOUT, f"thermal_{dev}.gds")}
    run = subprocess.run([sys.executable, EM_CLI], input=json.dumps(request), capture_output=True, text=True)
    result = json.loads(run.stdout)
    if not result.get("ok"):
        raise RuntimeError(f"export_thermal {dev}: {result.get('error')}")
    print(result["report"])
    return result


def keep_centre_heat_source(gds_in, gds_out, heat_layer):
    """Remove all heat rectangles on heat_layer except the one in the middle (by x)."""
    lib = gdstk.read_gds(gds_in)
    cell = lib.top_level()[0]
    heat = [p for p in cell.polygons if p.layer == heat_layer]
    if len(heat) != 5:
        raise RuntimeError(f"{gds_in}: expected 5 heat rectangles on layer {heat_layer}, found {len(heat)}")
    heat.sort(key=lambda p: sum(p.bounding_box()[i][0] for i in (0, 1)))
    for p in heat[:2] + heat[3:]:
        cell.remove(p)
    (x1, y1), (x2, y2) = heat[2].bounding_box()
    print(f"  heat source kept: {x2 - x1:.3f} x {y2 - y1:.3f} um at x = {(x1 + x2) / 2:.3f} um")
    lib.write_gds(gds_out)


def build(dev):
    export = export_thermal(dev)
    with open(export["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    os.remove(export["tsimcfg"])          # replaced by the <model>.tsimcfg files
    rows = config["thermal"]
    source = next(r for r in rows if r["type"] == "source")
    outline = next(r for r in rows if r["type"] == "constanttemp")
    source["power"] = POWER
    outline["target_layername"] = "BACKSIDEGND"
    outline["temp"] = T_BACKSIDE

    gds = os.path.join(LAYOUT, f"thermal_{dev}_centre.gds")
    keep_centre_heat_source(export["gds"], gds, source["source_layernum"])
    shutil.copyfile(os.path.splitext(export["gds"])[0] + "_thermalmap.json",
                    os.path.splitext(gds)[0] + "_thermalmap.json")

    for variant, changes in VARIANTS.items():
        model = f"{dev}_{variant}"
        values = dict(config["saved_values"])
        values.update(BASE)
        values.update(changes)
        folder = testcase_tools.write_model(HERE, dev, model, config, values, gds, STACKUP)
        print(f"  {os.path.relpath(folder, HERE)}")


if __name__ == "__main__":
    for dev in DEVICES:
        build(dev)
