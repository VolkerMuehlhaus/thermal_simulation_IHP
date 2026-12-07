# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Steady-state thermal (heat conduction) simulation of IHP SG13G2 layouts, checked against the PDK models and
measurements: GDSII + XML stackup -> gds2palace (gmsh mesh, Elmer input files) -> ElmerSolver. The repo holds no
library code; it holds test cases (`testcases/`), each a reproducible study with its own README, and background notes
(`fundamentals/`). There is no test suite or linter.

## Setup and commands

All tools live outside the repo. Scripts find them only through `tools_env.py` in the repo root (`PDK_ROOT`,
klayout_em_export from KLayout's salt folder or `KLAYOUT_EM_EXPORT`, KLayout via `KLAYOUT`/PATH, Elmer on the PATH).
Full setup for Windows and Linux: `SETUP.md`.

```bash
python check_setup.py        # in the repo root, venv active: lists every package/tool as ok or MISSING
```

Pipeline of one test case, run in its folder with the venv active (each README's "How to repeat this" has the exact
commands; KLayout is `klayout_app` on Windows, `klayout` on Linux):

```bash
klayout_app -zz -nc -rx -r make_npn_cells.py     # 1. layouts from the PDK pcell (KLayout batch mode)
python build_models.py --nx 4 --cellsize 0.0625    # 2. thermal export + model script + .tsimcfg per variant
python npn13G2_Nx4_thermal.py                      # 3. mesh (gds2palace + gmsh) -> elmer_model/<model>_data/
cd elmer_model/npn13G2_Nx4_thermal_data && ElmerSolver && cd ../..   # 4. solve (run inside the _data folder)
python -m setupEM.thermal_results npn13G2_Nx4_thermal.tsimcfg        # 5. mean/peak T -> <model>_temperatures.csv
python make_figures.py                             # 6. img/ for the README, prints the results table
```

For an unattended run, uncomment `settings['no_gui'] = True` in the model script (no gmsh window), or mesh with
`generate_model` of the gds2palace MCP server (registered in `.mcp.json`; it starts with `GDS2PALACE_PYTHON`, else
`python` on the PATH).

## How a test case is built

- `make_*cells.py` runs inside KLayout. It loads the PDK through klayout_em_export's loader
  (`tools_env.use_klayout_em_export_pdk_loader()`, then `pdk_env.load_pdk`) and writes one GDS per pcell variant.
- `build_models.py` (venv Python) drives the whole model setup:
  - It calls klayout_em_export's headless `em_cli.py` with a JSON request on stdin (`"command": "export_thermal"`,
    with a `box` region). The export writes `thermal_*.gds` (heat sources on layer 202, region outline on 201),
    a `.tsimcfg` and `_thermalmap.json` (which heat source belongs to which device).
  - It sets the test case's choices in the `.tsimcfg`: power, the 298 K backside on `BACKSIDEGND` over the whole
    outline, `variable_overrides`, the mesh settings.
  - It writes the model script with setupThermal's own writer (`setupEM.script_writer.thermal_script_text`), so
    `<model>.py` and `<model>.tsimcfg` describe the same model. The `.tsimcfg` opens in the setupThermal GUI.
- `<model>.py` and `<model>.tsimcfg` are generated. To change a model, change `build_models.py` and regenerate; don't
  edit the generated files by hand.
- Model names: `<base>` for the default mesh (`refined_cellsize` 0.125 µm), `<base>_mesh<size>` for the other mesh
  sizes, other suffixes for other variants (e.g. `_sub200` for 200 µm silicon). Meshes and Elmer results under
  `elmer_model/` are committed with the test case.
- Rth = ΔT / P. ΔT is the mean or the peak temperature rise of the heat source; the READMEs report both.

## Results so far that affect new work

- Mesh at HBT heat sources: 0.125 µm comes out 6–11 % too cool. Use about 0.03 µm, or run 0.25/0.125/0.0625/0.031 µm
  and extrapolate from the last three as a geometric series (`make_figures.py` does this).
- The stackup's silicon conductivity is IHP's fitted value (83 W/(m K) at 300 K, temperature-dependent table), not
  the textbook 130–156. Background and references: `testcases/npn_vs_PDK/npn13G2_Rth_vs_Nx/README.md`.
- Keep the power small (about 1 mW per emitter), so the temperature dependence of silicon doesn't change Rth.

## Stackup thermal data

Only `ThermalConductivity` (W/(m K)) or `ThermalConductivityTable` (temperature-dependent, via `<Tables>`)
is evaluated in steady-state runs. `Density` is passed to Elmer but unused.

## Conventions for test cases

- Use relative paths whenever possible. Model scripts and `.tsimcfg` files name the GDS file and the stackup relative
  to the test case folder; `sim_path` in a `.tsimcfg` stays empty. Scripts reach `tools_env.py` in the repo root by a
  relative path.
- No absolute paths to tools outside this repo in scripts or READMEs. Scripts get them from `tools_env.py`
  (`PDK_ROOT`, klayout_em_export from KLayout's salt folder or `KLAYOUT_EM_EXPORT`; em_cli.py finds KLayout itself).
  README commands use `python` (the active venv) and `klayout_app` (`klayout` on Linux). Anything that must work on
  Linux too: forward slashes, `os.path`, no Windows-only commands. A new tool or variable goes into `tools_env.py`,
  `check_setup.py` and `SETUP.md`.
- Each test case keeps a copy of the stackup it uses in its own folder (e.g. `SG13G2_FEM_200um.xml`), and its README
  says where the copy came from (gds2palace path and commit). Don't point a model at the stackup in gds2palace.
- READMEs follow the existing ones: the question, the model, results with figures, what we learn, open questions,
  "How to repeat this" with tool versions, a file table.
- `fundamentals/`: give sources for every value, and say whether it was measured on IHP material.

## Toolchain on the original machine (read-only reference unless asked)

These are the locations on the Windows machine where the repo was started. Scripts never use them; on another
machine only the environment variables in `SETUP.md` count.

| Tool | Where | Notes |
| --- | --- | --- |
| gds2palace | `D:\github-claude\gds2palace_ihp_sg13g2` | Builds the Elmer thermal model. Instructions: `AGENTS.md` (section 7, Elmer FEM) |
| setupEM / setupThermal | `D:\github-claude\setupEM` | setupThermal GUI, `script_writer`, `thermal_results`, `field_viewer`. Guide: `doc/setupEM_userguide.md`, section "setupThermal" |
| IHP-Open-PDK | `D:\github\IHP-Open-PDK` (`PDK_ROOT`) | Branch `dev`; the test cases used commit 0d4bb622. Pcells for the transistor layouts |
| klayout_em_export | KLayout salt folder, clone in `D:\github-claude\klayout_em_export` | Thermal export (`tools/em_cli.py`), PDK loader (`tests/pdk_env.py`) |
| gds2palace MCP | `D:\github-claude\gds2palace_mcp` | Inspects stackups and GDS, layout complexity, mesh size, layout previews, `generate_model` |
| Elmer FEM 26.2 | `C:\Program Files\Elmer 26.2\bin` | `ElmerGrid`, `ElmerSolver` on the PATH |

Python packages are installed in editable mode in `D:\venv\palace` (Python 3.13).

References in those repos:

- Thermal workflow, step by step:
  `gds2palace_ihp_sg13g2/more_examples/thermal_simulation_using_Elmer/Elmer_Thermal_Workflow.md` (stackup thermal
  properties, heat source and boundary marker layers, model script, ElmerSolver, results), with a worked example in
  the same folder.
- Headless temperature plots (PNG): follow `D:\github-claude\.claude\skills\field-viewer-cli\SKILL.md`
  (`setupEM/src/setupEM/field_viewer.py --screenshot`). Related skills there: `gds-layout-screenshot`,
  `stackup-cross-section-preview`. These skills don't load automatically in this repo; read the SKILL.md.
- Overview of all repos: `D:\github-claude\CLAUDE.md`.
