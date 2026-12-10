"""Build the thermal models of the LO core of a 24 GHz radar transceiver (lo_core, nySe08/radar-chip-24ghz,
Apache-2.0): the whole block with every device as a heat source, and the same without its resistors.

Steps, each skipped when its output is there:
  1. layout/lo_core.gds, lo_core.lvsdb, lo_core_lvs.cdl: the layout, the database of its LVS run and its netlist,
     downloaded at a fixed commit and checked (SHA-256)
  2. layout/thermal_lo_all.gds: the thermal export of the whole block (klayout_em_export) with the instance names
     of the LVS database: 111 heat sources, the npn13G2 with their footprints in its _thermalmap.json.
     layout/thermal_lo_nores.gds: the same with "resistors as heat sources" switched off: 44 heat sources, no
     resistor polysilicon
  3. layout/..._filled.gds: both with the repeated openings of the ground planes filled (gds_prepare_for_EM's
     fill_ground_holes, as the gds2palace MCP's simplify_layout runs it)
  4. models/lo/<model>/: the model folders (setupThermal's script writer)

Models: lo_all, every device at its power in the running circuit (dc/lo_tran.log, see README.md); lo_nores, the
transistors at the same powers, the resistors left out. device_heat_sources = 'coarse' at 2 um. lo_all_fine
(the README's verification): lo_all with the mesh at every heated resistor that setupThermal sets, an eighth of
the resistor's width (gds2palace's device data, detailed_mesh). The layouts and
models are not in git: this script makes them again. Mesh, solve and device temperatures:
python ../../../run_models.py models/lo/*

Run with the palace venv:  python build_model.py
Needs KLayout with the klayout_em_export package (with the thermal export's resistors option) and PDK_ROOT (see
SETUP.md in the repo root), setupEM 0.22.0 or newer, gds2palace with util_thermal_devices (branch coarse-thermal
until its release), and gds2palace_mcp with gds_prepare_for_EM newer than 1.10.0.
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

CELL = "lo_core"
COMMIT = "6cfe295ac8202d5d6d94fb9a81c20bd26b2ffc8e"
RAW = f"https://github.com/nySe08/radar-chip-24ghz/raw/{COMMIT}/"
LAYOUT = os.path.join(HERE, "layout")
FILES = {     # file in layout/: (path in the repo, SHA-256)
    "lo_core.gds": ("lo_core/layout/lo_core.gds", "5e7bde4cae11f3685cd69b54a17901a70f129948b30e5112fd4671cb809beaaa"),
    "lo_core.lvsdb": ("lo_core/layout/lvs_lo_core_042642/lo_core.lvsdb",
                      "987ec2b7215b957985be1446f5acade3ac101273d0b9d23146501449b823f798"),
    "lo_core_lvs.cdl": ("lo_core/layout/lo_core_lvs.cdl",
                        "da0b9249a231a3e9eba8a093a1cb50e1aa2dbbf0bcba050efa8dcf3827295431"),
    # the designer's post-layout netlists, for the circuit runs dc/lo_post.cir and dc/lo_hyb.cir (README, verification)
    "vco_locore_post.sp": ("phased_chip/blocks/vco_locore_post.sp",
                           "ed7d6b0358046ec919009b57c2ffa1c5a5652e042ad9c0bc369c37cd0021592f"),
    "vco_locore_hyb.sp": ("phased_chip/blocks/vco_locore_hyb.sp",
                          "c034a219d62b32cdcbbe59d5792cb7843a2dcc5a1f318be927489661f0733c0b"),
}
DESIGN = os.path.join(LAYOUT, "lo_core.gds")
LVSDB = os.path.join(LAYOUT, "lo_core.lvsdb")
STACKUP = os.path.join(HERE, "SG13G2_FEM_200um.xml")      # with field oxide (../../sio2_thermalcond), 200 um wafer
POWERS = os.path.join(HERE, "dc", "lo_tran.log")          # POWER <instance> <device> <parameters> <W>

T_BACKSIDE = 298.0           # K
H = 2.0                      # um, mesh size at the heat sources
SETTINGS = {
    "unit": 1e-6,
    "preprocess_gds": True,
    "merge_polygon_size": 2.0,
    "fill_factor_correction": True,
    "margin": 0.0,                      # the block's outline is the model's edge
    "meshsize_max": 100.0,
    "variable_overrides": {"total_thickness": 200},
    "iterative": True,
    "device_heat_sources": "coarse",
    "refined_cellsize": H,
}
MODELS = {     # model: (thermal export, resistors as heat sources, finer mesh at the heated resistors)
    "lo_all": ("lo_all", True, False),
    "lo_nores": ("lo_nores", False, False),
    "lo_all_fine": ("lo_all", True, True),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def get_design():
    os.makedirs(LAYOUT, exist_ok=True)
    for name, (path, digest) in FILES.items():
        target = os.path.join(LAYOUT, name)
        if not os.path.isfile(target):
            print(f"downloading {RAW + path}")
            urllib.request.urlretrieve(RAW + path, target + ".part")
            os.replace(target + ".part", target)
        if sha256(target) != digest:
            raise SystemExit(f"{target} is not the file of commit {COMMIT[:10]} (SHA-256 differs)")


def powers():
    """{instance name in upper case (as the LVS database has it): W} from the POWER lines of dc/lo_tran.log."""
    result = {}
    with open(POWERS, encoding="utf-8") as f:
        for line in f:
            if line.startswith("POWER "):
                _, name, _, *_, value = line.split()
                result[name.upper()] = float(value)
    return result


def export(model, resistors):
    out = os.path.join(LAYOUT, f"thermal_{model}.gds")
    if os.path.isfile(out):
        return out
    import gdstk
    top = next(c for c in gdstk.read_gds(DESIGN).top_level() if c.name == CELL)
    (x1, y1), (x2, y2) = top.bounding_box()
    result = testcase_tools.export_thermal(DESIGN, CELL, STACKUP, out, box=(x1, y1, x2, y2), lvsdb=LVSDB,
                                           resistors=resistors)
    print(result["report"])
    os.remove(result["tsimcfg"])          # replaced by the model's .tsimcfg
    return out


def fill_openings(gds):
    filled = os.path.splitext(gds)[0] + "_filled.gds"
    if os.path.isfile(filled):
        return filled
    from gds2palace_mcp.complexity import simplify_layout
    result = simplify_layout(gds, STACKUP, filled, cellname=CELL, fill_ground_holes=True,
                             variable_overrides=SETTINGS["variable_overrides"])
    for line in result["log_summary"]:
        print("  " + line)
    shutil.copyfile(os.path.splitext(gds)[0] + "_thermalmap.json", os.path.splitext(filled)[0] + "_thermalmap.json")
    return filled


def resistor_mesh(gds, layers):
    """[["source_<layer>", mesh size in um], ...] for the resistors on layers, as setupThermal sets it: the
    narrowest side of the heat shape times the device data's fraction, where that is below H."""
    devices = testcase_tools._thermal_devices()
    with open(os.path.splitext(gds)[0] + "_thermalmap.json", encoding="utf-8") as f:
        tmap = json.load(f)
    sizes = devices.detailed_mesh_sizes(devices.read_device_data(tmap.get("technology")), tmap,
                                        devices.heat_shape_widths(gds, sorted(layers), CELL))
    return [[f"source_{layer}", h] for layer, h in sorted(sizes.items()) if layer in layers and h < H]


def write_model(model, gds, power, fine=False):
    config, sources = testcase_tools.thermalmap_config(gds, T_BACKSIDE)
    name = {s["layer"]: s["instance"] for s in sources}
    missing = [s["device"] for s in sources if not s["instance"] or s["instance"].upper() not in power]
    if missing:
        raise SystemExit(f"{model}: no power for {missing}")
    values = dict(config["saved_values"], **SETTINGS)          # cellname, purpose of the export + the settings
    for row in config["thermal"]:
        if row["type"] == "source":
            row["power"] = max(power[name[row["source_layernum"]].upper()], 0.0)
    if fine:
        heated = {r["source_layernum"] for r in config["thermal"] if r["type"] == "source" and r["power"] > 0}
        values["refined_cellsize_override"] = resistor_mesh(gds, heated)
        sizes = [h for _, h in values["refined_cellsize_override"]]
        print(f"  finer mesh at {len(sizes)} resistors, {min(sizes):g} to {max(sizes):g} um")
    testcase_tools.write_model(HERE, "lo", model, config, values, gds, STACKUP)
    total = sum(r["power"] for r in config["thermal"] if r["type"] == "source")
    print(f"  models/lo/{model}: {len(sources)} heat sources, {total * 1e3:.1f} mW")


if __name__ == "__main__":
    get_design()
    for model_name, (export_name, with_resistors, fine_mesh) in MODELS.items():
        write_model(model_name, fill_openings(export(export_name, with_resistors)), powers(), fine_mesh)
