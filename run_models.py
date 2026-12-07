"""Mesh, solve and read out model folders of a test case (layout: testcase_tools.py). Windows and Linux.

    python run_models.py <model folder> [<model folder> ...]      e.g. models/Nx4/* in a test case folder

Per model folder, in that folder: the model script <model>.py (gds2palace and gmsh, without the gmsh window), then
ElmerSolver in elmer_model/<model>_data, then python -m setupEM.thermal_results <model>.tsimcfg, which writes
<model>_temperatures.csv. Options: --mesh-only, --solve-only (an existing mesh), --results-only.
Run with the Python of the venv that has gds2palace and setupEM.
"""
import argparse
import glob
import os
import runpy
import subprocess
import sys
import time


def mesh_without_gui(script):
    """Run a model script here, as __main__, with settings['no_gui'] = True forced (as the gds2palace MCP does)."""
    from gds2palace import simulation_setup
    original = simulation_setup.create_model

    def create_model(excite_ports, settings):
        settings["no_gui"] = True
        return original(excite_ports, settings)

    simulation_setup.create_model = create_model
    sys.path.insert(0, os.path.dirname(script))
    runpy.run_path(script, run_name="__main__")


def model_name(folder):
    """The model in a folder: the one <name>.py that has a <name>.tsimcfg next to it."""
    names = [f[:-3] for f in os.listdir(folder)
             if f.endswith(".py") and os.path.isfile(os.path.join(folder, f[:-3] + ".tsimcfg"))]
    if len(names) != 1:
        raise SystemExit(f"{folder}: expected one <model>.py with a <model>.tsimcfg, found {names or 'none'}")
    return names[0]


def run(folder, steps):
    folder = os.path.abspath(folder)
    model = model_name(folder)
    print(f"=== {model}  ({folder})", flush=True)
    t0 = time.time()
    if "mesh" in steps:
        # its own process: gmsh keeps state between models
        subprocess.run([sys.executable, os.path.abspath(__file__), "--_mesh", model + ".py"], cwd=folder,
                       check=True)
    if "solve" in steps:
        data = os.path.join(folder, "elmer_model", model + "_data")
        with open(os.path.join(data, "elmer_solver.log"), "w") as log:
            solver = subprocess.run(["ElmerSolver"], cwd=data, stdout=log, stderr=subprocess.STDOUT)
        if solver.returncode != 0:
            raise SystemExit(f"ElmerSolver failed for {model}, see {os.path.join(data, 'elmer_solver.log')}")
    if "results" in steps:
        subprocess.run([sys.executable, "-m", "setupEM.thermal_results", model + ".tsimcfg"], cwd=folder,
                       check=True)
    print(f"=== {model}: {time.time() - t0:.0f} s\n", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folders", nargs="*", help="model folders (models/<device>/<model>)")
    only = parser.add_mutually_exclusive_group()
    only.add_argument("--mesh-only", action="store_true", help="only the model script (mesh and Elmer input)")
    only.add_argument("--solve-only", action="store_true", help="only ElmerSolver and the results")
    only.add_argument("--results-only", action="store_true", help="only <model>_temperatures.csv")
    only.add_argument("--_mesh", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args._mesh:
        mesh_without_gui(os.path.abspath(args._mesh))
        return
    if not args.folders:
        parser.error("name at least one model folder")
    steps = ({"mesh"} if args.mesh_only else {"solve", "results"} if args.solve_only
             else {"results"} if args.results_only else {"mesh", "solve", "results"})
    folders = []
    for pattern in args.folders:        # expanded here too: PowerShell passes models/*/* unexpanded
        matches = sorted(glob.glob(pattern)) if glob.has_magic(pattern) else [pattern]
        folders += [f for f in matches if os.path.isdir(f)]
    if not folders:
        parser.error(f"no model folders in {' '.join(args.folders)}")
    failed = []
    for folder in folders:          # a failed model does not stop the others
        try:
            run(folder, steps)
        except (subprocess.CalledProcessError, SystemExit) as e:
            print(f"=== FAILED: {folder}: {e}\n", flush=True)
            failed.append(folder)
    if failed:
        print(f"{len(failed)} of {len(folders)} model(s) failed:\n  " + "\n  ".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
