# A whole block with and without its resistors: the LO core of a 24 GHz radar chip

A chip can have many resistors. Each of them makes the thermal model larger, and it is tempting to leave them out
and heat only the transistors. This test case shows on a real block what that costs and what it saves: 43
transistors and 67 resistors on 860 × 640 µm, each at its own power from a circuit simulation.

The report goes step by step: the design, the power of each device, the two models, the results.

**In short**

- The resistors carry 38 % of the block's power (58 of 155 mW). They are not small.
- Leaving them out still changes the transistor temperatures little: 0.3 to 1.7 K less, on rises of 4 to 33 K.
  A transistor's temperature is mostly its own heat.
- The model without resistors is 20 % smaller and is built in about half the time.
- But the hottest spots of the block are resistors, and the model without them cannot show that.

## Step 1: The design

`lo_core` is the local-oscillator block of an open-source 24 GHz FMCW radar transceiver in IHP SG13G2
([nySe08/radar-chip-24ghz](https://github.com/nySe08/radar-chip-24ghz), Apache-2.0, a student project; the block
is signed off with IHP's DRC and LVS decks, it was not fabricated). It holds a VCO with its tank coil, emitter
followers, pre-drivers for the RX and TX LO with their coils, and a divider by four with its driver.

`build_model.py` downloads three files at commit 6cfe295ac8 and checks their SHA-256: the layout
(`lo_core.gds`), the database of its LVS run (`lo_core.lvsdb`) and its netlist (`lo_core_lvs.cdl`).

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

**2a. Start from the LVS netlist.** `lo_core_lvs.cdl` lists every device of the layout with its nodes and its
instance name (`Qvco_6`, `Rvco_tail`, ...). These are the names the LVS database links to the layout, so each
power finds its device later.

**2b. Put a current meter in each device lead.** ngspice reports the current of a voltage source. The deck
generators (`dc/make_dc.py`, `dc/make_tran.py`) therefore put a 0 V source into the collector and base lead of
every transistor and into one lead of every resistor. The power of a device is then the sum of current times
voltage over its leads:

![A 0 V source in each lead measures its current; the power is current times voltage](img/lo_probe.png)

**2c. Bias it as the designer does.** VCC 2.5 V, VTUNE 1.25 V, BSEL 0 V (the upper band), as in the designer's
testbench `phased_chip/lo_core_post_tb.spice`.

**2d. First run: the DC operating point** (`dc/lo_dc.cir`, output `dc/lo_dc.log`). Coils are shorts, capacitors
and the varactor are open. The block takes 57.5 mA, 143.7 mW. This is the circuit at rest: the VCO does not
oscillate, the divider does not toggle.

**2e. Second run: the running circuit** (`dc/lo_tran.cir`, output `dc/lo_tran.log`). A transient of 20 ns with
the coils as the designer's fitted models (from the design's `lo_core/lo_cdl2spice.py`), the PDK's MIM capacitors
and varactor, and the designer's start-up kick. The divider outputs drive 10 pF and 50 Ω each, as in the
designer's testbench; the RX and TX LO outputs are open. Each device's power is the average of current times
voltage over the last 4 ns.

![The running circuit: VCO tank voltage, divider output and supply current over 0.4 ns](img/lo_waves.png)

The VCO runs at 30.8 GHz with 4.2 V peak to peak across the tank, the divider gives a quarter of that (7.70 GHz)
at about 1 V peak to peak across its two loads. The block takes 63.4 mA on average, 158.4 mW. Of these, 154.9 mW
are in the devices of the model; the rest is in the coils and the loads.

Both runs were made with ngspice-47 and the IHP PDK models of the IIC-OSIC-TOOLS container
(`hpretl/iic-osic-tools`, image of 2026-10-15) on hpz2.

**2f. Compare the two.** `powers.csv` has both powers for every device.

| Device kind | At DC | Running |
| --- | ---: | ---: |
| npn13G2 (43) | 104.1 mW | 95.9 mW |
| rppd (55) | 39.0 mW | 57.8 mW |
| rhigh (12) | 0.6 mW | 0.7 mW |
| nmos (1) | 0.0 mW | 0.6 mW |
| All devices | 143.7 mW | 154.9 mW |

Running, the circuit moves power from the transistors into the resistors: the share of the resistors goes from
27 % to 38 %. The largest change is the VCO's tail resistor (`Rvco_tail`), from 2.7 to 5.7 mW. The models use
the powers of the running circuit.

**2g. Check against the design's own numbers.** The design's README gives 128 to 145 mA. That is the supply
current of the designer's whole testbench (`phased_chip/quick_lopost.py`): the LO core together with four channel
drivers, two PA drivers, two PAs, four LNAs and four mixers on one supply. There is no figure for the LO core
alone to compare with. The divider output is specified at −7.1 dBm or more at the worst corner; this run gives
about −2 dBm per side at the typical corner. The VCO frequency is 30.8 GHz instead of 24.0 to 24.25 GHz, since
the LVS netlist has no wiring. The last section repeats the run with the designer's post-layout netlists, which
bring the VCO to 24.2 GHz, and compares the powers.

## Step 3: Where the power is

![The devices above 1 mW, by their power in the running circuit](img/lo_powers.png)

39 devices dissipate more than 1 mW: 26 transistors and 13 resistors. The four largest are
transistors of the divider's output stage, but resistors follow right behind them. 24 of the 67 resistors stay
below 0.1 mW.

![Every device at its place on the block, the circle's area is its power](img/lo_power_map.png)

On the block, each group of transistors has resistors of similar power next to it.

## Step 4: The two models

`build_model.py` makes the block twice, with the same settings:

| Model | Heat sources | Power |
| --- | --- | ---: |
| `lo_all` | all 111 devices, each at its power | 154.9 mW |
| `lo_nores` | the 43 npn13G2 and the nmos at the same powers, the resistors left out | 96.5 mW |

- **Thermal export** of the whole block (klayout_em_export) with the instance names from the LVS database. For
  `lo_nores` with "resistors as heat sources" switched off: the resistors get no heat source and their polysilicon
  is not drawn; their metal and contacts stay.
- **Powers by name:** `build_model.py` reads the `POWER` lines of `dc/lo_tran.log` and gives each heat source the
  power of its instance.
- **Ground plane openings filled** (`fill_ground_holes`): the Metal4 plane has 9,045 repeated small openings
  (3.5 × 3.5, 8 × 8 and 3 × 10 µm). Filled, the plane is one shape. The three coil openings stay.
- **Stackup** `SG13G2_FEM_200um.xml`, a copy of the one in `../../sio2_thermalcond`, with field oxide, backside
  at 298 K, the block's edges adiabatic. The 200 µm wafer is an assumption: the design gives no thickness.
- **`device_heat_sources = 'coarse'` at 2 µm:** each npn13G2 is its footprint plus the device correction
  `R_corr`. Resistors and the nmos stay detailed, at 2 µm too.
- Vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon.

## Step 5: Results

Solved on 10 December 2026 on hpz2 (Linux), both models at the same time, one Elmer process each, with gds2palace
5e53e1e and setupEM e5adc82 (branches `coarse-thermal`), klayout_em_export 2d2bff7 plus the resistors option, and
gds_prepare_for_EM 4ef8aa7. Both meshed at the first attempt.

| | `lo_all` | `lo_nores` |
| --- | ---: | ---: |
| Heat sources | 111 | 44 |
| Mesh nodes | 171,500 | 137,608 |
| Mesh, solve and device temperatures | 12 min 51 s | 6 min 46 s |
| Heat flow through the backside | 154.9 mW | 96.5 mW |
| Hottest mesh node | 462.4 K (a resistor) | 306.6 K |
| npn13G2 device temperature rise, mean | 4.1 to 33.5 K | 3.6 to 31.8 K |

### The transistors

![Device temperature rise of each npn13G2, with all devices heated and with the resistors left out](img/lo_compare.png)

Without the resistors every transistor comes out cooler, by 0.3 to 1.7 K. For the hottest transistors
(`Qdiv_o1`, `Qdiv_o2`, 33 K) that is 5 %; the largest relative change is 14 %, on a transistor that rises only
4 K. `transistors.csv` has both values for each transistor.

The reason is in how a transistor's temperature is made up. Its footprint rises 1.3 to 9.3 K above the backside,
from all the heat around it. The transistor itself adds its own power times `R_corr` on top, 1.6 to 25.6 K. Leaving
the resistors out changes only the first part.

![Temperature at the transistors' level without the resistors, from above](img/lo_temperature_nores.png)

`lo_nores`, seen from above at the level of the hottest point: the footprints of the transistors, at most 8.6 K
above the backside. (The device correction is not in this picture; it is added per transistor in
`lo_nores_temperatures.csv`.)

### The resistors

![Hottest point of each resistor above the backside, against its power](img/lo_resistors.png)

In `lo_all` ten resistors are hotter than the hottest transistor. The VCO's tail resistor is the hottest spot of
the block: 5.7 mW in 2 × 1.03 µm of polysilicon, 164 K above the backside at its hottest point. The two `Ref`
resistors follow with 86 K.

A 2 µm mesh does not resolve a resistor of 1 to 2 µm, so these numbers are a pointer only. The last section,
"Verification: the hot resistors", repeats the model with a fine mesh at the resistors and compares with the PDK's
own thermal model: the resistors come out hotter still. The power density alone says that this resistor deserves
a look: 2.8 mW/µm².

![Temperature at the level of the hottest point with all devices heated, from above](img/lo_temperature_all.png)

`lo_all` in the same view. The colour scale now ends at 462 K, so the picture shows only the few small hot
resistors; everything else is at the cold end of the scale.

### What this means for "resistors as heat sources"

- For the **transistor temperatures**, leaving the resistors out is a small error here, and it halves the time.
- It is safe only when the resistors really carry little power. Check that in the circuit simulation first, as in
  step 2. Here they carry 38 %, and the error is still small only because the transistors' own heat dominates.
- A model without resistors says nothing about the resistors. Here they are the hottest devices.

## The full run

git has the models and their small results. The full run adds the meshes and the result fields, about 290 MB
unpacked: `python get_full_run.py` downloads `lo_core_full_run.zip` (89 MB) from the release
`lo-core-full-run-2026-12-10` of this repo, checks its SHA-256 and unpacks it into `models/lo/`. It holds both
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
- **No wiring in the circuit run behind the models.** The VCO runs at 30.8 GHz instead of 24 GHz, and the
  divider is clocked that much faster. With the designer's final netlist (verification section) the block takes
  4 % less power, and five resistors of the pre-drivers and the divider driver take 33 to 57 % less. The models
  were not rebuilt with those powers.
- **Typical corner, 27 °C.** The circuit simulation does not know the temperatures of this model.
- **Resistor temperatures are not validated against measurement.** In `lo_all` the mesh is also too coarse for
  them (2 µm on resistors 0.5 to 16 µm wide); see the verification section for the fine mesh and the PDK's
  values.
- **The wafer thickness (200 µm) is assumed.**
- The density fill is not an issue here (the block has none), but the block is modelled alone, with adiabatic
  edges: on the chip its neighbours add heat.
- The device data of the npn13G2 (`R_corr`) were fitted without the field oxide; this stackup has it.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root. Then, in this folder, with the palace venv:

```bash
# 1. Download layout, LVS database and netlist; two thermal exports; fill the openings; write the models
python build_model.py

# 2. Mesh, solve and write the device temperatures (models/lo/<model>/<model>_temperatures.csv); about
#    13 and 7 minutes. Or skip it: python get_full_run.py
python ../../../run_models.py models/lo/lo_all models/lo/lo_nores

# 2b. The verification model with the fine mesh at the resistors: about 19 minutes, 6 GB of memory
python ../../../run_models.py models/lo/lo_all_fine

# 3. Figures (img/), powers.csv, transistors.csv, resistors.csv; the temperature views need the result fields of
#    step 2
python make_figures.py
```

The circuit runs (`dc/`), in the IIC-OSIC-TOOLS container. The decks are in git; the generators make them again
from the netlist that `build_model.py` downloads:

```bash
python dc/make_dc.py layout/lo_core_lvs.cdl dc/lo_dc.cir
python dc/make_tran.py layout/lo_core_lvs.cdl dc/lo_tran.cir
python dc/make_post.py layout/vco_locore_post.sp dc/lo_post.cir     # verification: the post-layout netlists
python dc/make_post.py layout/vco_locore_hyb.sp dc/lo_hyb.cir
cd dc
docker run --rm -v $PWD:/work -w /work --entrypoint bash hpretl/iic-osic-tools:latest -lc "ngspice -b lo_dc.cir" > lo_dc.log
docker run --rm -v $PWD:/work -w /work --entrypoint bash hpretl/iic-osic-tools:latest -lc "ngspice -b lo_tran.cir" | grep -v "Reference value" > lo_tran.log
```

`lo_post.cir` and `lo_hyb.cir` run the same way as `lo_tran.cir`. The transient takes about 1.5 minutes and also writes `lo_tran_waves.txt` (the waveforms; `make_figures.py`
keeps their last 0.4 ns in `lo_tran_waves.csv`).

| File | Content |
| --- | --- |
| `build_model.py` | download, exports, fill, model folders |
| `dc/make_dc.py`, `dc/make_tran.py` | the deck generators: LVS netlist to ngspice deck with a current meter per device lead |
| `dc/lo_dc.cir`, `.log`, `dc/lo_tran.cir`, `.log`, `dc/lo_tran_waves.csv` | the two circuit runs |
| `dc/make_post.py`, `dc/lo_post.cir`, `.log`, `dc/lo_hyb.cir`, `.log` | verification: the runs with the designer's post-layout and hybrid netlists |
| `powers.csv` | power per device: at DC, running (in the models), and with the two post-layout netlists |
| `make_figures.py`, `img/`, `transistors.csv` | the figures, and the device temperature rise per transistor in both models |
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
| Mesh nodes | 171,500 | 870,943 |
| Mesh, solve and device temperatures | 12 min 51 s | 19 min 17 s |
| Memory | 2.4 GB | 6.2 GB |
| Hottest mesh node | 462.4 K | 485.7 K |
| npn13G2 device temperature rise | 4.1 to 33.5 K | the same within −0.02 to +0.07 K |

**The PDK model.** The PDK's resistors (`r3_cmc`) carry a thermal conductance per area and per perimeter, the
same for rsil, rppd and rhigh: `gtha` = 6·10⁻⁶ W/K per µm², `gthp` = 2·10⁻⁶ W/K per µm
(`resistors_mod.lib`). With the drawn w and l, Rth = 1 / (gtha · w·l + gthp · 2(w + l)), and the temperature rise
is the power times Rth. The models have self-heating switched off by default (`sw_et=0`), and it was off in the
circuit runs of step 2: the circuit simulation did not use these temperatures.

![Mean temperature rise of the resistors above 1 mW: 2 um mesh, fine mesh and the PDK model](img/lo_verify.png)

The 13 resistors above 1 mW, mean temperature rise of the resistor body. `resistors.csv` has all 67, also with
the hottest point.

| Resistor | w × l (µm) | Power | PDK model | Simulated, 2 µm | Simulated, fine | Fine over PDK |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `Rvco_tail` | 2 × 1.03 | 5.7 mW | 233 K | 118 K | 158 K | 0.68 |
| `Ref_1`, `Ref_2` | 2 × 5.15 | 5.4 mW | 60 K | 61 K | 76 K | 1.25 |
| `Rdiv_t1`, `Rdiv_t2` | 10 × 1.66 | 4.9 mW | 33 K | 27 to 28 K | 34 to 35 K | 1.04 |
| `RDDV_t` | 4 × 1.0 | 3.5 mW | 80 K | 45 K | 58 K | 0.72 |
| `RPRX_t` | 2 × 0.53 | 3.5 mW | 214 K | 72 K | 104 K | 0.49 |
| `RDDV_d1`, `RDDV_d2` | 2 × 0.89 | 2.6 mW | 117 to 118 K | 57 K | 75 to 77 K | 0.64 to 0.65 |
| `RPTX_t` | 2 × 1.15 | 2.5 mW | 94 K | 50 K | 67 K | 0.71 |
| `Rdiv_eo1`, `Rdiv_eo2` | 16 × 0.68 | 1.2 mW | 9 K | 8 to 9 K | 10 to 11 K | 1.08 to 1.12 |
| `RDM1_lp` | 4 × 1.11 | 1.0 mW | 21 K | 15 K | 19 K | 0.88 |

What the two checks say:

- **The 2 µm mesh reads the resistors too cool.** With the fine mesh the mean rise is 1.2 to 1.4 times higher.
  The hottest point of `Rvco_tail` goes from 164 to 188 K above the backside, 486 K.
- **The transistors do not care.** Their device temperatures are the same within 0.07 K. The fine mesh is only
  needed when the resistor temperatures themselves are wanted.
- **The PDK model agrees that these resistors are hot.** For the short resistors (l about 1 µm or less) it gives
  even more than the simulation: the simulation is at 0.5 to 0.7 of the PDK value. For the longer `Ref`
  resistors the simulation is 1.25 times above it; the wide ones agree within 12 %.
- **This is the pattern of the resistor study.** `../../resistors/Rth_vs_PDK` found the same on single
  resistors with wiring: simulation at 0.44 to 0.61 of the PDK value for 0.5 × 0.5 and 1 × 1 µm, and 1.19 to
  1.27 for 1 × 4 and 4 × 4 µm. Short resistors lose much of their heat through their contacts into the metal,
  which a model with only area and perimeter terms does not have.
- **Either way the VCO tail resistor is far too hot** in this operating point: 158 K (simulation) to 233 K (PDK)
  above the backside on average. Its power was the open point, since the circuit run behind the models has no
  wiring. The next check settles it.

Two things to keep in mind. The simulated rise is above the backside and contains the heat of the neighbours
(the transistors' footprints nearby rise 1 to 9 K); the PDK value is the resistor's own heating only. And
neither is a measurement.

`lo_all_fine` is not in the full-run archive (806 MB); git has its model and small results.

### The powers with the designer's post-layout netlists

The models use powers from the LVS netlist, which has no wiring, and the VCO ran at 30.8 GHz. The designer has
two netlists with wiring, with the same device names (`phased_chip/blocks/` of the design's repository):

- `vco_locore_post.sp`: the LVS netlist plus the inductance, resistance and capacitance of every significant
  route.
- `vco_locore_hyb.sp`, the designer's final model: the routes' inductance and resistance, with the capacitances
  of a KLayout-PEX extraction.

`dc/make_post.py` puts the same current meters into them; supplies, loads and averaging are as in step 2
(`dc/lo_post.cir`, `dc/lo_hyb.cir` and their logs). `powers.csv` has all four powers per device.

| Circuit run | VCO frequency | Supply current | Power in the devices | Share of the resistors | `Rvco_tail` |
| --- | ---: | ---: | ---: | ---: | ---: |
| DC operating point | (at rest) | 57.5 mA | 143.7 mW | 27 % | 2.65 mW |
| LVS netlist, running (in the models) | 30.8 GHz | 63.4 mA | 154.9 mW | 38 % | 5.70 mW |
| Post-layout netlist, running | 27.6 GHz | 53.9 mA | 133.5 mW | 35 % | 6.17 mW |
| Hybrid netlist, running | 24.2 GHz | 60.2 mA | 148.2 mW | 35 % | 5.95 mW |

- **The hybrid netlist lands in the design's band:** 24.17 GHz, the divider at 6.04 GHz. This is the operating
  point to trust.
- **`Rvco_tail` keeps its power:** 5.95 mW against 5.70 mW in the models, in all three running circuits about
  6 mW. It is more than twice the DC value because the oscillation lifts the tail node: 1.0 V across the resistor
  on average. With the thermal resistances above, 5.95 mW give 165 K (simulation, fine mesh) to 243 K (PDK) on
  average over its body. The hot resistor is not an artefact of the missing wiring.
- **The `Ref` resistors go up a little:** 6.1 to 6.2 mW against 5.4 mW, 12 to 13 % more.
- **Five resistors go down a lot:** `RPRX_t`, `RPTX_t`, `RDDV_t`, `RDDV_d1` and `RDDV_d2` (tail and load
  resistors of the pre-drivers and of the divider driver, by their names) take 33 to 57 % less than in the
  models, close to their DC values. Their temperatures in the tables above are too high by about that much:
  `RPRX_t` 70 K instead of 104 K with the fine mesh.
- **The transistors change by up to 0.8 mW** each, in both directions; their total is the same (96.4 against
  95.9 mW).
- **The conclusions stand:** the resistors carry 35 % instead of 38 % of the power, and the hottest spot of the
  block is still the VCO's tail resistor.

The models were not rebuilt with the hybrid powers; that would change every number of steps 3 to 5 a little and
the full-run archive.
