# KLayout batch script: one npn13G2 pcell (IHP SG13G2 PDK, library SG13_dev) per GDS file in layout/, Nx = 1, 4, 8, 10.
# Run in this folder:  klayout_app -zz -nc -rx -r make_npn_cells.py   (KLayout from the PATH, or its full path)
# Needs the klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root.
# Uses klayout_em_export's PDK loader (tests/pdk_env.py), which registers the sg13g2 technology and SG13_dev.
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

lib = load_pdk("sg13g2")
pcell_id = lib.layout().pcell_declaration("npn13G2").id()

for nx in (1, 4, 8, 10):
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(f"npn13G2_Nx{nx}")
    ci = ly.add_pcell_variant(lib, pcell_id, {"Nx": nx})
    top.insert(pya.CellInstArray(ci, pya.Trans()))
    path = os.path.join(LAYOUT, f"npn13G2_Nx{nx}.gds")
    ly.write(path)
    b = top.dbbox()
    print(f"Nx={nx}: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")
