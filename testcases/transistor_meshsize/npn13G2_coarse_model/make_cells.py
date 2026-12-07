# KLayout batch script: the npn13G2 layouts of this test case (IHP SG13G2 PDK, library SG13_dev), in layout/:
#   npn13G2_Nx<N>.gds   one transistor, Nx = 1, 2, 4, 6, 8, 9, 10 (calibration)
#   row6.gds            six Nx = 1 in a row at 11 um pitch, as in an LO core (validation)
#   pair.gds            two Nx = 10 end to end at 22.45 um pitch (heat bars 5.6 um apart), as in a 180 GHz PA
#   npn13G2L_le2.5_Nx<N>.gds   npn13G2L, emitter 0.07 x 2.5 um, Nx = 1, 2, 4      checks of the R_corr formula on
#   npn13G2V_le5_Nx<N>.gds     npn13G2V, emitter 0.12 x 5 um, Nx = 1, 2, 4, 8     devices it was not fitted to
#                              (npn13G2's emitter is fixed at 0.07 x 0.9 um)
# Run in this folder:  klayout_app -zz -nc -rx -r make_cells.py   (KLayout from the PATH, or its full path)
# Needs the klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root.
import os
import sys

import pya

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py
import tools_env  # noqa: E402
import testcase_tools  # noqa: E402

LAYOUT = testcase_tools.layout_dir(HERE)
tools_env.use_klayout_em_export_pdk_loader()
from pdk_env import load_pdk  # noqa: E402

NX_LIST = (1, 2, 4, 6, 8, 9, 10)
CLUSTERS = {"row6": (1, [11.0 * i for i in range(6)]),     # name: (Nx, x positions of the instances in um)
            "pair": (10, [0.0, 22.45])}
CHECK_CELLS = {"npn13G2L_le2.5": ("npn13G2L", "2.5u", (1, 2, 4)),       # prefix: (pcell, emitter length, Nx)
               "npn13G2V_le5": ("npn13G2V", "5.0u", (1, 2, 4, 8))}

lib = load_pdk("sg13g2")


def write(name, nx, xs, pcell="npn13G2", params=None):
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(name)
    ci = ly.add_pcell_variant(lib, lib.layout().pcell_declaration(pcell).id(), dict(params or {}, Nx=nx))
    for x in xs:
        top.insert(pya.DCellInstArray(ci, pya.DTrans(x, 0.0)))
    path = os.path.join(LAYOUT, name + ".gds")
    ly.write(path)
    b = top.dbbox()
    print(f"{name}: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")


for nx in NX_LIST:
    write(f"npn13G2_Nx{nx}", nx, [0.0])
for name, (nx, xs) in CLUSTERS.items():
    write(name, nx, xs)
for prefix, (pcell, le, nxs) in CHECK_CELLS.items():
    for nx in nxs:
        write(f"{prefix}_Nx{nx}", nx, [0.0], pcell, {"le": le})
