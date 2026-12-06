# KLayout batch script: one npn13G2 pcell (IHP SG13G2 PDK, library SG13_dev) per GDS file, Nx = 1, 4, 10.
# Run:  IHP_PDK_ROOT='D:\github\IHP-Open-PDK' D:/KLayout/klayout_app.exe -zz -nc -rx -r make_npn_cells.py
# Uses klayout_em_export's PDK loader (tests/pdk_env.py), which registers the sg13g2 technology and SG13_dev.
import os
import sys

import pya

sys.path.insert(0, "D:/github-claude/klayout_em_export/tests")
from pdk_env import load_pdk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
lib = load_pdk("sg13g2")
pcell_id = lib.layout().pcell_declaration("npn13G2").id()

for nx in (1, 4, 8, 10):
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(f"npn13G2_Nx{nx}")
    ci = ly.add_pcell_variant(lib, pcell_id, {"Nx": nx})
    top.insert(pya.CellInstArray(ci, pya.Trans()))
    path = os.path.join(HERE, f"npn13G2_Nx{nx}.gds")
    ly.write(path)
    b = top.dbbox()
    print(f"Nx={nx}: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")
