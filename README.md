# Thermal simulation of IHP SG13G2 layouts

How warm does each transistor and resistor of a chip get? This repo computes it from the layout: steady-state heat
conduction in the IHP SG13G2 BiCMOS process, with open tools.

- **In:** a layout (GDS) and the power of each device.
- **Out:** the temperature of each device, and its thermal resistance Rth = ΔT / P.
- **How far to trust it:** every test case here compares the simulation with the PDK's models, with a measurement
  or with a finer simulation, and its README says what comes out.

Words such as footprint, `R_corr` or fine and coarse model are explained in the [glossary](#glossary).

![Two transistors of a power amplifier in a chip model: the colours are the model's temperatures, the labels each transistor's own temperature](testcases/chips/FMD_QNC_Stacked_180GHz_PA/img/pa180_detail_temperature.png)

Two of the 24 transistors of a 180 GHz power amplifier, from a model of the whole chip
([`chips/FMD_QNC_Stacked_180GHz_PA`](testcases/chips/FMD_QNC_Stacked_180GHz_PA/README.md)).

The steps, and the tool for each:

| Step | Tool | Result |
| --- | --- | --- |
| 1. Layout | KLayout, IHP-Open-PDK | the chip or a single device as GDS |
| 2. Thermal export | klayout_em_export | one heat source per device and the model region, as GDS layers |
| 3. Model | gds2palace, setupThermal | a 3D mesh (gmsh) and the input for the solver |
| 4. Solve | Elmer FEM | the temperature field |
| 5. Read out | setupEM | the temperature of each device as a CSV file |

## Where to start

| You want to … | Start here |
| --- | --- |
| see the device temperatures of a whole chip | [`chips/FMD_QNC_Stacked_180GHz_PA`](testcases/chips/FMD_QNC_Stacked_180GHz_PA/README.md) |
| know how well the simulation agrees with the PDK and with measurements | [`npn_vs_PDK`](testcases/npn_vs_PDK/README.md) |
| understand how a chip model gets by without a fine mesh at every transistor | [`transistor_meshsize`](testcases/transistor_meshsize/README.md) |
| run a model yourself | [Getting started](#getting-started), then [`npn_vs_PDK/npn13G2_Rth_vs_Nx`](testcases/npn_vs_PDK/npn13G2_Rth_vs_Nx/README.md), a small test case |

## What we found

1. **The mesh at a transistor's heat sources must be very fine.** At the emitters of an HBT, a 0.125 µm mesh gives
   a temperature rise 6 % to 11 % too low. Use about 0.03 µm, or several mesh sizes and extrapolate.
2. **A chip can't be meshed that finely, and doesn't have to be.** In a chip model each transistor is one heated
   rectangle on a 2 µm mesh, and a correction per transistor (`R_corr`) is added afterwards. Heated transistors
   come out within 0.8 % of a fine model; metal wired onto a transistor makes the method 5 % to 7 % too hot, the
   safe side. Without these coarse device models a whole tape-out did not mesh at all.
3. **Simulation and PDK agree for some devices and not for others.** npn13G2 with many emitters and npn13G2L with
   2.5 µm emitters: within 3 % to 5 %. For the npn13G2V the simulation is from 37 % below to 57 % above the PDK;
   for resistors it is 0.4 to 1.5 times the PDK value (with the oxide values under test, 1.4 W/(m·K) in the field oxide). Where they differ, we
   can't say which side is right: we have no measurement of these devices to decide it.
4. **Rth is not one number.** Silicon conducts heat less well when it is warm: on a chip at 85 °C Rth is 1.25
   times its room-temperature value, at 125 °C 1.4 times. Already 1 mW per emitter adds 2 % to 3 %.
5. **The silicon value matters, and it is not the textbook one.** The stackup uses IHP's fitted thermal
   conductivity of silicon, 83 W/(m·K) at 300 K, not 130 to 156 W/(m·K). With it, our flow reproduces the measured
   Rth of two SG13S HBTs within 1 % and 6 %.

## The test cases

Each test case is a study that can be repeated, with its own README: the question, the model, the results, what we
learn.

### 1. Single transistors against the PDK and a measurement

Overview with the main figures: [`testcases/npn_vs_PDK`](testcases/npn_vs_PDK/README.md).

| Test case | Question | Answer in one line |
| --- | --- | --- |
| [`npn13G2_Rth_vs_Nx`](testcases/npn_vs_PDK/npn13G2_Rth_vs_Nx/README.md) | Does the simulated Rth of the npn13G2 match the PDK model? | Within 3 % for 8 and 10 emitters, 14 % below the PDK for one. |
| [`SG13S_HBT_paper_check`](testcases/npn_vs_PDK/SG13S_HBT_paper_check/README.md) | Does our flow reproduce the measured Rth of two SG13S HBTs? | Yes, 1 % and 6 % below the measurement (the silicon value was fitted to these measurements). |
| [`npn13G2L_V_vs_PDK`](testcases/npn_vs_PDK/npn13G2L_V_vs_PDK/README.md) | And the npn13G2L and npn13G2V? | npn13G2L at 2.5 µm within 5 %; npn13G2V from 37 % below to 57 % above the PDK. |
| [`npn13G2L_V_Rth_grid`](testcases/npn_vs_PDK/npn13G2L_V_Rth_grid/README.md) | What is Rth over the whole size range of these two, and can sizes be interpolated? | 88 sizes simulated; interpolation within 0.9 %. |

### 2. Transistors in a chip model

Overview and the method in three steps: [`testcases/transistor_meshsize`](testcases/transistor_meshsize/README.md).

| Test case | Question | Answer in one line |
| --- | --- | --- |
| [`npn13G2_coarse_model`](testcases/transistor_meshsize/npn13G2_coarse_model/README.md) | How can a model with a 2 µm mesh still give each transistor's temperature? | One heated rectangle per transistor plus `R_corr`: within 0.8 % of a fine model. |
| [`npn13G2_Rth_vs_T_and_P`](testcases/transistor_meshsize/npn13G2_Rth_vs_T_and_P/README.md) | What changes at real power and on a warm chip? | Rth × 1.25 at 85 °C; a rule for the correction keeps the method within 1 % up to 125 °C. |
| [`npn13G2_mounting`](testcases/transistor_meshsize/npn13G2_mounting/README.md) | Does the method hold on a thinned die, a die attach, with a pillar on top? | Yes within 0.2 % to 0.8 %; 3 % to 7 % too hot where a via stack or pillar sits on the emitters. |

### 3. Resistors

Overview: [`testcases/resistors`](testcases/resistors/README.md).

| Test case | Question | Answer in one line |
| --- | --- | --- |
| [`Rth_vs_PDK`](testcases/resistors/Rth_vs_PDK/README.md) | How do rhigh, rppd and rsil compare with the PDK's thermal model, and what do other oxide values change? | 0.4 to 1.5 times the PDK value; the oxide values under test (1.4 W/(m·K) in the field oxide, 1.1 above) lower Rth by 7 % to 21 %. |
| [`Rth_vs_PDK_localFOX`](testcases/resistors/Rth_vs_PDK_localFOX/README.md) | Is field oxide only under the resistors enough in the stackup? | Yes: the same Rth within 0.5 %. |

### 4. Whole chips

Overview with both chips side by side: [`testcases/chips`](testcases/chips/README.md).

| Test case | Question | Answer in one line |
| --- | --- | --- |
| [`FMD_QNC_Stacked_180GHz_PA`](testcases/chips/FMD_QNC_Stacked_180GHz_PA/README.md) | Does a whole tape-out (24 npn13G2, 1.6 × 1.13 mm) mesh, solve and give each device a temperature? | Yes, in 10 minutes; the transistors run 49 to 50 K above the backside at 31 mW each. |
| [`radar24_lo_core`](testcases/chips/radar24_lo_core/README.md) | What does it cost to leave the resistors of a block out (43 npn13G2, 67 resistors)? | The transistors come out 0.2 to 1.6 K cooler, but the hottest spots of the block are resistors. |

Both chips are open designs by others; their READMEs name the authors.

### More

- Background notes on material data: [`fundamentals/`](fundamentals/), for example the
  [thermal conductivity of SiO2](fundamentals/material_properties/SiO2_thermal_conductivity.md).
- How the chip-model method came into the tools (gds2palace, setupThermal, the KLayout export), a finished plan:
  [setupThermal_integration_plan.md](setupThermal_integration_plan.md).

## Glossary

The words that the READMEs use, in the order in which a model is built.

| Term | Meaning here |
| --- | --- |
| Stackup | The layers of the process as an XML file: each metal, via, oxide and the silicon, with its height and thermal conductivity. gds2palace builds the 3D model from the layout and the stackup. |
| pcell | A parameterised device layout of the PDK, for example `npn13G2` with its number of emitters. |
| Nx | The number of emitters of an npn transistor, side by side. |
| Heat source | The volume in the model where a device's power is put in. |
| Heat bars | The heat sources of a transistor as the PDK marks them: one small rectangle below each emitter (0.17 × 1.0 µm for the npn13G2), in the top 40 nm of the silicon. |
| Thermal export | The step in KLayout (klayout_em_export) that writes the layout for the model: each device's heat source on a layer of its own, the model region, and a list of which heat source is which device. |
| Thermal map | That list: the file `_thermalmap.json` next to an exported layout. |
| Backside | The bottom of the silicon. In most models it is held at 298 K and is the only place where heat leaves. |
| Mesh size, h | The size of the mesh cells at the heat sources, in µm. Farther away the mesh gets coarser by itself. |
| Fine model, detailed model | A model with the heat bars as heat sources and a mesh fine enough for them (about 0.03 µm). Right for one device, far too large for a chip. |
| Coarse model | A chip-sized model with a mesh of about 2 µm, in which each transistor is one heated rectangle, its footprint. |
| Footprint | That rectangle: the transistor's outline as the PDK draws it on its `TRANS` layer. |
| Rth | Thermal resistance, Rth = ΔT / P: the temperature rise of a device above the backside per watt it dissipates, in K/W. |
| Mean and peak | ΔT from the average temperature of a device's heat source, or from its hottest point. The READMEs give both; the peak depends more on the mesh. |
| `R_corr` | The correction a coarse model needs per transistor, in K/W: the device is warmer than its footprint by its power times `R_corr`. |
| Device temperature | The temperature of the transistor itself. In a fine model the heat source's own; in a coarse model the footprint's plus the correction. |
| Silicon share | One fitted number (0.89) in the correction for a warm chip: how strongly `R_corr` follows the silicon's temperature-dependent conductivity. |
| Field oxide | The 0.4 µm of oxide between the polysilicon resistors and the silicon. |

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
simulation. To keep the repo small, some test cases commit only the temperatures, not the meshes and result fields:
`npn13G2L_V_vs_PDK`, `npn13G2L_V_Rth_grid`, the three test cases in `transistor_meshsize` and the two in
`resistors`. The two chips have their meshes and result fields as assets of a GitHub release: `get_full_run.py` in
each chip's folder downloads them.

The stored runs (`case.sif`, `thermal_sources.json`, the mesh files) name a stackup layer `EMITTER_CONTACT` that the
stackups no longer have: the tools now draw the emitter windows of an npn13G2 on `Cont`. The model is the same; a
model built again agrees within 0.05 % (mean) and 0.1 % (peak), checked on an npn13G2 with four emitters at a 2 µm
mesh. The release archives of the two chips still hold the layouts and stackups with that layer.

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
`models/Nx4/*` the models of one device. It expands `*` itself, so the same command works in PowerShell. A model of a
single device takes a few seconds, the finest meshes up to 30 s; a whole chip takes 10 to 20 minutes.

## Using Claude Code

`.mcp.json` starts the gds2palace MCP server for Claude Code (inspecting layouts and stackups, mesh size suggestions,
model generation), with the Python in `GDS2PALACE_PYTHON` (see [SETUP.md](SETUP.md)). [CLAUDE.md](CLAUDE.md) holds
the conventions of this repo for Claude Code, including the rules for new test cases.

## Licence

The scripts, texts, figures and results of this repo are under the Apache License 2.0, see [LICENSE](LICENSE).

- The device layouts in the test cases are made from pcells of the
  [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK), which is under Apache-2.0 as well.
- The layouts of the two chip designs in `testcases/chips` are not in this repo: the scripts download them from
  their authors' repositories, where they are under Apache-2.0. The circuit decks in each chip's `dc/` folder are
  made from those designs' schematics and netlists. Each chip's README names the author.
