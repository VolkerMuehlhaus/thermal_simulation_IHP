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
klayout_app -zz -nc -rx -r make_npn_cells.py        # 1. layout/<pcell>.gds from the PDK pcell (KLayout batch mode)
python build_models.py --nx 4 --cellsize 0.0625       # 2. thermal export -> layout/, model folders -> models/
python ../../../run_models.py models/Nx4/*            # 3. per model folder: mesh, ElmerSolver, <model>_temperatures.csv
python make_figures.py                                # 4. img/ for the README, prints the results table
```

`run_models.py` (repo root) meshes without the gmsh window, runs ElmerSolver in `elmer_model/<model>_data` and then
`python -m setupEM.thermal_results <model>.tsimcfg`, each in the model folder; `--mesh-only`, `--solve-only`,
`--results-only` run single steps. It expands `models/*/*` itself (PowerShell doesn't). By hand, every step runs in the
model folder, because gds2palace, ElmerSolver and `thermal_results` take paths from the current directory. Meshing also
works with `generate_model` of the gds2palace MCP server (registered in `.mcp.json`; it starts with
`GDS2PALACE_PYTHON`, else `python` on the PATH), which runs a script in its own folder.

## How a test case is built

Folder layout (documented and implemented in `testcase_tools.py`, repo root):

```text
testcases/<group>/<testcase>/
    README.md  build_models.py  make_figures.py  make_*cells.py
    <stackup>.xml                 the stackup, shared by all models of the test case
    layout/                       pcell GDS files, thermal exports and their _thermalmap.json
    img/                          figures of the README
    models/<device>/<model>/      one folder per model:
        <model>.py  <model>.tsimcfg  <model>_temperatures.csv
        copies of its layout GDS and its _thermalmap.json
        elmer_model/<model>_data/     mesh, case.sif, results
```

- `make_*cells.py` runs inside KLayout. It loads the PDK through klayout_em_export's loader
  (`tools_env.use_klayout_em_export_pdk_loader()`, then `pdk_env.load_pdk`) and writes one GDS per pcell variant
  into `layout/`.
- `build_models.py` (venv Python) drives the whole model setup:
  - It calls klayout_em_export's headless `em_cli.py` with a JSON request on stdin (`"command": "export_thermal"`,
    with a `box` region). The export writes `layout/thermal_*.gds` (heat sources on layer 202, region outline on
    201), a `.tsimcfg` and `_thermalmap.json` (which heat source belongs to which device).
  - It sets the test case's choices in the `.tsimcfg`: power, the 298 K backside on `BACKSIDEGND` over the whole
    outline, `variable_overrides`, the mesh settings.
  - `testcase_tools.write_model` writes each model folder: copies of the layout and thermal map, the model
    script from setupThermal's own writer (`setupEM.script_writer.thermal_script_text`) and `<model>.tsimcfg`, so
    both describe the same model. The `.tsimcfg` opens in the setupThermal GUI.
- Everything in a model folder is generated. To change a model, change `build_models.py` and regenerate; don't edit
  the generated files by hand. A rerun changes only the time stamps inside the GDS files: the BGNLIB record and one
  BGNSTR record per cell (bytes 16-32 and 72-88 only in a single-cell file).
- Model names: `<base>` for the default mesh (`refined_cellsize` 0.125 µm), `<base>_mesh<size>` for the other mesh
  sizes, other suffixes for other variants (e.g. `_sub200` for 200 µm silicon). Names stay unique across the test
  case, since the model folder, `.msh` and result files carry them. Meshes and Elmer results are committed with the
  test case; `npn13G2_coarse_model`, `npn13G2_Rth_vs_T_and_P`, `npn13G2_mounting` and `npn13G2L_V_vs_PDK` commit only the temperature CSVs (their `.gitignore`
  keeps `.msh`, `mesh/` and `.vtu` out).
- `make_figures.py` reads results through `testcase_tools.temperatures_csv` and `testcase_tools.result_vtu`.
- Rth = ΔT / P. ΔT is the mean or the peak temperature rise of the heat source; the READMEs report both.

## Results so far that affect new work

- Mesh at HBT heat sources: 0.125 µm comes out 6–11 % too cool. Use about 0.03 µm, or run 0.25/0.125/0.0625/0.031 µm
  and extrapolate from the last three as a geometric series (`make_figures.py` does this).
- The stackup's silicon conductivity is IHP's fitted value (83 W/(m K) at 300 K, temperature-dependent table), not
  the textbook 130–156. Background and references: `testcases/npn_vs_PDK/npn13G2_Rth_vs_Nx/README.md`.
- Power and temperature (`testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P`): 1 mW per emitter is not small,
  it already adds 2–3 % to Rth (k(T) of silicon). For a value that belongs to the device alone use 0.01 mW per
  emitter, as `npn13G2_coarse_model` and `testcase_tools` do; the `npn_vs_PDK` test cases use 1 mW and are not rerun. On a warm backside Rth is × 1.25
  (85 °C) to × 1.4 (125 °C), and a fixed `R_corr` is 14–30 % too low (unsafe side). Rule: solve the coarse model at
  the real power and backside temperature with k(T), then add the Kirchhoff transform of `P · R_corr` from the
  footprint's temperature with a silicon share of 0.89: `testcase_tools.device_rise`, with `R_corr` from
  `testcase_tools.r_corr`. Heated npn13G2 within 1 % (mean), 3 % (peak) up
  to 125 °C and 3 mW per emitter. Each device's own share is 0.82 (npn13G2 with a PA's wiring on it) to 0.90 (npn13G2, npn13G2L, npn13G2V); 0.89
  for all of them stays within 3 %, on the hot side. Not checked for resistors and MOSFETs. Keep model names short:
  on Windows gmsh can't open a mesh file whose path passes 260 characters.
- PDK Rth of the other npn types (`testcases/npn_vs_PDK/npn13G2L_V_vs_PDK`): npn13G2L at 2.5 µm within 5 %;
  npn13G2V from 37 % below (1 µm emitter) to 57 % above the PDK (Nx = 8, 5 µm). The PDK formulas scale with the
  emitter length much faster than simulation and measurement; 148 W/(m K) below the EPI doesn't explain it. Take
  `Rth_device` of the npn13G2V from a fine model, not from the PDK formula.
- Coarse models (h = 2–5 µm, chip level; `testcases/transistor_meshsize/npn13G2_coarse_model`, summary in its
  README, details in DETAILS.md): replace each transistor's heat bars by its PDK `TRANS` rectangle (26/0) on
  `Activ`, and add `P · R_corr` to the footprint's mean temperature. `R_corr = testcase_tools.r_corr(rth_device, W,
  L, h)` = Rth_device − half-space Rth of the W × L footprint · (0.956 − 0.272·h/√(W·L)); all values at 0.01 mW per emitter and 298 K. The mesh factor is fitted
  to npn13G2 footprints (gds2palace mesh, this stackup) and holds within 0.8 % of the device temperature for
  npn13G2L and npn13G2V too. Rth_device is one fine model per device type (npn13G2: `testcase_tools.rth_npn13G2`);
  a half-space value of the bars is 9–24 % too high (emitter contact and Metal1 carry heat away). The footprint
  needs a margin like `TRANS`: the bars' box grown to ≥ 5 µm (fallback without `TRANS`) is off by up to 4.4 % on
  long emitter rows. Heated transistors within 0.8 %; an unheated transistor next to a heated one within 1–10 %
  (mean), its peak not at all. In a real layout (60 GHz PA, 200 µm cut-out) metal wired onto the transistor makes
  the method 5–6.5 % too hot (safe side); without that wiring within 0.6 %. On the PA's whole chip against a fine model of the whole chip: +5.9 % (mean), +6.9 % (peak), the same wiring error in K/W; the far part is right within 0.2 %. Use h ≤ 2 µm (at 5 µm two models failed to mesh with gds2palace 0.13.3; newer versions mesh them by another random seed, but their `R_corr` at 5 µm is not computed). Don't use a factor
  `Rth_fine / Rth_coarse` (multiplies the neighbours' heat), and don't put a footprint on `HEAT_TRANSISTOR` (40 nm on
  STI oxide outside the drawn `Activ`).
- Mounting (`testcases/transistor_meshsize/npn13G2_mounting`): `R_corr` is unchanged (within 0.2 %) for silicon
  thinned to 20 µm and on a 25 µm die attach of 1–50 W/(m K), and within 0.8 % under a pillar that is not wired to
  the transistor. A via stack up to a TopMetal2 pad on the emitters makes the method 3–4 % too hot, a pillar on it
  3–7 % (assumed geometry; safe side). `R_corr` from the transistor with its wiring: within 2 % with the backside
  cooled, still 5 % too hot if the pillar is the only heat sink. Model tricks: a fixed temperature goes on any
  stackup layer (`constanttemp`), no backside boundary = adiabatic; the model extent follows the shapes in use, so
  without the backside boundary put small dummy shapes in the region's corners; mesh a pad with a 0 W heat source
  and `refined_cellsize_override`; compare fine models of two mountings at the same mesh size instead of
  extrapolating each (far-mesh scatter).
- Whole tape-out layouts: fill the repeated ground-plane openings before meshing (gds2palace MCP `measure_holes`, then
  `simplify_layout` with `fill_ground_holes`; changed the result by 0.1 %); unfilled, the OCC step ran > 28 min and was stopped. The
  60 GHz PA still didn't mesh with gds2palace 0.13.2: metal edges of several layers on one line (45°) leave
  zero-volume elements in a coarse mesh, and a finer `meshsize_max` made it worse. Use gds2palace 0.13.3 or newer
  (`stacked_edge_refinement`, retry with another random seed): the filled chip meshes and solves in 7 minutes
  (135k nodes; measured with commit ec40eca, the merge of that fix, which 0.13.3 contains). gds2palace 0.13.3 retries another seed only when gmsh reports a failure; newer versions (issue 134, PR 135) also on zero-volume elements in a finished mesh, which made the fine whole-chip model at 0.125 µm mesh with the default `stacked_edge_refinement` (with 0.13.3 set it to 2). After a crash inside gmsh, set `settings['mesh_random_seed']` as the message says. Whether it fails depends even on the polygon order, so check a fix over several orders. Reproducer
  and issues: `testcases/tool_issues/chip_mesh_slivers`.

## Stackup thermal data

Only `ThermalConductivity` (W/(m K)) or `ThermalConductivityTable` (temperature-dependent, via `<Tables>`)
is evaluated in steady-state runs. `Density` is passed to Elmer but unused.

## Conventions for test cases

- New test cases use the folder layout above, with `testcase_tools.write_model` for the model folders and
  `run_models.py` in the README's "How to repeat this".
- A model's `.py` and `.tsimcfg` name its GDS copy without a folder and the test case's stackup relative to the model
  folder (`../../../<stackup>.xml`); `sim_path` in a `.tsimcfg` stays empty (setupThermal then uses the GDS file's
  folder). This needs setupEM 0.22.0 or newer (`testcase_tools.SETUPEM_MINIMUM`, checked by `write_model` and
  `check_setup.py`): older setupEM resolved such paths from the current directory and, when started elsewhere, used
  the stackup bundled with gds2palace instead. Scripts reach `tools_env.py` and `testcase_tools.py` in the repo root
  by a relative path.
- No absolute paths to tools outside this repo in scripts or READMEs. Scripts get them from `tools_env.py`
  (`PDK_ROOT`, klayout_em_export from KLayout's salt folder or `KLAYOUT_EM_EXPORT`; em_cli.py finds KLayout itself).
  README commands use `python` (the active venv) and `klayout_app` (`klayout` on Linux). Anything that must work on
  Linux too: forward slashes, `os.path`, no Windows-only commands. A new tool or variable goes into `tools_env.py`,
  `check_setup.py` and `SETUP.md`.
- Each test case keeps a copy of the stackup it uses in its own folder (e.g. `SG13G2_FEM_200um.xml`), and its README
  says where the copy came from (gds2palace path and commit). All models of the test case use it. Don't point a model
  at the stackup in gds2palace.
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
