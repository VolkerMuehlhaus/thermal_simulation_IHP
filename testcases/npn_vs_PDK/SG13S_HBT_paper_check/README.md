# Check against measurement: SG13S HBTs from the IHP paper

**In short**

- Our flow reproduces the measured thermal resistance of the two SG13S HBTs: 1 % and 6 % below the measurement, with
  the mean temperature.
- This is not an independent validation: the stackup's silicon conductivity was fitted to these same measurements,
  in another simulator.

## The question

The thermal conductivity of silicon in our stackup (83 W/m·K at 300 K) was fitted by IHP to measured thermal
resistances of SG13S HBTs [1, 2]. The fit was done in a different simulator, with a different heat source. Does our
flow (klayout_em_export, setupThermal, gds2palace, Elmer) with this stackup reproduce the measured values?

If yes, our flow reproduces the fit that the silicon value comes from. If not, the difference shows how much of the
fitted silicon value only made up for the other simulator's setup.

This is not an independent validation: the silicon value was fitted to these same measurements. It covers two
devices, each with a single heated emitter.

## The measured devices

The paper measured transistors with five emitters in a row. Only the centre emitter was heated; the other four were
off. The thermal resistance of the centre emitter is our reference:

| Device | Drawn emitter | Emitter pitch | Measured Rth |
| --- | --- | --- | ---: |
| MFT1 | 0.12 × 0.48 µm | 1.7 µm | 11,500 K/W |
| MFT2 | 0.12 × 0.84 µm | 1.7 µm | 9,040 K/W |

The process was SG13S. Its metal stack is close to SG13G2, so our SG13G2 stackup describes it well.

## Our model of these devices

The open PDK has no SG13S cells. But the SG13G2 npn13G2 cell has the emitter length and width as parameters. With
Nx = 5, a width of 0.12 µm and a length of 0.48 µm or 0.84 µm, it comes close to the measured devices. The emitter
pitch is 1.85 µm instead of 1.7 µm.

![Layout of MFT2 as an npn13G2 cell, with the heated centre emitter](img/layout_MFT2.png)

As in the measurement, only the centre emitter is heated. The other four emitters, with their silicon, contacts and
metal, stay in the model and carry heat away.

The rest of the model is as in the npn13G2 test case (`../npn13G2_Rth_vs_Nx`):

- a 1 mm × 1 mm piece of chip, 750 µm silicon, backside held at 298 K;
- heat source: the PDK's heat rectangle of the emitter (here 0.22 × 0.58 µm and 0.22 × 0.94 µm), 40 nm thick at
  the top of the silicon;
- 1 mW in the centre emitter.

The temperature stays close to the heated emitter. It rises by 9.7 K there; the neighbours 1.85 µm away rise by
1.1 K, the outer emitters by 0.6 K:

![Temperature rise in the silicon surface of MFT2](img/temperature_MFT2.png)

## Two unknowns we can test

The paper does not give the wafer thickness. We ran both devices with 200 µm and with 750 µm silicon. The thermal
resistance changed by 0.5 % or less. The wafer thickness does not matter for such small heat sources.

The mesh size at the heat source matters a lot. We ran four mesh sizes, from 0.25 µm down to 0.031 µm. Each halving
of the mesh size raises Rth, but by less each time: each step is about 0.37 times the step before. From this we can
extrapolate the value for an infinitely fine mesh ("converged").

![Thermal resistance vs. mesh size, with the measured value](img/rth_convergence.png)

## The result

| Device | Measured | Mean, converged | Peak, converged |
| --- | ---: | ---: | ---: |
| MFT1 (0.12 × 0.48 µm) | 11,500 K/W | 11,373 K/W (−1 %) | 12,739 K/W (+11 %) |
| MFT2 (0.12 × 0.84 µm) | 9,040 K/W | 8,477 K/W (−6 %) | 9,391 K/W (+4 %) |

"Mean" is the temperature averaged over the heat source, "peak" its hottest point.

Note (added later): these values are for 1 mW in the emitter, which heats it by about 10 K and adds about 2 % through
the silicon's temperature dependence. At 0.01 mW the mean is 11,138 K/W (−3 %) for MFT1 and 8,346 K/W (−8 %) for
MFT2, the peak 12,470 K/W (+8 %) and 9,243 K/W (+2 %): `../npn13G2L_V_vs_PDK`. The papers don't state the power of
the measurement.

1. With the mean temperature, the simulation is 1 % and 6 % below the measurement. The paper's own simulation
   agreed within 5 %. So our flow with this stackup reproduces the measurements about as well as the original fit.
2. The measured value lies between the simulated mean and peak for both devices. The measured Rth comes from an
   electrical signal of the whole emitter, so it is a kind of average. The mean is the better match, but the
   measurement cannot decide this exactly.
3. The simulation changes more with the emitter length than the measurement: from 0.48 µm to 0.84 µm, Rth falls by a
   factor of 1.34 in the simulation and 1.27 in the measurement. Possible reasons are the different heat source
   (we use the drawn emitter plus 0.05 µm; the paper used the real emitter size from SEM pictures) and the
   different emitter pitch.
4. A mesh of 0.125 µm at the heat source is not fine enough for a comparison with measurements. It gives 6 % to
   11 % less than the converged value. For HBT heat sources, use 0.03 µm, or extrapolate from several mesh sizes as
   here. Each model takes only seconds.

## What this means for the npn13G2 test case

The npn13G2 results in `../npn13G2_Rth_vs_Nx` were first computed with 0.125 µm. Its heat sources are even narrower
(0.17 µm), so we expected the converged values there to be about 10 % higher. We have since run that test case at
the same four mesh sizes. The 0.125 µm values were 6 % to 11 % too low. For Nx = 1 the converged mean is 9,778 K/W
instead of 8,711 K/W, 14 % below the PDK model (11,352 K/W).

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active (`python` is its Python). On Linux, KLayout is
`klayout` instead of `klayout_app`.

```bash
# 1. npn13G2 cells with the paper's emitter size (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Thermal export, centre emitter only, model folders for all variants
python build_models.py

# 3. Mesh, solve and read the temperatures, for all models (or a single one: models/MFT1/MFT1_base)
#    (run_models.py is in the repo root, see the README there)
python ../../../run_models.py models/*/*

# 4. Figures and converged values
python -m gds_viewer layout/MFT2.gds --screenshot img/layout_MFT2_raw.png --width 1400 --fill-alpha 0.3
python make_figures.py
```

The model names are `<device>_<variant>`, each model has its own folder `models/<device>/<model>/`. Variants: `base`
(750 µm silicon, mesh 0.125 µm), `mesh0.25`, `mesh0.0625`, `mesh0.03125` (other mesh sizes) and `sub200` (200 µm
silicon).

Step 3 by hand, for one model, in its folder (this is what `run_models.py` does; `generate_model` of the gds2palace
MCP server can do the meshing instead):

```bash
cd models/MFT1/MFT1_base
python MFT1_base.py        # without a gmsh window: uncomment settings['no_gui'] = True in the script
cd elmer_model/MFT1_base_data && ElmerSolver && cd ../..
python -m setupEM.thermal_results MFT1_base.tsimcfg
```

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_cells.py` | `layout/MFT1.gds`, `layout/MFT2.gds` from the npn13G2 pcell |
| `build_models.py` | thermal export, centre emitter only, the model folders |
| `layout/thermal_<device>.gds` | the exported layout, all five heat sources |
| `layout/thermal_<device>_centre.gds` | the model layout: heat source of the centre emitter on layer 202 |
| `models/<device>/<model>/` | one model: the files below and copies of `thermal_<device>_centre.gds` and its thermal map |
| `<model>.py`, `<model>.tsimcfg` | model script (setupThermal's script writer) and setupThermal file |
| `<model>_temperatures.csv` | mean and peak temperature of the heat source |
| `elmer_model/<model>_data/` | gmsh mesh `<model>.msh`, Elmer input `case.sif`, results (`thermal_results_t0001.vtu`, opens in ParaView) |
| `make_figures.py`, `img/` | the figures of this README |

The stackup `SG13G2_FEM_200um.xml` is a copy of the file in gds2palace (`XML_stackup/latest/IHP`, last changed in
commit b29ab36 of 2026-12-01), kept here so that the test case always uses the stackup its results were made with.
All models use this one file. The model files hold no absolute paths: each model folder has its own copy of the layout,
and the stackup is `../../../SG13G2_FEM_200um.xml`. setupThermal and `thermal_results` take these paths from the
folder of the `.tsimcfg` from setupEM 0.22.0 on, so the model files need 0.22.0 or newer; `build_models.py` and
`check_setup.py` check that.

Tools: gds2palace 0.13.2, setupEM 0.19, klayout_em_export, Elmer 26.2, IHP-Open-PDK `dev` 0d4bb622. In MFT1 the
via merging warns that the merged Via1 has only 62.5 % of the drawn via area; Via1 is far from the heat source and
should matter little.

## References

1. F. Korndörfer, A. Datsuk, M. Kaynak, "Layout based electro-thermal simulation setup", IEEE SiRF 2018,
   pp. 68–70.
2. A. Datsuk, M. Kaynak, T. Krupkina, "Automation of electro-thermal simulations based on thermal conductivity
   optimization", EuroSimE 2018, DOI 10.1109/EuroSimE.2018.8369872.
