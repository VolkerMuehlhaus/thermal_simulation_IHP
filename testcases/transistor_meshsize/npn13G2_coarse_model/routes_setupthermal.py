"""The setupThermal route of work package 6, through setupThermal's own window (offscreen, no clicks needed).

For each route model (models/routes/, build_models.py --part routes, solved with run_models.py): its .tsimcfg without
the setting device_heat_sources, as the thermal export writes it, is loaded into setupThermal; "Device heat
sources" is set to coarse the way the combo box does it (for the whole chip, route_mpa60_chip_*, also without the
per-source mesh sizes, which setupThermal must then give the resistors itself); the script setupThermal writes must have the same settings
and heat sources as the route model's script. Then setupThermal's device table is made from the solved run and must
show the device temperatures of <model>_temperatures.csv. Screenshots of the Mesh tab and the log go to
routes_setupthermal/ (not in git).

Run with the palace venv:  python routes_setupthermal.py [model ...]   (default: route_npn13G2_Nx4_h2 route_row6_all_h2)
"""
import csv
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "routes_setupthermal")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts" if os.name == "nt" else "/usr/share/fonts")


def settings_lines(script):
    """The settings and heat source lines of a model script, without the file names, which differ by folder."""
    keep = []
    for line in script.splitlines():
        line = line.strip()
        if re.match(r"settings\['(GdsFile|SubstrateFile|sim_path|model_basename)'\]", line):
            continue
        if line.startswith("settings[") or "add_heatsource" in line or "add_consttemp" in line:
            keep.append(re.sub(r"\b(\d+)\.0\b", r"\1", line))     # 750 and 750.0 are the same value
    return keep


def check(model):
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    for name in ("information", "warning", "critical"):
        setattr(QMessageBox, name, staticmethod(lambda *a, **k: QMessageBox.Ok))
    setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.No))
    import setupEM.setupThermal as setupthermal

    folder = os.path.join(HERE, "models", "routes", model)
    work = tempfile.mkdtemp(prefix="route_")
    for name in os.listdir(folder):
        if name.endswith((".gds", "_thermalmap.json")):
            shutil.copy(os.path.join(folder, name), work)
    with open(os.path.join(folder, model + ".tsimcfg"), encoding="utf-8") as f:
        config = json.load(f)
    values = config["saved_values"]
    assert values.pop("device_heat_sources") == "coarse"
    if "_chip_" in model:                   # the whole chip: setupThermal must find the resistors' mesh itself
        values.pop("refined_cellsize_override")
    values["SubstrateFile"] = os.path.normpath(os.path.join(folder, values["SubstrateFile"])).replace("\\", "/")
    tsimcfg = os.path.join(work, model + ".tsimcfg")
    with open(tsimcfg, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

    win = setupthermal.MainWindow()
    win.load_configuration_from_file(tsimcfg, ask_unsaved=False, quiet=True, script_choice="config")
    mesh = win.mesh_tab
    mesh._update_device_mode_choice()
    ok = mesh.device_mode_box.model().item(1).isEnabled()
    print(f"{model}: coarse offered: {ok} {mesh.device_mode_note.text()!r}")
    mesh.device_mode_box.setCurrentIndex(1)
    mesh._device_mode_chosen(1)
    print(f"  after choosing coarse: mesh size {mesh.refinement_edit.text()} um, note {mesh.device_mode_note.text()!r}")
    win.modeleditor_tab.create_model_text(forExport=True)
    written = settings_lines(win.modeleditor_tab.model_edit.toPlainText())
    with open(os.path.join(folder, model + ".py"), encoding="utf-8") as f:
        route = settings_lines(f.read())
    same = sorted(written) == sorted(route)
    print(f"  script settings and heat sources equal to the route model's: {same}")
    if not same:
        print("    only setupThermal:", sorted(set(written) - set(route)))
        print("    only route model: ", sorted(set(route) - set(written)))

    os.makedirs(OUT, exist_ok=True)
    win.resize(1400, 900)
    win.tabs.setCurrentWidget(mesh) if hasattr(win, "tabs") else None
    mesh.grab().save(os.path.join(OUT, model + "_mesh_tab.png"))

    run = os.path.join(folder, "elmer_model", model + "_data")
    win.saved_values["sim_path"] = work
    win.saved_values["model_basename"] = model
    tab = win.create_model_tab
    tab.log_area.clear()
    tab._append_device_temperatures(run)
    log = tab.log_area.toPlainText()
    with open(os.path.join(OUT, model + "_log.txt"), "w", encoding="utf-8") as f:
        f.write(log)
    tab.log_area.grab().save(os.path.join(OUT, model + "_log.png"))
    with open(os.path.join(folder, model + "_temperatures.csv"), encoding="utf-8") as f:
        expected = [r for r in csv.DictReader(line for line in f if not line.startswith("#"))
                    if r["method"] == "coarse"]
    shown = bool(expected) and all(f"{float(r['T_device_mean_K']):.1f} K" in log for r in expected)   # the table's format
    print(f"  device table: {len(expected)} coarse devices, every device T mean of the CSV in the log: {shown}")
    win._script_dirty = False
    win._config_baseline = None
    win.close()
    app.processEvents()
    shutil.rmtree(work, ignore_errors=True)
    return ok and same and shown


if __name__ == "__main__":
    models = sys.argv[1:] or ["route_npn13G2_Nx4_h2", "route_row6_all_h2"]
    results = [check(m) for m in models]
    print("all passed" if all(results) else "FAILED")
