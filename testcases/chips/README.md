# Whole chips

The other test cases look at one device at a time. These two take real layouts as they were drawn, with all their
metal, and compute the temperature of every device at the power it has in the running circuit. They show what a
chip-sized thermal model needs, what it costs and what it tells.

Both chips are open designs by others, used with thanks: each README names its author and the source. The layouts
are not copied into this repo; the scripts download them.

## The two chips at a glance

| | [`FMD_QNC_Stacked_180GHz_PA`](FMD_QNC_Stacked_180GHz_PA/README.md) | [`radar24_lo_core`](radar24_lo_core/README.md) |
| --- | --- | --- |
| What it is | a three-stage power amplifier for 169 to 196 GHz, a tape-out | the local-oscillator block of a 24 GHz radar transceiver |
| Size | 1.6 × 1.13 mm | 860 × 640 µm |
| Heated devices | 24 npn13G2, 31 mW each | 43 npn13G2 and 67 resistors, 148 mW in all |
| Where the powers come from | a DC run of one stage in ngspice | a transient run of the block in ngspice |
| The question | does a whole tape-out mesh, solve and give each device a temperature? | what does it cost to leave the resistors out? |
| The answer | 🟢 yes, in 10 minutes; the transistors run 49 to 50 K above the backside | 🟡 the transistors come out only 0.2 to 1.6 K cooler, but the hottest devices of the block are resistors |

## 1. [`FMD_QNC_Stacked_180GHz_PA`](FMD_QNC_Stacked_180GHz_PA/README.md): a whole tape-out

<img src="FMD_QNC_Stacked_180GHz_PA/img/pa180_detail_temperature.png" width="800" alt="The temperature around the hottest pair of transistors, with footprint and device temperature of each">

- **What it shows:** the chip meshes and solves with the coarse device models: 409,000 nodes, 10 minutes for mesh
  and solve. Each transistor is one heated rectangle in the model (about 17 K above the backside); its own
  temperature (about 50 K above) comes from the correction that is added afterwards.
- **What a chip needs to mesh:** fill the repeated openings of the ground planes, use the coarse device models,
  merge the vias. Without the coarse device models this chip did not mesh at all.
- **Meant to be reused:** when a tool or a method changes, this chip shows whether a whole tape-out still works.

## 2. [`radar24_lo_core`](radar24_lo_core/README.md): with and without the resistors

<img src="radar24_lo_core/img/lo_power_map.png" width="620" alt="Every device of the block at its place, the circle's area is its power">

- **What it shows:** the resistors carry 35 % of the block's power. Leaving them out still changes the transistor
  temperatures little (0.2 to 1.6 K on rises of 4 to 36 K), and the model is 20 % smaller and built in less than
  half the time.
- **But:** the hottest devices of the block are resistors, and a model without them cannot show that. Leaving
  them out is safe only for the transistor temperatures, and only after a look at the powers.
- **Also in there:** how to get each device's power from a circuit simulation, step by step, and a check of the
  hot resistors with a fine mesh and against the PDK's resistor model.

## Mind when reading the temperatures

- **The colours of a chip picture are not device temperatures.** They show the coarse model; the device
  temperatures are in each model's `<model>_temperatures.csv`.
- **Density fill is left out** of the PA; it would spread heat, so the chip comes out warmer than with it. The
  radar block is modelled alone, without the heat of its neighbours on the chip.
- **Resistor temperatures are not validated against a measurement**, see [`../resistors`](../resistors/README.md).
- **The transistors' correction was fitted on a stackup without field oxide**; these models have it.
- Meshes and result fields are not in git: `python get_full_run.py` in a chip's folder downloads them from a
  release of this repo.

The method behind the device temperatures: [`../transistor_meshsize`](../transistor_meshsize/README.md).
