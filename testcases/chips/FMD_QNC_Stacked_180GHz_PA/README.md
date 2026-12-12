# A whole chip: the stacked 180 GHz power amplifier

A test case for thermal models of whole chips: a real tape-out with 24 heated transistors and 12 resistors on
1.6 × 1.13 mm, at its design power. It is meant to be reused. When a tool or a method changes, this chip shows
whether a whole tape-out still meshes, solves, and gives each device a temperature.

**In short**

- A whole tape-out meshes, solves and gives each device a temperature, with the coarse device models: 408,741 nodes,
  10 minutes for mesh and solve on Linux.
- At the design power (31 mW per npn13G2, from a DC run of one stage) the 24 transistors run 49 to 50 K above the
  backside.
- The full run (meshes and result field) is a release asset: `python get_full_run.py`.

## The design

`FMD_QNC_Stacked_180GHz_PA` from IHP's open tape-outs of the FMD-QNC project
([IHP-GmbH/TO_July2025](https://github.com/IHP-GmbH/TO_July2025/tree/main/FMD_QNC_Stacked_180GHz_PA), shuttle T593,
July 2025, Apache-2.0). A three-stage power amplifier for 169 to 196 GHz, 18.8 dBm saturated output power, 768 mW
DC power (its `specification.rst`). Wafer thickness 200 µm (its `metadata.json`).

Each stage is a stack of four levels: four groups of transistors in series between ground and the supply, so the
same current flows through all four and each takes a quarter of the supply voltage. "Level" is the position in
this series connection (level 1 at ground, level 4 at the supply), not a height in the chip. Each level has two
npn13G2 with 10 emitters, side by side, and one rppd (3 × 12 µm) that feeds the bases. In the layout the pairs sit end to end, like the pair in
`../../transistor_meshsize/npn13G2_coarse_model`.

`build_model.py` downloads the GDS at commit e9df51c830 and checks its SHA-256. It is the tape-out file, with its
density fill.

### Acknowledgement

The power amplifier was designed by Atif Ali ([Atif07Ali](https://github.com/Atif07Ali) on GitHub) at Neural
Semiconductor, within the FMD-QNC project. This test case exists because the design is open: layout, schematic and
specification are in IHP's open tape-out repository under Apache-2.0. Thank you. The design files are not copied
into this repo: `build_model.py` downloads the layout from the source. Everything here beyond the layout (device
powers, thermal model, temperatures) is our own work and no statement by the design's author.

## The power of each device

The repository gives the total (768 mW) and the schematic (`design_data/qucs-s/Stacked_180GHz_PA.sch`), but no
operating point. The schematic shows the bias: VCC 6.4 V, and bases at 1, 2.6, 4.2 and 5.8 V, each through an rppd.
All three stages have the same bias, so they have the same operating point.

`dc/stack_dc.cir` is one stage at DC in ngspice: the four levels in series from ground to VCC, with the
transmission lines and chokes as shorts and the capacitors open. It runs in ngspice with the IHP Open PDK's models
("How to repeat this" below); the output is `dc/stack_dc.log`.

![One stage at DC: four levels of two npn13G2 in series between ground and VCC, each base biased through an rppd](img/pa180_stack.png)

The sketch shows the DC paths only; the transmission lines, chokes and capacitors of the RF circuit are left out.

| Level (1 at ground, 4 at VCC) | V_CE | I_C per transistor | Power per transistor |
| --- | ---: | ---: | ---: |
| 1 | 1.601 V | 19.41 mA | 31.11 mW |
| 2 | 1.601 V | 19.37 mA | 31.03 mW |
| 3 | 1.600 V | 19.32 mA | 30.96 mW |
| 4 | 1.599 V | 19.28 mA | 30.85 mW |

One stage takes 248 mW, the chip 744 mW. That is 3 % below the 768 mW of the specification, which supports the
assumed DC paths. The rppd carry only the base current (91 µA through 1.06 kΩ), 9 µW each. The models use 31 mW
for every npn13G2 and 0 W for the resistors. Which transistor pair is which level is not needed at this spread
(±0.4 %).

The PDK's transistor model includes the transistor's own heating, but not the heat of its neighbours. A chip that
runs warmer than the simulation assumed would draw a little more current.

The stage is written by hand, because the schematic could not be netlisted directly: our Qucs-S installation
placed the PDK symbols' pins elsewhere than the designer's library, so its wires connected nothing.

## The model

`build_model.py` makes the whole chip as one model, `models/pa180/pa180_coarse_h2`:

- Thermal export of the whole chip (klayout_em_export): 36 heat sources on layers 202 to 237, the npn13G2 with
  their `TRANS` footprint. The export keeps only the stackup's layers: the density fill on datatype 22 is not in
  the model.
- The repeated openings of the ground planes filled (`fill_ground_holes`): 852 openings of 0.18 µm in Metal1.
- Stackup `SG13G2_FEM_200um.xml`, a copy of the one in `../../sio2_thermalcond`, with field oxide
  (1.4 W/(m·K)), 200 µm wafer, backside at 298 K, no heat through the chip's edges.
- `device_heat_sources = 'coarse'` at h = 2 µm: each npn13G2 is its footprint plus `R_corr`. Inside the
  footprint, its contacts with the emitter windows and its Metal1 are one block each (the device data's `blocks`),
  and the vias between the same two metal shapes are one rectangle each (`via_rectangles`, on by default in coarse
  models). Both keep the material's share as a fill factor. The rppd stay
  detailed, at 2 µm too. A heated resistor needs a mesh of an eighth of its width for its own peak; unheated (9 µW),
  its temperature is the chip's around it, which 2 µm resolves. The fine mesh would add about 60,000 nodes.
- Vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon.

The export has 224,000 polygons, 90 % of them vias, and 8,269 metal edges stacked on one line in several layers.
It has about 2.4 times the area of the 60 GHz PA of `../../transistor_meshsize/npn13G2_coarse_model`, which meshed
with 152,000 nodes in 9 minutes.

### What a whole chip needs to mesh

A tape-out layout is far more detailed than a thermal model needs, and gmsh cannot mesh it as drawn. Three
settings of the list above make the difference. Use them for your own chip:

| Setting | What it removes | Without it |
| --- | --- | --- |
| Fill the repeated ground-plane openings (`fill_ground_holes`) | hundreds to thousands of small holes in the ground planes | the geometry step runs for a long time (more than 28 minutes on the 60 GHz PA, then stopped) |
| `device_heat_sources = 'coarse'` | the transistors' small shapes: here 240 emitter windows of 0.07 µm, the contacts and Metal1 around them, the via arrays between the lower metals | this chip did not mesh at all: "Could not recover boundary mesh" at every random seed |
| Merge vias (`merge_polygon_size` 2 µm with `fill_factor_correction`) | 200,000 single vias | every via is a volume of its own to mesh |

In coarse mode each transistor is its footprint, with its contacts and its Metal1 as one block each and one
rectangle per via array; each keeps its share of metal as a fill factor. This changes the temperatures little:
against a model without blocks, rectangles and emitter windows, the device rises differ by −0.24 to +0.07 %.

gmsh's 3D step can still fail on a mesh this size ("Could not recover boundary mesh"). gds2palace then tries
again with another random seed by itself, up to three; this chip meshes at the second. You only see it in the
log.

## Results

Solved on 9 December 2026 on a Linux workstation, one Elmer process: `build_model.py`, then `run_models.py`. The
tools were the development versions that became gds2palace 0.14.0 and gds_prepare_for_EM 1.10.1 (gds2palace
e19df11, setupEM e010fbf, klayout_em_export 2d2bff7, gds_prepare_for_EM 4ef8aa7). git has the model and its small
results; the mesh and the result field are a release asset, see "The full run" below.

| | |
| --- | --- |
| Mesh | 408,741 nodes, 3.4 M elements |
| Mesh, solve and device temperatures | 10 min (`run_models.py`) |
| Heat flow through the backside | 0.744 W = 24 × 31 mW |
| Hottest mesh node of the chip | 317.2 K |
| npn13G2 footprints, mean rise | 15.9 to 17.1 K |
| npn13G2 device temperature, mean | 346.7 to 348.1 K (rise 48.7 to 50.1 K) |
| npn13G2 device temperature, peak | 352.6 to 354.0 K (rise 54.6 to 56.0 K) |
| rppd (unheated, detailed) | 303.6 to 304.7 K |

Each transistor adds `R_corr` × P = 938 K/W × 31 mW = 29 K to its footprint at room temperature. On a footprint
at about 315 K the silicon conducts less heat, and the results command scales this with the Kirchhoff transform
(silicon share 0.89, from `../../transistor_meshsize/npn13G2_Rth_vs_T_and_P`): 33 K. That study covers this case:
Nx = 10 at 3 mW per emitter, on a backside up to 125 °C; here it is Nx = 10 at 3.1 mW per emitter. The device runs
about three times as warm above the backside as its footprint. The spread between the 24 transistors is only 1.5 K, since all of them
carry the same power and the stages are alike. At these rises the limits below matter more than the mesh.

![The thermal export of the PA, with the 12 pairs of npn13G2 numbered from left to right](img/pa180_layout.png)

The thermal export (density fill left out), with its 12 pairs of npn13G2: one pair per level of a stage. The rppd
sit next to the pairs. `pairs.csv` has the device temperature rise of each transistor. The pairs at the ends of
the row run coolest (pair 1: 49.1 K, pair 12: 48.7 to 48.8 K), the inner pairs 49.5 to 50.1 K.

The temperatures of all 24 transistors, as the results command writes them (two transistors per pair, each with
31 mW; the pair numbers are those of the picture; rises are above the 298 K backside):

| Pair | Footprint, mean | Device, mean | Device, peak | Rise of the device, mean / peak |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 314.2 and 314.2 K | 347.1 and 347.1 K | 352.9 and 353.0 K | 49.1 to 49.1 K / 54.9 to 55.0 K |
| 2 | 314.8 and 314.9 K | 347.7 and 347.8 K | 353.6 and 353.7 K | 49.7 to 49.8 K / 55.6 to 55.7 K |
| 3 | 314.7 and 314.8 K | 347.6 and 347.8 K | 353.5 and 353.7 K | 49.7 to 49.8 K / 55.5 to 55.7 K |
| 4 | 314.7 and 314.9 K | 347.6 and 347.8 K | 353.5 and 353.7 K | 49.6 to 49.8 K / 55.5 to 55.7 K |
| 5 | 314.9 and 315.1 K | 347.9 and 348.1 K | 353.8 and 354.0 K | 49.9 to 50.1 K / 55.8 to 56.0 K |
| 6 | 315.0 and 315.0 K | 347.9 and 348.0 K | 353.8 and 353.9 K | 49.9 to 50.0 K / 55.8 to 55.9 K |
| 7 | 314.8 and 315.0 K | 347.8 and 347.9 K | 353.6 and 353.8 K | 49.8 to 49.9 K / 55.6 to 55.8 K |
| 8 | 314.7 and 314.9 K | 347.6 and 347.9 K | 353.5 and 353.7 K | 49.6 to 49.9 K / 55.5 to 55.7 K |
| 9 | 315.0 and 315.1 K | 347.9 and 348.1 K | 353.8 and 354.0 K | 49.9 to 50.1 K / 55.8 to 56.0 K |
| 10 | 314.8 and 314.9 K | 347.7 and 347.8 K | 353.6 and 353.7 K | 49.7 to 49.8 K / 55.6 to 55.7 K |
| 11 | 314.6 and 314.7 K | 347.5 and 347.7 K | 353.4 and 353.5 K | 49.5 to 49.7 K / 55.4 to 55.5 K |
| 12 | 313.9 and 314.0 K | 346.7 and 346.8 K | 352.6 and 352.7 K | 48.7 to 48.8 K / 54.6 to 54.7 K |

The footprint is what the coarse model computes; the device temperature is the footprint's plus the correction
described above. All columns are in `models/pa180/pa180_coarse_h2/pa180_coarse_h2_temperatures.csv`, which is also
the table that setupThermal shows for the model.

![Temperature in the plane of the hottest point, from above](img/pa180_temperature.png)

The temperature in the plane of the hottest point (the height of the transistors), seen from above. The footprints are
at 314 to 317 K; between them the chip is about 6 K above the backside, as the unheated rppd show.

**These colours are not the transistors' temperatures.** In a coarse model each transistor is one heated
rectangle, its footprint, and the picture shows what the mesh holds: the footprint, about 17 K above the backside.
The transistor itself is about 50 K above the backside. The results command adds the difference for each
transistor (its power times `R_corr`) and writes the device temperature to `<model>_temperatures.csv`. The two
pictures below show this at the hottest pair.

![The layout around the hottest pair of npn13G2, 90 µm wide](img/pa180_detail_layout.png)

The layout around the hottest pair (pair 9 of the layout picture), 90 × 90 µm: two npn13G2 with 10 emitters end
to end, and above them the rppd that feeds their bases.

![The temperature around the hottest pair, with footprint and device temperature of each transistor](img/pa180_detail_temperature.png)

The same 90 × 90 µm in the coarse model, cut through the footprints. The frames are the two footprints and the
rppd. The colours end at 317 K; the labels give each transistor's device temperature, 348 K on average and 354 K
at its hottest point. Inside a footprint the colours say nothing about the emitters: a detailed model of one
transistor would be needed to see them (`../../transistor_meshsize/npn13G2_coarse_model`).

![Vertical cut along x through the hottest point](img/pa180_section.png)

A vertical cut along x through the hottest point: the heat spreads from the transistors through the 200 µm of
silicon to the backside at 298 K.

## The full run

git has the model and its small results. The full run adds the meshes and the result field, about 400 MB
unpacked: `python get_full_run.py` downloads `pa180_coarse_h2_full_run.zip` (124 MB) from the release
`pa180-full-run-2026-12-09` of this repo, checks its SHA-256 and unpacks it into `models/pa180/pa180_coarse_h2/`.
It is that folder as `run_models.py` left it:

| File | Content |
| --- | --- |
| `pa180_coarse_h2.py`, `.tsimcfg` | the model: script and setupThermal file |
| `thermal_pa180_filled.gds`, `_thermalmap.json` | the layout (export, openings filled) and its thermal map |
| `pa180_coarse_h2_temperatures.csv` | temperature per heat source, device temperature per npn13G2 |
| `elmer_model/pa180_coarse_h2_data/pa180_coarse_h2.msh` | gmsh's mesh (153 MB) |
| `elmer_model/pa180_coarse_h2_data/mesh/` | the same mesh for Elmer (ElmerGrid, 141 MB) |
| `elmer_model/pa180_coarse_h2_data/case.sif`, `elmer_solver.log` | Elmer's input and log |
| `elmer_model/pa180_coarse_h2_data/thermal_results_t0001.vtu` | the temperature field (93 MB) |
| `elmer_model/pa180_coarse_h2_data/thermal_*.dat` | min/max temperature, heat flow, temperature per heat source |

To look at it without running anything:

- **setupThermal:** open `models/pa180/pa180_coarse_h2/pa180_coarse_h2.tsimcfg`, then "View fields": the
  temperature in setupEM's field viewer, with clip planes and the hotspot search.
- **Command line:** `fieldViewer models/pa180/pa180_coarse_h2/elmer_model/pa180_coarse_h2_data/thermal_results_t0001.vtu --source elmer_thermal`.
- **ParaView** opens the same `.vtu`.

**The same model with the tools' windows.** `build_model.py` runs the steps a designer takes, with the same code:

1. KLayout with klayout_em_export: open the tape-out GDS and export the whole chip for a thermal model. This
   writes the export GDS, its thermal map (with the transistors' footprints) and a `.tsimcfg`.
2. Fill the repeated ground-plane openings: `simplify_layout` of the gds2palace MCP with `fill_ground_holes`.
   setupEM's Simplify GDS doesn't offer this yet.
3. setupThermal: open the `.tsimcfg`, set "Device heat sources" to coarse, 31 mW for each npn13G2 and 0 W for the
   rppd, the backside at 298 K, 2 µm at the heat sources. Create Mesh, Start Simulation, then the device
   temperatures are in the log and in `<model>_temperatures.csv`.

## Limits

- The density fill is left out. It is metal, so it spreads heat; the chip comes out warmer than with it.
- The device data of the npn13G2 (`R_corr`) were fitted without the field oxide; this stackup has it.
- The operating point is the bias network's, at room temperature, without RF drive.
- Mesh the whole chip on Linux, or use the full run. On a Windows laptop with the same gmsh (4.15.2) an earlier
  version of this model failed at all three random seeds. It has not been tried on Windows with the current tools.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root. Then, in this folder, with the palace venv:

```bash
# 1. Download the GDS, thermal export, fill the ground plane openings, write the model (about 15 s)
python build_model.py

# 2. Mesh, solve and write the device temperatures (models/pa180/<model>/<model>_temperatures.csv); about
#    10 minutes, on Linux (see Limits). Or skip it: python get_full_run.py
python ../../../run_models.py models/pa180/*

# 3. Figures (img/) and pairs.csv; the temperature views need the result field of step 2
python make_figures.py
```

The DC operating point (`dc/`) is not needed for the steps above; its result is in `build_model.py` (31 mW per
npn13G2). To run it again you need ngspice with the IHP Open PDK set up for it, as the PDK describes: `PDK_ROOT`
and `PDK=ihp-sg13g2` set, the PDK's `libs.tech/ngspice/.spiceinit` copied to your home folder, and the PDK's
Verilog-A models compiled (`libs.tech/verilog-a/openvaf-compile-va.sh`). Then:

```bash
cd dc
ngspice -b stack_dc.cir > stack_dc.log
```

The committed log is from ngspice 47; ngspice 45.2 gives the same numbers. The
[IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container has ngspice and the PDK ready, if you
prefer that to an installation.

| File | Content |
| --- | --- |
| `build_model.py` | download, export, fill, model folders |
| `make_figures.py`, `img/`, `pairs.csv` | the figures (overview and the detail around the hottest pair), and the device temperatures per transistor pair |
| `get_full_run.py` | downloads the full run (meshes, result field) from the release |
| `SG13G2_FEM_200um.xml` | the stackup (copy from `../../sio2_thermalcond`) |
| `dc/stack_dc.cir`, `dc/stack_dc.log` | the DC operating point of one stage |
| `layout/`, `models/` | made by `build_model.py`, not in git apart from the model scripts and results |
| `models/pa180/pa180_coarse_h2/<model>_temperatures.csv` | per heat source its temperature, per npn13G2 its device temperature |
