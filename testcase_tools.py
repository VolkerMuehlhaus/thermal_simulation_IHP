"""Folder layout of a test case, shared by the build_models.py and make_figures.py scripts of all test cases.

    <testcase>/
        README.md, build_models.py, make_figures.py, make_*cells.py
        <stackup>.xml                   the test case's stackup (master copy)
        layout/                         pcell GDS files and the thermal exports
        img/                            figures of the README
        models/<device>/<model>/        one folder per model, self-contained:
            <model>.py, <model>.tsimcfg     model script and setupThermal file
            <gds>, <gds>_thermalmap.json    copy of the model's layout and its thermal map
            <stackup>.xml                   copy of the stackup
            <model>_temperatures.csv        temperature per heat source (setupEM.thermal_results)
            elmer_model/<model>_data/       mesh, Elmer input and results

A model folder names its files without a path, so it works wherever it is: gds2palace, ElmerSolver and
setupEM.thermal_results take paths from the current directory (run_models.py changes into the model folder), the
gds2palace MCP runs a script in its own folder, and setupThermal finds files next to the .tsimcfg it opens.

Only os, json and shutil are needed at import time; the gds2palace and setupEM imports are inside the functions.
"""
import json
import os
import shutil

LAYOUT = "layout"
MODELS = "models"


def layout_dir(testcase_dir):
    """<testcase>/layout, created if missing."""
    path = os.path.join(testcase_dir, LAYOUT)
    os.makedirs(path, exist_ok=True)
    return path


def model_dir(testcase_dir, device, model):
    """<testcase>/models/<device>/<model>"""
    return os.path.join(testcase_dir, MODELS, device, model)


def temperatures_csv(testcase_dir, device, model):
    return os.path.join(model_dir(testcase_dir, device, model), model + "_temperatures.csv")


def result_vtu(testcase_dir, device, model):
    return os.path.join(model_dir(testcase_dir, device, model), "elmer_model", model + "_data",
                        "thermal_results_t0001.vtu")


def thermal_objects(rows):
    """gds2palace thermal objects from the "thermal" rows of a .tsimcfg (heat sources and constant temperatures)."""
    from gds2palace import simulation_setup
    objects = simulation_setup.all_thermal_objects()
    for r in rows:
        if r["type"] == "source":
            objects.add_heatsource(simulation_setup.heatsource(
                power=r["power"], source_layernum=r["source_layernum"], target_layername=r["target_layername"]))
        else:
            objects.add_consttemp(simulation_setup.constanttemp(
                temp=r["temp"], source_layernum=r["source_layernum"], target_layername=r["target_layername"]))
    return objects


def write_model(testcase_dir, device, model, config, values, gds, stackup):
    """Write the folder of one model: copies of gds (with its _thermalmap.json, if there is one) and stackup, the model
    script <model>.py (setupThermal's own script writer) and <model>.tsimcfg. config is the .tsimcfg of the thermal
    export (its "thermal" rows are used as they are), values the model's saved_values; GdsFile, SubstrateFile, sim_path
    and model_basename are set here. Returns the folder."""
    from setupEM.script_writer import thermal_script_text
    folder = model_dir(testcase_dir, device, model)
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(gds, os.path.join(folder, os.path.basename(gds)))
    thermal_map = os.path.splitext(gds)[0] + "_thermalmap.json"
    if os.path.isfile(thermal_map):
        shutil.copyfile(thermal_map, os.path.join(folder, os.path.basename(thermal_map)))
    shutil.copyfile(stackup, os.path.join(folder, os.path.basename(stackup)))

    values = dict(values)
    values["GdsFile"] = os.path.basename(gds)
    values["SubstrateFile"] = os.path.basename(stackup)
    script_values = {k: v for k, v in values.items() if k not in ("sim_path", "model_basename")}
    values["sim_path"] = ""             # setupThermal: the folder of the GDS file, i.e. this folder
    values["model_basename"] = model
    script = thermal_script_text(script_values, thermal_objects(config["thermal"]), for_export=True)
    with open(os.path.join(folder, model + ".py"), "w", encoding="utf-8") as f:
        f.write(script)
    with open(os.path.join(folder, model + ".tsimcfg"), "w", encoding="utf-8") as f:
        json.dump(dict(config, saved_values=values), f, indent=4)
    return folder
