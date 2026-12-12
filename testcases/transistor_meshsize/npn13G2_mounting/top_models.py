"""Part top of the mounting test case: cooling from the top through a copper pillar (used by build_models.py).

The geometry is an assumption, not a real package: a 50 um TopMetal2 pad with a 40 um square copper pillar, 40 um
high, and 298 K at the pillar's top. Three positions:
  on    the pad over the transistor and connected to its emitter: a stack of via arrays and metal from the pcell's
        emitter Metal2 up to the pad (Via2 to TopVia2)
  over  the pad over the transistor, not connected (oxide between the transistor's Metal2 and the pad)
  side  the pad 60 um beside the transistor (centre to centre, in y), not connected
Cases (boundaries): <position> with the backside not cooled (all heat leaves through the pillar, flip-chip),
on_bs with the backside at 298 K as well, and stack_bs: the stack and the pad of position on without a pillar,
backside at 298 K (the stack as wiring only).

make_layouts() adds the shapes to the committed thermal exports of ../npn13G2_coarse_model/layout and writes
layout/thermal_npn13G2_Nx<N>_<position>[_trans].gds with their _thermalmap.json.
"""
import json
import os
import shutil

import gdstk

HERE = os.path.dirname(os.path.abspath(__file__))
EXPORTS = os.path.join(HERE, "..", "npn13G2_coarse_model", "layout")
LAYOUT = os.path.join(HERE, "layout")
STACKUP = os.path.join(HERE, "SG13G2_FEM_pillar.xml")

PAD, PILLAR = 50.0, 40.0          # um, square
SIDE_OFFSET = 60.0                # um, pad centre from the transistor's centre, in y
PILLAR_LAYER, MARKER = 400, 290   # stackup layer of the pillar; marker of the fixed temperature at its top
PAD_MARKER, H_PAD = 291, 2.0     # marker of the pad: a 0 W heat source on TopMetal2, to mesh the pad at H_PAD um
OUTLINE, CORNER = 201, 2.0        # region outline of the export; um, size of the corner squares
METAL2, TOPMETAL1, TOPMETAL2 = 10, 126, 134
# The stack from the emitter's Metal2 up: (via layer, via size, via pitch, enclosure in the plate, metal above).
# Sizes and pitches as in SG13G2 layouts (Via2 to Via4 like the pcell's Via1: 0.19 um at 0.41 um pitch).
STACK = ((29, 0.19, 0.41, 0.05, 30), (49, 0.19, 0.41, 0.05, 50), (66, 0.19, 0.41, 0.05, 67),
         (125, 0.42, 0.84, 0.1, TOPMETAL1), (133, 0.9, 1.96, 0.5, TOPMETAL2))
TOPMETAL1_MIN = 2.0               # um, the TopMetal1 plate is the Metal2 rectangle grown to this width
POSITIONS = ("on", "over", "side", "stack")     # stack: as on, without the pillar
# case: (position, backside at 298 K, pillar top at 298 K)
CASES = {"on": ("on", False, True), "over": ("over", False, True), "side": ("side", False, True),
         "on_bs": ("on", True, True), "stack_bs": ("stack", True, False)}
SUFFIX = {"fine": "", "trans": "_trans"}


def rect(cell, layer, x0, y0, x1, y1):
    cell.add(gdstk.rectangle((x0, y0), (x1, y1), layer=layer))


def via_array(cell, layer, box, size, pitch, enclosure):
    """Square vias in box, centred, at least one per direction."""
    x0, y0, x1, y1 = box
    counts = [max(1, int((length - 2 * enclosure - size) / pitch + 1e-9) + 1) for length in (x1 - x0, y1 - y0)]
    starts = [(a + b) / 2 - ((n - 1) * pitch + size) / 2 for (a, b), n in zip(((x0, x1), (y0, y1)), counts)]
    for i in range(counts[0]):
        for j in range(counts[1]):
            x, y = starts[0] + i * pitch, starts[1] + j * pitch
            rect(cell, layer, x, y, x + size, y + size)


def add_pillar(cell, position):
    """Pad, pillar and the marker of its top; for position on also the stack from the emitter's Metal2."""
    boxes = [p.bounding_box() for p in cell.get_polygons() if (p.layer, p.datatype) == (METAL2, 0)]
    assert len(boxes) == 1, "one emitter Metal2 rectangle expected"
    (x0, y0), (x1, y1) = boxes[0]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if position == "side":
        cy += SIDE_OFFSET
    if position in ("on", "stack"):
        plate = (x0, y0, x1, y1)
        for via, size, pitch, enclosure, metal in STACK:
            via_array(cell, via, plate, size, pitch, enclosure)     # on the plate below
            if metal == TOPMETAL1:
                grow = max(0.0, (TOPMETAL1_MIN - (y1 - y0)) / 2)
                plate = (x0, y0 - grow, x1, y1 + grow)
                rect(cell, metal, *plate)
            elif metal != TOPMETAL2:
                rect(cell, metal, *plate)
    for layer in (TOPMETAL2, PAD_MARKER):
        rect(cell, layer, cx - PAD / 2, cy - PAD / 2, cx + PAD / 2, cy + PAD / 2)
    # gds2palace takes the model's extent from the shapes it uses. Without the backside boundary the region outline
    # (201) is not among them, so a small TopMetal2 square in each corner of the outline keeps the model at 1 mm.
    (ox0, oy0), (ox1, oy1) = [p.bounding_box() for p in cell.get_polygons() if p.layer == OUTLINE][0]
    for x in (ox0, ox1 - CORNER):
        for y in (oy0, oy1 - CORNER):
            rect(cell, TOPMETAL2, x, y, x + CORNER, y + CORNER)
    for layer in (PILLAR_LAYER, MARKER) if position != "stack" else ():
        rect(cell, layer, cx - PILLAR / 2, cy - PILLAR / 2, cx + PILLAR / 2, cy + PILLAR / 2)


def layout_gds(nx, position, variant):
    return os.path.join(LAYOUT, f"thermal_npn13G2_Nx{nx}_{position}{SUFFIX[variant]}.gds")


def make_layouts(nx_list):
    os.makedirs(LAYOUT, exist_ok=True)
    for nx in nx_list:
        for variant, suffix in SUFFIX.items():
            source = os.path.join(EXPORTS, f"thermal_npn13G2_Nx{nx}{suffix}.gds")
            for position in POSITIONS:
                lib = gdstk.read_gds(source)
                add_pillar(lib.top_level()[0], position)
                out = layout_gds(nx, position, variant)
                lib.write_gds(out)
                with open(os.path.splitext(source)[0] + "_thermalmap.json", encoding="utf-8") as f:
                    thermal_map = json.load(f)
                thermal_map["gds"] = os.path.basename(out)
                with open(os.path.splitext(out)[0] + "_thermalmap.json", "w", encoding="utf-8") as f:
                    json.dump(thermal_map, f, indent=2)
                print(f"  layout/{os.path.basename(out)}")


def build(write, nx_list=(1, 4, 10), silicon=733.87, variants=None):
    """write: build_models.write. The pillar's top at 298 K; the backside only in case on_bs."""
    import build_models
    make_layouts(nx_list)
    for nx in nx_list:
        for case, (position, backside, pillar) in CASES.items():
            def extra(config, values, backside=backside, pillar=pillar):
                sink = [r for r in config["thermal"] if r["type"] != "source"]
                assert len(sink) == 1
                top = dict(sink[0], source_layernum=MARKER, target_layername="PILLARTOP")
                # Without this the pad and the oxide under it get the coarsest mesh, and the heat's way into the
                # pad changes from mesh to mesh by more than the fine models' own steps.
                config["thermal"].insert(-1, {"source_layernum": PAD_MARKER, "target_layername": "TopMetal2",
                                              "type": "source", "power": 0.0})
                values["refined_cellsize_override"] = [[f"source_{PAD_MARKER}", H_PAD]]
                if backside:
                    sink[0]["target_layername"] = "BACKSIDEGND"
                    if pillar:
                        config["thermal"].append(top)
                else:
                    sink[0].update(top)
            for variant, h in (variants or build_models.variants()):
                write(nx, f"p{case}", variant, h, silicon, STACKUP, gds=layout_gds(nx, position, variant),
                      extra=extra)
