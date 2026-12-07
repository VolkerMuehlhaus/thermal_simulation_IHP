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


def export_thermal(gds, cell, stackup, out, region_size=1000.0, box=None):
    """klayout_em_export's thermal export (headless CLI) of cell in gds over a square region of region_size um,
    centred on the cell, or over box (x1, y1, x2, y2) in um if given: heat source per device on its own layer (202,
    203, ...), region outline on 201. Writes out (.gds), its _thermalmap.json and a .tsimcfg next to it; returns the
    CLI's result (keys gds, tsimcfg, report, ...). Needs KLayout with klayout_em_export and PDK_ROOT (tools_env)."""
    import subprocess
    import sys
    import tools_env
    if box is None:
        import gdstk
        lib = gdstk.read_gds(gds)
        top = next(c for c in lib.top_level() if c.name == cell)
        (x1, y1), (x2, y2) = top.bounding_box()
        cx, cy, h = (x1 + x2) / 2, (y1 + y2) / 2, region_size / 2
        box = (cx - h, cy - h, cx + h, cy + h)
    request = {"command": "export_thermal", "gds": os.path.abspath(gds), "cell": cell,
               "stackup": os.path.abspath(stackup), "pdk": tools_env.pdk_sg13g2(),
               "box": [round(v, 3) for v in box], "out": os.path.abspath(out)}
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


# R_corr by calculation (testcases/transistor_meshsize/npn13G2_coarse_model, DETAILS.md "R_corr by calculation"):
#   R_corr = Rth_device - Rth_footprint(h)
# Rth_device: the transistor's own Rth (fine model or measurement; for npn13G2 the fit rth_npn13G2). Rth_footprint:
# the footprint rectangle alone in the coarse model, from the half-space solution times a mesh factor, fitted to the
# FEM footprints of that test case (gds2palace mesh, SG13G2_FEM_200um.xml stackup, h = 0.5-5 um).
#
# Two sets of values. The first is fitted to models with 1 mW per emitter on a 298 K backside, which holds 2-3 % from
# the silicon's k(T) (9.8 to 14 K rise); the coarse-model test case and its checks use it. The reference set
# (reference=True in the functions below) is fitted to the same models at 0.01 mW per emitter
# (testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P): it is what kirchhoff_rise and device_rise start from, for
# any power and backside temperature.
K_SILICON = 83.0                 # W/(m K), silicon at 300 K in the stackups (Si_vs_T_IHP)
FOOTPRINT_MESH = (0.964, 0.277)  # Rth_footprint = R_halfspace * (a - b * h / sqrt(W * L)); make_figures.py fits it
RTH_NPN13G2 = {"mean": (9778.0, -0.842), "peak": (10802.0, -0.838)}   # K/W * Nx^p, fine models, Nx = 1-10
FOOTPRINT_MESH_REF = (0.956, 0.272)                                        # reference: 298 K, small power
RTH_NPN13G2_REF = {"mean": (9594.0, -0.846), "peak": (10593.0, -0.842)}    # reference: 298 K, small power
T_REF = 298.0                    # K, backside of the reference models
SILICON_SHARE = 0.89             # npn13G2: R_corr follows k(T)^0.89 (298-398 K, up to 3 mW per emitter), see
#                                  kirchhoff_rise; fitted in npn13G2_Rth_vs_T_and_P


def _rect_pair_integral(a, b):
    """Integral over rectangle a and over rectangle b (x1, y1, x2, y2 in um) of 1 / |r - r'|, in um^3 (exact)."""
    import math

    def g(x, y):         # d^4 g / dx^2 dy^2 = 1 / sqrt(x^2 + y^2)
        x, y = abs(x), abs(y)
        r = math.hypot(x, y)
        if r == 0.0:
            return 0.0
        return (0.5 * x * x * y * math.asinh(y / x) if x else 0.0) + \
               (0.5 * x * y * y * math.asinh(x / y) if y else 0.0) - r ** 3 / 6

    xs = ((a[2] - b[0], 1), (a[0] - b[2], 1), (a[0] - b[0], -1), (a[2] - b[2], -1))
    ys = ((a[3] - b[1], 1), (a[1] - b[3], 1), (a[1] - b[1], -1), (a[3] - b[3], -1))
    return sum(sx * sy * g(dx, dy) for dx, sx in xs for dy, sy in ys)


def halfspace_rth(rects, k=K_SILICON):
    """Rth in K/W from the mean temperature of rectangles (x1, y1, x2, y2) in um, heated with one uniform heat flux, on
    the surface of a half-space of conductivity k in W/(m K) with an adiabatic top: <1/|r - r'|> / (2 pi k), exact.
    One rectangle W x L gives psi(L/W) / (k sqrt(W L)), psi = 0.4732 for a square (Yovanovich's spreading resistance
    of a rectangle with uniform flux)."""
    import math
    area = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)
    total = sum(_rect_pair_integral(a, b) for a in rects for b in rects)
    return total / area ** 2 / (2 * math.pi * k * 1e-6)


def footprint_rth(w, l, h, k=K_SILICON, reference=False):
    """Rth in K/W of a W x L um footprint on Activ, alone in a coarse gds2palace model with refined_cellsize h um (mean
    temperature of the footprint): the half-space value times the mesh factor FOOTPRINT_MESH (reference:
    FOOTPRINT_MESH_REF, the value at 298 K and small power)."""
    a, b = FOOTPRINT_MESH_REF if reference else FOOTPRINT_MESH
    return halfspace_rth([(0.0, 0.0, w, l)], k) * (a - b * h / (w * l) ** 0.5)


def r_corr(rth_device, w, l, h, reference=False):
    """R_corr in K/W, added to a footprint's mean temperature rise per watt in a coarse model: rth_device (the
    transistor's own Rth from its mean or peak temperature, fine model) minus footprint_rth(w, l, h). reference: the
    value at 298 K and small power, for device_rise; rth_device must then be a reference value too."""
    return rth_device - footprint_rth(w, l, h, reference=reference)


def rth_npn13G2(nx, kind="mean", reference=False):
    """Rth in K/W of an npn13G2 with nx emitters from the fine models (mean or peak temperature of the heat bars,
    converged), a power-law fit to Nx = 1-10: RTH_NPN13G2 (1 mW per emitter), or with reference RTH_NPN13G2_REF
    (298 K, small power)."""
    c, p = (RTH_NPN13G2_REF if reference else RTH_NPN13G2)[kind]
    return c * nx ** p


def device_rise(rise_footprint, t_footprint, power, r_corr_ref, table, share=SILICON_SHARE):
    """Temperature rise in K of a transistor over the backside, from a coarse model that was solved at the real power
    and backside temperature with the silicon's k(T): rise_footprint, the mean rise of its footprint in K, plus
    kirchhoff_rise of power (W) * r_corr_ref (K/W, the reference R_corr: r_corr(..., reference=True)) from the
    footprint's temperature t_footprint (K). table: the silicon's conductivity (stackup_table)."""
    return rise_footprint + kirchhoff_rise(power * r_corr_ref, t_footprint, table, T_REF, share)


def thermalmap_config(thermal_gds, t_backside):
    """The .tsimcfg content that the thermal export gives for thermal_gds, built from its _thermalmap.json: each heat
    source on its target layer at 0 W, the backside at t_backside (K) under the region outline. For models made from
    a committed thermal export, without running the export again. Returns (config, sources of the thermal map)."""
    with open(os.path.splitext(thermal_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        thermal_map = json.load(f)
    sources = thermal_map["sources"]
    config = {"application": "setupThermal", "data_format": "1.0",
              "saved_values": {"unit": 1e-6, "purpose": [0, 20], "cellname": thermal_map["cellname"],
                               "preprocess_gds": True},
              "thermal": [{"source_layernum": s["layer"], "target_layername": s["target_layer"], "type": "source",
                           "power": 0.0} for s in sources]
              + [{"source_layernum": thermal_map["outline_layer"], "target_layername": "BACKSIDEGND",
                  "type": "constanttemp", "temp": t_backside}]}
    return config, sources


def stackup_table(stackup, name):
    """(temperatures in K, values) of the table name in the <Tables> of a stackup XML, e.g. Si_vs_T_IHP."""
    import xml.etree.ElementTree as ET
    for table in ET.parse(stackup).getroot().iter("Table"):
        if table.get("Name") == name:
            points = sorted((float(p.get("Temperature")), float(p.get("Value"))) for p in table.iter("Point"))
            return [p[0] for p in points], [p[1] for p in points]
    raise RuntimeError(f"{stackup}: no table {name}")


def table_value(table, t):
    """The table (temperatures, values) at t, linear between its points and constant outside them."""
    import numpy as np
    return float(np.interp(t, table[0], table[1]))


def kirchhoff_rise(rise_ref, t_base, table, t_ref=T_REF, share=1.0):
    """Temperature rise in K above t_base of a heat source in a material whose conductivity follows table
    (temperatures, values; stackup_table), from the rise rise_ref that the same power gives at small power with
    the surroundings at t_ref (Kirchhoff transform): the rise d with
        integral of k(T) from t_base to t_base + d  =  k(t_ref) * rise_ref.
    Exact if all the heat flows through that material from a surface at t_base. With rise_ref = P * Rth: the rise
    of a device over a backside at t_base. With rise_ref = P * R_corr: the device over its footprint at t_base in
    a coarse model (testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P).
    share < 1 uses k(T)^share instead of k(T): for a device whose heat also flows through materials of constant
    conductivity (contacts, metal, oxide), so that its Rth follows the silicon less than in full. For the npn13G2:
    SILICON_SHARE, fitted in that test case."""
    import numpy as np
    target = table_value(table, t_ref) ** share * rise_ref

    def integral(d):
        t = np.linspace(t_base, t_base + d, 400)
        k = np.interp(t, table[0], table[1]) ** share
        return float(np.sum((k[1:] + k[:-1]) * np.diff(t)) / 2)

    lo, hi = 0.0, max(rise_ref, 1e-12)
    while integral(hi) < target:
        hi *= 2
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if integral(mid) < target else (lo, mid)
    return (lo + hi) / 2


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
