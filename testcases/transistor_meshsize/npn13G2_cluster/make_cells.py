# KLayout batch script: three npn13G2 pcells (IHP SG13G2 PDK, library SG13_dev) in a row, Nx = 1, 4, 10, with a gap
# of 10 um or 30 um between their outlines; one cell per gap, in layout/cluster_g<gap>.gds.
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

NX_ROW = (1, 4, 10)       # left to right
GAPS = (10.0, 30.0)       # um between the outlines of neighbouring transistors

lib = load_pdk("sg13g2")
pcell_id = lib.layout().pcell_declaration("npn13G2").id()

for gap in GAPS:
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(f"cluster_g{gap:g}")
    x = 0.0                               # left edge of the next transistor's outline, um
    for nx in NX_ROW:
        ci = ly.add_pcell_variant(lib, pcell_id, {"Nx": nx})
        box = ly.cell(ci).dbbox()
        dx = round(x - box.left, 3)
        top.insert(pya.DCellInstArray(ci, pya.DTrans(dx, 0.0)))
        print(f"  Nx={nx}: x {box.left + dx:.3f} .. {box.right + dx:.3f} um")
        x = box.right + dx + gap
    path = os.path.join(LAYOUT, f"cluster_g{gap:g}.gds")
    ly.write(path)
    b = top.dbbox()
    print(f"gap {gap:g} um: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")
