"""Figures of the 180 GHz PA test case (img/), from the layout and the results of models/pa180/pa180_coarse_h2.

  img/pa180_layout.png        the thermal export (layout/thermal_pa180.gds), the pairs of npn13G2 numbered 1 to 12
                              (from left to right); pairs.csv: the device temperature rise of each pair's transistors
  img/pa180_temperature.png   the temperature in the plane of the hottest point, seen from above (setupEM's field
                              viewer)
  img/pa180_section.png       a vertical cut through the hottest point, along x

Run with the palace venv after build_model.py and run_models.py:  python make_figures.py
The two temperature views need the result field (elmer_model/pa180_coarse_h2_data/thermal_results_t0001.vtu),
which is not in git: run the model, or unpack the full run of the release (python get_full_run.py). Without it only
the layout figure is made.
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


def main():
    os.makedirs(IMG, exist_ok=True)
    print("written:", fig_layout())
    if not os.path.isfile(VTU):
        print(f"no result field ({os.path.relpath(VTU, HERE)}): temperature views skipped")
        return
    print("written:", field_view(os.path.join(IMG, "pa180_temperature.png"),
                                 "--clip-axis", "Z", "--clip-max", "--view-axis", "Z+"))
    print("written:", field_view(os.path.join(IMG, "pa180_section.png"),
                                 "--clip-axis", "Y", "--clip-max", "--view-axis", "Y-"))


if __name__ == "__main__":
    main()
