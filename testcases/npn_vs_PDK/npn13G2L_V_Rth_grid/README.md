# npn13G2L and npn13G2V: Rth over the whole pcell range

**In short**

- Rth of the npn13G2L and npn13G2V over the whole pcell range, as fine models: the device data for the coarse
  models.
- Sizes between two simulated ones can be interpolated. One power law in Nx per emitter length fits within 0.6 %
  (mean) and 1.6 % (peak).
- A left-out emitter length is predicted from its neighbours within 0.9 % and 1.6 %.

## The question

The coarse device models (`../../transistor_meshsize/npn13G2_coarse_model`) need `Rth_device` of every transistor:
the transistor alone, as a fine model. For npn13G2 a power law in Nx covers the whole pcell. For npn13G2L and
npn13G2V, fine models existed only for a few sizes (`../npn13G2L_V_vs_PDK`), and the PDK's own Rth formula is not a
substitute (up to 57 % off for npn13G2V). The plan for the tools (`setupThermal_integration_plan.md` in the repo
root, decision 11) therefore asks for fine models of the whole pcell range first.

This test case makes them, and asks whether a device size between two simulated sizes can be interpolated.

## The models

The pcell range, from the PDK's layout rules (6.1.1, "Pre-defined Transistor Layouts") and process specification:

| Device | Emitter | Emitter length | Nx | Cells here |
| --- | --- | --- | --- | ---: |
| npn13G2L | 0.07 µm wide | 1.0 to 2.5 µm | 1 to 4 | 4 lengths × 4 = 16 |
| npn13G2V | 0.12 µm wide | 1.0 to 5.0 µm | 1 to 8 | 9 lengths × 8 = 72 |

The lengths are in steps of 0.5 µm. Every cell is a fine model as in `../npn13G2L_V_vs_PDK`: the PDK pcell in a
1 mm × 1 mm piece of a 750 µm wafer, the PDK's heat bars in the top 40 nm of the silicon, backside at 298 K,
0.01 mW per emitter, the stackup's silicon (83 W/(m K)). Mesh at the heat bars 0.125, 0.0625 and 0.031 µm,
extrapolated to 0. That makes 264 models.

They ran on a Linux workstation with 16 cores, 16 models at a time, one core each: 3.6 minutes for all 264. One
model on many cores is slower for this job, because meshing (about half the time of a model) uses one core anyway.

## Results

![Rth from the mean temperature against the number of emitters, one line per emitter length](img/rth_vs_nx.png)

Every value of the figure and the peak values are in `results.csv`.

**The mesh series converge well.** Each mesh step shrinks the change by a factor of 0.36 to 0.51, so the
extrapolation holds. The finest mesh alone is 0.4 % to 2.4 % too cool.

**A power law in Nx fits each emitter length.** Rth = a · Nx^p, as for the npn13G2, with p between −0.88 (short
emitters) and −0.69 (5 µm npn13G2V): the longer the emitter, the less each added emitter helps. The cells lie
within 0.6 % (mean) and 1.6 % (peak) of their length's power law. The peak's deviations are of the size of its
scatter between two runs of the same model (see below), so the law loses nothing that the models can resolve.
The coefficients are in `power_laws.csv`.

**A length between two simulated lengths can be interpolated.** Between the power laws of the two neighbouring
lengths, log(a) and p linear over log(length). To test it, each inner length was left out and predicted from its
two neighbours, which are then 1 µm apart, twice the grid step: the largest error against the cells of that length
is 0.9 % (mean) and 1.6 % (peak). Interpolating the cells' values instead of the laws is no better (0.8 % and
2.0 %). Between neighbours 0.5 µm apart the error is smaller still.

**The earlier fine models come out the same.** The ten cells that `../npn13G2L_V_vs_PDK` also simulated agree
within 0.15 % (mean) and 0.6 % (peak).

## What follows for the device data

- The device data file holds npn13G2L and npn13G2V as one power law in Nx per emitter length (`power_laws.csv`),
  interpolated in the length between grid points. No device size of the PDK range is left without data.
- Outside the PDK range there is no data, and the tools say so.

## How to repeat this

The tools used here: gds2palace 0.13.2 (commit fad8e20, which contains ec40eca), setupEM 0.22.1, klayout_em_export
(commit ae8b3f5), Elmer 26.2, KLayout 0.30.12, IHP-Open-PDK `dev` commit 0d4bb622. The models were meshed and solved
on Linux; the cells and exports were made on Windows.

Run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of `klayout_app`.

```bash
# 1. The 88 layouts from the PDK pcells (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Their thermal exports and the 264 model folders. Without --export: the committed exports, no KLayout needed.
python build_models.py --export

# 3. Mesh, solve and write <model>_temperatures.csv: 16 models at a time (at most the number of physical cores)
python ../../../run_models.py --lanes 16 "models/*/*_h0.03125" "models/*/*_h0.0625" "models/*/*_h0.125"

# 4. Figure (img/), results.csv, power_laws.csv; prints the tables
python make_figures.py
```

As in `../npn13G2L_V_vs_PDK`, the meshes and result fields (`.msh`, `mesh/`, `.vtu`) stay out of git
(`.gitignore`); the model scripts, the Elmer input and every `<model>_temperatures.csv` are committed, so step 4
works from a fresh clone.
