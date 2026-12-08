"""Build the models of the resistor check: thermal resistance of rhigh, rppd and rsil against the PDK's resistor
model, alone and with wiring, for two oxide conductivities.

Layouts (make_cells.py, in layout/): <type>_w<w>_l<l>.gds and <type>_w<w>_l<l>_strips.gds for rhigh, rppd, rsil at
w x l = 0.5 x 0.5, 1 x 1, 1 x 4 and 4 x 4 um. --export makes their thermal exports layout/thermal_<cell>.gds (needs
KLayout with the klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root): the heated body (the PDK's
HeatRes shape) on layer 202 for HEAT_RESISTOR, the unheated polysilicon heads under the contacts on HEAT_RESISTOR
(321), the region outline on 201. Without --export the script uses the committed exports and needs neither.

Variants (model name <type>_w<w>_l<l>_<variant>_<stackup>_h<h>, in models/<type>_w<w>_l<l>/):
  a    the resistor alone
  s    with the Metal1 strips (8 x 50 um on each terminal)
  t    alone, with both Metal1 heads of the pcell held at the backside temperature: the most that cooling through
       the terminals can do. Layout thermal_<cell>_term.gds: the export of the resistor alone with the two Metal1
       heads copied to layer 203.
Stackups:
  ox1  SG13G2_FEM_200um.xml: SiO2 1.0 W/(m K) everywhere, also in the 0.4 um below the polysilicon
  fox  SG13G2_FEM_200um_fox.xml: 1.4 W/(m K) in the 0.4 um of field oxide below the polysilicon (layer FOX),
       1.1 W/(m K) in the oxide above

All models: h = 0.125, 0.0625 and 0.03125 um at the heated body, 0.01 mW, 1 mm region, 750 um silicon, backside at
298 K, vias merged at 2 um with fill factor correction, as in the other test cases.

Run with the palace venv:  python build_models.py [--export]
Needs setupEM 0.22.0 or newer.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

STACKUPS = {"ox1": os.path.join(HERE, "SG13G2_FEM_200um.xml"),
            "fox": os.path.join(HERE, "SG13G2_FEM_200um_fox.xml")}
TYPES = ("rhigh", "rppd", "rsil")
SIZES = ((0.5, 0.5), (1.0, 1.0), (1.0, 4.0), (4.0, 4.0))      # w, l in um
VARIANTS = ("a", "s", "t")
H_FINE = (0.125, 0.0625, 0.03125)            # um, extrapolated from these three
H_COARSE = (2.0, 1.0, 0.5, 0.25)             # um, --coarse: how far a resistor's mesh can be coarsened (fox only)
POWER = 1e-5                                 # W: small, so that the silicon's k(T) plays no part
T_BACKSIDE = 298.0                           # K
METAL1 = 8                                   # GDS layer of Metal1
TERMINALS = 203                              # marker layer of the terminals held at T_BACKSIDE (variant t)
LAYOUT = testcase_tools.layout_dir(HERE)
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


def device_name(pcell, w, l):
    return f"{pcell}_w{w:g}_l{l:g}"


def model_name(device, variant, stackup, h):
    return f"{device}_{variant}_{stackup}_h{h:g}"


def thermal_gds(device, variant):
    return os.path.join(LAYOUT, f"thermal_{device}{ {'a': '', 's': '_strips', 't': '_term'}[variant] }.gds")


def write_terminal_layout(device):
    """thermal_<device>_term.gds: the export of the resistor alone, with its two Metal1 heads copied to TERMINALS."""
    import gdstk
    source, out = thermal_gds(device, "a"), thermal_gds(device, "t")
    lib = gdstk.read_gds(source)
    cell = lib.top_level()[0]
    heads = [p for p in cell.polygons if (p.layer, p.datatype) == (METAL1, 0)]
    if len(heads) != 2:
        raise RuntimeError(f"{source}: {len(heads)} Metal1 shapes, expected the 2 heads")
    cell.add(*(gdstk.Polygon(p.points, layer=TERMINALS) for p in heads))
    lib.write_gds(out)
    shutil.copyfile(os.path.splitext(source)[0] + "_thermalmap.json", os.path.splitext(out)[0] + "_thermalmap.json")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the models of the resistor check")
    parser.add_argument("--export", action="store_true", help="make the thermal exports again (KLayout, PDK)")
    parser.add_argument("--coarse", action="store_true",
                        help="only the models with the coarse mesh sizes H_COARSE, stackup fox")
    args = parser.parse_args()
    devices = [device_name(pcell, w, l) for pcell in TYPES for w, l in SIZES]
    stackups, sizes = (("fox",), H_COARSE) if args.coarse else (tuple(STACKUPS), H_FINE)
    if args.export:
        for device in devices:
            for cell in (device, device + "_strips"):
                result = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUPS["fox"],
                                                       os.path.join(LAYOUT, f"thermal_{cell}.gds"))
                print(result["report"])
                os.remove(result["tsimcfg"])          # replaced by the <model>.tsimcfg files
            write_terminal_layout(device)
    for device in devices:
        for variant in VARIANTS:
            gds = thermal_gds(device, variant)
            for stackup in stackups:
                for h in sizes:
                    config, _ = testcase_tools.thermalmap_config(gds, T_BACKSIDE)
                    source, = [r for r in config["thermal"] if r["type"] == "source"]
                    source["power"] = POWER
                    if variant == "t":
                        config["thermal"].append({"source_layernum": TERMINALS, "target_layername": "Metal1",
                                                  "type": "constanttemp", "temp": T_BACKSIDE})
                    values = dict(config["saved_values"])
                    values.update(SETTINGS)
                    values["refined_cellsize"] = h
                    model = model_name(device, variant, stackup, h)
                    testcase_tools.write_model(HERE, device, model, config, values, gds, STACKUPS[stackup])
                    print(f"  models/{device}/{model}")
