"""Build the setupThermal models of the npn13G2 thermal resistance test case (Nx = 1, 4, 10).

Per Nx:
  1. klayout_em_export's thermal export (headless CLI) of the PDK pcell in npn13G2_Nx<N>.gds, over a 1 mm x 1 mm
     region centred on the device: heat source on HEAT_TRANSISTOR (the PDK's HeatTrans shapes), emitter windows on
     EMITTER_CONTACT, region outline on layer 201  ->  thermal_Nx<N>.gds, .tsimcfg, _thermalmap.json
  2. the test case settings go into the .tsimcfg (as setupThermal would save them): power, backside at 298 K over the
     whole region outline, 750 um substrate, mesh
  3. the model script npn13G2_Nx<N>_thermal.py, written by setupThermal's own script writer (File > Export form)

Run with the palace venv:  python build_models.py
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root).
make_npn_cells.py (KLayout) makes the npn13G2_Nx<N>.gds files.

The files written here hold no absolute paths: the GDS file and the stackup are named relative to this folder (the
stackup is a copy kept here, see README), and sim_path is empty (setupThermal then uses the folder of the GDS file;
thermal_results, run in this folder, the current folder).
"""
import json
import os
import subprocess
import sys

import gdstk
from gds2palace import simulation_setup
from setupEM.script_writer import thermal_script_text

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py
import tools_env  # noqa: E402

EM_CLI = tools_env.em_cli()          # klayout_em_export (KLAYOUT_EM_EXPORT); it finds KLayout itself
PDK = tools_env.pdk_sg13g2()         # PDK_ROOT/ihp-sg13g2
STACKUP_NAME = "SG13G2_FEM_200um.xml"                  # copy of the gds2palace stackup, kept in this folder
STACKUP = os.path.join(HERE, STACKUP_NAME)            # full path, for the export only

NX_LIST = (1, 4, 10)
POWER_PER_EMITTER = 1e-3      # W
T_BACKSIDE = 298.0            # K
REGION_SIZE = 1000.0          # um, square region (model extent) centred on the device
SETTINGS = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,          # as the stackup README's npn13G2 validation
    "fill_factor_correction": True,
    "margin": 0.0,                      # the region box is the model extent
    "refined_cellsize": 0.125,          # um at the heat sources (stackup README: 6-8 % below converged)
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 750},
    "iterative": True,
}


def device_center(gds_path):
    lib = gdstk.read_gds(gds_path)
    (x1, y1), (x2, y2) = lib.top_level()[0].bounding_box()
    return (x1 + x2) / 2, (y1 + y2) / 2


def export_thermal(nx):
    src = os.path.join(HERE, f"npn13G2_Nx{nx}.gds")
    cx, cy = device_center(src)
    h = REGION_SIZE / 2
    box = [round(cx - h, 3), round(cy - h, 3), round(cx + h, 3), round(cy + h, 3)]
    request = {"command": "export_thermal", "gds": src, "cell": f"npn13G2_Nx{nx}", "stackup": STACKUP, "pdk": PDK,
               "box": box, "out": os.path.join(HERE, f"thermal_Nx{nx}.gds")}
    run = subprocess.run([sys.executable, EM_CLI], input=json.dumps(request), capture_output=True, text=True)
    result = json.loads(run.stdout)
    if not result.get("ok"):
        raise RuntimeError(f"export_thermal Nx={nx}: {result.get('error')}")
    print(result["report"])
    return result


def build(nx, cellsize=None):
    export = export_thermal(nx)
    with open(export["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    rows = config["thermal"]
    sources = [r for r in rows if r["type"] == "source"]
    outline = [r for r in rows if r["type"] == "constanttemp"]
    assert len(sources) == 1 and len(outline) == 1, rows
    sources[0]["power"] = nx * POWER_PER_EMITTER
    outline[0]["target_layername"] = "BACKSIDEGND"
    outline[0]["temp"] = T_BACKSIDE

    basename = f"npn13G2_Nx{nx}_thermal" + (f"_mesh{cellsize:g}" if cellsize else "")
    values = config["saved_values"]
    values.update(SETTINGS)
    if cellsize:
        values["refined_cellsize"] = cellsize
    values["GdsFile"] = os.path.basename(export["gds"])          # relative to this folder
    values["SubstrateFile"] = STACKUP_NAME
    values["sim_path"] = ""
    values["model_basename"] = basename

    thermal_objects = simulation_setup.all_thermal_objects()
    for r in rows:
        if r["type"] == "source":
            thermal_objects.add_heatsource(simulation_setup.heatsource(
                power=r["power"], source_layernum=r["source_layernum"], target_layername=r["target_layername"]))
        else:
            thermal_objects.add_consttemp(simulation_setup.constanttemp(
                temp=r["temp"], source_layernum=r["source_layernum"], target_layername=r["target_layername"]))

    script_values = {k: v for k, v in values.items() if k not in ("sim_path", "model_basename")}
    script = thermal_script_text(script_values, thermal_objects, for_export=True)
    with open(os.path.join(HERE, basename + ".py"), "w", encoding="utf-8") as f:
        f.write(script)
    with open(os.path.join(HERE, basename + ".tsimcfg"), "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)
    os.remove(export["tsimcfg"])          # superseded by <basename>.tsimcfg
    print(f"Nx={nx}: {basename}.py, {basename}.tsimcfg  (power {nx * POWER_PER_EMITTER * 1e3:g} mW)\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the npn13G2 thermal models")
    parser.add_argument("--nx", type=int, nargs="+", default=list(NX_LIST), help="emitter counts (default 1 4 10)")
    parser.add_argument("--cellsize", type=float, default=None,
                        help="refined_cellsize in um instead of 0.125; the model name gets _mesh<value>")
    args = parser.parse_args()
    for nx in args.nx:
        build(nx, args.cellsize)
