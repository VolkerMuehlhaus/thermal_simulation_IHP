# KLayout batch script: the resistors of this test case (IHP SG13G2 PDK, library SG13_dev), in layout/:
#   <type>_w<w>_l<l>.gds          rhigh, rppd, rsil with w x l = 0.5 x 0.5, 1 x 1, 1 x 4 and 4 x 4 um, alone
#   <type>_w<w>_l<l>_strips.gds   the same with a Metal1 strip on each terminal: 8 um wide, 50 um long, centred on the
#                                 resistor's axis, from the inner edge of the pcell's Metal1 head outwards (it covers the
#                                 head and stays off the body). The strips end in the oxide: no pads.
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

TYPES = ("rhigh", "rppd", "rsil")
SIZES = ((0.5, 0.5), (1.0, 1.0), (1.0, 4.0), (4.0, 4.0))      # w, l in um
STRIP_W, STRIP_L = 8.0, 50.0                                  # um
METAL1, POLYRES = (8, 0), (128, 0)

lib = load_pdk("sg13g2")

for pcell in TYPES:
    for w, l in SIZES:
        for strips in (False, True):
            name = f"{pcell}_w{w:g}_l{l:g}" + ("_strips" if strips else "")
            ly = pya.Layout()
            ly.dbu = 0.001
            ly.technology_name = "sg13g2"
            top = ly.create_cell(name)
            ci = ly.add_pcell_variant(lib, lib.layout().pcell_declaration(pcell).id(), {"w": f"{w:g}u", "l": f"{l:g}u"})
            top.insert(pya.DCellInstArray(ci, pya.DTrans(0.0, 0.0)))
            body = pya.Region(top.begin_shapes_rec(ly.find_layer(*POLYRES))).merged().bbox().to_dtype(ly.dbu)
            heads = sorted((b.to_dtype(ly.dbu) for b in
                            (p.bbox() for p in pya.Region(top.begin_shapes_rec(ly.find_layer(*METAL1))).merged().each())),
                           key=lambda b: b.center().y)
            assert len(heads) == 2 and heads[0].top <= body.bottom and heads[1].bottom >= body.top, (name, heads, body)
            if strips:
                xc = body.center().x
                m1 = ly.layer(*METAL1)
                top.shapes(m1).insert(pya.DBox(xc - STRIP_W / 2, heads[0].top - STRIP_L, xc + STRIP_W / 2, heads[0].top))
                top.shapes(m1).insert(pya.DBox(xc - STRIP_W / 2, heads[1].bottom, xc + STRIP_W / 2,
                                               heads[1].bottom + STRIP_L))
            path = os.path.join(LAYOUT, name + ".gds")
            ly.write(path)
            b = top.dbbox()
            print(f"{name}: body {body.width():g} x {body.height():g} um, Metal1 heads {body.bottom - heads[0].top:.3f} "
                  f"and {heads[1].bottom - body.top:.3f} um from the body, bbox {b.left:.3f},{b.bottom:.3f} .. "
                  f"{b.right:.3f},{b.top:.3f} um")
