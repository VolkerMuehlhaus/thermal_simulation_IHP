"""Mesh, solve and read out model folders of a test case (layout: testcase_tools.py). Windows and Linux.

    python run_models.py <model folder> [<model folder> ...]      e.g. models/Nx4/* in a test case folder

Per model folder, in that folder: the model script <model>.py (gds2palace and gmsh, without the gmsh window), then
ElmerSolver in elmer_model/<model>_data, then python -m setupEM.thermal_results <model>.tsimcfg, which writes
<model>_temperatures.csv. Options: --mesh-only, --solve-only (an existing mesh), --results-only.
--lanes N runs N models at once, each in its own process with one thread, its output in <model folder>/run_models.log
(on hpz2: at most 16 lanes, the number of physical cores).
Run with the Python of the venv that has gds2palace and setupEM.
"""
import argparse
import concurrent.futures
import glob
import os
import platform
import runpy
import subprocess
import sys
import time

if platform.system() == "Linux":
    # Without it ElmerSolver hangs when started from an ssh shell (hwloc's GL plug-in probes X displays)
    os.environ.setdefault("HWLOC_COMPONENTS", "-gl")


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


def run_in_lane(folder, step_args):
    """One model folder in its own process (this script without --lanes), output to <folder>/run_models.log, with
    one thread for gmsh and Elmer, so that the lanes don't compete for cores. Returns (folder, ok, seconds)."""
    env = dict(os.environ, OMP_NUM_THREADS="1")
    t0 = time.time()
    with open(os.path.join(folder, "run_models.log"), "w") as log:
        result = subprocess.run([sys.executable, os.path.abspath(__file__)] + step_args + [folder],
                                stdout=log, stderr=subprocess.STDOUT, env=env)
    return folder, result.returncode == 0, time.time() - t0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("folders", nargs="*", help="model folders (models/<device>/<model>)")
    only = parser.add_mutually_exclusive_group()
    only.add_argument("--mesh-only", action="store_true", help="only the model script (mesh and Elmer input)")
    only.add_argument("--solve-only", action="store_true", help="only ElmerSolver and the results")
    only.add_argument("--results-only", action="store_true", help="only <model>_temperatures.csv")
    only.add_argument("--_mesh", help=argparse.SUPPRESS)
    parser.add_argument("--lanes", type=int, default=1, help="models run at once (default 1)")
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
    if args.lanes > 1:
        step_args = (["--mesh-only"] if args.mesh_only else ["--solve-only"] if args.solve_only
                     else ["--results-only"] if args.results_only else [])
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(args.lanes) as pool:
            jobs = [pool.submit(run_in_lane, os.path.abspath(f), step_args) for f in folders]
            for done, job in enumerate(concurrent.futures.as_completed(jobs), 1):
                folder, ok, seconds = job.result()
                print(f"[{done}/{len(folders)}, {time.time() - t0:.0f} s] {'ok    ' if ok else 'FAILED'} "
                      f"{seconds:5.0f} s  {folder}", flush=True)
                if not ok:
                    failed.append(folder)
        folders_done = len(folders)
        if failed:
            print(f"{len(failed)} of {folders_done} model(s) failed (see run_models.log in each):\n  "
                  + "\n  ".join(failed))
            sys.exit(1)
        return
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
