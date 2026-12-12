"""Figures of the 180 GHz PA test case (img/), from the layout and the results of models/pa180/pa180_coarse_h2.

  img/pa180_stack.png         sketch of one stage at DC: the four levels in series from ground to VCC, with the
                              values of dc/stack_dc.cir and dc/stack_dc.log
  img/pa180_layout.png        the thermal export (layout/thermal_pa180.gds), the pairs of npn13G2 numbered 1 to 12
                              (from left to right); pairs.csv: the device temperature rise of each pair's transistors
  img/pa180_temperature.png   the temperature in the plane of the hottest point, seen from above (setupEM's field
                              viewer), with a note: the colours are the coarse model's temperatures, the transistors'
                              device temperatures are higher
  img/pa180_section.png       a vertical cut through the hottest point, along x
  img/pa180_detail_layout.png        the layout around the hottest pair of npn13G2 (DETAIL um wide)
  img/pa180_detail_temperature.png   the temperature there, at the transistors' level, with each transistor's
                                     footprint and device temperature

Run with the palace venv after build_model.py and run_models.py:  python make_figures.py
The two temperature views need the result field (elmer_model/pa180_coarse_h2_data/thermal_results_t0001.vtu),
which is not in git: run the model, or unpack the full run of the release (python get_full_run.py). Without it only
the layout figures are made.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

CELL = "FMD_QNC_Stacked_180GHz_PA"
MODEL = "pa180_coarse_h2"
MODEL_DIR = os.path.join(HERE, "models", "pa180", MODEL)
EXPORT = os.path.join(HERE, "layout", "thermal_pa180.gds")
MAP = os.path.join(MODEL_DIR, "thermal_pa180_filled_thermalmap.json")
TEMPERATURES = os.path.join(MODEL_DIR, MODEL + "_temperatures.csv")
VTU = os.path.join(MODEL_DIR, "elmer_model", MODEL + "_data", "thermal_results_t0001.vtu")
IMG = os.path.join(HERE, "img")
PAIR_DISTANCE = 50.0         # um: npn13G2 whose centres are closer than this are one pair (one level of a stage)
DETAIL = 90.0                # um: width and height of the detail views around the hottest pair
BELOW_HOTTEST = 0.1          # um: the detail view cuts this far below the hottest node, inside the footprints


def transistor_pairs():
    """[(x, y, [dT_device_mean_K, ...])] per pair of npn13G2, at the pair's centre, from left to right."""
    with open(MAP, encoding="utf-8") as f:
        boxes = {s["device"]: s["bbox_um"] for s in json.load(f)["sources"] if s["pcell"] == "npn13G2"}
    rises = {r["device"]: r["dT_device_mean_K"] for r in testcase_tools.read_temperatures(TEMPERATURES)
             if r["device"] in boxes}
    centres = {d: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for d, b in boxes.items()}
    pairs = []
    for device, (x, y) in sorted(centres.items(), key=lambda item: item[1]):
        for pair in pairs:
            px, py = pair[0][0], pair[0][1]
            if abs(px - x) < PAIR_DISTANCE and abs(py - y) < PAIR_DISTANCE:
                pair.append((x, y, rises[device]))
                break
        else:
            pairs.append([(x, y, rises[device])])
    pairs = [(sum(p[0] for p in pair) / len(pair), sum(p[1] for p in pair) / len(pair), [p[2] for p in pair])
             for pair in pairs]
    return sorted(pairs, key=lambda p: (round(p[0]), p[1]))


def fig_layout():
    import gdstk
    import gds_viewer
    top, = [c for c in gdstk.read_gds(EXPORT).top_level() if c.name == CELL]
    pairs = transistor_pairs()
    # gds_viewer writes a label on the side toward the layout's centre: two pairs on one line on both sides of the
    # centre would get their numbers on top of each other, so the right one's label goes 30 um up
    (x0, _), (x1, _) = top.bounding_box()
    centre = (x0 + x1) / 2
    labels = [[x, y, str(i)] for i, (x, y, _) in enumerate(pairs, 1)]
    for a in labels:
        for b in labels:
            if 0 < b[0] - a[0] < 160 and abs(b[1] - a[1]) < 30 and a[0] < centre < b[0]:
                b[1] += 30
    with open(os.path.join(HERE, "pairs.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("# npn13G2 pairs of img/pa180_layout.png: centre (um) and the device temperature rise (mean, K above the "
                "298 K backside) of its two transistors, from " + MODEL + "_temperatures.csv\n")
        f.write("pair,x_um,y_um,dT_device_mean_K_1,dT_device_mean_K_2\n")
        for i, (x, y, rises) in enumerate(pairs, 1):
            f.write(f"{i},{x:.1f},{y:.1f}," + ",".join(f"{r:.2f}" for r in sorted(rises)) + "\n")
    out = os.path.join(IMG, "pa180_layout.png")
    gds_viewer.render_screenshot(top, out, background="#ffffff", width_px=2400, labels=labels, fill_alpha=0.15)
    return out


def field_view(out, *options):
    """One picture of the temperature field with setupEM's field viewer (off-screen)."""
    subprocess.run([sys.executable, "-m", "setupEM.field_viewer", VTU, "--source", "elmer_thermal", "--field", "temp",
                    *options, "--screenshot", out], check=True)
    return out


def sources():
    """[(thermal map entry, row of the temperatures file)] of all heat sources."""
    with open(MAP, encoding="utf-8") as f:
        entries = json.load(f)["sources"]
    rows = {r["device"]: r for r in testcase_tools.read_temperatures(TEMPERATURES)}
    return [(e, rows[e["device"]]) for e in entries]


def detail_window():
    """(x1, y1, x2, y2) in um: DETAIL x DETAIL around the pair of npn13G2 with the hottest transistor."""
    x, y, _ = max(transistor_pairs(), key=lambda p: max(p[2]))
    return x - DETAIL / 2, y - DETAIL / 2, x + DETAIL / 2, y + DETAIL / 2


def note_on_picture(path, lines):
    """Write lines of text into the white band at the top of a field viewer picture."""
    from matplotlib import font_manager
    from PIL import Image, ImageDraw, ImageFont
    image = Image.open(path).convert("RGB")
    size = round(image.width / 58)
    font = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), size)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((image.width / 2, size * (1.6 + 1.5 * i)), line, fill="#191919", font=font, anchor="ma")
    image.save(path)


def temperature_note():
    npn = [r for e, r in sources() if e["pcell"] == "npn13G2"]
    span = lambda key: f"{min(r[key] for r in npn):.0f} to {max(r[key] for r in npn):.0f} K"
    return ["Colours: the temperature in the coarse model. Each transistor is one heated footprint there,",
            f"at {span('T_mean_K')} on average. The transistors themselves are hotter. Their device temperature",
            f"(footprint plus device correction) is {span('T_device_mean_K')} on average and {span('T_device_max_K')}"
            " at the hottest point."]


def fig_detail_layout():
    """The export clipped to the detail window, with the devices named."""
    import gdstk
    import gds_viewer
    x1, y1, x2, y2 = detail_window()
    top, = [c for c in gdstk.read_gds(EXPORT).top_level() if c.name == CELL]
    window = gdstk.rectangle((x1, y1), (x2, y2))
    by_layer = {}
    for polygon in top.polygons:
        (a, b), (c, d) = polygon.bounding_box()
        if a < x2 and c > x1 and b < y2 and d > y1:
            by_layer.setdefault((polygon.layer, polygon.datatype), []).append(polygon)
    cell = gdstk.Cell("detail")
    for (layer, datatype), polygons in by_layer.items():
        cell.add(*gdstk.boolean(polygons, window, "and", layer=layer, datatype=datatype))
    labels = []
    for entry, _ in sources():
        a, b, c, d = entry["bbox_um"]
        if x1 < (a + c) / 2 < x2 and y1 < (b + d) / 2 < y2:
            labels.append([(a + c) / 2, (b + d) / 2, entry["pcell"]])
    out = os.path.join(IMG, "pa180_detail_layout.png")
    gds_viewer.render_screenshot(cell, out, background="#ffffff", width_px=1600, labels=labels, fill_alpha=0.15)
    return out


def fig_detail_temperature():
    """The temperature in the detail window, in a plane through the transistors' footprints, with the footprint and
    device temperature of each transistor."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pyvista as pv
    x1, y1, x2, y2 = detail_window()
    mesh = pv.read(VTU)
    mesh.points *= 1e6                                      # Elmer's result is in m
    temperature = mesh.point_data["temperature"]
    z = float(mesh.points[int(np.argmax(temperature)), 2]) - BELOW_HOTTEST
    plane = mesh.clip_box((x1 - 5, x2 + 5, y1 - 5, y2 + 5, z - 5, z + 5), invert=False).slice(
        normal="z", origin=((x1 + x2) / 2, (y1 + y2) / 2, z)).triangulate()
    triangles = plane.faces.reshape(-1, 4)[:, 1:]
    text, text2 = "#191919", "#666666"
    plt.rcParams.update({"font.size": 10, "text.color": text, "axes.labelcolor": text, "xtick.color": text2,
                         "ytick.color": text2, "axes.edgecolor": text2})
    fig, ax = plt.subplots(figsize=(8.6, 7.2))
    colours = ax.tripcolor(plane.points[:, 0], plane.points[:, 1], triangles, plane.point_data["temperature"],
                           shading="gouraud", cmap="coolwarm", vmin=298.0, vmax=float(temperature.max()))
    for entry, row in sources():
        rect = entry.get("footprint", {}).get("rect_um") or entry["bbox_um"]
        a, b, c, d = rect
        if not (x1 < (a + c) / 2 < x2 and y1 < (b + d) / 2 < y2):
            continue
        coarse = row["method"] == "coarse"
        ax.add_patch(plt.Rectangle((a, b), c - a, d - b, fill=False, edgecolor=text, linewidth=1.2,
                                   linestyle="-" if coarse else "--"))
        if coarse:
            label = (f"{entry['pcell']}, {row['power_W'] * 1e3:.0f} mW\nfootprint (colours): {row['T_mean_K']:.1f} K\n"
                     f"device: {row['T_device_mean_K']:.1f} K mean,\n{row['T_device_max_K']:.1f} K peak")
        else:
            label = f"{entry['pcell']}, unheated\n{row['T_mean_K']:.1f} K"
        left = (a + c) / 2 < (x1 + x2) / 2 if coarse else False
        ax.annotate(label, xy=(a if left else c, (b + d) / 2), xytext=(-14 if left else 14, 0),
                    textcoords="offset points", ha="right" if left else "left", va="center", fontsize=9.5,
                    bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=text2, linewidth=0.6),
                    arrowprops=dict(arrowstyle="-", color=text, linewidth=0.8))
    ax.set_xlim(x1, x2)
    ax.set_ylim(y1, y2)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.set_title("Around the hottest transistors: the coarse model's temperature and the device temperatures",
                 loc="left", fontsize=11)
    fig.colorbar(colours, ax=ax, shrink=0.8, label="temperature in the coarse model (K)")
    fig.tight_layout()
    out = os.path.join(IMG, "pa180_detail_temperature.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def dc_values():
    """The values that dc/stack_dc.log prints (ngspice 'print'), by name."""
    values = {}
    with open(os.path.join(HERE, "dc", "stack_dc.log")) as f:
        for line in f:
            name, _, value = line.partition(" = ")
            try:
                values[name.strip()] = float(value)
            except ValueError:
                pass
    return values


def fig_stack():
    """One stage at DC as a sketch: four levels in series between ground and VCC, each level two npn13G2 in
    parallel with one rppd to its base bias. Voltages, current and power from dc/stack_dc.log."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    v = dc_values()
    vcc, bias = 6.4, (1.0, 2.6, 4.2, 5.8)                  # as in dc/stack_dc.cir
    emitter = [0.0, v["v(e2)"], v["v(e3)"], v["v(e4)"], vcc]
    current = [v["i(ve1)"], -v["i(vl1)"], -v["i(vl2)"], -v["i(vl3)"], v["i(vc4)"]]   # at each level's emitter, ..., VCC
    ink, grey, blue, orange = "#191919", "#666666", "#2370cd", "#e8590c"
    step = 2.2
    fig, ax = plt.subplots(figsize=(9.6, 8.0), dpi=150)
    wire = {"color": ink, "lw": 1.6, "solid_capstyle": "round"}
    for k in range(4):
        y = k * step + 1.1
        ax.axhspan(y - 1.0, y + 1.0, xmin=0.0, xmax=1.0, color="#f3f6fb" if k % 2 == 0 else "#ffffff", zorder=0)
        # the transistor: base bar, collector up, emitter down with its arrow
        ax.plot([-0.3, -0.3], [y - 0.42, y + 0.42], color=ink, lw=3.2, solid_capstyle="butt")
        ax.plot([-0.3, 0.0, 0.0], [y + 0.18, y + 0.55, y + 1.1], **wire)
        ax.plot([0.0, 0.0], [y - 1.1, y - 0.55], **wire)
        ax.annotate("", xy=(0.0, y - 0.55), xytext=(-0.3, y - 0.18),
                    arrowprops={"arrowstyle": "-|>", "color": ink, "lw": 1.6, "shrinkA": 0, "shrinkB": 0})
        # base: bias voltage, rppd, base
        ax.plot([-3.3, -2.5], [y, y], **wire)
        ax.plot([-1.5, -0.3], [y, y], **wire)
        ax.add_patch(Rectangle((-2.5, y - 0.16), 1.0, 0.32, fc="white", ec=ink, lw=1.6))
        ax.text(-2.0, y + 0.26, "rppd", ha="center", va="bottom", fontsize=9, color=grey)
        ax.plot([-3.3], [y], marker="o", ms=6, mfc="white", mec=ink, mew=1.6)
        ax.text(-3.5, y, f"{bias[k]:g} V", ha="right", va="center", fontsize=10)
        ax.text(0.3, y + 0.28, f"level {k + 1}", ha="left", va="center", fontsize=11, fontweight="bold")
        ax.text(0.3, y - 0.12, "2 × npn13G2 (Nx = 10), in parallel", ha="left", va="center", fontsize=9, color=grey)
        i_c = current[k + 1] / 2                           # collector current per transistor
        v_ce = emitter[k + 1] - emitter[k]
        ax.text(4.3, y + 0.28, f"V_CE {v_ce:.2f} V", ha="left", va="center", fontsize=10, color=blue)
        ax.text(4.3, y - 0.12, f"{v_ce * i_c * 1e3:.0f} mW per transistor", ha="left", va="center", fontsize=10,
                color=orange)
        if k:
            ax.plot([0.0], [y - 1.1], marker="o", ms=4, color=ink)
            ax.text(-0.2, y - 1.1, f"{emitter[k]:.1f} V", ha="right", va="center", fontsize=9, color=blue)
    top = 4 * step
    ax.plot([-0.6, 0.6], [top, top], color=ink, lw=2.4)
    ax.text(0.0, top + 0.15, f"VCC {vcc:g} V", ha="center", va="bottom", fontsize=10)
    for i, half in enumerate((0.45, 0.3, 0.15)):               # ground
        ax.plot([-half, half], [-0.14 * i, -0.14 * i], color=ink, lw=1.8)
    ax.text(0.7, -0.14, "ground", ha="left", va="center", fontsize=10)
    ax.annotate("", xy=(8.3, 0.5), xytext=(8.3, top - 0.5),
                arrowprops={"arrowstyle": "-|>", "color": grey, "lw": 1.4})
    mean = sum(current) / len(current)
    ax.text(8.5, top / 2, f"the same current through all four levels:\nabout {mean * 1e3:.1f} mA, "
            f"{mean * 500:.1f} mA per transistor", rotation=90, ha="left", va="center", fontsize=9,
            color=grey, linespacing=1.4)
    ax.set_xlim(-4.6, 9.4)
    ax.set_ylim(-0.7, top + 0.7)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("One stage of the PA at DC: four levels in series share the supply voltage", fontsize=11,
                 loc="left")
    fig.tight_layout()
    out = os.path.join(IMG, "pa180_stack.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def main():
    os.makedirs(IMG, exist_ok=True)
    print("written:", fig_stack())
    print("written:", fig_layout())
    print("written:", fig_detail_layout())
    if not os.path.isfile(VTU):
        print(f"no result field ({os.path.relpath(VTU, HERE)}): temperature views skipped")
        return
    out = field_view(os.path.join(IMG, "pa180_temperature.png"),
                     "--clip-axis", "Z", "--clip-max", "--view-axis", "Z+")
    note_on_picture(out, temperature_note())
    print("written:", out)
    print("written:", fig_detail_temperature())
    print("written:", field_view(os.path.join(IMG, "pa180_section.png"),
                                 "--clip-axis", "Y", "--clip-max", "--view-axis", "Y-"))


if __name__ == "__main__":
    main()
