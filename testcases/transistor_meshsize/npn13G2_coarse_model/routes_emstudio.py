"""The EMStudio route of work package 6: EMStudio's own Elmer thermal template, filled as EMStudio fills it.

EMStudio (IHP-GmbH/EMStudio, unmodified) writes a thermal model from scripts/elmer_thermal_model.py: it replaces
the top-level variables (gds_filename, cellname, XML_filename, merge_polygon_size, variable_overrides), writes the
settings grid as settings['...'] lines and the thermal table as add_heatsource / add_consttemp lines. That an
unmodified EMStudio keeps settings['device_heat_sources'] = 'coarse' through load, save and run was checked in work
package 0 (check 3). This script fills the template the same way, from the route models (build_models.py --part
routes), with the setting, and runs it twice: with the template's read_gds(purposelist=[0]) as it is, and with
[0, 20], the purposes the thermal export writes. Each model is meshed, solved and evaluated with gds2palace's results
command; the device temperatures are compared with the route model's (setupThermal's script).

Models in models/routes_emstudio/<route model>_p0 and _p020. Run with the palace venv, Elmer on the PATH:
    python routes_emstudio.py [route model ...]    (default: route_npn13G2_Nx4_h2 route_row6_all_h2 route_row6_one_h2)
EMSTUDIO: the EMStudio repo (default D:/github/EMStudio).
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EMSTUDIO = os.environ.get("EMSTUDIO", "D:/github/EMStudio")
TEMPLATE = os.path.join(EMSTUDIO, "scripts", "elmer_thermal_model.py")
PURPOSES = {"p0": "[0]", "p020": "[0, 20]"}


def fill_template(config, stackup, purposes):
    """The template as EMStudio fills it from the route model's .tsimcfg content."""
    values = config["saved_values"]
    with open(TEMPLATE, encoding="utf-8") as f:
        script = f.read()

    def var(name, value):
        nonlocal script
        script, n = re.subn(rf"(?m)^{name}\s*=.*$", f"{name} = {value}", script)
        assert n == 1, name

    var("gds_filename", repr(values["GdsFile"]))
    var("cellname", repr(values["cellname"]))
    var("XML_filename", repr(stackup))
    var("merge_polygon_size", repr(values["merge_polygon_size"]))
    var("variable_overrides", repr(values["variable_overrides"]))
    grid = {"margin": values["margin"], "refined_cellsize": values["refined_cellsize"],
            "meshsize_max": values["meshsize_max"]}
    for key, value in grid.items():
        script, n = re.subn(rf"(?m)^settings\['{key}'\] = .*$", f"settings['{key}'] = {value!r}", script)
        assert n == 1, key
    extra = {k: values[k] for k in ("fill_factor_correction", "iterative", "device_heat_sources",
                                    "refined_cellsize_override") if k in values}
    lines = "".join(f"settings['{k}'] = {v!r}\n" for k, v in extra.items())
    script = script.replace("settings['no_gui'] = True\n", "settings['no_gui'] = True\n" + lines, 1)
    objects = ""
    for r in config["thermal"]:
        if r["type"] == "source":
            objects += (f"thermal_objects.add_heatsource(simulation_setup.heatsource(power={r['power']!r}, "
                        f"source_layernum={r['source_layernum']}, target_layername='{r['target_layername']}'))\n")
        else:
            objects += (f"thermal_objects.add_consttemp(simulation_setup.constanttemp(temp={r['temp']!r}, "
                        f"source_layernum={r['source_layernum']}, target_layername='{r['target_layername']}'))\n")
    marker = "thermal_objects = simulation_setup.all_thermal_objects()\n"
    assert marker in script
    script = script.replace(marker, marker + objects, 1)
    assert script.count("purposelist=[0],") == 1
    return script.replace("purposelist=[0],", f"purposelist={purposes},")


def device_rows(csv_path):
    with open(csv_path, encoding="utf-8") as f:
        return {int(r["layer"]): r for r in csv.DictReader(line for line in f if not line.startswith("#"))}


def run(route):
    src = os.path.join(HERE, "models", "routes", route)
    with open(os.path.join(src, route + ".tsimcfg"), encoding="utf-8") as f:
        config = json.load(f)
    stackup = os.path.normpath(os.path.join(src, config["saved_values"]["SubstrateFile"]))
    reference = device_rows(os.path.join(src, route + "_temperatures.csv"))
    for tag, purposes in PURPOSES.items():
        model = f"{route}_{tag}"
        folder = os.path.join(HERE, "models", "routes_emstudio", model)
        os.makedirs(folder, exist_ok=True)
        for name in os.listdir(src):
            if name.endswith((".gds", "_thermalmap.json")):
                shutil.copy(os.path.join(src, name), folder)
        rel = os.path.relpath(stackup, folder).replace("\\", "/")
        with open(os.path.join(folder, model + ".py"), "w", encoding="utf-8") as f:
            f.write(fill_template(config, rel, purposes))
        log = open(os.path.join(folder, "route.log"), "w", encoding="utf-8")
        subprocess.run([sys.executable, "-u", model + ".py"], cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                       check=True)
        data = os.path.join(folder, "elmer_model", model + "_data")
        subprocess.run(["ElmerSolver", "case.sif"], cwd=data, stdout=log, stderr=subprocess.STDOUT, check=True)
        out = os.path.join(folder, model + "_temperatures.csv")
        subprocess.run([sys.executable, "-m", "gds2palace.util_thermal_devices", data, "--csv", out], stdout=log,
                       stderr=subprocess.STDOUT, check=True)
        rows = device_rows(out)
        errors = [100 * (float(rows[l]["dT_device_mean_K"]) / float(r["dT_device_mean_K"]) - 1)
                  for l, r in reference.items() if float(r["power_W"]) > 0 and r["dT_device_mean_K"]]
        coarse = sum(1 for r in rows.values() if r["method"] == "coarse")
        print(f"{model:30s} coarse {coarse}/{len(rows)}  device T mean against setupThermal's script: "
              f"{min(errors):+.3f} .. {max(errors):+.3f} %")


if __name__ == "__main__":
    for route in sys.argv[1:] or ["route_npn13G2_Nx4_h2", "route_row6_all_h2", "route_row6_one_h2"]:
        run(route)
