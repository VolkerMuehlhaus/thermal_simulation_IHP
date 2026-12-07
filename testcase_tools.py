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


def export_thermal(gds, cell, stackup, out, region_size=1000.0):
    """klayout_em_export's thermal export (headless CLI) of cell in gds over a square region of region_size um,
    centred on the cell: heat source per device on its own layer (202, 203, ...), region outline on 201. Writes out
    (.gds), its _thermalmap.json and a .tsimcfg next to it; returns the CLI's result (keys gds, tsimcfg, report, ...).
    Needs KLayout with klayout_em_export and PDK_ROOT (tools_env)."""
    import subprocess
    import sys
    import gdstk
    import tools_env
    lib = gdstk.read_gds(gds)
    top = next(c for c in lib.top_level() if c.name == cell)
    (x1, y1), (x2, y2) = top.bounding_box()
    cx, cy, h = (x1 + x2) / 2, (y1 + y2) / 2, region_size / 2
    request = {"command": "export_thermal", "gds": os.path.abspath(gds), "cell": cell,
               "stackup": os.path.abspath(stackup), "pdk": tools_env.pdk_sg13g2(),
               "box": [round(cx - h, 3), round(cy - h, 3), round(cx + h, 3), round(cy + h, 3)],
               "out": os.path.abspath(out)}
    run = subprocess.run([sys.executable, tools_env.em_cli()], input=json.dumps(request), capture_output=True,
                         text=True)
    result = json.loads(run.stdout)
    if not result.get("ok"):
        raise RuntimeError(f"export_thermal {cell}: {result.get('error')}")
    return result


def footprint_rect(bbox, minimum):
    """bbox (x1, y1, x2, y2) grown to at least minimum in x and y, centred on it."""
    x1, y1, x2, y2 = bbox
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    w, h = max(x2 - x1, minimum), max(y2 - y1, minimum)
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def heat_bbox(gds, layer):
    """Bounding box (x1, y1, x2, y2) of the shapes on one heat-source layer of an exported GDS."""
    import gdstk
    boxes = [p.bounding_box() for p in gdstk.read_gds(gds).top_level()[0].polygons if p.layer == layer]
    if not boxes:
        raise RuntimeError(f"{gds}: no shapes on heat-source layer {layer}")
    return (min(b[0][0] for b in boxes), min(b[0][1] for b in boxes),
            max(b[1][0] for b in boxes), max(b[1][1] for b in boxes))


def replace_heat_shapes(gds_in, gds_out, rects):
    """Copy of gds_in (and its _thermalmap.json) in which the shapes on each heat-source layer are replaced by one
    rectangle: rects = {layer: (x1, y1, x2, y2)}."""
    import gdstk
    lib = gdstk.read_gds(gds_in)
    cell = lib.top_level()[0]
    for layer, rect in rects.items():
        shapes = [p for p in cell.polygons if p.layer == layer]
        if not shapes:
            raise RuntimeError(f"{gds_in}: no shapes on heat-source layer {layer}")
        cell.remove(*shapes)
        cell.add(gdstk.rectangle(rect[:2], rect[2:], layer=layer))
    lib.write_gds(gds_out)
    thermal_map = os.path.splitext(gds_in)[0] + "_thermalmap.json"
    if os.path.isfile(thermal_map):
        shutil.copyfile(thermal_map, os.path.splitext(gds_out)[0] + "_thermalmap.json")


def write_footprints(gds_in, gds_out, layers, minimum):
    """Copy of gds_in (and its _thermalmap.json) in which the shapes on each heat-source layer in layers are replaced
    by one footprint rectangle: their bounding box grown to at least minimum um in x and y (footprint_rect).
    Returns {layer: (x1, y1, x2, y2)}."""
    rects = {layer: footprint_rect(heat_bbox(gds_in, layer), minimum) for layer in layers}
    replace_heat_shapes(gds_in, gds_out, rects)
    return rects


TRANS_LAYER = (26, 0)     # SG13G2 TRANS, drawing: the npn13G2 pcell draws one rectangle per transistor


def trans_footprints(layout_gds, export_gds, layers):
    """{layer: (x1, y1, x2, y2)}: for each heat-source layer of the thermal export, the bounding box of the TRANS
    (26/0) shape of the same transistor in the original layout (the export drops 26/0; it keeps the coordinates).
    A TRANS shape belongs to a heat source if it contains the source's heat shapes."""
    import gdstk
    top = [c for c in gdstk.read_gds(layout_gds).top_level() if c.name != "$$$CONTEXT_INFO$$$"]
    trans = [p.bounding_box() for c in top for p in c.copy("flat").flatten().polygons
             if (p.layer, p.datatype) == TRANS_LAYER]
    rects = {}
    for layer in layers:
        x1, y1, x2, y2 = heat_bbox(export_gds, layer)
        hits = {(round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4)) for a, b in trans
                if a[0] <= x1 + 1e-6 and a[1] <= y1 + 1e-6 and b[0] >= x2 - 1e-6 and b[1] >= y2 - 1e-6}
        if len(hits) != 1:
            raise RuntimeError(f"{layout_gds}: {len(hits)} TRANS shapes around heat source {layer}, expected 1")
        rects[layer] = hits.pop()
    return rects


def read_temperatures(csv_path):
    """Rows of a <model>_temperatures.csv (setupEM.thermal_results) as dicts, numbers as float where possible."""
    import csv
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    for row in rows:
        for k, v in row.items():
            try:
                row[k] = float(v)
            except (TypeError, ValueError):
                pass
    return rows


def read_rth(csv_path, source=0):
    """(Rth from the mean, Rth from the peak temperature) in K/W of one heat source in a <model>_temperatures.csv
    (setupEM.thermal_results): dT / power. source: the row number among the heat sources."""
    import csv
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    row = rows[source]
    p = float(row["power_W"])
    return float(row["dT_mean_K"]) / p, float(row["dT_max_K"]) / p


def extrapolate_geometric(values):
    """Converged value from the last three values of a sequence that halves the mesh size each step: the steps form a
    geometric series."""
    a, b, c = values[-3:]
    r = (c - b) / (b - a)
    return c + (c - b) * r / (1 - r)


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
