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

Each stage is a stack of four levels. Each level has two npn13G2 with 10 emitters, side by side, and one rppd
(3 × 12 µm) that feeds the bases. In the layout the pairs sit end to end, like the pair in
`../../transistor_meshsize/npn13G2_coarse_model`.

`build_model.py` downloads the GDS at commit e9df51c830 and checks its SHA-256. It is the tape-out file, with its
density fill.

## The power of each device

The repository gives the total (768 mW) and the schematic (`design_data/qucs-s/Stacked_180GHz_PA.sch`), but no
operating point. The schematic shows the bias: VCC 6.4 V, and bases at 1, 2.6, 4.2 and 5.8 V, each through an rppd.
All three stages have the same bias, so they have the same operating point.

`dc/stack_dc.cir` is one stage at DC in ngspice: the four levels in series from ground to VCC, with the
transmission lines and chokes as shorts and the capacitors open. It was run with ngspice-47 and the IHP PDK models
of the IIC-OSIC-TOOLS container (`hpretl/iic-osic-tools`, image of 2026-10-15) on hpz2; the output is
`dc/stack_dc.log`.

| Level (from ground) | V_CE | I_C per transistor | Power per transistor |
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

The schematic could not be netlisted directly: Qucs-S (in the same container) placed the PDK symbols' pins
elsewhere than the designer's library, so its wires connect nothing. Hence the hand-written stage.

## The model

`build_model.py` makes the whole chip as one model, `models/pa180/pa180_coarse_h2`:

- Thermal export of the whole chip (klayout_em_export): 36 heat sources on layers 202 to 237, the npn13G2 with
  their `TRANS` footprint. The export keeps only the stackup's layers: the density fill on datatype 22 is not in
  the model.
- The repeated openings of the ground planes filled (`fill_ground_holes`): 852 openings of 0.18 µm in Metal1.
- Stackup `SG13G2_FEM_200um.xml`, a copy of the one in `../../sio2_thermalcond`, with field oxide
  (1.4 W/(m·K)), 200 µm wafer, backside at 298 K, the chip's edges adiabatic.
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

## Results

Solved on 9 December 2026 on hpz2 (Linux), with the tools of the branches `coarse-thermal` (gds2palace e19df11,
setupEM e010fbf, klayout_em_export 2d2bff7) and gds_prepare_for_EM 4ef8aa7: `build_model.py`, then
`run_models.py`. One Elmer process, iterative solver. Against the earlier runs of the same day (gds2palace 1843b79
and bb01c40), the device rises differ by −0.04 to +0.08 K: those had the transistors' Metal1 blocks without their
fill factor (solid Metal1), and gds2palace now joins the shapes of a metal layer in 2D, which makes the mesh a
little different. git has the model and its small results; the mesh and the result field are a release asset, see
"The full run" below.

| | |
| --- | --- |
| Mesh | 408,741 nodes, 3.4 M elements, at gmsh's second random seed |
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

![Temperature in the plane of the hottest point, from above](img/pa180_temperature.png)

The temperature in the plane of the hottest point (the transistors' level), seen from above. The footprints are
at 314 to 317 K; between them the chip is about 6 K above the backside, as the unheated rppd show.

![Vertical cut along x through the hottest point](img/pa180_section.png)

A vertical cut along x through the hottest point: the heat spreads from the transistors through the 200 µm of
silicon to the backside at 298 K.

### Getting the whole chip to mesh

The chip did not mesh with the transistors as drawn. gmsh's 3D step stopped with "Could not recover boundary
mesh" at every random seed, and the last fallback (HXT) crashed. Meshing parts of the chip found the cause in the
lower stack at the transistors: 240 emitter windows of 0.07 µm, the small contacts and Metal1 around them, and the
via arrays between the lower metals.

| Diagnostic run (removed) | What changed | Result |
| --- | --- | --- |
| `full_fused` | each heat source one volume | failed at seeds 1 to 3, HXT crashed |
| `full_merged` | plus the emitter windows as one block | failed the same way |
| `full_noemit` | no emitter windows at all | meshed at seed 2, but gmsh wrote 18 elements on node 0, which crashed ElmerGrid |
| `noemit_guard` | the same, with gds2palace's new check for such elements | 430,474 nodes at seed 2, 47 min |
| `v1_blocks` | contacts with emitter windows and Metal1 as one block per transistor | 425,239 nodes at seed 2, 42 min |
| `v2_viarects` | plus via rectangles | 407,349 nodes at seed 1, 36 min |
| `full_blocks` | the same as committed in gds2palace (bb01c40) | 403,987 nodes at seed 1, 20 min |
| `pa180_coarse_h2` | gds2palace e19df11: metal layers joined in 2D, Metal1 blocks with their fill factor | 408,741 nodes at seed 2, 9 min |

The blocks and via rectangles change the temperatures little. `noemit_guard` has neither, and no emitter windows.
Against it, each transistor's device rise differs by −0.24 to +0.07 %, and its footprint rise by −0.64 to +0.19 %.
The device data were refitted with blocks and rectangles (`../../transistor_meshsize/npn13G2_coarse_model`,
"Refit with device blocks and via rectangles" in its `DETAILS.md`). The refit moves the device rises here by
+0.07 %.

The last row is the committed run. gds2palace builds it in about half the time: it joins the shapes of each metal
layer in 2D instead of with gmsh's 3D Boolean operations. Its first random seed fails ("Could not recover boundary
mesh"), the second meshes. Which seed works depends on details such as the order of the shapes (gds2palace issue
136); gds2palace tries seeds 1 to 3, then HXT.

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
- The whole chip doesn't mesh on Windows. On a Windows laptop with the same gmsh (4.15.2), the same model failed
  at gmsh's random seeds 1, 2 and 3 ("Could not recover boundary mesh"), and HXT, the last fallback, crashed. On
  Linux it meshes (at the second seed since gds2palace joins metal layers in 2D; not tried again on Windows since).
  Mesh it on Linux, or use the full run.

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

The DC operating point (`dc/`), in the IIC-OSIC-TOOLS container:

```bash
docker run --rm -v $PWD/dc:/work -w /work --entrypoint bash hpretl/iic-osic-tools:latest -lc "ngspice -b stack_dc.cir"
```

| File | Content |
| --- | --- |
| `build_model.py` | download, export, fill, model folders |
| `make_figures.py`, `img/`, `pairs.csv` | the figures, and the device temperatures per transistor pair |
| `get_full_run.py` | downloads the full run (meshes, result field) from the release |
| `SG13G2_FEM_200um.xml` | the stackup (copy from `../../sio2_thermalcond`) |
| `dc/stack_dc.cir`, `dc/stack_dc.log` | the DC operating point of one stage |
| `layout/`, `models/` | made by `build_model.py`, not in git apart from the model scripts and results |
| `models/pa180/pa180_coarse_h2/<model>_temperatures.csv` | per heat source its temperature, per npn13G2 its device temperature |
