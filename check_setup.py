"""Check that this machine can reproduce the test cases (see SETUP.md). Windows and Linux.

Run with the Python of the venv that has gds2palace and setupEM:  python check_setup.py
"""
import importlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tools_env  # noqa: E402
import testcase_tools  # noqa: E402

problems = []


def report(ok, what, detail, hint="", optional=False):
    print(f"  {'ok' if ok else ('note' if optional else 'MISSING'):8s} {what:24s} {detail}")
    if not ok and optional:
        print(f"  {'':8s} {'':24s} {hint}")
    elif not ok:
        problems.append(f"{what}: {hint or detail}")


print("Python packages (in", sys.executable + ")")
for module, pip_name in (("gds2palace", "gds2palace"), ("setupEM", "setupEM"), ("gds_viewer", "gds-viewer"),
                         ("gdstk", "gdstk"), ("gmsh", "gmsh"), ("meshio", "meshio"), ("matplotlib", "matplotlib"),
                         ("pyvista", "pyvista"), ("gds2palace_mcp", "gds2palace-mcp")):
    try:
        m = importlib.import_module(module)
        if module == "setupEM":
            try:
                report(True, module, testcase_tools.check_setupem())
            except RuntimeError as e:
                report(False, module, f"{m.__version__}, too old", str(e))
            continue
        if module == "gds2palace":
            try:
                importlib.import_module("gds2palace.util_thermal_devices")
            except ImportError:
                report(False, module, f"{m.__version__}, without util_thermal_devices",
                       testcase_tools.GDS2PALACE_THERMAL_DEVICES)
                continue
        report(True, module, getattr(m, "__version__", ""))
    except Exception as e:      # noqa: BLE001 - any import problem counts
        report(False, module, f"cannot import ({e.__class__.__name__})", f"pip install {pip_name}",
               optional=module == "gds2palace_mcp")

print("Tools outside this repo")
for what, func in (("PDK_ROOT (IHP-Open-PDK)", tools_env.pdk_root),
                   ("klayout_em_export", tools_env.klayout_em_export)):
    try:
        report(True, what, func())
    except RuntimeError as e:
        report(False, what, str(e))

klayout = None
try:    # the same search as the thermal export: klayout_em_export's em_cli.py (KLAYOUT, PATH, usual install folders)
    sys.path.insert(0, os.path.dirname(tools_env.em_cli()))
    import em_cli
    klayout = em_cli.find_klayout()
except (RuntimeError, ImportError, SystemExit):
    klayout = os.environ.get("KLAYOUT") or shutil.which("klayout") or shutil.which("klayout_app")
if klayout and os.path.isfile(klayout):
    version = subprocess.run([klayout, "-zz", "-v"], capture_output=True, text=True).stdout.strip()
    report(True, "KLayout", f"{klayout} ({version})")
else:
    report(False, "KLayout", "not found", "install KLayout and put it on the PATH, or set KLAYOUT to the executable")

for exe in ("ElmerGrid", "ElmerSolver"):
    path = shutil.which(exe)
    report(bool(path), exe, path or "not on the PATH", "install Elmer and put its bin folder on the PATH")

print("Claude Code MCP server (.mcp.json, optional)")
mcp_python = os.environ.get("GDS2PALACE_PYTHON") or shutil.which("python") or ""
if mcp_python:
    run = subprocess.run([mcp_python, "-c", "import gds2palace_mcp"], capture_output=True)
    report(run.returncode == 0, "gds2palace MCP server",
           f"{mcp_python}" + ("" if os.environ.get("GDS2PALACE_PYTHON") else " (python on the PATH)"),
           "for Claude Code: set GDS2PALACE_PYTHON to the Python of the venv that has gds2palace-mcp",
           optional=True)
else:
    report(False, "gds2palace MCP server", "no Python found", "set GDS2PALACE_PYTHON", optional=True)

print()
if problems:
    print("Not ready yet:")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print("Ready: all tools for the test cases found.")
