# npn13G2 in a coarse model: the TRANS marker as the footprint

> **Part 3 of 3: the footprint to use.** The `R_corr` table below is the one for chip models with npn13G2. Parts 1
> and 2, `../npn13G2_footprint` and `../npn13G2_cluster`, develop the method and explain why it works.

## The question

Parts 1 and 2 (`../npn13G2_footprint`, `../npn13G2_cluster`) put each transistor's heat into a *footprint*: the
heat bars' bounding box, grown to at least 5 or 10 µm. The transistor's temperature is then the footprint's mean
temperature in the coarse model plus `P · R_corr`. That worked within 0.7 % for transistors 10 µm or more apart.

Two real layouts are denser:

- **An LO core** (860 × 640 µm, 41 npn13G2): Nx = 1, 2, 4, 6, 9, 10, the Nx = 1 in rows of six at 11 µm pitch. The
  heat bars of neighbours are 10.8 µm apart. Footprints of 10 µm would come within 1 µm of each other.
- **A 180 GHz PA** (1600 × 1125 µm, 24 npn13G2): all Nx = 10, in pairs with the two rows of heat bars end to end,
  5.6 µm apart. The two transistors of a pair share their collector ring.

A square footprint also looks nothing like a transistor with many emitters, which is a long row. The PDK draws a
rectangle on layer 26/0 (`TRANS`, drawing) around each npn13G2: the heat bars' box plus about 2.4 µm on every side
(4.9 × 5.3 µm for Nx = 1, 21.6 × 5.3 µm for Nx = 10). It follows the transistor's shape and size, it is part of every
layout, and in both designs the `TRANS` rectangles neither overlap nor touch anything else.

Does the `TRANS` rectangle work as the footprint? We need `R_corr` for it at every transistor size used in the two
designs, and a check that it holds for neighbours as close as in these designs.

## Why the shape of the footprint matters, and where

The footprint has three jobs:

1. **The transistor's own heating.** Any shape works here, because `R_corr` is calibrated with the same shape. The
   footprint only has to be a few mesh cells wide in its short direction, so that the coarse result doesn't depend on
   mesh details.
2. **Room.** It must not overlap another transistor's footprint, and should not reach over other devices, since it
   replaces the oxide below it with silicon.
3. **Heat between neighbours.** The coarse model releases the transistor's heat over the footprint, not at the bars,
   and reads a neighbour's temperature as the mean over its footprint. A footprint that reaches out towards a
   neighbour puts heat closer to it and raises the coupling; one that grows sideways lowers it.

How large the third effect is can be estimated without FEM, on a half-space of silicon.

### A half-space estimate of the heat between neighbours

**The model.** Far from a transistor, its heat spreads into the substrate as if from a point. On a half-space of
silicon whose top surface lets no heat out, a point source of power P on the surface raises the temperature at a
distance r by

```text
ΔT(r) = P / (2π k r)          k = 83 W/(m K), the silicon of the stackup
```

All the heat goes into the lower half, so it is 2π, not the 4π of a full space. For two transistors, the source's
power is spread evenly over its heat shape (the real heat bars, or the footprint), and the receiver's temperature is
the mean over its own shape, which is what the coarse model reads. The coupling, the receiver's rise per watt in the
source, is then

```text
R_21 = 1 / (2π k) · < 1 / |r − r'| >        averaged over r' in the source and r in the receiver
```

`halfspace_estimate.py` computes this average on a grid of 0.12 µm over both shapes. It does it once with the real
heat bars (0.17 × 1.0 µm at 1.85 µm pitch) and once with each footprint rule. The ratio of the two is the error that
the footprint's shape adds to the coupling. The margins of the `TRANS` rectangle and of the device outline (the outer
edge of the collector ring, the bars' box plus about 3.2 µm) are measured on the PDK pcell.

**Check against FEM.** In part 2, Nx = 4 heats its unheated Nx = 1 neighbour, 19.5 µm away. The estimate gives
99.5 K/W, or 0.398 K at 4 mW. The fine FEM model gives 0.394 K. The estimate of the shape effect also matches: the
5 and 10 µm footprints change the coupling by −0.4 % and +1.1 % in the estimate, and by −0.8 % and +0.7 % in the
coarse FEM models at h = 2 µm.

**What it leaves out.** The heat sink at the backside, 750 µm down, and the edges of the 1 mm model; the layers at
the surface (the heat bars sit 0.36 µm deep in `Activ`, between oxide, with contacts and metal above, which carry a
little heat sideways); the coarse mesh, which smears the footprint's heat; and the temperature dependence of k.
Each of these changes the coupling in the same way for the real bars and for a footprint, at distances of 5 to 35 µm:
the backside lowers both by 1 % to 2 %, the surface layers matter only within about 1 µm. So the ratio, the shape
effect, stays right even where the absolute value is a few % off. The estimate says nothing about a transistor's own
heating, which depends on the 0.4 µm structure under its bars. That is what `R_corr` is for.

**What it gives.** The error that each footprint rule adds to the coupling between two transistors, for the
situations found in the two designs:

| Situation | 5 µm footprint | 10 µm footprint | `TRANS` | Device outline |
| --- | ---: | ---: | ---: | ---: |
| Part 2: Nx4 → Nx1, 19.5 µm | −0.4 % | +1.1 % | +1.3 % | +2.2 % |
| LO core row: Nx1 → Nx1, 11 µm | +1.8 % | +8.4 % | +1.4 % | +2.9 % |
| LO core row: Nx1 → Nx1, 22 µm | +0.4 % | +1.8 % | +0.4 % | +0.7 % |
| LO core: Nx10 → Nx4, 16 µm to the side | +2.3 % | +6.0 % | −0.8 % | −1.0 % |
| LO core: Nx10 → Nx10, 34 µm | −1.2 % | −1.8 % | +2.1 % | +3.5 % |
| PA pair: Nx10 → Nx10 end to end, 5.6 µm | −3.9 % | −5.8 % | +8.3 % | overlaps |

A footprint that reaches out towards the neighbour raises the coupling: the 10 µm square in the LO row, `TRANS` and the
outline at the end of a long row. One that is wider than the row of bars in the other direction lowers it: the 5 and
10 µm footprints of the end-to-end pair, which are 5 or 10 µm tall instead of 1 µm.

For a heated transistor this hardly matters: its own heating is 10 to 15 times larger than what a neighbour adds, so
+8 % on the coupling is about +0.5 % on its temperature. It matters for transistors that are off, whose temperature
comes only from their neighbours. The FEM models below check the estimate for the LO row and the PA pair.

## The model

The models are those of parts 1 and 2: a 1 mm × 1 mm piece of a 750 µm silicon wafer, 1 mW per emitter, backside at
298 K. They come in two groups.

**Calibration**, one transistor per model, for every size in the two designs: Nx = 1, 2, 4, 6, 8, 9, 10.

- **fine**: the PDK's heat bars on `HEAT_TRANSISTOR`, at mesh sizes 0.25, 0.125, 0.0625 and 0.03125 µm, and the
  value extrapolated from them. Nx = 1, 4, 8 and 10 are taken from `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`, which has
  the same settings. Nx = 2, 6 and 9 are new here.
- **trans**: the heat bars replaced by the transistor's `TRANS` rectangle on `Activ`, at h = 0.5, 1, 2 and 5 µm.

**Validation**, the two dense situations of the designs, each with two power cases:

![The two validation layouts with the TRANS and the 5 µm footprints](img/clusters.png)

- **row6**: six Nx = 1 in a row at 11 µm pitch, as in the LO core. Either all six are heated (1 mW each), or only
  the third.
- **pair**: two Nx = 10 end to end, heat bars 5.6 µm apart, as in the PA. Either both are heated (10 mW each), or
  only the left one. Their `TRANS` rectangles are 0.9 µm apart.

Each case is modelled three times: **fine** (heat bars, 0.0625 µm), **trans** and **fp5** (the 5 µm footprint of
parts 1 and 2), the last two at h = 2 and 5 µm. Each transistor's temperature in the coarse models is
`T_footprint,mean + P · R_corr`, with `R_corr` of the single transistor at the same h. As in part 2, `R_corr` is taken
against the single transistor's fine model at 0.0625 µm, so that the fine model's own mesh error cancels. For fp5,
`R_corr` comes from `../npn13G2_footprint/corrections.csv`.

## Results

### The correction for the TRANS footprint

![Rth of the fine model and of the TRANS footprint, and R_corr, vs the number of emitters](img/calibration.png)

On the left, the fine model (dashed) and the `TRANS` footprint in the coarse model. The footprint's Rth is a third of
the device's for Nx = 10 and a tenth for Nx = 1. On the right, `R_corr`, the gap between the two. It is almost the
same at every mesh size: from h = 0.5 µm it rises by 1 % to 2.4 % up to h = 2 µm and by 3 % to 7 % up to h = 5 µm.
Take it at the h of the coarse model.

`R_corr` in K/W for the `TRANS` footprint, from the mean / peak temperature of the converged fine model
(`trans_corrections.csv` has all mesh sizes, F, and the values against the fine model at 0.0625 µm):

| Nx | P | Rth fine | h = 0.5 µm | h = 1 µm | h = 2 µm | h = 5 µm |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 mW | 9778 / 10840 | 8736 / 9797 | 8766 / 9828 | 8835 / 9896 | 8987 / 10049 |
| 2 | 2 mW | 5440 / 5991 | 4548 / 5099 | 4573 / 5124 | 4622 / 5173 | 4754 / 5305 |
| 4 | 4 mW | 3056 / 3394 | 2350 / 2688 | 2364 / 2702 | 2396 / 2735 | — |
| 6 | 6 mW | 2163 / 2416 | 1571 / 1823 | 1581 / 1834 | 1604 / 1857 | 1663 / 1915 |
| 8 | 8 mW | 1696 / 1890 | 1181 / 1376 | 1189 / 1384 | 1206 / 1400 | 1263 / 1458 |
| 9 | 9 mW | 1538 / 1708 | 1055 / 1225 | 1062 / 1232 | 1078 / 1248 | — |
| 10 | 10 mW | 1403 / 1568 | 946 / 1111 | 953 / 1117 | 969 / 1134 | 1005 / 1170 |

— : the model didn't mesh (see below).

For Nx = 1 the `TRANS` rectangle (4.9 × 5.3 µm) is about the 5 µm footprint, and so is `R_corr` (8835 against 8812 K/W
at h = 2 µm). For Nx = 10 it is longer (21.6 µm against 16.8 µm), and `R_corr` is 9 % larger (969 against 888 K/W).

**Sizes in between.** `R_corr` follows a smooth line over Nx in log-log scale. Interpolated in log-log from Nx = 1, 4,
8 and 10, it gives the computed values of Nx = 2, 6 and 9 within 0.5 % at h ≤ 2 µm. At h = 5 µm the worst is −1.7 %
(Nx = 2), because Nx = 4 is missing there. A transistor size that isn't in the table can be interpolated.

**Meshing.** Two of the 28 `TRANS` models failed in gmsh, both at h = 5 µm: Nx = 4 and Nx = 9. As in part 1, the
failing elements have zero volume and sit in the oxide next to the transistor's own small shapes, here at the top of
the contacts. The same can happen in a chip model at h = 5 µm.

### The validation

![Error of coarse model plus R_corr against the fine model, per transistor](img/validation_error.png)

Each point is one transistor: the coarse model plus `P · R_corr`, against the fine model, in % of the fine model's
temperature rise. Squares are the `TRANS` footprint, circles the 5 µm footprint. The grey band is ±1 %. The top row is
the mean temperature, the bottom row the peak. "(off)" marks unheated transistors, whose temperature comes only from
their neighbours.

- **Heated transistors** are right with both footprints: within 0.3 % (mean) and 0.4 % (peak) at h = 2 µm, 0.4 % and
  0.6 % at h = 5 µm for `TRANS`, and 0.5 % and 0.5 % for the 5 µm footprint. This holds in the dense row (all six
  heated, 9.7 to 9.9 K) and in the pair (14.6 K).
- **Unheated transistors in the row** are within 1 % at h = 2 µm. At h = 5 µm the neighbours of the heated one come
  out up to 2.4 % (`TRANS`) and 1.7 % (5 µm footprint) too warm. That is 4 mK on 0.17 K.
- **The unheated transistor of the pair** comes out 8.3 % (h = 2 µm) and 9.6 % (h = 5 µm) too warm with `TRANS`, and
  4.0 % and 2.1 % too cool with the 5 µm footprint. Its fine mean rise is 0.99 K, so `TRANS` adds 0.08 K. The `TRANS`
  rectangles of the pair face each other at 0.9 µm, which puts the heat closer to the neighbour than the bars are.
- **The peak of the unheated Nx = 10 in the pair** is 1.57 K in the fine model, against a mean of 0.99 K: the emitters
  at the end facing the heated transistor are much warmer than those at the far end. The footprint's mean can't show
  that, so every footprint comes out 31 % to 39 % too low on the peak. The footprint's hottest node doesn't help
  either: +57 % for `TRANS`, whose end reaches towards the heat. (For the 5 µm footprint it happens to be within 3 %.)

The half-space estimate predicted the shape effects. Error of the coupling, estimate against the coarse FEM models at
h = 2 µm:

| Unheated receiver | 5 µm footprint, estimate | 5 µm footprint, FEM | `TRANS`, estimate | `TRANS`, FEM |
| --- | ---: | ---: | ---: | ---: |
| LO row, 11 µm from the heated one | +1.8 % | +1.0 % to +1.1 % | +1.4 % | +0.4 % to +0.9 % |
| LO row, 22 µm | +0.4 % | +0.1 % | +0.4 % | +0.1 % to +0.2 % |
| PA pair, end to end | −3.9 % | −4.0 % | +8.3 % | +8.3 % |

(Two values: the receivers on both sides of the heated transistor.) In the row the estimate is about 0.5 points too
high, in the pair it is exact. It is a quick check of the shape effect in a new layout.

## What we learn

1. The `TRANS` rectangle works as the footprint. Heated transistors come out within 0.4 % (mean) and 0.6 % (peak) of
   the fine model, at h = 2 and 5 µm, in the densest situations of both designs: as good as the 5 µm footprint.
2. It needs no rule: it is drawn by the PDK around every npn13G2, follows the transistor's shape and size, and doesn't
   overlap in either design. The 10 µm footprint doesn't fit the LO core, and the device outlines overlap in the PA.
3. `R_corr` for `TRANS` is in the table above. Sizes in between can be interpolated in log-log over Nx, within 0.5 %
   at h ≤ 2 µm.
4. The shape of the footprint matters only for a transistor that is off or barely heated, right next to a heated one.
   End to end at 5.6 µm, `TRANS` puts 8 % too much heat into the unheated neighbour (0.08 K at 10 mW), the 5 µm
   footprint 2 % to 4 % too little. A half-space estimate predicts these shape effects within about 0.5 points.
5. The peak temperature of an unheated transistor that is heated from one end can't come from a footprint mean: it
   is 31 % to 39 % too low.
6. At h = 5 µm, two of seven transistor sizes didn't mesh with `TRANS`. Use h ≤ 2 µm, or check the mesh.

## Open questions

- The peak of unheated transistors: a temperature at the end of the footprint facing the heat (not the hottest
  node) might work. It would need a rule and a check.
- Meshing at h = 5 µm: as in part 1, a footprint that also removes the small front-end shapes under it would give
  gmsh nothing small to mesh around, but needs its own `R_corr`.
- A model of the whole LO core or PA, coarse with `TRANS` footprints, against a fine model of a part of it. The
  validation here used only the two closest situations from the designs.
- Other npn types (npn13G2L, npn13G2V) need their own `R_corr`. Whether the PDK draws their `TRANS` the same way is not
  checked.
- At the power of a real PA, the silicon's k(T) makes Rth depend on the temperature (see part 1).

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`.

Two other test cases must be solved first (their results are committed with them):

- `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`: the fine models of Nx = 1, 4, 8 and 10, all four mesh sizes
- `../npn13G2_footprint`: `corrections.csv`, the `R_corr` of the 5 µm footprint

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622.

```bash
# 1. Make the transistor and cluster layouts from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Thermal exports, footprint layouts and the 60 model folders (or a part: --part calibration)
python build_models.py

# 3. Mesh, solve and write <model>_temperatures.csv (2 models fail to mesh, see above; run_models.py goes on and
#    lists them at the end)
python ../../../run_models.py models/*/*

# 4. Figures for this README, trans_corrections.csv and validation.csv
python make_figures.py

# 5. The half-space estimate (numpy only, about a minute)
python halfspace_estimate.py
```

The model names are `npn13G2_Nx<N>_<variant>_h<h>` (variant fine or trans) in `models/Nx<N>/`, and
`<cluster>_<case>_<variant>_h<h>` (cluster row6 or pair, case all or one, variant fine, trans or fp5) in
`models/<cluster>/`.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_cells.py` | makes `layout/npn13G2_Nx<N>.gds`, `layout/row6.gds` and `layout/pair.gds` from the PDK pcell |
| `build_models.py` | thermal exports, footprint layouts, the settings of this test case, the model folders |
| `layout/thermal_<cell>.gds` | the exported layout: heat bars on layers 202 and up (one per transistor), region outline on 201 |
| `layout/thermal_<cell>_trans.gds`, `_fp5.gds` | the same with each transistor's heat bars replaced by its footprint |
| `layout/*_thermalmap.json` | which heat source belongs to which transistor |
| `models/<device>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (mesh, Elmer input, results) |
| `make_figures.py`, `img/` | the figures of this README |
| `trans_corrections.csv` | Rth_coarse, `R_corr` and F of the `TRANS` footprint, against the converged fine value and the one at 0.0625 µm |
| `validation.csv` | every transistor of the validation: fine, footprint, footprint + `P · R_corr`, errors |
| `halfspace_estimate.py` | the half-space estimate of the coupling between neighbours |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in parts 1 and 2. All
  models use this one file.
- The thermal export doesn't keep layer 26/0. The `TRANS` rectangles are read from the layout the export was made
  from, and each is matched to the heat source whose bars it contains (`testcase_tools.trans_footprints`).
- The footprint replaces only the heat bars. The emitter contacts and all other shapes of the transistors stay.
- The model settings are those of parts 1 and 2: 1 mm export region and margin 0, backside at 298 K under the outline
  on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon.
