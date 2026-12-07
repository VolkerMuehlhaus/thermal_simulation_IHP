"""Build the models of the npn13G2L / npn13G2V check against the PDK's Rth, and of the test with textbook silicon
below the EPI.

Most layouts are committed thermal exports of other test cases:
  npn13G2 (Nx = 1, 2, 4, 6, 8, 9, 10), npn13G2L (emitter 0.07 x 2.5 um, Nx = 1, 2, 4) and npn13G2V (0.12 x 5 um,
  Nx = 1, 2, 4, 8): ../../transistor_meshsize/npn13G2_coarse_model/layout
  MFT1, MFT2 (the measured SG13S devices, centre emitter heated): ../SG13S_HBT_paper_check/layout
The shorter emitters (npn13G2L with 1.0 um, npn13G2V with 1.0 and 2.5 um, Nx = 1) are layout/<cell>.gds of
make_cells.py; --export makes their thermal exports layout/thermal_<cell>.gds (needs KLayout with the
klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root). Without --export the script uses the
committed exports and needs neither.

All models are fine models (the PDK's heat bars on HEAT_TRANSISTOR) at h = 0.125, 0.0625 and 0.03125 um, with
0.01 mW per heated emitter, so that the silicon's temperature dependence stays out. 1 mm region, 750 um silicon,
backside at 298 K, vias merged at 2 um with fill factor correction, as in the other test cases.

Stackups (model name <cell>_<stackup>_h<h>, in models/<cell>/):
  ihp      SG13G2_FEM_200um.xml: IHP's fitted silicon (83 W/(m K) at 298 K) everywhere. Built for npn13G2L, npn13G2V,
           MFT1 and MFT2; the npn13G2 values are those of ../../transistor_meshsize/npn13G2_Rth_vs_T_and_P
           (part lowpower: same stackup, power and settings).
  bulk148  SG13G2_FEM_200um_bulk148.xml: the same, but 148 W/(m K) in the substrate below the 3.75 um EPI. Built for
           all devices.

Run with the palace venv:  python build_models.py [--export]
Needs setupEM 0.22.0 or newer.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

STACKUPS = {"ihp": os.path.join(HERE, "SG13G2_FEM_200um.xml"),
            "bulk148": os.path.join(HERE, "SG13G2_FEM_200um_bulk148.xml")}
COARSE = os.path.join(HERE, "..", "..", "transistor_meshsize", "npn13G2_coarse_model", "layout")
PAPER = os.path.join(HERE, "..", "SG13S_HBT_paper_check", "layout")

H_FINE = (0.125, 0.0625, 0.03125)            # um, extrapolated from these three
POWER_PER_EMITTER = 1e-5                     # W
T_BACKSIDE = 298.0                           # K
LAYOUT = testcase_tools.layout_dir(HERE)
EMITTER_LENGTH = {"npn13G2": 0.9, "npn13G2L": 2.5, "npn13G2V": 5.0, "SG13S": None}     # um, unless the cell says
SHORT = {"npn13G2L_le1_Nx1": ("npn13G2L", 1.0), "npn13G2V_le1_Nx1": ("npn13G2V", 1.0),
         "npn13G2V_le2.5_Nx1": ("npn13G2V", 2.5)}       # make_cells.py: cell: (type, emitter length in um)
# cell: (type, Nx, heated emitters, thermal export, stackups to build)
DEVICES = {}
for _nx in (1, 2, 4, 6, 8, 9, 10):
    DEVICES[f"npn13G2_Nx{_nx}"] = ("npn13G2", _nx, _nx, os.path.join(COARSE, f"thermal_npn13G2_Nx{_nx}.gds"),
                                   ("bulk148",))
for _nx in (1, 2, 4):
    DEVICES[f"npn13G2L_le2.5_Nx{_nx}"] = ("npn13G2L", _nx, _nx,
                                          os.path.join(COARSE, f"thermal_npn13G2L_le2.5_Nx{_nx}.gds"),
                                          ("ihp", "bulk148"))
for _nx in (1, 2, 4, 8):
    DEVICES[f"npn13G2V_le5_Nx{_nx}"] = ("npn13G2V", _nx, _nx,
                                        os.path.join(COARSE, f"thermal_npn13G2V_le5_Nx{_nx}.gds"),
                                        ("ihp", "bulk148"))
for _dev in ("MFT1", "MFT2"):
    DEVICES[_dev] = ("SG13S", 5, 1, os.path.join(PAPER, f"thermal_{_dev}_centre.gds"), ("ihp", "bulk148"))
for _cell in SHORT:
    DEVICES[_cell] = (SHORT[_cell][0], 1, 1, os.path.join(LAYOUT, f"thermal_{_cell}.gds"), ("ihp",))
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


def model_name(cell, stackup, h):
    return f"{cell}_{stackup}_h{h:g}"


def emitter_length(cell):
    """Emitter length in um of a cell of DEVICES (None for the SG13S devices)."""
    return SHORT[cell][1] if cell in SHORT else EMITTER_LENGTH[DEVICES[cell][0]]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Build the models of the npn13G2L / npn13G2V check")
    parser.add_argument("--export", action="store_true",
                        help="make the thermal exports of the short-emitter cells again (KLayout, PDK)")
    if parser.parse_args().export:
        for cell in SHORT:
            result = testcase_tools.export_thermal(os.path.join(LAYOUT, cell + ".gds"), cell, STACKUPS["ihp"],
                                                   os.path.join(LAYOUT, f"thermal_{cell}.gds"))
            print(result["report"])
            os.remove(result["tsimcfg"])          # replaced by the <model>.tsimcfg files
    for cell, (_, _, heated, gds, stackups) in DEVICES.items():
        for stackup in stackups:
            for h in H_FINE:
                config, _ = testcase_tools.thermalmap_config(gds, T_BACKSIDE)
                source, = [r for r in config["thermal"] if r["type"] == "source"]
                source["power"] = heated * POWER_PER_EMITTER
                values = dict(config["saved_values"])
                values.update(SETTINGS)
                values["refined_cellsize"] = h
                model = model_name(cell, stackup, h)
                testcase_tools.write_model(HERE, cell, model, config, values, gds, STACKUPS[stackup])
                print(f"  models/{cell}/{model}")
