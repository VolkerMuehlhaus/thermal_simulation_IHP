# KLayout batch script: npn13G2 pcells (IHP SG13G2 PDK) with the emitter size of the SG13S test structures in
# Korndoerfer et al., SiRF 2018: five emitter fingers, drawn emitter 0.12 x 0.48 um and 0.12 x 0.84 um.
# Run:  IHP_PDK_ROOT='D:\github\IHP-Open-PDK' D:/KLayout/klayout_app.exe -zz -nc -rx -r make_cells.py
import os
import sys

import pya

sys.path.insert(0, "D:/github-claude/klayout_em_export/tests")
from pdk_env import load_pdk  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEVICES = {"MFT1": "0.48u", "MFT2": "0.84u"}     # name: emitter length; width 0.12 um, Nx = 5

lib = load_pdk("sg13g2")
pcell_id = lib.layout().pcell_declaration("npn13G2").id()
for name, le in DEVICES.items():
    ly = pya.Layout()
    ly.dbu = 0.001
    ly.technology_name = "sg13g2"
    top = ly.create_cell(name)
    ci = ly.add_pcell_variant(lib, pcell_id, {"Nx": 5, "le": le, "we": "0.12u"})
    top.insert(pya.CellInstArray(ci, pya.Trans()))
    path = os.path.join(HERE, f"{name}.gds")
    ly.write(path)
    print(f"{name}: {path}  bbox {top.dbbox()}")
    for layer, label in ((33, "EmWind"), (51, "HeatTrans")):
        li = ly.find_layer(layer, 0)
        if li is None:
            print(f"  {label}: none")
            continue
        boxes = [p.bbox() for p in pya.Region(top.begin_shapes_rec(li)).merged().each()]
        print(f"  {label} ({layer}/0): {len(boxes)} shapes, " + ", ".join(
            f"{b.width() * ly.dbu:.3f} x {b.height() * ly.dbu:.3f} at x={b.center().x * ly.dbu:.3f}" for b in boxes))
