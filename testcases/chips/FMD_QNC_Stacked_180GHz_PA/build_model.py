"""Build the thermal model of the stacked 180 GHz PA (FMD_QNC_Stacked_180GHz_PA, IHP-GmbH/TO_July2025, Apache-2.0).

Steps, each skipped when its output is there:
  1. layout/FMD_QNC_Stacked_180GHz_PA.gds: the tape-out GDS, downloaded at a fixed commit and checked (SHA-256)
  2. layout/thermal_pa180.gds: the thermal export of the whole chip (klayout_em_export), heat sources 202 to 237,
     footprints of the npn13G2 in its _thermalmap.json
  3. layout/thermal_pa180_filled.gds: the export with the repeated openings of its ground planes filled
     (gds_prepare_for_EM's fill_ground_holes, as the gds2palace MCP's simplify_layout runs it), and the same map
  4. models/pa180/<model>/: the model folders (setupThermal's script writer)

Models (MODELS below): pa180_coarse_h2, the design power: 31 mW per npn13G2 (dc/stack_dc.log, see README.md), the
rppd at 0 W (9 uW each); device_heat_sources = 'coarse' at 2 um. The resistors stay detailed but get no finer
mesh: unheated, their temperature is the chip's around them, which 2 um resolves (a heated resistor would get an
eighth of its width, gds2palace detailed_mesh_sizes). The layouts and models are not in git: this script makes
them again. Mesh, solve and device temperatures: python ../../../run_models.py models/pa180/*

Run with the palace venv:  python build_model.py
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root), setupEM 0.22.0 or
newer, gds2palace with util_thermal_devices (branch coarse-thermal until its release), and gds2palace_mcp with
gds_prepare_for_EM newer than 1.10.0 (branch keyhole-ground-holes: 1.10.0 finds no opening in KLayout's keyhole
polygons).
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py, testcase_tools.py
import testcase_tools  # noqa: E402

CELL = "FMD_QNC_Stacked_180GHz_PA"
COMMIT = "e9df51c8301531a1238b560ab5e01adeadc4cf7e"
URL = (f"https://github.com/IHP-GmbH/TO_July2025/raw/{COMMIT}/FMD_QNC_Stacked_180GHz_PA/design_data/gds/"
       "FMD_QNC_Stacked_180GHz_PA.gds")
SHA256 = "09bae3264564a571be109079b98404c50b4a15db1ef8c59cd4915732ac5dcfce"
LAYOUT = os.path.join(HERE, "layout")
DESIGN = os.path.join(LAYOUT, CELL + ".gds")
EXPORT = os.path.join(LAYOUT, "thermal_pa180.gds")
FILLED = os.path.join(LAYOUT, "thermal_pa180_filled.gds")
STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")      # with field oxide (../../sio2_thermalcond), 200 um wafer

P_NPN = 31.0e-3              # W per npn13G2 Nx=10: dc/stack_dc.log, 30.85 to 31.11 mW over the four levels
T_BACKSIDE = 298.0           # K
H = 2.0                      # um, mesh size at the heat sources
SETTINGS = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,                      # the chip outline is the model's edge
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 200},
    "iterative": True,
    "device_heat_sources": "coarse",
    "refined_cellsize": H,
}
MODELS = {"pa180_coarse_h2": {"npn13G2": P_NPN, "rppd": 0.0}}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def get_design():
    if not os.path.isfile(DESIGN):
        os.makedirs(LAYOUT, exist_ok=True)
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, DESIGN + ".part")
        os.replace(DESIGN + ".part", DESIGN)
    if sha256(DESIGN) != SHA256:
        raise SystemExit(f"{DESIGN} is not the tape-out GDS of commit {COMMIT[:10]} (SHA-256 differs)")


def export():
    if os.path.isfile(EXPORT):
        return
    import gdstk
    top = next(c for c in gdstk.read_gds(DESIGN).top_level() if c.name == CELL)
    (x1, y1), (x2, y2) = top.bounding_box()
    result = testcase_tools.export_thermal(DESIGN, CELL, STACKUP, EXPORT, box=(x1, y1, x2, y2))
    print(result["report"])
    os.remove(result["tsimcfg"])          # replaced by the model's .tsimcfg


def fill_openings():
    if os.path.isfile(FILLED):
        return
    from gds2palace_mcp.complexity import simplify_layout
    result = simplify_layout(EXPORT, STACKUP, FILLED, cellname=CELL, fill_ground_holes=True,
                             variable_overrides=SETTINGS["variable_overrides"])
    for line in result["log_summary"]:
        print("  " + line)
    shutil.copyfile(os.path.splitext(EXPORT)[0] + "_thermalmap.json",
                    os.path.splitext(FILLED)[0] + "_thermalmap.json")


def write_models():
    config, sources = testcase_tools.thermalmap_config(FILLED, T_BACKSIDE)
    pcell = {s["layer"]: s["pcell"] for s in sources}
    values = dict(config["saved_values"], **SETTINGS)          # cellname, purpose of the export + the settings
    for model, power in MODELS.items():
        cfg = json.loads(json.dumps(config))
        for row in cfg["thermal"]:
            if row["type"] == "source":
                row["power"] = power[pcell[row["source_layernum"]]]
        testcase_tools.write_model(HERE, "pa180", model, cfg, values, FILLED, STACKUP)
        total = sum(r["power"] for r in cfg["thermal"] if r["type"] == "source")
        print(f"  models/pa180/{model}: {len(sources)} heat sources, {total * 1e3:.0f} mW")


if __name__ == "__main__":
    get_design()
    export()
    fill_openings()
    write_models()
