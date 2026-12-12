"""Figures of the LO core test case (img/) and powers.csv, from the layout, the circuit runs (dc/) and the results
of models/lo/lo_all and lo_nores.

  powers.csv                 per device: its power at DC (dc/lo_dc.log) and in the running circuit, with the LVS
                             netlist (lo_tran.log), the designer's post-layout netlist (lo_post.log) and hybrid
                             netlist (lo_hyb.log, used in the models)
  dc/lo_hyb_waves.csv       the last 0.4 ns of dc/lo_hyb_waves.txt (ngspice's output, not in git), for lo_waves.png
  img/lo_layout.png          the layout (thermal export), the device of highest power named in each cluster above 2 mW
  img/lo_probe.png           sketch: how the circuit run gets the power of one device
  img/lo_waves.png           the running circuit: VCO, divider output, supply current
  img/lo_powers.png          the devices above 1 mW, by power
  img/lo_power_map.png       where the power is: every device at its place
  img/lo_compare.png         device temperature rise of each npn13G2, with and without the resistors
  img/lo_resistors.png       temperature rise of the resistors (lo_all) against their power
  img/lo_temperature_all.png, lo_temperature_nores.png   the temperature at the transistors' level, from above,
                             with a note: the colours are the coarse model's temperatures, not the devices'
  img/lo_detail_<place>_layout.png, lo_detail_<place>_temperature.png   layout and temperature (lo_all) around the
                             hottest devices (DETAILS): the divider's output stage and the VCO's tail resistor
  img/lo_verify.png, resistors.csv   verification: the resistors above 1 mW at 2 um mesh (lo_all), with the finer
                             mesh (lo_all_fine) and from the PDK model's thermal resistance

Run with the palace venv after build_model.py and run_models.py:  python make_figures.py
The temperature views need the result fields (not in git): run the models, or python get_full_run.py.
"""
import csv
import json
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))     # repo root: testcase_tools.py
import testcase_tools  # noqa: E402

CELL = "lo_core"
IMG = os.path.join(HERE, "img")
DC = os.path.join(HERE, "dc")
EXPORT = os.path.join(HERE, "layout", "thermal_lo_all.gds")
BLUE, ORANGE, AQUA, INK, GREY = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
KIND = {"npn13G2": ("transistor (npn13G2)", BLUE), "rppd": ("resistor (rppd, rhigh)", ORANGE),
        "rhigh": ("resistor (rppd, rhigh)", ORANGE), "sg13_lv_nmos": ("nmos", AQUA), "nmos": ("nmos", AQUA)}
T_BACKSIDE = 298.0
# detail views of lo_all: place: (the instances in the middle, width and height in um, title)
DETAILS = {"divider": (("QDIV_O1", "QDIV_O2"), 90.0, "the divider's output stage, the hottest transistors"),
           "vco": (("RVCO_TAIL", "REF_1", "REF_2"), 130.0, "the VCO's tail and reference resistors, the hottest devices")}
DETAIL_POWER = 1e-3          # W: the detail views name the devices from this power on
BELOW_HOTTEST = 0.1          # um: the detail views cut this far below the hottest node of a footprint


def model_dir(model):
    return os.path.join(HERE, "models", "lo", model)


def thermal_map(model):
    with open(os.path.join(model_dir(model), f"thermal_{model}_filled_thermalmap.json"), encoding="utf-8") as f:
        return json.load(f)["sources"]


def read_powers(log):
    """{instance: (device, parameters, W)} from the POWER lines of an ngspice log."""
    result = {}
    with open(os.path.join(DC, log), encoding="utf-8") as f:
        for line in f:
            if line.startswith("POWER "):
                t = line.split()
                result[t[1]] = (t[2], " ".join(t[3:-1]), float(t[-1]))
    return result


def write_powers():
    """powers.csv; returns the powers of the models (the hybrid netlist's)."""
    dc, lvs = read_powers("lo_dc.log"), read_powers("lo_tran.log")
    post, hyb = read_powers("lo_post.log"), read_powers("lo_hyb.log")
    with open(os.path.join(HERE, "powers.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("# power per device of lo_core: at the DC operating point (dc/lo_dc.log), and averaged over 4 ns of "
                "the running circuit with the LVS netlist (dc/lo_tran.log), the designer's post-layout netlist "
                "(dc/lo_post.log) and hybrid netlist (dc/lo_hyb.log, used in the models)\n")
        f.write("instance,device,parameters,P_dc_mW,P_lvs_netlist_mW,P_post_layout_mW,P_hybrid_mW\n")
        for name, (device, par, p) in sorted(hyb.items(), key=lambda item: -item[1][2]):
            f.write(f"{name},{device},{par},{dc[name][2] * 1e3:.4f},{lvs[name][2] * 1e3:.4f},"
                    f"{post[name][2] * 1e3:.4f},{p * 1e3:.4f}\n")
    return hyb


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=GREY, labelsize=9)
    ax.grid(True, color="#e6e6e6", linewidth=0.6)
    ax.set_axisbelow(True)


def legend(ax, kinds, **kw):
    from matplotlib.patches import Patch
    seen = []
    for k in kinds:
        if KIND[k] not in seen:
            seen.append(KIND[k])
    ax.legend(handles=[Patch(color=c, label=n) for n, c in seen], frameon=False, fontsize=9, labelcolor=INK, **kw)


def fig_layout(powers):
    import gdstk
    import gds_viewer
    top, = [c for c in gdstk.read_gds(EXPORT).top_level() if c.name == CELL]
    by_name = {s["instance"].upper(): s for s in thermal_map("lo_all")}
    labels = []          # one name per cluster: a device closer than 60 um to a named one gets no label
    for name, (_, _, p) in sorted(powers.items(), key=lambda item: -item[1][2]):
        if p >= 2e-3:
            b = by_name[name.upper()]["bbox_um"]
            x, y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if all(abs(x - lx) > 60 or abs(y - ly) > 60 for lx, ly, _ in labels):
                labels.append([x, y, name])
    out = os.path.join(IMG, "lo_layout.png")
    gds_viewer.render_screenshot(top, out, background="#ffffff", width_px=2400, labels=labels, fill_alpha=0.15)
    return out


def fig_probe():
    """Sketch: a transistor and a resistor with a 0 V source in each lead."""
    fig, ax = plt.subplots(figsize=(8.4, 3.4), dpi=200)
    ax.set_xlim(0, 84)
    ax.set_ylim(0, 34)
    ax.axis("off")

    def meter(x, y, text, dx=0.0, dy=0.0):
        ax.add_patch(plt.Circle((x, y), 1.6, fc="white", ec=BLUE, lw=1.6, zorder=3))
        ax.text(x, y, "A", ha="center", va="center", fontsize=7, color=BLUE, zorder=4)
        ax.text(x + dx, y + dy, text, ha="center", va="center", fontsize=8.5, color=INK)

    def wire(*points):
        ax.plot([p[0] for p in points], [p[1] for p in points], color=INK, lw=1.3, solid_capstyle="round")

    # transistor
    ax.add_patch(plt.Rectangle((14, 11), 9, 12, fc="#f4f4f4", ec=INK, lw=1.3))
    ax.text(18.5, 17, "npn13G2", ha="center", va="center", fontsize=9, color=INK)
    wire((18.5, 23), (18.5, 31)); meter(18.5, 27, "$i_C$", dx=4)
    wire((14, 17), (3, 17)); meter(8.5, 17, "$i_B$", dy=3.4)
    wire((18.5, 11), (18.5, 3))
    ax.text(18.5, 32.3, "C", ha="center", fontsize=9, color=GREY); ax.text(1.6, 17, "B", va="center", fontsize=9, color=GREY)
    ax.text(18.5, 0.6, "E", ha="center", fontsize=9, color=GREY)
    ax.text(27, 17, "$P = i_C\\,(v_C - v_E) + i_B\\,(v_B - v_E)$", va="center", fontsize=10, color=INK)
    # resistor
    ax.add_patch(plt.Rectangle((62, 11), 6, 12, fc="#f4f4f4", ec=INK, lw=1.3))
    ax.text(65, 17, "rppd", ha="center", va="center", fontsize=9, color=INK, rotation=90)
    wire((65, 23), (65, 31)); meter(65, 27, "$i$", dx=3.4)
    wire((65, 11), (65, 3))
    ax.text(65, 32.3, "a", ha="center", fontsize=9, color=GREY); ax.text(65, 0.6, "b", ha="center", fontsize=9, color=GREY)
    ax.text(70.5, 17, "$P = i\\,(v_a - v_b)$", va="center", fontsize=10, color=INK)
    ax.text(42, 31.5, "A = a 0 V source: ngspice reports its current", ha="center", fontsize=8.5, color=BLUE)
    out = os.path.join(IMG, "lo_probe.png")
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def waves():
    """(t in ns from the start of the window, vd, vpll, icc in mA) of the last 0.4 ns; dc/lo_hyb_waves.csv is
    written from ngspice's lo_hyb_waves.txt when that is there."""
    small = os.path.join(DC, "lo_hyb_waves.csv")
    full = os.path.join(DC, "lo_hyb_waves.txt")
    if os.path.isfile(full):
        rows = [[float(v) for v in line.split()] for line in open(full) if line.strip() and not line.lstrip().startswith("time")]
        t_end = rows[-1][0]
        rows = [r for r in rows if r[0] >= t_end - 0.4e-9]
        with open(small, "w", encoding="utf-8", newline="") as f:
            f.write("# the last 0.4 ns of the transient run dc/lo_hyb.cir: VCO tank voltage vcop - vcon, divider output "
                    "across the two 50 ohm loads, supply current\n")
            f.write("t_s,v_vco_V,v_pll_V,i_cc_A\n")
            for r in rows:
                f.write(f"{r[0]:.6e},{r[1]:.5f},{r[2]:.5f},{r[3]:.6f}\n")
    with open(small, encoding="utf-8") as f:
        rows = [[float(v) for v in line.split(",")] for line in f if line[0].isdigit()]
    t0 = rows[0][0]
    return [(r[0] - t0) * 1e9 for r in rows], [r[1] for r in rows], [r[2] for r in rows], [r[3] * 1e3 for r in rows]


def fig_waves():
    t, vd, vpll, icc = waves()
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 5.6), dpi=200, sharex=True)
    for ax, y, title in ((axes[0], vd, "VCO tank, differential (V)"),
                         (axes[1], vpll, "Divider output into 2 x 50 ohm, differential (V)"),
                         (axes[2], icc, "Supply current (mA)")):
        ax.plot(t, y, color=BLUE, lw=1.6)
        ax.set_title(title, loc="left", fontsize=9.5, color=INK)
        style(ax)
    mean = sum(icc) / len(icc)
    axes[2].axhline(mean, color=GREY, lw=1.0, ls="--")
    axes[2].text(t[-1], max(icc) + 1.0, f"mean {mean:.0f} mA", va="bottom", ha="right", fontsize=8.5, color=GREY)
    axes[2].set_xlabel("time (ns)", fontsize=9, color=GREY)
    fig.tight_layout()
    out = os.path.join(IMG, "lo_waves.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def fig_powers(powers):
    rows = sorted(((n, d, p * 1e3) for n, (d, _, p) in powers.items() if p >= 1e-3), key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(7.2, 0.21 * len(rows) + 1.0), dpi=200)
    ax.barh([r[0] for r in rows], [r[2] for r in rows], color=[KIND[r[1]][1] for r in rows], height=0.72)
    style(ax)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=8, colors=INK)
    ax.set_xlabel("power in the running circuit (mW)", fontsize=9, color=GREY)
    ax.margins(y=0.01)
    legend(ax, [r[1] for r in reversed(rows)], loc="lower right")
    fig.tight_layout()
    out = os.path.join(IMG, "lo_powers.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def fig_power_map(powers):
    sources = thermal_map("lo_all")
    fig, ax = plt.subplots(figsize=(7.6, 5.9), dpi=200)
    ax.add_patch(plt.Rectangle((0, 0), 860, 640, fc="#fafafa", ec="#bbbbbb", lw=1.0, zorder=0.4))
    # TopMetal2 (GDS layer 134) of the layout, faded, to see where on the chip the devices are
    import gdstk
    top = [c for c in gdstk.read_gds(EXPORT).cells if c.name == CELL][0]
    for poly in top.get_polygons(layer=134, datatype=0):
        ax.fill(poly.points[:, 0], poly.points[:, 1], fc="#e9e2d6", ec="#d3c9b8", lw=0.5, zorder=0.5)
    upper = {n.upper(): v for n, v in powers.items()}
    for s in sorted(sources, key=lambda s: -upper[s["instance"].upper()][2]):
        b = s["bbox_um"]
        p = upper[s["instance"].upper()][2] * 1e3
        ax.scatter((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, s=max(p, 0.02) * 60, color=KIND[s["pcell"]][1], alpha=0.75,
                   edgecolors="white", linewidths=0.8)
    for p in (1, 5, 10):
        ax.scatter([], [], s=p * 60, color="#bbbbbb", label=f"{p} mW")
    size_legend = ax.legend(frameon=False, fontsize=8.5, loc="upper left", labelspacing=1.1, borderpad=0.8)
    ax.add_artist(size_legend)
    legend(ax, ["npn13G2", "rppd"], loc="upper right")
    ax.set_aspect("equal")
    ax.set_xlim(-10, 870)
    ax.set_ylim(-10, 650)
    ax.set_xlabel("x (um)", fontsize=9, color=GREY)
    ax.set_ylabel("y (um)", fontsize=9, color=GREY)
    style(ax)
    ax.grid(False)
    fig.tight_layout()
    out = os.path.join(IMG, "lo_power_map.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def temperatures(model):
    path = os.path.join(model_dir(model), model + "_temperatures.csv")
    return {r["device"]: r for r in testcase_tools.read_temperatures(path)} if os.path.isfile(path) else None


def fig_compare(powers):
    both, without = temperatures("lo_all"), temperatures("lo_nores")
    if not both or not without:
        return None
    names = {s["device"]: s["instance"] for s in thermal_map("lo_all")}
    rows = [(names[d], float(r["dT_device_mean_K"]), float(without[d]["dT_device_mean_K"]))
            for d, r in both.items() if d in without and r.get("method") == "coarse"]
    rows.sort(key=lambda r: r[1])
    with open(os.path.join(HERE, "transistors.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("# device temperature rise (mean, K above the 298 K backside) of each npn13G2: all devices heated "
                "(lo_all) and resistors left out (lo_nores)\n")
        f.write("instance,dT_all_K,dT_no_resistors_K,difference_K\n")
        for n, a, b in reversed(rows):
            f.write(f"{n},{a:.2f},{b:.2f},{b - a:.2f}\n")
    fig, ax = plt.subplots(figsize=(7.2, 0.2 * len(rows) + 1.1), dpi=200)
    y = range(len(rows))
    ax.hlines(y, [r[2] for r in rows], [r[1] for r in rows], color="#bbbbbb", lw=1.4, zorder=1)
    ax.scatter([r[1] for r in rows], y, s=30, color=BLUE, label="all devices heated", zorder=2)
    ax.scatter([r[2] for r in rows], y, s=30, color=ORANGE, label="resistors left out", zorder=2)
    ax.set_yticks(list(y))
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.5, color=INK)
    ax.set_xlabel("device temperature rise above the backside (K)", fontsize=9, color=GREY)
    style(ax)
    ax.grid(axis="y", visible=False)
    ax.margins(y=0.015)
    ax.legend(frameon=False, fontsize=9, loc="lower right", labelcolor=INK)
    fig.tight_layout()
    out = os.path.join(IMG, "lo_compare.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def fig_resistors(powers):
    both = temperatures("lo_all")
    if not both:
        return None
    upper = {n.upper(): v for n, v in powers.items()}
    rows = [(upper[s["instance"].upper()][2] * 1e3, float(both[s["device"]]["T_max_K"]) - T_BACKSIDE, s["instance"])
            for s in thermal_map("lo_all") if s["pcell"] in ("rppd", "rhigh")]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=200)
    ax.scatter([r[0] for r in rows], [r[1] for r in rows], s=34, color=ORANGE, edgecolors="white", linewidths=0.8)
    for p, dt, n in sorted(rows, key=lambda r: -r[1])[:4]:
        ax.annotate(n, (p, dt), xytext=(6, 2), textcoords="offset points", fontsize=8, color=INK)
    ax.set_xlabel("power of the resistor (mW)", fontsize=9, color=GREY)
    ax.set_ylabel("hottest point of the resistor above the backside (K)", fontsize=9, color=GREY)
    style(ax)
    fig.tight_layout()
    out = os.path.join(IMG, "lo_resistors.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


GTHA, GTHP = 6e-6, 2e-6      # W/K per um2 and per um: r3_cmc gtha, gthp of rsil, rppd, rhigh (resistors_mod.lib)


def rth_pdk(parameters):
    """K/W of the PDK's resistor model for 'w=2u l=1.03u': 1 / (gtha w l + gthp 2 (w + l)), drawn w and l, as in
    ../../resistors/Rth_vs_PDK."""
    v = {k: float(x.rstrip("u")) for k, x in (item.split("=") for item in parameters.split())}
    return 1.0 / (GTHA * v["w"] * v["l"] + GTHP * 2 * (v["w"] + v["l"]))


def fig_verify(powers):
    coarse, fine = temperatures("lo_all"), temperatures("lo_all_fine")
    if not coarse or not fine:
        return None
    upper = {n.upper(): (n, v) for n, v in powers.items()}
    rows = []
    for s in thermal_map("lo_all"):
        if s["pcell"] not in ("rppd", "rhigh"):
            continue
        name, (kind, par, p) = upper[s["instance"].upper()]
        c, f = coarse[s["device"]], fine[s["device"]]
        rows.append((name, kind, par, p, rth_pdk(par), float(c["dT_mean_K"]), float(c["dT_max_K"]),
                     float(f["dT_mean_K"]), float(f["dT_max_K"])))
    rows.sort(key=lambda r: -r[3])
    with open(os.path.join(HERE, "resistors.csv"), "w", encoding="utf-8", newline="") as f:
        f.write("# resistors of lo_core: power in the running circuit, the PDK model's thermal resistance and its "
                "temperature rise at that power, and the simulated rise above the 298 K backside (mean over the body "
                "and hottest point) at 2 um mesh (lo_all) and with w/8 at the resistor (lo_all_fine)\n")
        f.write("instance,device,parameters,P_mW,Rth_PDK_K_per_W,dT_PDK_K,dT_mean_2um_K,dT_max_2um_K,dT_mean_fine_K,"
                "dT_max_fine_K\n")
        for n, kind, par, p, rth, cm, cx, fm, fx in rows:
            f.write(f"{n},{kind},{par},{p * 1e3:.4f},{rth:.0f},{p * rth:.2f},{cm:.2f},{cx:.2f},{fm:.2f},{fx:.2f}\n")
    rows = [r for r in rows if r[3] >= 1e-3][::-1]
    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(rows) + 1.3), dpi=200)
    y = list(range(len(rows)))
    lo = [min(r[3] * r[4], r[5], r[7]) for r in rows]
    hi = [max(r[3] * r[4], r[5], r[7]) for r in rows]
    ax.hlines(y, lo, hi, color="#bbbbbb", lw=1.4, zorder=1)
    ax.scatter([r[5] for r in rows], y, s=34, color=ORANGE, label="simulated, 2 um mesh", zorder=2)
    ax.scatter([r[7] for r in rows], y, s=34, color=BLUE, label="simulated, mesh w/8 at the resistor", zorder=3)
    ax.scatter([r[3] * r[4] for r in rows], y, s=40, color=AQUA, marker="D", label="PDK model, P x Rth", zorder=2)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r[0]}  ({r[2].replace('w=', '').replace(' l=', ' x ').replace('u', '')} um)" for r in rows],
                       fontsize=8, color=INK)
    ax.set_xlabel("temperature rise of the resistor body, mean (K)", fontsize=9, color=GREY)
    style(ax)
    ax.grid(axis="y", visible=False)
    ax.margins(y=0.05)
    ax.legend(frameon=False, fontsize=9, loc="lower right", labelcolor=INK)
    fig.tight_layout()
    out = os.path.join(IMG, "lo_verify.png")
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


def result_field(model):
    return os.path.join(model_dir(model), "elmer_model", model + "_data", "thermal_results_t0001.vtu")


def note_on_picture(path, lines):
    """Write lines of text into the white band at the top of a field viewer picture."""
    from matplotlib import font_manager
    from PIL import Image, ImageDraw, ImageFont
    image = Image.open(path).convert("RGB")
    size = round(image.width / 58)
    font = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), size)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(lines):
        draw.text((image.width / 2, size * (1.6 + 1.5 * i)), line, fill=INK, font=font, anchor="ma")
    image.save(path)


def temperature_note(model):
    rows = list(temperatures(model).values())
    npn = [r for r in rows if r["pcell"] == "npn13G2"]
    span = lambda key: f"{min(r[key] for r in npn):.0f} to {max(r[key] for r in npn):.0f} K"
    lines = ["Colours: the temperature in the coarse model. Each transistor is one heated footprint there,",
             f"at {span('T_mean_K')} on average. The transistors themselves are hotter: their device temperature",
             f"(footprint plus device correction) is {span('T_device_mean_K')} on average."]
    if any(r["pcell"] in ("rppd", "rhigh") for r in rows):
        lines.append("The small bright spots are resistors, too small for this 2 µm mesh: they are hotter still.")
    return lines


def field_view(model):
    vtu = result_field(model)
    if not os.path.isfile(vtu):
        print(f"no result field of {model}: temperature view skipped")
        return None
    out = os.path.join(IMG, f"lo_temperature_{model[3:]}.png")
    subprocess.run([sys.executable, "-m", "setupEM.field_viewer", vtu, "--source", "elmer_thermal", "--field", "temp",
                    "--clip-axis", "Z", "--clip-max", "--view-axis", "Z+", "--screenshot", out], check=True)
    note_on_picture(out, temperature_note(model))
    return out


def detail_window(place, model="lo_all"):
    """(x1, y1, x2, y2) in um of the detail view: its size around the centre of its instances."""
    names, size, _ = DETAILS[place]
    boxes = [s["bbox_um"] for s in thermal_map(model) if s["instance"] in names]
    x = (min(b[0] for b in boxes) + max(b[2] for b in boxes)) / 2
    y = (min(b[1] for b in boxes) + max(b[3] for b in boxes)) / 2
    return x - size / 2, y - size / 2, x + size / 2, y + size / 2


def named_devices(place, model="lo_all"):
    """[(thermal map entry, temperatures row)] of the devices in the detail view from DETAIL_POWER on."""
    x1, y1, x2, y2 = detail_window(place, model)
    rows = temperatures(model)
    found = []
    for entry in thermal_map(model):
        a, b, c, d = entry["bbox_um"]
        row = rows[entry["device"]]
        if x1 < (a + c) / 2 < x2 and y1 < (b + d) / 2 < y2 and (row["power_W"] or 0.0) >= DETAIL_POWER:
            found.append((entry, row))
    return found


def fig_detail_layout(place):
    """The export clipped to the detail window, with the devices from DETAIL_POWER on named."""
    import gdstk
    import gds_viewer
    x1, y1, x2, y2 = detail_window(place)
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
    labels = [[(e["bbox_um"][0] + e["bbox_um"][2]) / 2, (e["bbox_um"][1] + e["bbox_um"][3]) / 2, e["instance"]]
              for e, _ in named_devices(place)]
    out = os.path.join(IMG, f"lo_detail_{place}_layout.png")
    gds_viewer.render_screenshot(cell, out, background="#ffffff", width_px=1600, labels=labels, fill_alpha=0.15)
    return out


def fig_detail_temperature(place, model="lo_all"):
    """The temperature of the coarse model in the detail window, at the transistors' level, with the temperature of
    each named device: for a transistor its footprint's and its device temperature, for a resistor its own."""
    import numpy as np
    import pyvista as pv
    vtu = result_field(model)
    if not os.path.isfile(vtu):
        return None
    x1, y1, x2, y2 = detail_window(place, model)
    devices = named_devices(place, model)
    mesh = pv.read(vtu)
    mesh.points *= 1e6                                      # Elmer's result is in m
    box = mesh.clip_box((x1 - 5, x2 + 5, y1 - 5, y2 + 5, mesh.bounds[4], mesh.bounds[5]), invert=False)
    # the transistors' level: just below the hottest node inside a footprint (the resistors lie above it, on the
    # field oxide)
    z = None
    for entry, row in devices:
        if row["method"] == "coarse":
            a, b, c, d = entry["footprint"]["rect_um"]
            inside = (box.points[:, 0] > a) & (box.points[:, 0] < c) & (box.points[:, 1] > b) & (box.points[:, 1] < d)
            hottest = np.where(inside)[0][np.argmax(box.point_data["temperature"][inside])]
            z = max(z or 0.0, float(box.points[hottest, 2]))
    if z is None:
        z = float(box.points[int(np.argmax(box.point_data["temperature"])), 2])
    plane = box.slice(normal="z", origin=((x1 + x2) / 2, (y1 + y2) / 2, z - BELOW_HOTTEST)).triangulate()
    triangles = plane.faces.reshape(-1, 4)[:, 1:]
    seen = (plane.points[:, 0] > x1) & (plane.points[:, 0] < x2) & (plane.points[:, 1] > y1) & (plane.points[:, 1] < y2)
    fig, ax = plt.subplots(figsize=(13.0, 7.6))
    colours = ax.tripcolor(plane.points[:, 0], plane.points[:, 1], triangles, plane.point_data["temperature"],
                           shading="gouraud", cmap="coolwarm", vmin=T_BACKSIDE,
                           vmax=float(plane.point_data["temperature"][seen].max()))
    middle = (x1 + x2) / 2
    for entry, row in sorted(devices, key=lambda d: d[0]["bbox_um"][0]):
        coarse = row["method"] == "coarse"
        a, b, c, d = entry["footprint"]["rect_um"] if coarse else entry["bbox_um"]
        ax.add_patch(plt.Rectangle((a, b), c - a, d - b, fill=False, edgecolor=INK, linewidth=1.2,
                                   linestyle="-" if coarse else "--"))
        head = f"{entry['instance']} ({entry['pcell']}), {row['power_W'] * 1e3:.1f} mW\n"
        if coarse:
            label = head + (f"footprint (colours): {row['T_mean_K']:.1f} K\ndevice: {row['T_device_mean_K']:.1f} K mean, "
                            f"{row['T_device_max_K']:.1f} K peak")
        else:
            label = head + f"{row['T_mean_K']:.0f} K mean, {row['T_max_K']:.0f} K peak\n(2 µm mesh: too cool)"
        left = (a + c) / 2 < middle
        # the labels stand beside the picture, so that they hide nothing of it
        ax.annotate(label, xy=(a if left else c, (b + d) / 2), xytext=(-0.17 if left else 1.03, (b + d) / 2),
                    textcoords=("axes fraction", "data"), ha="right" if left else "left", va="center", fontsize=9,
                    annotation_clip=False,
                    bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=GREY, linewidth=0.6),
                    arrowprops=dict(arrowstyle="-", color=INK, linewidth=0.8))
    ax.set_xlim(x1, x2)
    ax.set_ylim(y1, y2)
    ax.set_aspect("equal")
    ax.set_xlabel("x (µm)")
    ax.set_ylabel("y (µm)")
    ax.tick_params(colors=GREY)
    ax.set_title(f"Around {DETAILS[place][2]}", loc="left", fontsize=11, color=INK)
    fig.subplots_adjust(left=0.29, right=0.75, top=0.94, bottom=0.2)
    bar = fig.add_axes([0.34, 0.07, 0.36, 0.025])
    fig.colorbar(colours, cax=bar, orientation="horizontal",
                 label="temperature in the coarse model, at the transistors' level (K)")
    out = os.path.join(IMG, f"lo_detail_{place}_temperature.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main():
    os.makedirs(IMG, exist_ok=True)
    powers = write_powers()
    for out in (fig_layout(powers), fig_probe(), fig_waves(), fig_powers(powers), fig_power_map(powers),
                fig_compare(powers), fig_resistors(powers), fig_verify(powers), field_view("lo_all"),
                field_view("lo_nores"), *(f(place) for place in DETAILS
                                           for f in (fig_detail_layout, fig_detail_temperature))):
        if out:
            print("written:", os.path.relpath(out, HERE))


if __name__ == "__main__":
    main()
