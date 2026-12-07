"""Folder layout of a test case, shared by the build_models.py and make_figures.py scripts of all test cases.

    <testcase>/
        README.md, build_models.py, make_figures.py, make_*cells.py
        <stackup>.xml                   the test case's stackup, shared by all its models
        layout/                         pcell GDS files and the thermal exports
        img/                            figures of the README
        models/<device>/<model>/        one folder per model:
            <model>.py, <model>.tsimcfg     model script and setupThermal file
            <gds>, <gds>_thermalmap.json    copy of the model's layout and its thermal map
            <model>_temperatures.csv        temperature per heat source (setupEM.thermal_results)
            elmer_model/<model>_data/       mesh, Elmer input and results

A model names its layout without a folder and the stackup relative to the model folder (../../../<stackup>.xml), so
it works wherever the test case is. The model script takes both from the current directory (run_models.py changes
into the model folder; the gds2palace MCP runs a script in its own folder). setupThermal and
python -m setupEM.thermal_results take them from the folder of the .tsimcfg, from setupEM 0.22.0 on
(SETUPEM_MINIMUM); older versions took them from the current directory and fell back to the stackup bundled with
gds2palace.

Only os, json and shutil are needed at import time; the gds2palace and setupEM imports are inside the functions.
"""
import json
import os
import shutil

LAYOUT = "layout"
MODELS = "models"
SETUPEM_MINIMUM = (0, 22, 0)    # relative paths in a .tsimcfg from its folder (setupEM issue #75)


def _version_tuple(text):
    parts = []
    for part in str(text).split(".")[:3]:
        digits = "".join(c for c in part if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts + [0] * (3 - len(parts)))


def check_setupem():
    """The installed setupEM version; RuntimeError if it is older than SETUPEM_MINIMUM."""
    import setupEM
    version = getattr(setupEM, "__version__", "0")
    if _version_tuple(version) < SETUPEM_MINIMUM:
        minimum = ".".join(map(str, SETUPEM_MINIMUM))
        raise RuntimeError(f"setupEM {version} is too old for the test cases: they need {minimum} or newer, which "
                           f"reads the relative stackup path of a .tsimcfg from its folder. "
                           f"pip install --upgrade setupEM")
    return version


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
    """Write the folder of one model: a copy of gds (with its _thermalmap.json, if there is one), the model script
    <model>.py (setupThermal's own script writer) and <model>.tsimcfg. The stackup stays where it is (in the test case
    folder) and is named relative to the model folder. config is the .tsimcfg of the thermal export (its "thermal"
    rows are used as they are), values the model's saved_values; GdsFile, SubstrateFile, sim_path and model_basename
    are set here. Needs setupEM SETUPEM_MINIMUM or newer. Returns the folder."""
    check_setupem()
    from setupEM.script_writer import thermal_script_text
    folder = model_dir(testcase_dir, device, model)
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(gds, os.path.join(folder, os.path.basename(gds)))
    thermal_map = os.path.splitext(gds)[0] + "_thermalmap.json"
    if os.path.isfile(thermal_map):
        shutil.copyfile(thermal_map, os.path.join(folder, os.path.basename(thermal_map)))

    values = dict(values)
    values["GdsFile"] = os.path.basename(gds)
    values["SubstrateFile"] = os.path.relpath(stackup, folder).replace("\\", "/")
    script_values = {k: v for k, v in values.items() if k not in ("sim_path", "model_basename")}
    values["sim_path"] = ""             # setupThermal: the folder of the GDS file, i.e. this folder
    values["model_basename"] = model
    script = thermal_script_text(script_values, thermal_objects(config["thermal"]), for_export=True)
    with open(os.path.join(folder, model + ".py"), "w", encoding="utf-8") as f:
        f.write(script)
    with open(os.path.join(folder, model + ".tsimcfg"), "w", encoding="utf-8") as f:
        json.dump(dict(config, saved_values=values), f, indent=4)
    return folder
