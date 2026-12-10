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
| [`npn_vs_PDK/npn13G2L_V_vs_PDK`](testcases/npn_vs_PDK/npn13G2L_V_vs_PDK/README.md) | Does the simulated Rth of the npn13G2L and npn13G2V match the PDK models? | npn13G2L with 2.5 µm emitters: within 5 %. npn13G2V: no, from 37 % below (1 µm emitter) to 57 % above (eight 5 µm emitters). The PDK formulas fall much faster with the emitter length than the simulation and the SG13S measurement. Better silicon below the EPI doesn't explain it. |
| [`npn_vs_PDK/npn13G2L_V_Rth_grid`](testcases/npn_vs_PDK/npn13G2L_V_Rth_grid/README.md) | Rth of npn13G2L and npn13G2V over the whole pcell range, for the coarse models' device data: can sizes between two simulated ones be interpolated? | Yes. One power law in Nx per emitter length fits within 0.6 % (mean) and 1.6 % (peak); a left-out length is predicted from its neighbours within 0.9 % and 1.6 %. |
| [`transistor_meshsize/npn13G2_coarse_model`](testcases/transistor_meshsize/npn13G2_coarse_model/README.md) | How can a chip model with a 2 to 5 µm mesh still give each transistor's temperature? | The npn13G2's `TRANS` rectangle on `Activ` as its heat source, plus a fixed `R_corr` per transistor size and mesh size (table for Nx = 1 to 10, or a formula: the transistor's own Rth minus the footprint's half-space Rth times a mesh factor). Heated transistors within 0.8 % in layouts as dense as a real LO core and PA; 5 % to 6.5 % too hot (safe side) in a real 60 GHz PA, whose wiring cools the transistor. |
| [`resistors/Rth_vs_PDK`](testcases/resistors/Rth_vs_PDK/README.md) | How do rhigh, rppd and rsil compare with the PDK's thermal model, alone and with wiring, and what does a field oxide of 1.4 W/(m K) (1.1 above) change? | The new oxide values lower Rth by 7 % to 21 %. Resistors of 1 × 4 and 4 × 4 µm are then 1.2 to 1.5 times the PDK value (before 1.4 to 1.9), those of 0.5 × 0.5 and 1 × 1 µm 0.4 to 0.9 times. Metal1 strips on the terminals take 11 % to 32 % off. |
| [`transistor_meshsize/npn13G2_Rth_vs_T_and_P`](testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P/README.md) | What happens to Rth and to the coarse-model method at real power and on a warm chip? | Rth is × 1.25 at 85 °C and × 1.4 at 125 °C; a fixed `R_corr` is then 14 % to 30 % too low. A Kirchhoff transform of `P · R_corr` from the footprint's temperature (silicon share 0.89) keeps heated transistors within 1 % (mean) and 3 % (peak) up to 125 °C and 3 mW per emitter. The 1 mW per emitter of the `npn_vs_PDK` test cases already adds 2 % to 3 %; the coarse-model values are for small power. |
| [`transistor_meshsize/npn13G2_mounting`](testcases/transistor_meshsize/npn13G2_mounting/README.md) | Does the coarse-model method still hold on a thinned die, on a die attach, and with cooling from the top? | `R_corr` is unchanged (within 0.2 %) for silicon down to 20 µm and on a die attach, and within 0.8 % under a pillar that is not wired to the transistor. A via stack and pillar on the emitters (assumed geometry) make the method 3 % to 7 % too hot (safe side). |
| [`chips/FMD_QNC_Stacked_180GHz_PA`](testcases/chips/FMD_QNC_Stacked_180GHz_PA/README.md) | Does a whole tape-out (24 npn13G2, 12 rppd, 1.6 × 1.13 mm) at its design power mesh, solve and give each device a temperature? | Yes, with the coarse device models: 409,000 nodes, 10 minutes for mesh and solve; the transistors run 49 to 50 K above the backside, at 31 mW each. |
| [`chips/radar24_lo_core`](testcases/chips/radar24_lo_core/README.md) | What does it cost to leave the resistors of a whole block out (43 npn13G2, 67 resistors, 860 × 640 µm, each device at its power from a circuit simulation)? | The transistors come out 0.2 to 1.6 K cooler on rises of 4 to 36 K, although the resistors carry 35 % of the power; the model is 20 % smaller and built in less than half the time. But the hottest spots of the block are resistors. |

Three findings apply to every test case:

- The mesh at small heat sources must be fine. At HBT emitters, 0.125 µm gives 6 % to 11 % too low a temperature
  rise; use about 0.03 µm, or several mesh sizes and extrapolate. Where that is too fine (chip models), use the
  footprint and `R_corr` of [`transistor_meshsize/npn13G2_coarse_model`](testcases/transistor_meshsize/npn13G2_coarse_model/README.md).
- Rth depends on the power and on the chip's temperature, because the silicon's conductivity falls with
  temperature. Values with 1 mW per emitter at 298 K are 2 % to 3 % above the small-power value; on a warm chip
  use the rule of [`transistor_meshsize/npn13G2_Rth_vs_T_and_P`](testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P/README.md).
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
simulation. Four test cases (`npn13G2_coarse_model`, `npn13G2_Rth_vs_T_and_P`, `npn13G2_mounting`,
`npn13G2L_V_vs_PDK`) commit only the temperatures, not the meshes and result fields, to keep the repo small. The
whole chip (`chips/FMD_QNC_Stacked_180GHz_PA`) has its meshes and result field as an asset of a GitHub release:
`get_full_run.py` in its folder downloads them.

**Emitter windows on `Cont` (10 December 2026).** An npn13G2's emitter is connected to Metal1 directly over its
emitter windows. The thermal export first drew them on a stackup layer of their own, `EMITTER_CONTACT` (GDS 322), a
copy of `Cont`. The tools now draw them on `Cont` and the stackups have lost that layer. The inputs of all test cases
were converted without new runs: the stackups, the exported layouts (emitter windows moved from GDS 322 to GDS 6)
and the thermal maps. The stored runs are as they were made, so `case.sif`, `thermal_sources.json` and the mesh
files still name `EMITTER_CONTACT`. The thermal model is the same. A model built again gives the same
result within the mesh difference (0.05 % in the mean and 0.1 % in the peak on an npn13G2 with four emitters at
a 2 µm mesh). The
release archives of the two chips hold the layouts and stackups from before.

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
