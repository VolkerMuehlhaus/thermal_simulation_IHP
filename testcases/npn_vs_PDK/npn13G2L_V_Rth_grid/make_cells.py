# KLayout batch script: npn13G2L and npn13G2V over the whole pcell range (IHP SG13G2 PDK, library SG13_dev), in
# layout/<pcell>_le<emitter length>_Nx<Nx>.gds:
#   npn13G2L  emitter 0.07 x 1.0, 1.5, 2.0, 2.5 um, Nx = 1 to 4    (16 cells)
#   npn13G2V  emitter 0.12 x 1.0, 1.5, ..., 5.0 um, Nx = 1 to 8    (72 cells)
# Ranges from the PDK documents: SG13G2_os_layout_rules.pdf, 6.1.1 "Pre-defined Transistor Layouts", and the SG13
# Process Specification (rev. 1.3). The pcells limit Nx the same way (RangeConstraint) and don't limit the length.
# Run in this folder:  klayout_app -zz -nc -rx -r make_cells.py   (KLayout from the PATH, or its full path)
# Needs the klayout_em_export package and PDK_ROOT, see SETUP.md in the repo root.
import os
import sys

import pya

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: tools_env.py
sys.path.insert(0, HERE)                                     # grid.py
import tools_env  # noqa: E402
import testcase_tools  # noqa: E402
import grid  # noqa: E402

LAYOUT = testcase_tools.layout_dir(HERE)
tools_env.use_klayout_em_export_pdk_loader()
from pdk_env import load_pdk  # noqa: E402

lib = load_pdk("sg13g2")

for name, (pcell, le, nx) in grid.CELLS.items():
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(name)
    ci = ly.add_pcell_variant(lib, lib.layout().pcell_declaration(pcell).id(), {"le": f"{le:.1f}u", "Nx": nx})
    top.insert(pya.DCellInstArray(ci, pya.DTrans(0.0, 0.0)))
    path = os.path.join(LAYOUT, name + ".gds")
    ly.write(path)
    b = top.dbbox()
    print(f"{name}: {path}  bbox {b.left:.3f},{b.bottom:.3f} .. {b.right:.3f},{b.top:.3f} um")
