"""Build the models of the npn13G2 coarse-model method: footprint on Activ plus R_corr.

Calibration, one transistor per model (layout/npn13G2_Nx<N>.gds, Nx = 1, 2, 4, 6, 8, 9, 10), in models/Nx<N>/:
  fine   the PDK heat bars on HEAT_TRANSISTOR at h = 0.25, 0.125, 0.0625, 0.03125 um: the reference
  trans  the heat bars replaced by the transistor's TRANS rectangle (26/0) on Activ, h = 0.5, 1, 2, 5 um: the method
  fp5    the heat bars replaced by their bounding box grown to at least 5 um in x and y, on Activ, h = 0.5, 1, 2, 5 um:
         the fallback for devices without a TRANS rectangle
  bars   the PDK heat bars on HEAT_TRANSISTOR at h = 1, 2, 5 um, only for Nx = 1, 4, 8, 10: what a coarse mesh does
         without the method
  trans and fp5 are gds2palace coarse models (device_heat_sources = 'coarse', COARSE): the footprint is written into
  their layout's thermal map, and gds2palace joins the transistor's contacts and Metal1 into blocks and the vias into
  rectangles, as in a chip model. The heat shapes in their GDS are the footprint itself.
  Model name: npn13G2_Nx<N>_<variant>_h<h>.

Validation, several transistors per model, in models/<cluster>/:
  row6   six Nx = 1 in a row at 11 um pitch (as in an LO core); case "all": each 0.01 mW, case "one": only the third
  pair   two Nx = 10 end to end, heat bars 5.6 um apart (as in a 180 GHz PA); case "all": each 0.1 mW, case "one":
         only the left one
  variants fine (h = 0.0625 um), trans and fp5 (h = 2 and 5 um)
  Model name: <cluster>_<case>_<variant>_h<h>.

Many transistors (part array), in models/array30/: 30 npn13G2 with Nx = 1, 2, 4, 6, 8, 10 mixed, 6 columns at 26 um
and 5 rows at 10 um pitch (make_cells.py). Case "all": each 0.01 mW per emitter; case "mixed": each its own power,
0.25 to 2 times that (ARRAY_FACTORS, by the device's place in the map). Variants fine (h = 0.0625 um) and trans
(h = 1 and 2 um). Model name: array30_<case>_<variant>_h<h>.

Check of the R_corr formula (testcase_tools.r_corr) on devices it was not fitted to (CHECK_DEVICES), in
models/<cell>/ for each layout/<cell>.gds:
  npn13G2L, emitter 0.07 x 2.5 um, Nx = 1, 2, 4: cells npn13G2L_le2.5_Nx<N>
  npn13G2V, emitter 0.12 x 5 um, Nx = 1, 2, 4, 8: cells npn13G2V_le5_Nx<N>
  fine at the four fine mesh sizes, trans and fp5 at h = 0.5, 1, 2, 5 um. Model name: <cell>_<variant>_h<h>.

Verification on a real chip (part mpa60), in models/mpa60/: the 60 GHz MPA, a partner design that is not in the
repo; its GDS path comes from the environment variable MPA60_GDS. The whole chip (700 x 750 um), without its fill
(the thermal export leaves datatype 22 out), with its one npn13G2 Nx = 10 at 0.1 mW and three resistors at 0 W (mesh
2 um at them). fine at the four fine mesh sizes, model name mpa60_fine_h<h>: the settings of the whole chip's fine
reference (made by hand on the chip with filled openings, see DETAILS.md).
The whole-chip layouts (layout/thermal_mpa60*) and models stay out of git (.gitignore). Part mpa60 also writes a
200 um cut-out around the transistor from the export, with the heat bars (layout/mpa60_cutout.gds) and with the TRANS
footprint (layout/mpa60_cutout_trans.gds), each with its _thermalmap.json (the heat sources inside it); these are
kept. Part mpa60_cutout makes the same models from the cut-out, in models/mpa60_cutout/ (model name
mpa60_cutout_<variant>_h<h>); it needs only the committed cut-out files, not the design. It also makes the
wiring check, in models/mpa60_nowiring/: the cut-out with all its metal and vias (Metal1 to TopMetal2, MIM) replaced
by the metal of the isolated pcell (layout/thermal_npn13G2_Nx10.gds), moved onto the transistor
(layout/mpa60_nowiring.gds, _trans.gds).

The tools' route (part routes, work package 6 of setupThermal_integration_plan.md), in models/routes/: fresh thermal
exports of npn13G2_Nx4, row6 and array30 (layout/thermal_route_<cell>.gds, with the footprints in the thermal map),
modelled with gds2palace's setting device_heat_sources = 'coarse' at h = 2 um: the export's heat bars stay in the
GDS, gds2palace puts the footprint in their place. Model name: route_<cell>[_<case>]_h2. With MPA60_GDS also the
PA cut-out: a fresh whole-chip export (layout/thermal_mpa60_route.gds, not in git), cut out as in part mpa60
(layout/mpa60_cutout_route.gds), model route_mpa60_cutout_h2. And the whole chip with its ground plane openings
filled (layout/thermal_mpa60_route_filled.gds: layout/thermal_mpa60_filled.gds, made by hand, see DETAILS.md, with the
map of the route export, which has the footprint; not in git), models
route_mpa60_chip_{one,all}_h2 (not in git): the transistor alone heated, or all four heat sources (0.1 mW each).
Its three resistors stay detailed, with the mesh size setupThermal gives them (gds2palace detailed_mesh_sizes, an
eighth of their width); routes_setupthermal.py checks that setupThermal writes the same.

The thermal export drops layer 26/0; the TRANS rectangles come from the layout the export was made from
(testcase_tools.trans_footprints). A footprint goes on Activ, not on HEAT_TRANSISTOR: HEAT_TRANSISTOR is the top
40 nm of Activ, and a footprint larger than the drawn Activ would lie on the oxide (STI) next to it.
Settings as in ../../npn_vs_PDK/npn13G2_Rth_vs_Nx: 1 mm region, 750 um silicon, backside at 298 K, vias merged at 2 um
with fill factor correction. The power is 0.01 mW per emitter, not the 1 mW used there: 1 mW heats the bars by 10 to
14 K, and the silicon's k(T) then adds 2-3 % to Rth (../npn13G2_Rth_vs_T_and_P). With 0.01 mW the values belong to
the transistor alone, at 298 K.

Run with the palace venv:  python build_models.py [--part calibration validation array npn13G2L npn13G2V mpa60
                                                 mpa60_cutout routes]
Needs KLayout with the klayout_em_export package and PDK_ROOT (see SETUP.md in the repo root), and setupEM 0.22.0
or newer. make_cells.py (KLayout) makes the layouts.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py, testcase_tools.py
import testcase_tools  # noqa: E402

STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")   # copy of the gds2palace stackup, kept in this folder
LAYOUT = testcase_tools.layout_dir(HERE)

NX_LIST = (1, 2, 4, 6, 8, 9, 10)
NX_FINE = NX_LIST                            # fine models of every size
NX_BARS = (1, 4, 8, 10)
H_FINE = (0.25, 0.125, 0.0625, 0.03125)      # um, fine models, extrapolated as in npn13G2_Rth_vs_Nx
H_FOOTPRINT = (0.5, 1.0, 2.0, 5.0)           # um, trans and fp5
H_BARS = (1.0, 2.0, 5.0)                     # um, coarse heat bars
FOOTPRINTS = ("trans", "fp5")
FP_MINIMUM = 5.0                             # um, minimum size of the fp5 footprint in x and y
CLUSTERS = {"row6": {"nx": 1, "heated_one": 2}, "pair": {"nx": 10, "heated_one": 0}}   # see make_cells.py
CASES = ("all", "one")
H_CLUSTER_FINE = 0.0625
H_CLUSTER = (2.0, 5.0)
ARRAY = "array30"                            # see make_cells.py
ARRAY_CASES = ("all", "mixed")
ARRAY_FACTORS = (0.25, 1.0, 2.0, 0.5, 1.5)   # case mixed: power of the i-th source of the map, times POWER_PER_EMITTER
ARRAY_RUNS = (("fine", 0.0625), ("trans", 1.0), ("trans", 2.0))
CHECK_DEVICES = {                            # part: (cell prefix, Nx), see make_cells.py
    "npn13G2L": ("npn13G2L_le2.5", (1, 2, 4)),
    "npn13G2V": ("npn13G2V_le5", (1, 2, 4, 8)),
}
MPA60 = {"env": "MPA60_GDS", "cell": "FMD_QNC_60_ghz_mpa", "pcell": "npn13G2", "nx": 10}
H_UNHEATED = 2.0                             # um, mesh at the unheated resistors of the chip
CUTOUT = 200.0                               # um, size of layout/mpa60_cutout.gds around the transistor
CUTOUT_GDS = {"fine": os.path.join(LAYOUT, "mpa60_cutout.gds"), "trans": os.path.join(LAYOUT, "mpa60_cutout_trans.gds")}
NOWIRING_GDS = {"fine": os.path.join(LAYOUT, "mpa60_nowiring.gds"),
                "trans": os.path.join(LAYOUT, "mpa60_nowiring_trans.gds")}
WIRING = (8, 19, 10, 29, 30, 49, 50, 66, 67, 125, 126, 133, 134, 36, 129)   # Metal1 to TopMetal2, vias, MIM, Vmim
CONT = 6
TARGET = {"fine": "HEAT_TRANSISTOR", "bars": "HEAT_TRANSISTOR", "trans": "Activ", "fp5": "Activ"}
COARSE = {"device_heat_sources": "coarse"}   # trans and fp5: gds2palace's coarse model of the footprint (see above)
POWER_PER_EMITTER = 1e-5                     # W: small, so that the silicon's k(T) plays no part
T_BACKSIDE = 298.0                           # K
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


def export(cell, gds=None, name=None, box=None):
    """Thermal export of cell in gds (default layout/<cell>.gds) to layout/thermal_<name>.gds (default name: cell),
    over box or the 1 mm square; returns (export result, .tsimcfg content with the backside set)."""
    result = testcase_tools.export_thermal(gds or os.path.join(LAYOUT, cell + ".gds"), cell, STACKUP,
                                           os.path.join(LAYOUT, f"thermal_{name or cell}.gds"), box=box)
    print(result["report"])
    with open(result["tsimcfg"], encoding="utf-8") as f:
        config = json.load(f)
    os.remove(result["tsimcfg"])          # replaced by the <model>.tsimcfg files
    outline = next(r for r in config["thermal"] if r["type"] == "constanttemp")
    outline["target_layername"] = "BACKSIDEGND"
    outline["temp"] = T_BACKSIDE
    return result, config


def devices(thermal_gds):
    """Heat-source layers of an export, left to right, with their Nx: [(layer, nx), ...]."""
    with open(os.path.splitext(thermal_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    return [(s["layer"], int(s["params"]["Nx"])) for s in sorted(sources, key=lambda s: s["bbox_um"][0])]


def footprint_layouts(cell, result, layers, layout_gds=None):
    """layout/thermal_<cell>_trans.gds and _fp5.gds; returns {variant: gds}. The TRANS rectangles come from layout_gds
    (default layout/<cell>.gds)."""
    gds = {"fine": result["gds"], "bars": result["gds"]}
    rects = testcase_tools.trans_footprints(layout_gds or os.path.join(LAYOUT, cell + ".gds"), result["gds"], layers)
    gds["trans"] = os.path.join(LAYOUT, f"thermal_{cell}_trans.gds")
    testcase_tools.replace_heat_shapes(result["gds"], gds["trans"], rects)
    print("  trans: " + ", ".join(f"{r[2] - r[0]:.2f} x {r[3] - r[1]:.2f} um" for _, r in sorted(rects.items())))
    gds["fp5"] = os.path.join(LAYOUT, f"thermal_{cell}_fp5.gds")
    testcase_tools.write_footprints(result["gds"], gds["fp5"], layers, FP_MINIMUM)
    set_map_footprints(gds["trans"], layers, "TRANS")
    set_map_footprints(gds["fp5"], layers, "fp5")
    return gds


def set_map_footprints(gds, layers, how):
    """Write the footprint of each heat-source layer in layers into the _thermalmap.json of gds (a trans or fp5
    layout, whose heat shapes are the footprint): the bounding box of the layer's shapes, on Activ."""
    path = os.path.splitext(gds)[0] + "_thermalmap.json"
    with open(path, encoding="utf-8") as f:
        thermal_map = json.load(f)
    for source in thermal_map["sources"]:
        if source["layer"] in layers:
            rect = [round(v, 4) for v in testcase_tools.heat_bbox(gds, source["layer"])]
            source["footprint"] = {"rect_um": rect, "target_layer": "Activ", "from": how}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(thermal_map, f, indent=2)


def variant_settings(variant, extra=None):
    """extra (more saved_values), with COARSE for the footprint variants."""
    return dict(extra or {}, **(COARSE if variant in FOOTPRINTS else {}))


def write(device, model, config, gds, h, target, powers, extra=None):
    """One model folder; powers = {layer: W}; target: the target layer of every heat source, or {layer: target} for
    some of them (the others keep the export's). extra: more saved_values."""
    cfg = json.loads(json.dumps(config))
    for r in cfg["thermal"]:
        if r["type"] == "source":
            r["power"] = powers[r["source_layernum"]]
            if not isinstance(target, dict):
                r["target_layername"] = target
            elif r["source_layernum"] in target:
                r["target_layername"] = target[r["source_layernum"]]
    values = dict(cfg["saved_values"])
    values.update(SETTINGS)
    values.update(extra or {})
    values["refined_cellsize"] = h
    testcase_tools.write_model(HERE, device, model, cfg, values, gds, STACKUP)
    print(f"  models/{device}/{model}")


def single_runs(nx):
    """(variant, h) of the models of one transistor."""
    runs = [("fine", h) for h in H_FINE] if nx in NX_FINE else []
    runs += [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT]
    runs += [("bars", h) for h in H_BARS] if nx in NX_BARS else []
    return runs


def build_single(cell, device, runs):
    result, config = export(cell)
    (layer, nx), = devices(result["gds"])
    gds = footprint_layouts(cell, result, [layer])
    for variant, h in runs:
        write(device, f"{cell}_{variant}_h{h:g}", config, gds[variant], h, TARGET[variant],
              {layer: nx * POWER_PER_EMITTER}, variant_settings(variant))


def build_cluster(name):
    result, config = export(name)
    devs = devices(result["gds"])
    assert all(nx == CLUSTERS[name]["nx"] for _, nx in devs), devs
    gds = footprint_layouts(name, result, [layer for layer, _ in devs])
    runs = [("fine", H_CLUSTER_FINE)] + [(v, h) for v in FOOTPRINTS for h in H_CLUSTER]
    for case in CASES:
        powers = {layer: nx * POWER_PER_EMITTER if case == "all" or i == CLUSTERS[name]["heated_one"] else 0.0
                  for i, (layer, nx) in enumerate(devs)}
        for variant, h in runs:
            write(name, f"{name}_{case}_{variant}_h{h:g}", config, gds[variant], h, TARGET[variant], powers,
                  variant_settings(variant))


def array_sources(thermal_gds):
    """The heat sources of an export in the order of its map: [(layer, nx), ...]."""
    with open(os.path.splitext(thermal_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        return [(s["layer"], int(s["params"]["Nx"])) for s in json.load(f)["sources"]]


def array_powers(case, sources):
    """{layer: W} of the array in case all or mixed."""
    return {layer: nx * POWER_PER_EMITTER * (1.0 if case == "all" else ARRAY_FACTORS[i % len(ARRAY_FACTORS)])
            for i, (layer, nx) in enumerate(sources)}


def build_array():
    result, config = export(ARRAY)
    sources = array_sources(result["gds"])
    gds = footprint_layouts(ARRAY, result, [layer for layer, _ in sources])
    for case in ARRAY_CASES:
        for variant, h in ARRAY_RUNS:
            write(ARRAY, f"{ARRAY}_{case}_{variant}_h{h:g}", config, gds[variant], h, TARGET[variant],
                  array_powers(case, sources), variant_settings(variant))


def write_cutout(thermal_gds, center, size, out):
    """The shapes of thermal_gds within a size x size um square around center, clipped to it, in out (cell
    mpa60_cutout), with a _thermalmap.json of the heat sources that have shapes in it."""
    import gdstk
    cx, cy = center
    window = gdstk.rectangle((cx - size / 2, cy - size / 2), (cx + size / 2, cy + size / 2))
    (wx1, wy1), (wx2, wy2) = window.bounding_box()
    cell = gdstk.read_gds(thermal_gds).top_level()[0]
    lib = gdstk.Library(unit=1e-6, precision=1e-9)
    cut = lib.new_cell("mpa60_cutout")
    for p in cell.copy("flat").flatten().polygons:
        (a, b), (c, d) = p.bounding_box()
        if c <= wx1 or a >= wx2 or d <= wy1 or b >= wy2:
            continue
        cut.add(*gdstk.boolean(p, window, "and", layer=p.layer, datatype=p.datatype))
    lib.write_gds(out)
    with open(os.path.splitext(thermal_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        thermal_map = json.load(f)
    layers = {p.layer for p in cut.polygons}
    thermal_map["sources"] = [s for s in thermal_map["sources"] if s["layer"] in layers]
    for s in thermal_map["sources"]:
        x1, y1, x2, y2 = s["bbox_um"]
        s["cut_by_region"] = s["cut_by_region"] or not (wx1 <= x1 and x2 <= wx2 and wy1 <= y1 and y2 <= wy2)
    thermal_map.update(gds=os.path.basename(out), cellname=cut.name, lvsdb=None)
    with open(os.path.splitext(out)[0] + "_thermalmap.json", "w", encoding="utf-8") as f:
        json.dump(thermal_map, f, indent=2)
    print(f"  {out}: {len(cut.polygons)} shapes, heat sources " + ", ".join(str(s["layer"])
                                                                           for s in thermal_map["sources"]))


def mpa60_models(device, config, gds_of, sources, coarse=True):
    """The fine and (coarse=True) trans models of the MPA's npn13G2 (0.1 mW; the other heat sources at 0 W, mesh
    H_UNHEATED at them) in models/<device>/; gds_of = {variant: gds}."""
    npn, = [s for s in sources if s["pcell"] == MPA60["pcell"]]
    assert int(npn["params"]["Nx"]) == MPA60["nx"], npn["params"]
    layer = npn["layer"]
    others = [s["layer"] for s in sources if s["layer"] != layer]
    powers = {s: 0.0 for s in others}
    powers[layer] = MPA60["nx"] * POWER_PER_EMITTER
    extra = {"refined_cellsize_override": [[f"source_{s}", H_UNHEATED] for s in others]}
    set_map_footprints(gds_of["trans"], [layer], "TRANS")
    for variant, h in [("fine", h) for h in H_FINE] + [("trans", h) for h in H_FOOTPRINT if coarse]:
        write(device, f"{device}_{variant}_h{h:g}", config, gds_of[variant], h, {layer: TARGET[variant]}, powers,
              variant_settings(variant, extra))


def build_mpa60():
    """The whole chip: thermal export, its fine models in models/mpa60/ (not in git; the settings of the fine
    reference, see DETAILS.md), and the two cut-outs. The coarse model of the whole chip is part routes."""
    import gdstk
    gds = os.environ.get(MPA60["env"], "")
    if not os.path.isfile(gds):
        raise SystemExit(f"--part mpa60 needs the environment variable {MPA60['env']}: the path of "
                         "FMD_QNC_60_ghz_mpa_filled.gds (the 60 GHz MPA, not in the repo)")
    top = next(c for c in gdstk.read_gds(gds).top_level() if c.name == MPA60["cell"])
    (x1, y1), (x2, y2) = top.bounding_box()
    result, config = export(MPA60["cell"], gds, "mpa60", (x1, y1, x2, y2))
    with open(os.path.splitext(result["gds"])[0] + "_thermalmap.json", encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    npn, = [s for s in sources if s["pcell"] == MPA60["pcell"]]
    gds_of = footprint_layouts("mpa60", result, [npn["layer"]], layout_gds=gds)
    mpa60_models("mpa60", config, gds_of, sources, coarse=False)
    bx1, by1, bx2, by2 = npn["bbox_um"]
    for variant, out in CUTOUT_GDS.items():
        write_cutout(gds_of[variant], ((bx1 + bx2) / 2, (by1 + by2) / 2), CUTOUT, out)


def pcell_transform(pcell_gds, pcell_layer, cutout_gds, cutout_layer):
    """(rotation, x_reflection, dx, dy) that puts the pcell export's transistor onto the cut-out's: the heat bars'
    centres on each other, and of the 8 orientations the one whose Cont shapes match the cut-out's best."""
    import gdstk
    def load(gds, layer):
        cell = gdstk.read_gds(gds).top_level()[0]
        x1, y1, x2, y2 = testcase_tools.heat_bbox(gds, layer)
        return cell, ((x1 + x2) / 2, (y1 + y2) / 2)
    pcell, (pcx, pcy) = load(pcell_gds, pcell_layer)
    cut, (ccx, ccy) = load(cutout_gds, cutout_layer)
    cont = [p.copy().translate(-pcx, -pcy) for p in pcell.polygons if (p.layer, p.datatype) == (CONT, 0)]
    reach = max(abs(v) for p in cont for corner in p.bounding_box() for v in corner) + 1.0
    window = gdstk.rectangle((ccx - reach, ccy - reach), (ccx + reach, ccy + reach))
    target = gdstk.boolean([p for p in cut.polygons if (p.layer, p.datatype) == (CONT, 0)], window, "and")
    best = None
    for rotation in (0, 90, 180, 270):
        for reflect in (False, True):
            moved = [transformed(p, rotation, reflect, ccx, ccy) for p in cont]
            miss = sum(q.area() for q in gdstk.boolean(moved, target, "xor"))
            if best is None or miss < best[0]:
                best = (miss, (rotation, reflect, ccx - pcx, ccy - pcy), (rotation, reflect))
    area = sum(p.area() for p in cont)
    print(f"  pcell onto the cut-out: rotation {best[2][0]}, reflected {best[2][1]}, Cont mismatch "
          f"{best[0]:.3f} of {area:.3f} um2")
    return best[2][0], best[2][1], pcx, pcy, ccx, ccy


def transformed(polygon, rotation, reflect, x, y):
    """polygon (centred on the pcell's heat bars) mirrored at the x axis if reflect, rotated by rotation degrees,
    moved to (x, y)."""
    import math
    q = polygon.copy()
    if reflect:
        q.mirror((0, 0), (1, 0))
    return q.rotate(math.radians(rotation)).translate(x, y)


def write_nowiring(cutout_gds, out, pcell_gds, move):
    """cutout_gds without its WIRING layers, with those of pcell_gds (the isolated transistor's export) moved onto
    its transistor instead (move from pcell_transform); out gets a copy of the cut-out's thermal map."""
    import gdstk
    rotation, reflect, pcx, pcy, ccx, ccy = move
    cell = gdstk.read_gds(cutout_gds).top_level()[0]
    pcell = gdstk.read_gds(pcell_gds).top_level()[0]
    lib = gdstk.Library(unit=1e-6, precision=1e-9)
    new = lib.new_cell(cell.name)
    new.add(*[p.copy() for p in cell.polygons if p.layer not in WIRING])
    new.add(*[transformed(p.copy().translate(-pcx, -pcy), rotation, reflect, ccx, ccy)
              for p in pcell.polygons if p.layer in WIRING])
    lib.write_gds(out)
    with open(os.path.splitext(cutout_gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        thermal_map = json.load(f)
    thermal_map["gds"] = os.path.basename(out)
    with open(os.path.splitext(out)[0] + "_thermalmap.json", "w", encoding="utf-8") as f:
        json.dump(thermal_map, f, indent=2)
    print(f"  {out}: {len(new.polygons)} shapes")


def cutout_models(device, gds_of):
    """The fine and trans models of a cut-out (gds_of = {variant: gds}) in models/<device>/. The .tsimcfg content is
    what the thermal export gives, built here from the thermal map: each heat source on its target layer, the
    backside at T_BACKSIDE under the outline."""
    with open(os.path.splitext(gds_of["fine"])[0] + "_thermalmap.json", encoding="utf-8") as f:
        thermal_map = json.load(f)
    sources = thermal_map["sources"]
    config = {"application": "setupThermal", "data_format": "1.0",
              "saved_values": {"unit": 1e-6, "purpose": [0, 20], "cellname": thermal_map["cellname"],
                               "preprocess_gds": True},
              "thermal": [{"source_layernum": s["layer"], "target_layername": s["target_layer"], "type": "source",
                           "power": 0.0} for s in sources]
              + [{"source_layernum": thermal_map["outline_layer"], "target_layername": "BACKSIDEGND",
                  "type": "constanttemp", "temp": T_BACKSIDE}]}
    mpa60_models(device, config, gds_of, sources)


def build_mpa60_cutout():
    """The models of the 200 um cut-out (layout/mpa60_cutout*.gds), and of the cut-out without its wiring."""
    cutout_models("mpa60_cutout", CUTOUT_GDS)
    pcell_gds = os.path.join(LAYOUT, f"thermal_npn13G2_Nx{MPA60['nx']}.gds")
    def npn_layer(gds):
        with open(os.path.splitext(gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
            npn, = [s for s in json.load(f)["sources"] if s["pcell"] == MPA60["pcell"]]
        return npn["layer"]
    move = pcell_transform(pcell_gds, npn_layer(pcell_gds), CUTOUT_GDS["fine"], npn_layer(CUTOUT_GDS["fine"]))
    for variant, out in NOWIRING_GDS.items():
        write_nowiring(CUTOUT_GDS[variant], out, pcell_gds, move)
    cutout_models("mpa60_nowiring", NOWIRING_GDS)

ROUTE_H = 2.0                                # um, mesh size at the heat sources of the route models
ROUTE_SETTINGS = {"device_heat_sources": "coarse"}


def build_routes():
    """The tools' route: fresh exports with footprints, models with device_heat_sources = 'coarse' (see above)."""
    cell = "npn13G2_Nx4"
    result, config = export(cell, name=f"route_{cell}")
    (layer, nx), = devices(result["gds"])
    write("routes", f"route_{cell}_h{ROUTE_H:g}", config, result["gds"], ROUTE_H, {}, {layer: nx * POWER_PER_EMITTER},
          ROUTE_SETTINGS)
    result, config = export("row6", name="route_row6")
    devs = devices(result["gds"])
    for case in CASES:
        powers = {layer: nx * POWER_PER_EMITTER if case == "all" or i == CLUSTERS["row6"]["heated_one"] else 0.0
                  for i, (layer, nx) in enumerate(devs)}
        write("routes", f"route_row6_{case}_h{ROUTE_H:g}", config, result["gds"], ROUTE_H, {}, powers, ROUTE_SETTINGS)
    result, config = export(ARRAY, name=f"route_{ARRAY}")
    sources = array_sources(result["gds"])
    for case in ARRAY_CASES:
        write("routes", f"route_{ARRAY}_{case}_h{ROUTE_H:g}", config, result["gds"], ROUTE_H, {},
              array_powers(case, sources), ROUTE_SETTINGS)
    gds = os.environ.get(MPA60["env"], "")
    if not os.path.isfile(gds):
        print(f"  no PA cut-out: {MPA60['env']} is not set")
        return
    import gdstk
    top = next(c for c in gdstk.read_gds(gds).top_level() if c.name == MPA60["cell"])
    (x1, y1), (x2, y2) = top.bounding_box()
    result, _ = export(MPA60["cell"], gds, "mpa60_route", (x1, y1, x2, y2))
    with open(os.path.splitext(result["gds"])[0] + "_thermalmap.json", encoding="utf-8") as f:
        npn, = [s for s in json.load(f)["sources"] if s["pcell"] == MPA60["pcell"]]
    bx1, by1, bx2, by2 = npn["bbox_um"]
    cutout = os.path.join(LAYOUT, "mpa60_cutout_route.gds")
    write_cutout(result["gds"], ((bx1 + bx2) / 2, (by1 + by2) / 2), CUTOUT, cutout)
    with open(os.path.splitext(cutout)[0] + "_thermalmap.json", encoding="utf-8") as f:
        thermal_map = json.load(f)
    sources = thermal_map["sources"]
    config = {"application": "setupThermal", "data_format": "1.0",
              "saved_values": {"unit": 1e-6, "purpose": [0, 20], "cellname": thermal_map["cellname"],
                               "preprocess_gds": True},
              "thermal": [{"source_layernum": s["layer"], "target_layername": s["target_layer"], "type": "source",
                           "power": 0.0} for s in sources]
              + [{"source_layernum": thermal_map["outline_layer"], "target_layername": "BACKSIDEGND",
                  "type": "constanttemp", "temp": T_BACKSIDE}]}
    others = [s["layer"] for s in sources if s["layer"] != npn["layer"]]
    powers = {s: 0.0 for s in others}
    powers[npn["layer"]] = MPA60["nx"] * POWER_PER_EMITTER
    write("routes", f"route_mpa60_cutout_h{ROUTE_H:g}", config, cutout, ROUTE_H, {}, powers,
          dict(ROUTE_SETTINGS, refined_cellsize_override=[[f"source_{s}", H_UNHEATED] for s in others]))
    build_chip_routes()


CHIP_FILLED = os.path.join(LAYOUT, "thermal_mpa60_route_filled.gds")


def build_chip_routes():
    """The whole chip, openings filled: route_mpa60_chip_one_h2 (the transistor at 0.1 mW, the rest at 0 W) and
    route_mpa60_chip_all_h2 (all heat sources at 0.1 mW); the resistors' mesh from gds2palace's device data."""
    from gds2palace import util_thermal_devices, util_thermal_map
    if not os.path.isfile(CHIP_FILLED):
        print(f"  no whole-chip routes: {CHIP_FILLED} is missing (see DETAILS.md)")
        return
    tmap = util_thermal_map.read_thermal_map(os.path.splitext(CHIP_FILLED)[0] + "_thermalmap.json")
    sources = tmap["sources"]
    layers = [s["layer"] for s in sources]
    widths = util_thermal_devices.heat_shape_widths(CHIP_FILLED, layers, tmap["cellname"])
    sizes = util_thermal_devices.detailed_mesh_sizes(util_thermal_devices.read_device_data(tmap.get("technology")),
                                                     tmap, widths)
    npn, = [s["layer"] for s in sources if s["pcell"] == MPA60["pcell"]]
    config = {"application": "setupThermal", "data_format": "1.0",
              "saved_values": {"unit": 1e-6, "purpose": [0, 20], "cellname": tmap["cellname"],
                               "preprocess_gds": True},
              "thermal": [{"source_layernum": s["layer"], "target_layername": s["target_layer"], "type": "source",
                           "power": 0.0} for s in sources]
              + [{"source_layernum": tmap["outline_layer"], "target_layername": "BACKSIDEGND",
                  "type": "constanttemp", "temp": T_BACKSIDE}]}
    override = [[f"source_{layer}", h] for layer, h in sorted(sizes.items()) if h < ROUTE_H]
    for case in ("one", "all"):
        power = MPA60["nx"] * POWER_PER_EMITTER
        powers = {layer: power if case == "all" or layer == npn else 0.0 for layer in layers}
        write("routes", f"route_mpa60_chip_{case}_h{ROUTE_H:g}", config, CHIP_FILLED, ROUTE_H, {}, powers,
              dict(ROUTE_SETTINGS, refined_cellsize_override=override))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the npn13G2 coarse-model models")
    parts = ["calibration", "validation", "array"] + list(CHECK_DEVICES) + ["mpa60", "mpa60_cutout", "routes"]
    parser.add_argument("--part", nargs="+", choices=parts, default=[p for p in parts if p not in ("mpa60", "routes")],
                        help="default: all parts but mpa60, which needs the design (MPA60_GDS), and routes")
    args = parser.parse_args()
    if "calibration" in args.part:
        for nx in NX_LIST:
            build_single(f"npn13G2_Nx{nx}", f"Nx{nx}", single_runs(nx))
    if "validation" in args.part:
        for name in CLUSTERS:
            build_cluster(name)
    if "array" in args.part:
        build_array()
    for part, (prefix, nxs) in CHECK_DEVICES.items():
        if part in args.part:
            for nx in nxs:
                build_single(f"{prefix}_Nx{nx}", f"{prefix}_Nx{nx}",
                             [("fine", h) for h in H_FINE] + [(v, h) for v in FOOTPRINTS for h in H_FOOTPRINT])
    if "mpa60" in args.part:
        build_mpa60()
    if "mpa60_cutout" in args.part:
        build_mpa60_cutout()
    if "routes" in args.part:
        build_routes()
