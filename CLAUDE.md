# Thermal simulation for IHP SG13G2

Steady-state thermal (heat conduction) simulation of IHP SG13G2 layouts:
GDSII + XML stackup -> gds2palace (gmsh mesh, Elmer input files) -> ElmerSolver.

## Toolchain (sibling repos in `D:\github-claude`, read-only reference unless asked)

The locations below are those of the original Windows machine. Scripts never use them directly: they find the tools
through `tools_env.py` (environment variables, KLayout's salt folder, the PATH). Setup on any machine, Windows or
Linux: `SETUP.md`, check with `python check_setup.py`.

| Tool | Where | Notes |
|---|---|---|
| gds2palace | `D:\github-claude\gds2palace_ihp_sg13g2` | Builds the Elmer thermal model. Instructions: `AGENTS.md` (section 7, Elmer FEM) |
| setupThermal | `D:\github-claude\setupEM` (entry point `setupEM.setupThermal:main`) | PySide6 GUI over the same gds2palace functions. Guide: `doc/setupEM_userguide.md`, section "setupThermal" |
| gds2palace MCP | `D:\github-claude\gds2palace_mcp` | Registered in `.mcp.json` as `gds2palace`. Inspects stackups and GDS, checks layout complexity, suggests mesh size, previews layouts |
| Elmer FEM 26.2 | `C:\Program Files\Elmer 26.2\bin` | `ELMER_HOME` is set; `ElmerGrid` and `ElmerSolver` are on PATH |

All Python packages are installed in editable mode in `D:\venv\palace` (Python 3.13):
gds2palace, setupEM, gds2palace_mcp, gds_prepare_for_EM, gds_viewer, gmsh, meshio.
Run scripts with `D:/venv/palace/Scripts/python.exe`.

## Key references

- Thermal workflow, step by step: `D:\github-claude\gds2palace_ihp_sg13g2\more_examples\thermal_simulation_using_Elmer\Elmer_Thermal_Workflow.md`
  (stackup thermal properties, heat source and boundary marker layers, model script, ElmerSolver, results).
  Worked example: `elmer_thermal_simplest_typicalvalues.py`, `SG13_interposer_thermal_typicalvalues.xml`, `simplest_with_source.gds` in the same folder.
- Larger test case: `D:\github-claude\gds2palace_ihp_sg13g2\test_data\thermal_simulation_using_Elmer_advanced_v2`
- Thermal summary script: `D:\github-claude\gds2palace_ihp_sg13g2\scripts\thermal_summary.py`
- Headless temperature plots (PNG): follow the skill in `D:\github-claude\.claude\skills\field-viewer-cli\SKILL.md`
  (uses `setupEM/src/setupEM/field_viewer.py --screenshot`). Related skills in the same folder:
  `gds-layout-screenshot`, `stackup-cross-section-preview`.
- Workspace overview of all repos: `D:\github-claude\CLAUDE.md`

## Stackup thermal data

Only `ThermalConductivity` (W/(m K)) or `ThermalConductivityTable` (temperature-dependent, via `<Tables>`)
is evaluated in steady-state runs. `Density` is passed to Elmer but unused.

## This repo

- `fundamentals/` — material property research and other background (e.g. `material_properties/SiO2_thermal_conductivity.md`).
  State sources and whether a value was measured on IHP material.
- `testcases/` — thermal test cases (layout, stackup, model script, results).

Conventions for test cases:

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
