# npn13G2L and npn13G2V: thermal resistance against the PDK model

**In short**

- npn13G2L with 2.5 µm emitters: the simulated Rth is within 5 % of the PDK model.
- npn13G2V: it does not match, from 37 % below (1 µm emitter) to 57 % above (eight 5 µm emitters).
- The PDK formulas fall much faster with the emitter length than the simulation and the SG13S measurement do. Better
  silicon below the EPI doesn't explain it.

## The question

The PDK's circuit models hold a thermal resistance for all three npn types (`sg13g2_hbt_mod.lib`; El is the emitter
length in µm):

```text
npn13G2    Rth = 3260 K/W · (4 / Nx)^0.9
npn13G2L   Rth = 1630 K/W · (2.5 / El)^0.85 · (4 / Nx)^0.8
npn13G2V   Rth = 1550 K/W · (2.5 / El)^1 · (4 / Nx)^0.88
```

`../npn13G2_Rth_vs_Nx` compares the first with our simulation. The coarse-model test case
(`../../transistor_meshsize/npn13G2_coarse_model`) made fine models of the npn13G2L with 2.5 µm emitters and of the
npn13G2V with 5 µm emitters, but did not compare them with the PDK. Doing that shows a large difference for the
npn13G2V: up to 57 %. This test case asks where it comes from.

## The models

All models are fine models as in the other test cases: the PDK pcell in a 1 mm × 1 mm piece of a 750 µm wafer, the
PDK's heat bars in the top 40 nm of the silicon, backside at 298 K, mesh at the heat bars 0.125, 0.0625 and
0.031 µm, extrapolated to 0.

The power is 0.01 mW per emitter. At the 1 mW of the earlier test cases, the silicon's temperature dependence
already adds 2 % to 3 % to Rth (see `../../transistor_meshsize/npn13G2_Rth_vs_T_and_P`), by a different amount for
each device.

- **Devices**: npn13G2 (Nx = 1 to 10), npn13G2L with 2.5 µm emitters (Nx = 1, 2, 4), npn13G2V with 5 µm emitters
  (Nx = 1, 2, 4, 8), and the two measured SG13S devices of `../SG13S_HBT_paper_check` (MFT1, MFT2, centre emitter
  heated).
- **Shorter emitters**, Nx = 1: npn13G2L with 1.0 µm, npn13G2V with 1.0 and 2.5 µm. They test the PDK's
  dependence on the emitter length.
- **A test of one explanation**: the same devices with 148 W/(m K) (pure silicon) in the substrate below the
  3.75 µm EPI, instead of IHP's fitted 83 W/(m K) everywhere (`SG13G2_FEM_200um_bulk148.xml`). The idea: the fitted
  value comes from single emitters, which only see the first few µm of silicon. If the silicon below is better, a
  large transistor would be cooler than our stackup says. This is a test, not IHP data.

## Results

Rth from the mean temperature of the heat bars, against the PDK model:

![Rth vs number of emitters for the three npn types: PDK model, simulation with the stackup, simulation with 148 W/(m K) below the EPI](img/rth_vs_pdk.png)

Rth in K/W (mean / peak), and the difference to the PDK model or to the measurement:

| Device | Nx | PDK or measured | Simulation, the stackup | Difference | 148 W/(m K) below the EPI | Difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| npn13G2, 0.9 µm | 1 | 11352 | 9591 / 10627 | −16 % / −6 % | 9476 / 10512 | −17 % / −7 % |
| | 4 | 3260 | 2982 / 3309 | −9 % / +2 % | 2872 / 3199 | −12 % / −2 % |
| | 10 | 1429 | 1364 / 1522 | −5 % / +7 % | 1274 / 1426 | −11 % / 0 % |
| npn13G2L, 2.5 µm | 1 | 4941 | 4694 / 5113 | −5 % / +3 % | 4584 / 5004 | −7 % / +1 % |
| | 2 | 2838 | 2699 / 2902 | −5 % / +2 % | 2588 / 2791 | −9 % / −2 % |
| | 4 | 1630 | 1545 / 1700 | −5 % / +4 % | 1443 / 1596 | −11 % / −2 % |
| npn13G2V, 5 µm | 1 | 2625 | 2863 / 3117 | +9 % / +19 % | 2748 / 2999 | +5 % / +14 % |
| | 2 | 1426 | 1759 / 1902 | +23 % / +33 % | 1642 / 1781 | +15 % / +25 % |
| | 4 | 775 | 1083 / 1194 | +40 % / +54 % | 980 / 1089 | +26 % / +40 % |
| | 8 | 421 | 660 / 734 | +57 % / +74 % | 573 / 641 | +36 % / +52 % |
| MFT1 (measured), 0.48 µm | 1 of 5 | 11500 | 11138 / 12470 | −3 % / +8 % | 11025 / 12358 | −4 % / +7 % |
| MFT2 (measured), 0.84 µm | 1 of 5 | 9040 | 8346 / 9243 | −8 % / +2 % | 8231 / 9128 | −9 % / +1 % |

Shorter emitters, Nx = 1, with the stackup:

| Device | Emitter | PDK | Simulation (mean / peak) | Difference |
| --- | --- | ---: | ---: | ---: |
| npn13G2L | 0.07 × 1.0 µm | 10767 | 8399 / 9207 | −22 % / −14 % |
| npn13G2L | 0.07 × 2.5 µm | 4941 | 4694 / 5113 | −5 % / +3 % |
| npn13G2V | 0.12 × 1.0 µm | 13125 | 8240 / 9072 | −37 % / −31 % |
| npn13G2V | 0.12 × 2.5 µm | 5250 | 4633 / 5089 | −12 % / −3 % |
| npn13G2V | 0.12 × 5.0 µm | 2625 | 2863 / 3117 | +9 % / +19 % |

`results.csv` has every device, also the npn13G2 with Nx = 2, 6, 8 and 9.

### The npn13G2L at 2.5 µm agrees

The simulation is 5 % below the PDK for Nx = 1, 2 and 4 alike, and it falls with Nx^−0.80, as the PDK's formula
does. That is the same picture as for large npn13G2.

### The difference is in how Rth scales with the size

How Rth falls with the emitter length and with the number of emitters (Rth ∝ length^−a · Nx^−b):

| | Emitter length, exponent a | Number of emitters, exponent b |
| --- | --- | --- |
| npn13G2L, PDK | 0.85 | 0.80 |
| npn13G2L, simulation | 0.63 (1.0 to 2.5 µm) | 0.80 |
| npn13G2V, PDK | 1.00 | 0.88 |
| npn13G2V, simulation | 0.66 (1.0 to 5 µm) | 0.71 (5 µm emitters) |
| SG13S, measured [1] | 0.43 (0.48 to 0.84 µm) | — |
| SG13S, simulation | 0.52 (0.48 to 0.84 µm) | — |

The PDK's npn13G2V formula scales with almost 1 / (El · Nx), the emitter area. The simulation scales much more
slowly, and so does the one measurement we have. The two meet near 3 to 4 µm emitter length for Nx = 1 and move
apart in both directions: the PDK is 37 % higher for a 1 µm emitter and 57 % lower for eight 5 µm emitters.

Two checks that don't depend on the details of our model:

- **The short end, against the measurement.** The PDK gives the npn13G2V with a 0.12 × 1.0 µm emitter 13125 K/W.
  The measured SG13S device with a 0.12 × 0.84 µm emitter, which is shorter, has 9040 K/W. (SG13S is an older
  process, and the measured emitter sits between four unheated ones, so this is a hint, not a proof.)
- **The long end, against plain heat spreading.** Take the box around all heat bars of the npn13G2V with Nx = 8
  (16.6 × 5.1 µm), heat it evenly, and put it on a half-space of 83 W/(m K) silicon. No arrangement of the heat
  inside the device can be cooler than that, apart from what the metal carries away. It gives 571 K/W. The PDK's
  421 K/W is 26 % below it. In the simulation, contacts and metal lower Rth by about 8 % against the bars on bare
  silicon, not by 26 % and more.

### Better silicon below the EPI does not explain it

With 148 W/(m K) below the EPI, the npn13G2V with Nx = 8 comes down from +57 % to +36 %. At the same time the
npn13G2 and npn13G2L, which agreed within 5 % to 9 % for Nx ≥ 4, drop to 11 % to 12 % below the PDK. The measured SG13S
devices hardly change (1 %), as expected for single emitters. So this change can't bring all three types onto
their PDK curves. Expressed as one silicon value per device, the PDK formulas would need 85 to 90 W/(m K) for the
npn13G2, 92 to 98 for the npn13G2L and 103 to 142 for the npn13G2V (half-space of the heat bars).

## What we learn

1. For the npn13G2L with 2.5 µm emitters, simulation and PDK agree within 5 % (mean temperature), for every Nx.
2. For the npn13G2V, and for short npn13G2L emitters, they don't: the PDK formulas fall much faster with the emitter
   length (exponents 0.85 and 1.0) than the simulation (0.63 and 0.66) and than the SG13S measurement (0.43). For
   the npn13G2V the same holds for the number of emitters (0.88 against 0.71).
3. The simulation's side is not a matter of settings we could find: the power is small, the mesh converged, the
   layouts are the PDK's pcells, and the result for Nx = 8 is bounded from below by plain heat spreading. Better
   silicon below the EPI doesn't remove the difference either.
4. We can't say from here that the PDK's npn13G2V value is wrong: we have no measurement of an npn13G2V, and our
   silicon value was fitted to single short emitters. But the PDK's three formulas can't all follow from one
   description of the silicon, and the npn13G2V's is the one that differs.
5. For chip models, take `Rth_device` of the npn13G2V and of npn13G2L emitters shorter than 2.5 µm from fine
   models, not from the PDK formula, and say so. The difference is up to 57 %, and its direction (the simulation
   is hotter for long emitters) is the safe one.
6. At small power the npn13G2 is 16 % (Nx = 1) to 5 % (Nx = 10) below the PDK with the mean temperature, instead of
   14 % to 2 % at 1 mW per emitter. The SG13S devices are 3 % and 8 % below the measurement instead of 1 % and 6 %;
   the measured value still lies between the simulated mean and peak. The papers don't state the power of the
   measurement.

## Open questions

- A measured Rth of an npn13G2V (and of an npn13G2 with all emitters heated) would decide between the PDK formula
  and the simulation. Where the PDK's npn13G2V thermal resistance comes from (measured, or scaled with the emitter
  area) is a question for IHP.
- The silicon value is one number for the whole chip. Its fit can't tell the silicon below a few µm from the
  silicon at the transistor. The test here shows how much that matters: 148 W/(m K) below the EPI changes single
  emitters by 1 %, an npn13G2 with Nx = 10 by 7 % and an npn13G2V with Nx = 8 by 13 %. For a whole chip it would
  matter more. A measurement of the heating between transistors some 10 µm apart would test it.
- The simulation falls faster with the emitter length than the SG13S measurement (0.52 against 0.43). The heat
  source may be the reason: we use the PDK's heat rectangle, which grows with the drawn emitter.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`.

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622 (pcells and `sg13g2_hbt_mod.lib`).

```bash
# 1. The three short-emitter layouts from the PDK pcells (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Their thermal exports and the 90 model folders. Without --export: the committed exports, no KLayout needed.
python build_models.py --export

# 3. Mesh, solve and write <model>_temperatures.csv. About 15 minutes.
python ../../../run_models.py models/*/*

# 4. Figure (img/) and results.csv; prints the table
python make_figures.py
```

Step 4 needs the solved reference models of `../../transistor_meshsize/npn13G2_Rth_vs_T_and_P` (the npn13G2 with
the standard stackup at 0.01 mW per emitter; its results are committed with it).

Unlike the older test cases, this one keeps its meshes and result fields (`.msh`, `mesh/`, `.vtu`) out of git
(`.gitignore`): they would add several GB. The model scripts, the Elmer input and every `<model>_temperatures.csv`
are committed, so step 4 (figure and table) works from a fresh clone; step 3 makes the meshes and fields again.

The model names are `<cell>_<stackup>_h<h>` in `models/<cell>/`: stackup `ihp` (the standard stackup) or `bulk148`,
h the mesh size at the heat bars in µm.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `.gitignore` | keeps meshes and `.vtu` files out of git |
| `SG13G2_FEM_200um_bulk148.xml` | the same with 148 W/(m K) at 298 K in the `Substrate` material (table `Si_bulk_148`: the IHP table scaled). Only for the test in this folder |
| `make_cells.py` | makes `layout/npn13G2L_le1_Nx1.gds`, `npn13G2V_le1_Nx1.gds` and `npn13G2V_le2.5_Nx1.gds` from the PDK pcells |
| `build_models.py` | the thermal exports of those three (`layout/thermal_<cell>.gds`), the settings of this test case, the model folders |
| `models/<cell>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (Elmer input and scalar results; mesh and `.vtu` after a run) |
| `make_figures.py`, `img/` | the figure and the table |
| `results.csv` | every device: Rth mean and peak with both stackups, the PDK or measured value, the half-space values of its heat bars and of the box around them |

Details of the setup that are not mentioned above:

- The layouts of the other devices are committed thermal exports: `../../transistor_meshsize/npn13G2_coarse_model/layout`
  (npn13G2, npn13G2L with 2.5 µm, npn13G2V with 5 µm) and `../SG13S_HBT_paper_check/layout` (MFT1, MFT2 with the
  centre emitter's heat source).
- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01). The `bulk148` models are the one
  exception to the rule that all models of a test case use the same stackup: the second stackup is the question.
- 148 W/(m K) is the value commonly given for pure silicon at room temperature (the READMEs here quote 130 to 156
  from textbooks). It was not measured on IHP material, and the value below the EPI of a real wafer is not known to
  us.
- Model settings as in the other test cases: 1 mm export region and margin 0, backside at 298 K under the outline
  on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver.
- The PDK formula for the npn13G2V and npn13G2L takes the emitter length from the instance parameter `le`; the
  emitter width is not in the formulas.

## References

1. F. Korndörfer, A. Datsuk, M. Kaynak, "Layout based electro-thermal simulation setup", IEEE SiRF 2018,
   pp. 68–70. Measured values as quoted in `../SG13S_HBT_paper_check`.
