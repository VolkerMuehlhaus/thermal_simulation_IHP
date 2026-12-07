# Thermal simulation of IHP SG13G2 layouts

Steady-state thermal simulation of transistors and circuits in the IHP SG13G2 BiCMOS process, from the layout to the
temperature of each heat source. Each test case compares the simulation with the PDK's models or with measurements,
and its README says what we learn from it.

```text
layout (KLayout, IHP-Open-PDK pcells)
  -> thermal export (klayout_em_export): heat sources and model region as GDS layers
  -> model (gds2palace, setupThermal): 3D mesh with gmsh, Elmer input files
  -> solve (Elmer FEM, ElmerSolver)
  -> temperature per heat source, thermal resistance Rth = ΔT / P (setupEM)
```

## Test cases

| Test case | Question | Result |
| --- | --- | --- |
| [`npn_vs_PDK/npn13G2_Rth_vs_Nx`](testcases/npn_vs_PDK/npn13G2_Rth_vs_Nx/README.md) | Does the simulated Rth of the npn13G2 with 1, 4, 8 and 10 emitters match the PDK model? | For 8 and 10 emitters within 3 % (mean temperature). For one emitter 14 % below the PDK model: the simulation falls as Nx^−0.84, the PDK model as Nx^−0.9. |
| [`npn_vs_PDK/SG13S_HBT_paper_check`](testcases/npn_vs_PDK/SG13S_HBT_paper_check/README.md) | Does our flow reproduce the measured Rth of SG13S HBTs that IHP used to fit the silicon conductivity of the stackup? | Yes: with the mean temperature 1 % and 6 % below the measurement. |
| [`transistor_meshsize/npn13G2_footprint`](testcases/transistor_meshsize/npn13G2_footprint/README.md) | How can a chip model with a 2 to 5 µm mesh still give each transistor's temperature? (calibration) | A footprint of 5 to 10 µm on `Activ` instead of the heat bars, plus a fixed `R_corr` per transistor, footprint and mesh size. Table for npn13G2 Nx = 1, 4, 8, 10. |
| [`transistor_meshsize/npn13G2_cluster`](testcases/transistor_meshsize/npn13G2_cluster/README.md) | Does that correction hold when transistors heat each other? (validation) | Yes: three npn13G2 in a row, every transistor within 0.7 %, unheated neighbours within 2 %. A factor instead of `R_corr` fails. |
| [`transistor_meshsize/npn13G2_trans_footprint`](testcases/transistor_meshsize/npn13G2_trans_footprint/README.md) | Can the PDK's `TRANS` rectangle be the footprint, in layouts as dense as a real LO core and PA? | Yes: `R_corr` for Nx = 1 to 10, heated transistors within 0.6 %, unheated ones within 1 % in a row and 8 % end to end. |

Two findings apply to every test case:

- The mesh at small heat sources must be fine. At HBT emitters, 0.125 µm gives 6 % to 11 % too low a temperature
  rise; use about 0.03 µm, or several mesh sizes and extrapolate. Where that is too fine (chip models), use the
  footprint and `R_corr` of [`transistor_meshsize`](testcases/transistor_meshsize/README.md).
- The stackup uses IHP's fitted thermal conductivity of silicon (83 W/(m·K) at 300 K, falling with temperature), not
  the textbook value of 130 to 156 W/(m·K).

Background notes on material data are in [`fundamentals/`](fundamentals/), for example the
[thermal conductivity of SiO2](fundamentals/material_properties/SiO2_thermal_conductivity.md).

## Getting started

1. Install the tools and tell the scripts where they are: [SETUP.md](SETUP.md). It works on Windows and Linux.
2. Check the setup, in this folder, with the venv active:

   ```bash
   python check_setup.py
   ```

3. Open a test case README and follow its section "How to repeat this".

## How a test case is organized

```text
testcases/<group>/<testcase>/
    README.md                     question, model, results, how to repeat it
    build_models.py               thermal export and all model folders of the test case
    make_figures.py               the figures of the README, from the results
    make_*cells.py                the layouts, from the PDK pcells (KLayout batch mode)
    <stackup>.xml                 the stackup, shared by all models of the test case
    layout/                       pcell layouts and thermal exports
    img/                          figures of the README
    models/<device>/<model>/      one folder per model:
        <model>.py                    model script (gds2palace)
        <model>.tsimcfg               the same model as a setupThermal file
        <model>_temperatures.csv      mean and peak temperature per heat source
        <layout>.gds                  copy of the model's layout, with its _thermalmap.json
        elmer_model/<model>_data/     mesh, Elmer input and results (thermal_results_t0001.vtu opens in ParaView)
```

The model files hold no absolute paths: a model names its layout without a folder and the stackup as
`../../../<stackup>.xml`. They run wherever the repo is, and the `.tsimcfg` opens in setupThermal from any folder
(setupEM 0.22.0 or newer). Meshes and results are part of the repo, so every figure can be checked without running a
simulation.

## Tools in this folder

| File | What it does |
| --- | --- |
| [`check_setup.py`](check_setup.py) | Lists every package and tool the test cases need, with `ok` or `MISSING` and what to do. |
| [`run_models.py`](run_models.py) | Meshes, solves and reads out model folders (see below). |
| [`testcase_tools.py`](testcase_tools.py) | The folder layout above, for the scripts of the test cases: `write_model` writes a model folder, `temperatures_csv` and `result_vtu` find the results. It requires setupEM 0.22.0 or newer. |
| [`tools_env.py`](tools_env.py) | Finds the tools outside this repo (IHP-Open-PDK, klayout_em_export, KLayout) from environment variables, see [SETUP.md](SETUP.md). |

### run_models.py

```bash
python run_models.py <model folder> [<model folder> ...]
```

For each model folder, `run_models.py` runs three steps in that folder:

1. The model script `<model>.py`: gds2palace meshes the model with gmsh, without opening the gmsh window, and writes
   the Elmer input to `elmer_model/<model>_data/`.
2. `ElmerSolver` in `elmer_model/<model>_data/`. Its output goes to `elmer_solver.log` there.
3. `python -m setupEM.thermal_results <model>.tsimcfg`, which writes `<model>_temperatures.csv`.

Options: `--mesh-only` runs step 1, `--solve-only` steps 2 and 3 on an existing mesh, `--results-only` step 3.

It works from any folder. In a test case folder, `python ../../../run_models.py models/*/*` runs all its models and
`models/Nx4/*` the models of one device. It expands `*` itself, so the same command works in PowerShell. Each model
takes a few seconds; the finest meshes in the test cases take up to 30 s.

## Using Claude Code

`.mcp.json` starts the gds2palace MCP server for Claude Code (inspecting layouts and stackups, mesh size suggestions,
model generation), with the Python in `GDS2PALACE_PYTHON` (see [SETUP.md](SETUP.md)). [CLAUDE.md](CLAUDE.md) holds
the conventions of this repo for Claude Code, including the rules for new test cases.
