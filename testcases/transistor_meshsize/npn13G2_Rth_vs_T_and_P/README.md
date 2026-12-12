# npn13G2: Rth and R_corr at real power and on a warm chip

**In short**

- Rth of the npn13G2 is 1.25 times higher at 85 °C and 1.4 times at 125 °C. A fixed `R_corr` is then 14 % to 30 %
  too low.
- The cure: a Kirchhoff transform of `P · R_corr` from the footprint's temperature, with a silicon share of 0.89. It
  keeps heated transistors within 1 % (mean) and 3 % (peak) up to 125 °C and 3 mW per emitter.
- The 1 mW per emitter of the `npn_vs_PDK` test cases already adds 2 % to 3 % to Rth; the coarse-model values are
  for small power.

## The question

The test cases in `npn_vs_PDK` compute the thermal resistance of the npn13G2 with 1 mW per emitter and the backside
at 298 K, and so did the coarse-model test case at first.
In a real chip neither holds: an emitter dissipates a few mW, and the chip is at 85 °C or more. The stackup's
silicon conducts heat worse as it gets warmer (83 W/(m K) at 298 K, 65 at 85 °C, 56 at 125 °C), so Rth rises with
both.

Three questions:

1. How much of the published Rth and `R_corr` values is already due to the 1 mW? What are the values at small
   power?
2. How much do Rth and the coarse-model method of [`../npn13G2_coarse_model`](../npn13G2_coarse_model/README.md)
   change on a warm backside and at real power?
3. Is there a rule that gets the device temperature from the values at 298 K and small power, without new fine
   models?

## The models

The layouts, settings and mesh sizes are those of `../npn13G2_coarse_model`: one npn13G2 in a 1 mm × 1 mm piece of a
750 µm wafer, with the PDK's heat bars (fine model, mesh extrapolated to 0) or with the `TRANS` footprint on `Activ`
(coarse model). Only the power and the backside temperature change:

- **Reference**: 298 K, 0.01 mW per emitter (0.1 K rise), Nx = 1, 2, 4, 6, 8, 9 and 10, fine models and both
  footprints at h = 0.5 to 5 µm. At this power the silicon's temperature dependence plays no part.
- **Matrix**: Nx = 1, 4 and 10, with the backside at 298 K, 358 K (85 °C) and 398 K (125 °C), each with 0.01, 1 and
  3 mW per emitter. Fine models, and the `TRANS` footprint at h = 2 µm.
- **Clusters**: the two dense layouts of the coarse-model validation, all transistors heated with 3 mW per emitter
  on a 398 K backside: six Nx = 1 in a row at 11 µm pitch (row6), and two Nx = 10 end to end (pair).
- **Other devices**, to see whether the rule's one fitted number carries over: npn13G2L (2.5 µm emitters, Nx = 1
  and 4), npn13G2V (5 µm emitters, Nx = 1 and 8), and the npn13G2 Nx = 10 of the 60 GHz PA in its 200 µm cut-out,
  with the chip's wiring and with only the pcell's metal. Backside at 298 K, 85 °C and 125 °C with 0.01 mW per
  emitter, and 125 °C with 3 mW per emitter.

The hottest silicon in these models is at 472 K. The stackup's table ends at 493 K.

## Results

### 1 mW per emitter is not small power

Rth of the fine models in K/W (mean / peak temperature of the heat bars):

| Nx | 0.01 mW per emitter (reference) | 1 mW per emitter (`npn13G2_Rth_vs_Nx`) | Difference |
| ---: | ---: | ---: | ---: |
| 1 | 9591 / 10627 | 9778 / 10840 | +1.9 % |
| 2 | 5325 / 5861 | 5440 / 5991 | +2.2 % |
| 4 | 2982 / 3309 | 3056 / 3394 | +2.5 % |
| 6 | 2108 / 2351 | 2163 / 2416 | +2.6 % |
| 8 | 1650 / 1837 | 1696 / 1890 | +2.8 % |
| 9 | 1495 / 1659 | 1538 / 1708 | +2.9 % |
| 10 | 1364 / 1522 | 1403 / 1568 | +2.9 % |

With 1 mW per emitter the heat bars are 10 to 14 K warmer than the backside, and that already lowers the silicon's
conductivity near them by 4 % to 6 %. The values at 1 mW are right for 1 mW at 298 K, but they are not a property
of the transistor alone. The reference values are.

The reference values follow a power law within 0.4 % (mean) and 0.8 % (peak):

```text
Rth_device = 9594 K/W · Nx^−0.846   (mean)        10593 K/W · Nx^−0.842   (peak)
```

The footprint's mesh factor, fitted in the same way as in the coarse-model test case, is
`0.956 − 0.272 · h / √(W·L)` (with 1 mW per emitter it was 0.964 and 0.277). With it, `R_corr` from the formula
gives the device temperature within 0.5 % of the FEM models with `TRANS`, and 1.4 % with the 5 µm footprint.

Reference `R_corr` in K/W for the `TRANS` footprint (mean temperature; for the peak add the difference of the two
Rth values above):

| Nx | h = 0.5 µm | h = 1 µm | h = 2 µm | h = 5 µm |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 8551 | 8582 | 8650 | 8802 |
| 2 | 4436 | 4461 | 4509 | 4641 |
| 4 | 2280 | 2294 | 2326 | — |
| 6 | 1520 | 1530 | 1553 | 1610 |
| 8 | 1140 | 1148 | 1164 | 1220 |
| 9 | 1016 | 1023 | 1039 | — |
| 10 | 912 | 918 | 934 | 969 |

— : the model didn't mesh, as in the coarse-model test case. These values are 2 % to 4 % below the ones published
there. `reference.csv` has all of them, for both footprints.

### Rth on a warm backside and at real power

![Rth of the fine models over the power per emitter, for three backside temperatures](img/rth_vs_power.png)

The points are fine models, the dashed line is the reference value.

| Change | Rth (mean) against the reference |
| --- | --- |
| Backside at 85 °C, small power | × 1.25 (Nx = 1) to × 1.26 (Nx = 10) |
| Backside at 125 °C, small power | × 1.41 to × 1.43 |
| 3 mW per emitter, backside at 298 K | × 1.06 to × 1.09 |
| 3 mW per emitter, backside at 125 °C | × 1.50 to × 1.56 |

The silicon alone would give × 1.28 at 85 °C and × 1.47 at 125 °C. Rth rises a little less, because part of the heat
flows through the emitter contact, the metal and the oxide, whose conductivity is constant in the stackup.

### The coarse method without a correction for temperature

The coarse model was solved at the same backside temperature and power, with the silicon's k(T), so the footprint's
temperature is right. Adding `P · R_corr` with the reference `R_corr` then leaves the device too cool, because
`R_corr` is 70 % to 90 % of the device's temperature rise:

| Case | Device temperature rise (mean), coarse method against the fine model |
| --- | --- |
| 298 K, 1 mW per emitter | −1.9 % to −2.5 % |
| 298 K, 3 mW per emitter | −5.6 % to −7.4 % |
| 85 °C, 0.01 to 3 mW | −14 % to −22 % |
| 125 °C, 0.01 to 3 mW | −20 % to −30 % |

This error is on the unsafe side.

### The rule: Kirchhoff transform with a silicon share

If all the heat flows through one material whose conductivity depends on the temperature, the nonlinear problem can
be solved exactly from the linear one (Kirchhoff transform). The rise δ above a base temperature T_base follows
from the rise θ at small power and reference temperature:

```text
∫ k(T) dT  from T_base to T_base + δ   =   k(T_ref) · θ
```

For the device over its footprint: T_base is the footprint's temperature in the coarse model, and θ = P · `R_corr`
with the reference `R_corr`. Used as it is, the rule over-corrects by 2 % to 6 % (mean) and up to 8 % (peak),
because not all of `R_corr` is silicon. With k(T)^s in place of k(T) and one fitted number, the silicon share
s = 0.89, it fits:

```text
ΔT_device = ΔT_footprint + δ
∫ k(T)^0.89 dT  from T_footprint to T_footprint + δ   =   k(298 K)^0.89 · P · R_corr
```

**What the silicon share means.** It says how strongly the device's own rise follows the silicon's k(T):

- Only the silicon (`Activ`, EPI, substrate) has a temperature-dependent conductivity in the stackup. Part of the
  transistor's heat leaves through the emitter contact, Metal1 and the oxide, whose conductivity is constant
  there. That part of `R_corr` doesn't grow on a warm chip.
- s = 1 would treat `R_corr` as pure silicon (the plain Kirchhoff transform, which over-corrects). s = 0 would be
  no temperature correction at all: δ = P · `R_corr`. s = 0.89 says that `R_corr` behaves almost, but not fully,
  like silicon.
- The share is a fit, not a value derived from the geometry: one number, fitted to the mean temperatures of the
  npn13G2 with 1, 4 and 10 emitters (details below).

In code: `testcase_tools.device_rise(rise_footprint, t_footprint, power, r_corr_ref, table)`, with `r_corr_ref`
from `testcase_tools.r_corr(testcase_tools.rth_npn13G2(nx), W, L, h)` and `table`
from `testcase_tools.stackup_table(stackup, "Si_vs_T_IHP")`.

![Error of the coarse method against the fine model, without correction, with the Kirchhoff transform, and with the silicon share](img/coarse_error.png)

Error of the device's temperature rise against the fine model:

| | Mean temperature | Peak temperature |
| --- | --- | --- |
| Matrix, reference `R_corr` as it is | −1.9 % to −30 % | −1.9 % to −29 % |
| Matrix, Kirchhoff transform, all silicon | +0.2 % to +5.7 % | +0.4 % to +8.1 % |
| Matrix, Kirchhoff transform, share 0.89 | −0.3 % to +0.7 % | 0 % to +2.8 % |
| Matrix, the same with `R_corr` from the formula | −0.7 % to +0.6 % | −0.4 % to +2.3 % |
| Clusters (not in the fit), share 0.89 | +0.6 % to +0.9 % | +2.3 % to +3.1 % |

The share was fitted to the mean temperatures of the matrix. The clusters were not in the fit: there the footprints
are 6 K (row6) and 24 K (pair) above the backside, mostly from the neighbours' heat, and the rule takes that from
the footprint's temperature.

The same transform also gives a single device's Rth over a backside at any temperature, from its reference Rth:
within 1.4 % (mean) and 2.4 % (peak) with the share 0.89. `matrix.csv` and `clusters.csv` have every case.

### Does the share carry over to other devices?

The share was fitted to the npn13G2 with Nx = 1, 4 and 10 together. Fitted to each device by itself (at 85 °C and
125 °C, small power), it comes out as follows. The last two columns are the error of the coarse method when the
common 0.89 is used anyway, over all hot cases of that device:

| Device | Own share, mean / peak | Error with 0.89, mean | Error with 0.89, peak |
| --- | --- | --- | --- |
| npn13G2, Nx = 1 | 0.88 / 0.84 | +0.1 % to +0.7 % | +1.1 % to +2.8 % |
| npn13G2, Nx = 4 | 0.895 / 0.855 | −0.2 % to 0 % | +0.6 % to +1.9 % |
| npn13G2, Nx = 10 | 0.90 / 0.86 | −0.3 % to −0.1 % | +0.5 % to +1.8 % |
| npn13G2L, 2.5 µm, Nx = 1 | 0.845 / 0.83 | +0.8 % to +1.6 % | +1.2 % to +1.9 % |
| npn13G2L, 2.5 µm, Nx = 4 | 0.86 / 0.855 | +0.4 % to +1.0 % | +0.5 % to +1.0 % |
| npn13G2V, 5 µm, Nx = 1 | 0.86 / 0.83 | +0.6 % to +1.0 % | +1.2 % to +2.0 % |
| npn13G2V, 5 µm, Nx = 8 | 0.90 / 0.865 | −0.2 % to −0.1 % | +0.2 % to +0.8 % |
| npn13G2 Nx = 10 in the 60 GHz PA, pcell metal only | 0.90 / 0.87 | −0.2 % to 0 % | +0.3 % to +1.4 % |
| npn13G2 Nx = 10 in the 60 GHz PA, with the chip's wiring | 0.82 / 0.80 | +1.0 % to +2.7 % | +0.5 % to +2.2 % |

- The share is not one number: it runs from 0.82 to 0.90 for the mean and from 0.80 to 0.87 for the peak. It is
  lower where more of the heat leaves through contacts and metal: small devices, and most of all the transistor
  with the chip's wiring on it.
- Using 0.89 for all of them costs little: at most +2.7 % (mean) and +2.8 % (peak), and never more than 0.3 % too
  cool. 0.89 is near the upper end of the range, and a share that is too high makes the device too hot.
- These errors are for the temperature correction alone. `R_corr` is each device's own reference value here. The
  wired transistor's 5 % to 6 % from `R_corr` of the isolated transistor (coarse-model test case) comes on top.
- The peak of the wired cut-out at 3 mW is less certain than the others: its three mesh sizes don't converge
  well (steps of 54 and 39 K/W), which moves the extrapolated value by about 3 %.

`shares.csv` has these values, and the share of each whole device over the backside (0.865 to 0.945).

## What we learn

1. Rth and `R_corr` values computed with 1 mW per emitter hold 2 % to 4 % from the silicon's temperature
   dependence. That is more than the 0.3 % to 0.9 % that the coarse-model checks quote. The values to build on are
   the reference values above; the coarse-model test case has since been rerun at 0.01 mW per emitter and gives the
   same values.
2. On a warm chip, a fixed `R_corr` is wrong by 14 % to 30 %, on the unsafe side. For a system-level model this is
   the largest error of the method found so far.
3. The coarse model itself must be solved with the real power, the real backside temperature and the silicon's
   k(T). Then the footprint's temperature is right, and it is the base for the correction.
4. One rule covers power and temperature: the Kirchhoff transform of `P · R_corr` from the footprint's
   temperature, with a silicon share of 0.89. It keeps heated transistors within 1 % (mean) and 3 % (peak, on the
   safe side) from 25 °C to 125 °C and up to 3 mW per emitter, also in dense layouts.
5. `R_corr` needs no new fine models for another temperature: the reference value and the silicon's k(T) table are
   enough.
6. The share 0.89 is not a constant of the technology. For the three npn types and a wired transistor it lies
   between 0.82 and 0.90. Using 0.89 for all of them stays within 3 % and errs on the hot side. A device's own
   share takes two more fine models (85 °C and 125 °C at small power) and brings it within 0.3 % (mean).

## Limits and open questions

- The share is checked for the three npn types and one wired transistor, in this stackup. Devices whose heat
  flows mainly through oxide (poly resistors) or that sit in a different structure (MOSFETs) are not checked; for a
  resistor the share should be far lower, and the rule in this form may not fit.
- The peak comes out up to 3 % too hot with the share fitted to the mean. A share of its own for the peak would
  remove that; it is not fitted here.
- Backside temperatures of 298 K to 398 K and up to 3 mW per emitter are covered. The stackup's table ends at
  493 K, and it has a kink at its first point (295 K), just below the 298 K backside.
- All of this follows the stackup's k(T), which is IHP's fit (see `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`). Whether the
  real silicon near the transistor follows that curve is not checked here. The metal's and the oxide's
  conductivity are constant in the stackup; in reality they change with temperature too, by less.
- Unheated transistors need no correction (P = 0); their limits are those of the coarse-model test case.
- The test cases in `npn_vs_PDK` still use 1 mW per emitter (2 % to 3 % above the small-power value). The
  coarse-model test case is rerun at 0.01 mW per emitter; `testcase_tools` holds only these values.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. KLayout and the PDK are not needed: the layouts are
the committed thermal exports of `../npn13G2_coarse_model/layout`.

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, Elmer 26.2.

```bash
# 1. The 280 model folders (or a part: --part lowpower, matrix, clusters or share)
python build_models.py

# 2. Mesh, solve and write <model>_temperatures.csv (2 models fail to mesh, see above; run_models.py goes on and
#    lists them at the end). About 75 minutes.
python ../../../run_models.py models/*/*

# 3. Figures (img/), reference.csv, matrix.csv and clusters.csv; prints the tables
python make_figures.py
```

Unlike the older test cases, this one keeps its meshes and result fields (`.msh`, `mesh/`, `.vtu`) out of git
(`.gitignore`): they would add several GB. The model scripts, the Elmer input and every `<model>_temperatures.csv`
are committed, so step 3 (figures and tables) works from a fresh clone; step 2 makes the meshes and fields again.

The model names are `<cell>_<variant>_h<h>_T<T>_P<P>` in `models/<cell>/`: cell `npn13G2_Nx<N>`, `row6`, `pair`,
`npn13G2L_Nx<N>` and `npn13G2V_Nx<N>` (the cells `npn13G2L_le2.5_Nx<N>` and `npn13G2V_le5_Nx<N>`, with short names
so that the mesh files' paths stay below 260 characters on Windows), `mpa60_cutout` or `mpa60_nowiring`;
variant `fine` (heat bars), `trans` or `fp5` (footprints); h the mesh size at the heat source in µm; T the backside
temperature in K, rounded (358 is 358.15 K, 398 is 398.15 K); P the power per emitter in mW.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `.gitignore` | keeps meshes and `.vtu` files out of git |
| `build_models.py` | the settings of this test case and the model folders |
| `models/<cell>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (Elmer input and scalar results; mesh and `.vtu` after a run) |
| `make_figures.py`, `img/` | the figures and the tables |
| `reference.csv` | 298 K, 0.01 mW per emitter: Rth of the fine models, of both footprints, `R_corr`, and the footprint from the formula |
| `matrix.csv` | every Nx, backside temperature and power: the fine model, and the errors of each way to predict it |
| `clusters.csv` | the same for every transistor of row6 and pair |
| `shares.csv` | per device: its own silicon share (mean, peak; whole device and coarse method), and the coarse method's error with 0.89 and with its own share |
| `../../../testcase_tools.py` | `kirchhoff_rise`, `device_rise`, `stackup_table`, and the reference values (`rth_npn13G2`, `footprint_rth`, `r_corr`, `SILICON_SHARE`) |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in
  `../npn13G2_coarse_model`. All models use this one file.
- The model settings are those of the coarse-model test case: 1 mm region and margin 0, backside under the outline
  on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver.
- The fine values are extrapolated from the last three mesh sizes, as elsewhere: the reference from 0.25, 0.125,
  0.0625 and 0.03125 µm, the matrix from 0.125, 0.0625 and 0.03125 µm. The matrix at 298 K and 1 mW reproduces the
  published values (9778, 3056 and 1403 K/W).
- In the clusters, the fine model has h = 0.0625 µm, and `R_corr` is taken against the single transistor's
  reference at the same mesh size, so that the fine mesh's own error cancels (as in the coarse-model validation).
- The table is read linearly between its points, as Elmer does.
