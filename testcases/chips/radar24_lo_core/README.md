# A whole block with and without its resistors: the LO core of a 24 GHz radar chip

A chip can have many resistors. Each of them makes the thermal model larger, and it is tempting to leave them out
and heat only the transistors. This test case shows on a real block what that costs and what it saves: 43
transistors and 67 resistors on 860 × 640 µm, each at its own power from a circuit simulation.

The report goes step by step: the design, the power of each device, the two models, the results.

**In short**

- The resistors carry 35 % of the block's power (52 of 148 mW). They are not small.
- Leaving them out still changes the transistor temperatures little: 0.2 to 1.6 K less, on rises of 4 to 36 K.
  A transistor's temperature is mostly its own heat.
- The model without resistors is 20 % smaller and is built in less than half the time (7 instead of 16 minutes).
  Nearly all of that time is building the model; Elmer solves either one in under a minute.
- But the hottest spots of the block are resistors, and the model without them cannot show that.

## Step 1: The design

`lo_core` is the local-oscillator block of an open-source 24 GHz FMCW radar transceiver in IHP SG13G2
([nySe08/radar-chip-24ghz](https://github.com/nySe08/radar-chip-24ghz), Apache-2.0, a student project; the block
is signed off with IHP's DRC and LVS decks, it was not fabricated). It holds a VCO with its tank coil, emitter
followers, pre-drivers for the RX and TX LO with their coils, and a divider by four with its driver.

`build_model.py` downloads five files at commit 6cfe295ac8 and checks their SHA-256: the layout
(`lo_core.gds`), the database of its LVS run (`lo_core.lvsdb`), its LVS netlist (`lo_core_lvs.cdl`) and the
designer's two netlists with wiring (`vco_locore_post.sp`, `vco_locore_hyb.sp`).

### Acknowledgement

The radar transceiver is the work of Bora Alkan ([nySe08](https://github.com/nySe08) on GitHub), an independent
student project (M.Sc. Electrical Engineering, TU/e), published under Apache-2.0. This test case is only possible
because the project is open down to the LVS database and the post-layout netlists: they give every device its
name and its power. Thank you. The design files are not copied into this repo: `build_model.py` downloads them
from the source. The circuit runs, the thermal models and every conclusion here are our own work, on one block
taken out of its chip, and no statement by the designer.

![The layout of the LO core, with the device of highest power named in each cluster](img/lo_layout.png)

The thermal export of the block. The three coils sit in openings of the Metal4 ground plane. The names mark the
device of highest power in each cluster of devices (step 3).

| Devices | Count |
| --- | ---: |
| npn13G2 (1 to 10 emitters) | 43 |
| rppd | 55 |
| rhigh | 12 |
| sg13_lv_nmos | 1 |

## Step 2: The power of each device

A thermal model needs one power per device. The design's repository gives none, so they come from a circuit
simulation of the block's own netlist. The steps:

**2a. Pick the netlist.** The design has three netlists of this block, all with the same device names
(`Qvco_6`, `Rvco_tail`, ...). These are the names the LVS database links to the layout, so each power finds its
device later.

- `lo_core_lvs.cdl`, the LVS netlist: the devices and their nodes, no wiring.
- `vco_locore_post.sp`: the same plus the inductance, resistance and capacitance of every significant route.
- `vco_locore_hyb.sp`, the designer's final model: the routes' inductance and resistance, with the capacitances
  of a KLayout-PEX extraction.

The models use the powers from the hybrid netlist. The other two serve as a comparison (2f).

**2b. Put a current meter in each device lead.** ngspice reports the current of a voltage source. The deck
generators (`dc/make_post.py` for the designer's netlists, `dc/make_dc.py` and `dc/make_tran.py` for the LVS
netlist) therefore put a 0 V source into the collector and base lead of every transistor and into one lead of
every resistor. The power of a device is then the sum of current times voltage over its leads:

![A 0 V source in each lead measures its current; the power is current times voltage](img/lo_probe.png)

**2c. Bias it as the designer does.** VCC 2.5 V, VTUNE 1.25 V, BSEL 0 V (the upper band), as in the designer's
testbench `phased_chip/lo_core_post_tb.spice`.

**2d. First run: the DC operating point** (`dc/lo_dc.cir`, output `dc/lo_dc.log`, LVS netlist). Coils are
shorts, capacitors and the varactor are open. The block takes 57.5 mA, 143.7 mW. This is the circuit at rest: the
VCO does not oscillate, the divider does not toggle.

**2e. The running circuit** (`dc/lo_hyb.cir`, output `dc/lo_hyb.log`, hybrid netlist). A transient of 20 ns
with the designer's coil models, the PDK's MIM capacitors and varactor, and the designer's start-up kick. The
divider outputs drive 10 pF and 50 Ω each, as in the designer's testbench; the RX and TX LO outputs are open.
Each device's power is the average of current times voltage over the last 4 ns.

![The running circuit: VCO tank voltage, divider output and supply current over 0.4 ns](img/lo_waves.png)

The VCO runs at 24.17 GHz, in the design's band, with 3.9 V peak to peak across the tank. The divider gives a
quarter of that (6.04 GHz) at 0.8 V peak to peak across its two loads. The block takes 60.2 mA on average,
150.5 mW. Of these, 148.2 mW are in the devices of the model; the rest is in the coils, the wiring and the loads.

All runs were made with ngspice-47 and the models of the IHP Open PDK ("How to repeat this" below).

**2f. Compare the runs.** The same transient was also run with the LVS netlist (`dc/lo_tran.cir`) and the
post-layout netlist (`dc/lo_post.cir`). `powers.csv` has all four powers for every device.

| Circuit run | VCO frequency | Supply current | Power in the devices | Share of the resistors | `Rvco_tail` |
| --- | ---: | ---: | ---: | ---: | ---: |
| DC operating point | (at rest) | 57.5 mA | 143.7 mW | 27 % | 2.65 mW |
| LVS netlist, running | 30.8 GHz | 63.4 mA | 154.9 mW | 38 % | 5.70 mW |
| Post-layout netlist, running | 27.6 GHz | 53.9 mA | 133.5 mW | 35 % | 6.17 mW |
| Hybrid netlist, running (in the models) | 24.2 GHz | 60.2 mA | 148.2 mW | 35 % | 5.95 mW |

By device kind, at rest and running (hybrid netlist):

| Device kind | At DC | Running |
| --- | ---: | ---: |
| npn13G2 (43) | 104.1 mW | 96.4 mW |
| rppd (55) | 39.0 mW | 50.9 mW |
| rhigh (12) | 0.6 mW | 0.7 mW |
| nmos (1) | 0.0 mW | 0.2 mW |
| All devices | 143.7 mW | 148.2 mW |

- **Running, the circuit moves power from the transistors into the resistors:** their share goes from 27 % to
  35 %. A DC operating point is not enough for the powers of this block.
- **The largest change is the VCO's tail resistor** (`Rvco_tail`), from 2.7 to 6.0 mW. The oscillation lifts
  the tail node: 1.0 V across the resistor on average. All three running circuits give about 6 mW.
- **The wiring matters for some devices.** Without it (LVS netlist) the VCO runs at 30.8 GHz, and five
  resistors of the pre-drivers and the divider driver (`RPRX_t`, `RPTX_t`, `RDDV_t`, `RDDV_d1`, `RDDV_d2`) take
  1.5 to 2.3 times the power they take with the hybrid netlist.

**2g. Check against the design's own numbers.** The design's README gives 128 to 145 mA. That is the supply
current of the designer's whole testbench (`phased_chip/quick_lopost.py`): the LO core together with four channel
drivers, two PA drivers, two PAs, four LNAs and four mixers on one supply. There is no figure for the LO core
alone to compare with. The VCO frequency is in the band of 24.0 to 24.25 GHz. The divider output is specified at
−7.1 dBm or more at the worst corner; this run gives about −4 dBm per side at the typical corner.

## Step 3: Where the power is

![The devices above 1 mW, by their power in the running circuit](img/lo_powers.png)

38 devices dissipate more than 1 mW: 26 transistors and 12 resistors. The two largest are transistors of the
divider's output stage (10.4 mW each), but three resistors follow right behind them with about 6 mW. 26 of the
67 resistors stay below 0.1 mW.

![Every device at its place on the block, the circle's area is its power](img/lo_power_map.png)

On the block, each group of transistors has resistors of similar power next to it. The pale shapes are the
TopMetal2 of the layout (wiring and the three inductors), drawn for orientation only.

## Step 4: The two models

`build_model.py` makes the block twice, with the same settings:

| Model | Heat sources | Power |
| --- | --- | ---: |
| `lo_all` | all 111 devices, each at its power | 148.2 mW |
| `lo_nores` | the 43 npn13G2 and the nmos at the same powers, the resistors left out | 96.6 mW |

- **Thermal export** of the whole block (klayout_em_export) with the instance names from the LVS database. For
  `lo_nores` with "resistors as heat sources" switched off: the resistors get no heat source and their polysilicon
  is not drawn; their metal and contacts stay.
- **Powers by name:** `build_model.py` reads the `POWER` lines of `dc/lo_hyb.log` and gives each heat source the
  power of its instance.
- **Ground plane openings filled** (`fill_ground_holes`): the Metal4 plane has 9,045 repeated small openings
  (3.5 × 3.5, 8 × 8 and 3 × 10 µm). Filled, the plane is one shape. The three coil openings stay.
- **Stackup** `SG13G2_FEM_200um.xml`, a copy of the one in `../../sio2_thermalcond`, with field oxide, backside
  at 298 K, no heat through the block's edges. The 200 µm wafer is an assumption: the design gives no thickness.
- **`device_heat_sources = 'coarse'` at 2 µm:** each npn13G2 is its footprint plus the device correction
  `R_corr`. Resistors and the nmos stay detailed, at 2 µm too.
- Vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon.

## Step 5: Results

Solved on 10 December 2026 on a Linux workstation, one Elmer process per model. The tools were the development
versions that became gds2palace 0.14.0 and gds_prepare_for_EM 1.10.1 (gds2palace 5e53e1e, setupEM e5adc82,
klayout_em_export 51a5ee7, gds_prepare_for_EM 4ef8aa7). Both meshed at the first attempt.

| | `lo_all` | `lo_nores` |
| --- | ---: | ---: |
| Heat sources | 111 | 44 |
| Mesh nodes | 171,498 | 137,605 |
| Heat flow through the backside | 148.2 mW | 96.6 mW |
| Hottest mesh node | 469.6 K (a resistor) | 307.2 K |
| npn13G2 device temperature rise, mean | 4.0 to 35.9 K | 3.5 to 34.4 K |
| Memory | 2.4 GB | 2.2 GB |

### Time

| | `lo_all` | `lo_nores` |
| --- | ---: | ---: |
| Model building in gds2palace (geometry, mesh, Elmer's input) | 15 min 51 s | 7 min 15 s |
| of this, gmsh meshing | 1 min 24 s | 1 min 4 s |
| Elmer solve | 51 s | 33 s |
| Total, with the device temperatures | 16 min 42 s | 7 min 48 s |

The total is the wall time of `run_models.py`, the Elmer time is from Elmer's log, the meshing time from gmsh's
messages; model building is the total less the Elmer time. Nearly all the time goes into the geometry,
before gmsh meshes it. With the resistors it takes twice as long.
The three models of this report ran side by side on one machine; two side by side took 12 min 51 s and
6 min 46 s in an earlier run.

### The transistors

![Device temperature rise of each npn13G2, with all devices heated and with the resistors left out](img/lo_compare.png)

Without the resistors every transistor comes out cooler, by 0.2 to 1.6 K. For the hottest transistors
(`Qdiv_o1`, `Qdiv_o2`, 36 K) that is 4 %; the largest relative change is 14 %, on a transistor that rises only
4 K. `transistors.csv` has both values for each transistor.

The reason is in how a transistor's temperature is made up. Its footprint rises 1.3 to 9.7 K above the backside,
from all the heat around it. The transistor itself adds its own power times `R_corr` on top, 1.5 to 26.3 K. Leaving
the resistors out changes only the first part.

![Temperature at the transistors' level without the resistors, from above](img/lo_temperature_nores.png)

`lo_nores`, seen from above at the level of the hottest point: the footprints of the transistors, at most 9.2 K
above the backside.

**These colours are not the transistors' temperatures.** In a coarse model each transistor is one heated
rectangle, its footprint, and the picture shows what the mesh holds. The transistor itself is hotter: the results
command adds its power times `R_corr` and writes the device temperature to `<model>_temperatures.csv`. The detail
of the divider's output stage shows both numbers side by side (`lo_all`, the model with all devices):

![The layout around the divider's output stage, 90 µm wide, devices above 1 mW named](img/lo_detail_divider_layout.png)

The layout around the hottest transistors, `Qdiv_o1` and `Qdiv_o2`, 90 × 90 µm. The devices above 1 mW are named:
four transistors and four resistors.

![The temperature around the divider's output stage, with footprint and device temperature of each transistor](img/lo_detail_divider_temperature.png)

The same 90 × 90 µm in the coarse model, at the transistors' level. Solid frames are transistor footprints,
dashed frames resistors. The footprints of `Qdiv_o1` and `Qdiv_o2` are at 308 K in the picture; the transistors
are at 334 K on average and 338 K at their hottest point. Inside a footprint the colours say nothing about the
emitters. The resistors are in the model as drawn, so their colours are close to their own temperature, but on a 2 µm
mesh that reads too cool (see the verification section).

### The resistors

![Hottest point of each resistor above the backside, against its power](img/lo_resistors.png)

In `lo_all` six resistors are hotter than the hottest transistor. The VCO's tail resistor is the hottest spot of
the block: 6.0 mW in 2 × 1.03 µm of polysilicon, 172 K above the backside at its hottest point. The two `Ref`
resistors follow with 96 to 97 K.

A 2 µm mesh does not resolve a resistor of 1 to 2 µm, so these numbers are a pointer only. The last section,
"Verification: the hot resistors", repeats the model with a fine mesh at the resistors and compares with the PDK's
own thermal model: the resistors come out hotter still. The power density alone says that this resistor deserves
a look: 2.9 mW/µm².

![Temperature at the level of the hottest point with all devices heated, from above](img/lo_temperature_all.png)

`lo_all` in the same view. The colour scale now ends at 470 K, so the picture shows only the few small hot
resistors; everything else is at the cold end of the scale. A closer look at the hottest of them:

![The layout around the VCO's tail and reference resistors, 130 µm wide, devices above 1 mW named](img/lo_detail_vco_layout.png)

The layout around the VCO's tail resistor and the two `Ref` resistors, 130 × 130 µm, with the devices above 1 mW
named.

![The temperature around the VCO's tail and reference resistors](img/lo_detail_vco_temperature.png)

The same 130 × 130 µm in `lo_all`, at the transistors' level. Each resistor is a spot of a few µm; the labels
give its mean and its hottest point in this model. The cut lies just below the resistors, in the field oxide, so
the colours stay below the labels' values. The two emitter followers between them (`Qef_1`, `Qef_2`) hardly show: their footprints
are at 300 K, the transistors at 308 K.

### What this means for "resistors as heat sources"

- For the **transistor temperatures**, leaving the resistors out is a small error here, and it more than halves
  the time.
- It is safe only when the resistors really carry little power. Check that in the circuit simulation first, as in
  step 2. Here they carry 35 %, and the error is still small only because the transistors' own heat dominates.
- A model without resistors says nothing about the resistors. Here they are the hottest devices.

## The full run

git has the models and their small results. The full run adds the meshes and the result fields, about 290 MB
unpacked: `python get_full_run.py` downloads `lo_core_full_run.zip` (94 MB) from the release
`lo-core-full-run-2026-12-10-hybrid` of this repo, checks its SHA-256 and unpacks it into `models/lo/`. It holds both
model folders as `run_models.py` left them:

| File (per model) | Content |
| --- | --- |
| `<model>.py`, `.tsimcfg` | the model: script and setupThermal file |
| `thermal_<model>_filled.gds`, `_thermalmap.json` | the layout (export, openings filled) and its thermal map |
| `<model>_temperatures.csv` | temperature per heat source by instance name, device temperature per npn13G2 |
| `elmer_model/<model>_data/<model>.msh` | gmsh's mesh |
| `elmer_model/<model>_data/mesh/` | the same mesh for Elmer (ElmerGrid) |
| `elmer_model/<model>_data/case.sif`, `elmer_solver.log` | Elmer's input and log |
| `elmer_model/<model>_data/thermal_results_t0001.vtu` | the temperature field |
| `elmer_model/<model>_data/thermal_*.dat` | min/max temperature, heat flow, temperature per heat source |

To look at it without running anything:

- **setupThermal:** open `models/lo/lo_all/lo_all.tsimcfg`, then "View fields".
- **Command line:** `fieldViewer models/lo/lo_all/elmer_model/lo_all_data/thermal_results_t0001.vtu --source elmer_thermal`.
- **ParaView** opens the same `.vtu`.

**The same models with the tools' windows.** `build_model.py` runs the steps a designer takes, with the same
code:

1. KLayout with klayout_em_export: open `lo_core.gds`, choose the LVS database in the Thermal tab's Names step.
   For `lo_nores`, switch off "resistors as heat sources" under Sources. Export the whole block for a thermal
   model.
2. Fill the repeated ground-plane openings: `simplify_layout` of the gds2palace MCP with `fill_ground_holes`.
3. setupThermal: open the `.tsimcfg`, set "Device heat sources" to coarse, the power of each instance (from
   `powers.csv`), the backside at 298 K, 2 µm at the heat sources. Create Mesh, Start Simulation.

## Limits

- **The powers are of the block alone.** The RX and TX LO outputs are open; on the chip they drive the channel
  and PA drivers. The pre-drivers' power may differ with their loads.
- **The wiring is not a full extraction.** The hybrid netlist has the inductance and resistance of the
  significant routes as the designer entered them, and extracted capacitances. Step 2f shows how much some
  device powers move with the wiring.
- **Typical corner, 27 °C.** The circuit simulation does not know the temperatures of this model.
- **Resistor temperatures are not validated against measurement.** In `lo_all` the mesh is also too coarse for
  them (2 µm on resistors 0.5 to 16 µm wide); see the verification section for the fine mesh and the PDK's
  values.
- **The wafer thickness (200 µm) is assumed.**
- The density fill is not an issue here (the block has none), but the block is modelled alone, with no heat
  through its edges: on the chip its neighbours add heat.
- The device data of the npn13G2 (`R_corr`) were fitted without the field oxide; this stackup has it.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root. Then, in this folder, with the palace venv:

```bash
# 1. Download layout, LVS database and netlists; two thermal exports; fill the openings; write the models
python build_model.py

# 2. Mesh, solve and write the device temperatures (models/lo/<model>/<model>_temperatures.csv); about
#    17 and 8 minutes. Or skip it: python get_full_run.py
python ../../../run_models.py models/lo/lo_all models/lo/lo_nores

# 2b. The verification model with the fine mesh at the resistors: about 25 minutes, 6 GB of memory
python ../../../run_models.py models/lo/lo_all_fine

# 3. Figures (img/), powers.csv, transistors.csv, resistors.csv; the temperature views need the result fields of
#    step 2
python make_figures.py
```

The circuit runs (`dc/`) are not needed for the steps above: their output is in git, and `build_model.py` reads
the powers from `dc/lo_hyb.log`. To run them again you need ngspice with the IHP Open PDK set up for it, as the
PDK describes: `PDK_ROOT` and `PDK=ihp-sg13g2` set, the PDK's `libs.tech/ngspice/.spiceinit` copied to your home
folder, and the PDK's Verilog-A models compiled (`libs.tech/verilog-a/openvaf-compile-va.sh`). The decks are in
git too; the generators make them again from the netlists that `build_model.py` downloads:

```bash
python dc/make_post.py layout/vco_locore_hyb.sp dc/lo_hyb.cir       # the run behind the models
python dc/make_dc.py layout/lo_core_lvs.cdl dc/lo_dc.cir            # comparison: DC, LVS and post-layout netlist
python dc/make_tran.py layout/lo_core_lvs.cdl dc/lo_tran.cir
python dc/make_post.py layout/vco_locore_post.sp dc/lo_post.cir
cd dc
ngspice -b lo_hyb.cir | grep -v "Reference value" > lo_hyb.log      # about 2 minutes
ngspice -b lo_dc.cir > lo_dc.log
```

`lo_tran.cir` and `lo_post.cir` run the same way as `lo_hyb.cir`. A transient also
writes `<deck>_waves.txt` (the waveforms; `make_figures.py` keeps the last 0.4 ns of the hybrid run in
`dc/lo_hyb_waves.csv`).

The committed logs are from ngspice 47. With ngspice 45.2 the DC run gives the same numbers, and the hybrid
transient gives each device's power within 0.7 % (148.19 instead of 148.18 mW in total). The
[IIC-OSIC-TOOLS](https://github.com/iic-jku/IIC-OSIC-TOOLS) container has ngspice and the PDK ready, if you
prefer that to an installation.

| File | Content |
| --- | --- |
| `build_model.py` | download, exports, fill, model folders |
| `dc/make_post.py`, `dc/lo_hyb.cir`, `.log`, `dc/lo_hyb_waves.csv` | the circuit run behind the models: deck generator (designer's netlist to ngspice deck with a current meter per device lead), deck, output, waveforms |
| `dc/lo_post.cir`, `.log` | comparison: the same with the post-layout netlist |
| `dc/make_dc.py`, `dc/make_tran.py`, `dc/lo_dc.cir`, `.log`, `dc/lo_tran.cir`, `.log` | comparison: DC operating point and running circuit with the LVS netlist |
| `powers.csv` | power per device in the four circuit runs; the hybrid column is in the models |
| `make_figures.py`, `img/`, `transistors.csv` | the figures (with the detail views of the divider's output stage and the VCO's resistors), and the device temperature rise per transistor in both models |
| `resistors.csv` | per resistor: power, the PDK model's Rth and rise, the simulated rise at 2 µm and with the fine mesh |
| `get_full_run.py` | downloads the full run (meshes, result fields) from the release |
| `SG13G2_FEM_200um.xml` | the stackup (copy from `../../sio2_thermalcond`) |
| `layout/`, `models/` | made by `build_model.py`, not in git apart from the model scripts and results |

## Verification: the hot resistors

Step 5 found resistors far hotter than any transistor, with a mesh too coarse for them. Two checks: the same
model with a fine mesh at the resistors, and the temperature the PDK's own resistor model gives.

**The fine mesh.** `lo_all_fine` is `lo_all` with the mesh that setupThermal sets at a heated resistor: an
eighth of its narrow side (gds2palace's device data; at this size the resistor study
`../../resistors/Rth_vs_PDK` found Rth 2 to 6 % below its fine-mesh limit). Here that is 0.07 to 0.25 µm at the
67 resistors instead of 2 µm.

| | `lo_all` | `lo_all_fine` |
| --- | ---: | ---: |
| Mesh at the resistors | 2 µm | 0.07 to 0.25 µm |
| Mesh nodes | 171,498 | 870,934 |
| Memory | 2.4 GB | 6.2 GB |
| Model building in gds2palace | 15 min 51 s | 18 min 46 s |
| of this, gmsh meshing | 1 min 24 s | 4 min 29 s |
| Elmer solve | 51 s | 6 min 16 s |
| Total, with the device temperatures | 16 min 42 s | 25 min 2 s |
| Hottest mesh node | 469.6 K | 493.9 K |
| npn13G2 device temperature rise | 4.0 to 35.9 K | the same within −0.02 to +0.07 K |

**The PDK model.** The PDK's resistors (`r3_cmc`) carry a thermal conductance per area and per perimeter, the
same for rsil, rppd and rhigh: `gtha` = 6·10⁻⁶ W/K per µm², `gthp` = 2·10⁻⁶ W/K per µm
(`resistors_mod.lib`). With the drawn w and l, Rth = 1 / (gtha · w·l + gthp · 2(w + l)), and the temperature rise
is the power times Rth. The models have self-heating switched off by default (`sw_et=0`), and it was off in the
circuit runs of step 2: the circuit simulation did not use these temperatures.

![Mean temperature rise of the resistors above 1 mW: 2 um mesh, fine mesh and the PDK model](img/lo_verify.png)

The 12 resistors above 1 mW, mean temperature rise of the resistor body. `resistors.csv` has all 67, also with
the hottest point.

| Resistor | w × l (µm) | Power | PDK model | Simulated, 2 µm | Simulated, fine | Fine over PDK |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `Ref_1`, `Ref_2` | 2 × 5.15 | 6.1 to 6.2 mW | 67 to 68 K | 68 to 69 K | 85 K | 1.25 to 1.26 |
| `Rvco_tail` | 2 × 1.03 | 6.0 mW | 243 K | 123 K | 165 K | 0.68 |
| `Rdiv_t1`, `Rdiv_t2` | 10 × 1.66 | 4.5 to 4.6 mW | 31 K | 26 K | 33 K | 1.05 |
| `RPRX_t` | 2 × 0.53 | 2.4 mW | 143 K | 49 K | 70 K | 0.49 |
| `RDDV_t` | 4 × 1.0 | 2.3 mW | 52 K | 30 K | 38 K | 0.73 |
| `RPTX_t` | 2 × 1.15 | 1.6 mW | 60 K | 32 K | 43 K | 0.72 |
| `Rdiv_eo1`, `Rdiv_eo2` | 16 × 0.68 | 1.2 mW | 9 K | 8 to 9 K | 10 K | 1.08 to 1.12 |
| `RDDV_d1`, `RDDV_d2` | 2 × 0.89 | 1.1 mW | 51 K | 25 to 26 K | 34 K | 0.66 to 0.67 |

What the two checks say:

- **The 2 µm mesh reads the resistors too cool.** With the fine mesh the mean rise is 1.2 to 1.4 times higher.
  The hottest point of `Rvco_tail` goes from 172 to 196 K above the backside, 494 K.
- **The transistors do not care.** Their device temperatures are the same within 0.07 K. The fine mesh is only
  needed when the resistor temperatures themselves are wanted.
- **The PDK model agrees that these resistors are hot.** For the short resistors (l about 1 µm or less) it gives
  even more than the simulation: the simulation is at 0.5 to 0.7 of the PDK value. For the longer `Ref`
  resistors the simulation is 1.25 times above it; the wide ones agree within 12 %.
- **This is the pattern of the resistor study.** `../../resistors/Rth_vs_PDK` found the same on single
  resistors with wiring: simulation at 0.44 to 0.61 of the PDK value for 0.5 × 0.5 and 1 × 1 µm, and 1.19 to
  1.27 for 1 × 4 and 4 × 4 µm. Short resistors lose much of their heat through their contacts into the metal,
  which a model with only area and perimeter terms does not have.
- **Either way the VCO tail resistor is far too hot** in this operating point: 165 K (simulation) to 243 K (PDK)
  above the backside on average. It is not an artefact of a netlist without wiring: its power is about 6 mW in
  all three running circuits of step 2f.

Two things to keep in mind. The simulated rise is above the backside and contains the heat of the neighbours
(the transistors' footprints nearby rise 1 to 10 K); the PDK value is the resistor's own heating only. And
neither is a measurement.

`lo_all_fine` is not in the full-run archive (about 800 MB); git has its model and small results.
