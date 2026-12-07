# KLayout batch script: npn13G2L and npn13G2V with shorter emitters (IHP SG13G2 PDK, library SG13_dev), in layout/:
#   npn13G2L_le1_Nx1.gds     npn13G2L, emitter 0.07 x 1.0 um, Nx = 1
#   npn13G2V_le1_Nx1.gds     npn13G2V, emitter 0.12 x 1.0 um, Nx = 1
#   npn13G2V_le2.5_Nx1.gds   npn13G2V, emitter 0.12 x 2.5 um, Nx = 1
# The cells with the longest emitters (2.5 and 5 um) are those of ../../transistor_meshsize/npn13G2_coarse_model.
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

CELLS = {"npn13G2L_le1_Nx1": ("npn13G2L", "1.0u"),       # name: (pcell, emitter length)
         "npn13G2V_le1_Nx1": ("npn13G2V", "1.0u"),
         "npn13G2V_le2.5_Nx1": ("npn13G2V", "2.5u")}

lib = load_pdk("sg13g2")

for name, (pcell, le) in CELLS.items():
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(name)
    ci = ly.add_pcell_variant(lib, lib.layout().pcell_declaration(pcell).id(), {"le": le, "Nx": 1})
    top.insert(pya.DCellInstArray(ci, pya.DTrans(0.0, 0.0)))
    path = os.path.join(LAYOUT, name + ".gds")
    ly.write(path)
    b = top.dbbox()
    print(f"{name}: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")
