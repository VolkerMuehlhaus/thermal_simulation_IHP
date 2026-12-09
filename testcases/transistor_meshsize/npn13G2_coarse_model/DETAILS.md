# npn13G2 in a coarse thermal model: details

The summary is in [README.md](README.md): the method, its assumptions, and what it covers. This file has the
models, all results, and how to repeat them.

## The model

The models are those of `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`: npn13G2 from the PDK pcell in a 1 mm × 1 mm piece of a
750 µm silicon wafer, backside at 298 K. The power is small, 0.01 mW per emitter (a rise of 0.1 K), so that the
silicon's k(T) plays no part and Rth belongs to the device alone; with the 1 mW per emitter of that test case Rth is
2 % to 3 % higher (`../npn13G2_Rth_vs_T_and_P`). Only the heat source and the mesh at the heat source
(`refined_cellsize`, h) change:

- **fine**: the PDK's heat bars on `HEAT_TRANSISTOR`, at h = 0.25, 0.125, 0.0625 and 0.03125 µm, and the value
  extrapolated from them ("converged"). This is the reference.
- **trans**: the heat bars replaced by the `TRANS` rectangle on `Activ`, at h = 0.5, 1, 2 and 5 µm.
- **fp5**: the heat bars replaced by their bounding box grown to at least 5 µm in x and y, on `Activ`, at the same h.

trans and fp5 are built with gds2palace's coarse mode (`device_heat_sources = 'coarse'`, the footprint written into
the thermal map), as a chip model would be. That mode also simplifies the transistor's own small shapes: its
contacts and emitter windows inside the footprint become one block, its Metal1 inside the footprint another, each
with a fill factor that keeps the metal's share, and vias between the same two metal shapes become one rectangle
with a fill factor (`via_rectangles`). The fit includes these blocks (see "Refit with device blocks" below).
- **bars**: the heat bars as in the fine model, but at h = 1, 2 and 5 µm. This shows what a coarse mesh does without
  the method.

The sketch shows the transistor with 4 emitters. On the left is the top view, with the transistor's `Activ` (blue),
its four heat bars (orange) and the two footprints. On the right are two cuts along the dashed line, through one
emitter:

![Top view of the npn13G2 with Nx = 4 and its footprints, and cuts through the heat bar and the TRANS footprint](img/footprint_sketch.png)

- **Top cut, the fine model:** the heat bar is the top 40 nm of the `Activ` silicon, under the emitter contact. Its
  heat flows down through 0.36 µm of silicon into the EPI.
- **Bottom cut, the coarse model:** gds2palace gives the footprint the z range and the material of its target layer,
  so it is a block of silicon, 0.4 µm high, heated as a whole. It sits on the EPI everywhere. Under the footprint it
  replaces both the transistor's own `Activ` and the oxide between the `Activ` shapes. `R_corr` takes care of that,
  since it is calibrated with the same footprint.

The contacts and Metal1 above the transistor stay in every model: as drawn in the fine and bars models, as blocks in
the trans and fp5 models.

**Calibration**, one transistor per model, for every size in two real designs (an LO core and a 180 GHz PA): Nx = 1,
2, 4, 6, 8, 9 and 10. The bars models are made for Nx = 1, 4, 8 and 10 only.

**Validation**, the two densest situations of those designs, each with two power cases:

![The two validation layouts with the TRANS and the 5 µm footprints](img/clusters.png)

- **row6**: six Nx = 1 in a row at 11 µm pitch, as in the LO core. Their heat bars are 10.8 µm apart. Either all six
  are heated (0.01 mW each), or only the third.
- **pair**: two Nx = 10 end to end, as in the PA. Their heat bars are 5.6 µm apart, their `TRANS` rectangles 0.9 µm,
  and they share their collector ring. Either both are heated (0.1 mW each), or only the left one.
- **array30**: 30 transistors in one model, Nx = 1, 2, 4, 6, 8 and 10 mixed: 6 columns at 26 µm pitch and 5 rows at
  10 µm, each row shifted by one size. The `TRANS` rectangles are 4.45 to 21 µm apart in x and 4.7 µm in y. Either
  all are heated at 0.01 mW per emitter, or each at 0.25, 1, 2, 0.5 or 1.5 times that, in turn through the thermal
  map ("mixed"). It is the step towards a chip: the largest model before had six heated transistors.

Each case is modelled as fine (heat bars, 0.0625 µm), trans and fp5 (h = 2 and 5 µm); array30 as fine and trans
(h = 1 and 2 µm). Here `R_corr` is taken against
the single transistor's fine model at 0.0625 µm, so that the fine model's own mesh error cancels.

**A real design**: the npn13G2 Nx = 10 of a 60 GHz PA, in a 200 µm cut-out with all its wiring, and the same
cut-out with only the pcell's own metal ([its own section](#a-real-design-the-60-ghz-power-amplifier)).

## Results

### What a coarse mesh does

![Rth of the coarse heat source vs mesh size, against the fine reference](img/coarse_vs_h.png)

The dashed line is the fine reference. Without a footprint, the heat bars come out far too cool on a coarse mesh:
at h = 2 µm, 41 % for Nx = 4 (1751 instead of 2982 K/W) and 48 % for Nx = 1. The error depends on h, so it can't be
corrected with a fixed value.

The footprints are cooler still, since their heat is spread over a larger area. But they change much less with h,
because they are a few mesh cells wide: the `TRANS` footprint falls by 5 % to 10 % from h = 0.5 to 2 µm, and that
is a small part of the device's Rth. `R_corr` adds
the difference to the dashed line back.

### The correction

![Rth of the fine model and of the TRANS footprint, and R_corr, vs the number of emitters](img/calibration.png)

On the left, the fine model (dashed) and the `TRANS` footprint in the coarse model. The footprint's Rth is a third of
the device's for Nx = 10 and a tenth for Nx = 1: most of a small transistor's Rth sits in the first few µm around the
bars. On the right, `R_corr`, the gap between the two. It is almost the same at every mesh size: from h = 0.5 µm it
rises by 1.2 % to 2.4 % up to h = 2 µm and by 3 % to 7 % up to h = 5 µm. Take it at the h of the coarse model.

`R_corr` in K/W for the `TRANS` footprint, from the mean / peak temperature of the converged fine model:

| Nx | Rth fine | h = 0.5 µm | h = 1 µm | h = 2 µm | h = 5 µm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 9591 / 10627 | 8552 / 9587 | 8584 / 9620 | 8653 / 9688 | 8803 / 9838 |
| 2 | 5325 / 5861 | 4438 / 4973 | 4459 / 4995 | 4511 / 5047 | 4637 / 5173 |
| 4 | 2982 / 3309 | 2280 / 2608 | 2295 / 2622 | 2326 / 2654 | 2406 / 2733 |
| 6 | 2108 / 2351 | 1520 / 1764 | 1530 / 1774 | 1553 / 1796 | 1611 / 1854 |
| 8 | 1650 / 1837 | 1140 / 1328 | 1148 / 1335 | 1164 / 1352 | 1221 / 1408 |
| 9 | 1495 / 1659 | 1017 / 1181 | 1023 / 1187 | 1039 / 1203 | 1087 / 1251 |
| 10 | 1364 / 1522 | 912 / 1070 | 919 / 1077 | 934 / 1092 | 970 / 1128 |

`R_corr` for the fallback, the 5 µm footprint, at the mesh sizes of a chip model:

| Nx | h = 2 µm | h = 5 µm |
| ---: | ---: | ---: |
| 1 | 8632 / 9668 | 8774 / 9809 |
| 2 | 4360 / 4896 | 4559 / 5095 |
| 4 | 2088 / 2416 | 2198 / 2525 |
| 6 | 1409 / 1652 | 1497 / 1741 |
| 8 | 1061 / 1248 | 1131 / 1318 |
| 9 | 952 / 1116 | 1013 / 1176 |
| 10 | 856 / 1014 | 913 / 1071 |

For Nx = 1 the two footprints are about the same size, and so is `R_corr`. For Nx = 10 the `TRANS` rectangle is longer
(21.6 µm against 16.8 µm), and `R_corr` is 9 % larger.

`corrections.csv` has all values: Rth_coarse, `R_corr` and F for both footprints and every Nx and h, against the
converged fine model and against the one at 0.0625 µm.

**Sizes in between.** For the `TRANS` footprint, `R_corr` follows a smooth line over Nx in log-log scale.
Interpolated in log-log from Nx = 1, 4, 8 and 10, it gives the computed values of Nx = 2, 6 and 9 within 0.5 % at
h ≤ 2 µm. At h = 5 µm the worst is −0.8 % (Nx = 2). The 5 µm footprint
interpolates less well for Nx = 2 (−2.6 % to −3.7 %): for Nx = 1 and 2 it is the same 5 × 5 µm square, and only from
Nx = 3 on it grows with the transistor.

**Meshing.** With the device blocks and via rectangles, all 56 trans and fp5 models meshed at gmsh's first random
seed, also at h = 5 µm. Before the refit, with the transistor's contacts as drawn, two of the 28 `TRANS` models
failed at h = 5 µm (Nx = 4 and 9): zero-volume elements in the oxide at the top of the contacts, where a 5 µm mesh
had to fit around features of 0.1 to 0.6 µm. gds2palace newer than 0.13.3 meshed them with another random seed.

### R_corr by calculation

The table holds one value per transistor size, footprint and h. It splits into two parts of different origin:

```text
R_corr = Rth_device − Rth_footprint(h)
```

- `Rth_device` is the transistor's own Rth, from the fine model. It depends on the transistor's layout (bars,
  emitter contact, Metal1, the `Activ` it sits on), not on the coarse model.
- `Rth_footprint(h)` is the footprint alone in the coarse model. It depends only on the rectangle (W × L) and h, not
  on the transistor.

**The footprint part is a formula.** A rectangle with uniform heat flux on the surface of a silicon half-space
(adiabatic top) has an exact mean temperature: the spreading resistance of a rectangle (Yovanovich), here with
k = 83 W/(m K), the stackup's silicon at 298 K:

```text
R_halfspace = ψ(ε) / (k · √(W·L)),   ε = L / W
ψ(ε) = (√ε / π) · [ asinh(1/ε) + asinh(ε)/ε + (ε/3) · (1 − (1 + 1/ε²)^1.5) + 1/(3ε²) ]
       (ψ = 0.4732 for a square)
```

The FEM footprint comes out below that. Its ratio to the half-space value falls on one straight line in
h / √(W·L) for both footprint rules, all Nx and all h (the 54 npn13G2 footprint models, filled marks):

![The footprint's Rth over the half-space value, and the device temperature with R_corr from the formula](img/rcorr_formula.png)

```text
Rth_footprint(h) = R_halfspace · (0.953 − 0.267 · h / √(W·L))
```

- At h → 0 the footprint is 4.7 % below the half-space value. It is a 0.4 µm block of silicon on the EPI, under
  the contacts and Metal1, not a flat source on bare silicon.
- The slope is the coarse mesh's own error: the cooler, the larger h is against the footprint.
- The line meets the FEM footprints within 1.0 % (`TRANS`) and 1.7 % (5 µm footprint) at h ≤ 2 µm, and within
  2.2 % and 4.4 % at h = 5 µm. The footprint is a small part of the device's Rth, so this is at most 1 % of the
  device temperature (below).

**The device part is not.** The same half-space solution applied to the heat bars (all bars of the transistor, one
heat flux) gives 14 % (Nx = 10) to 21 % (Nx = 1) more than the fine model. The emitter contact and Metal1 sit
directly on the 0.17 µm bars and carry heat up and sideways, and that is a matter of each device's layout. So
`Rth_device` stays one number per device type: from a fine model, a measurement or the PDK model. For npn13G2 a
power law fits the converged fine models of Nx = 1 to 10 within 0.4 % (mean) and 0.8 % (peak):

```text
Rth_device = 9594 K/W · Nx^−0.846   (mean)        10593 K/W · Nx^−0.842   (peak)
```

The PDK's own Rth, 3260 K/W · (4 / Nx)^0.9, is 5 % to 18 % higher (see `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`).

**Together**, for npn13G2:

```text
R_corr = 9594 K/W · Nx^−0.846 − R_halfspace(W, L) · (0.953 − 0.267 · h / √(W·L))
```

In code: `testcase_tools.r_corr(testcase_tools.rth_npn13G2(nx), W, L, h)`, with W and L of the footprint in µm. Used
instead of the table, it changes the device temperature by at most 0.6 % (mean) and 0.9 % (peak) with `TRANS`, and
1.0 % with the 5 µm footprint, for every Nx and h (right of the figure).

**Check on devices that were not in the fit: npn13G2L and npn13G2V.** The npn13G2's emitter is always
0.07 × 0.9 µm (DRC rule npn13G2.a). Two other npn types have longer emitters, their own contacts (their emitters
connect to Metal1 through `Cont`) and a `TRANS` rectangle:

- **npn13G2L**, emitter 0.07 × 2.5 µm (lengths 1.0 to 2.5 µm are allowed), Nx = 1, 2, 4 at 2.8 µm pitch: heat bars of
  0.17 × 2.6 µm, `TRANS` 6.0 × 6.9 to 14.4 × 6.9 µm.
- **npn13G2V**, emitter 0.12 × 5 µm (1 to 5 µm allowed), Nx = 1, 2, 4, 8 at 2.34 µm pitch: heat bars of
  0.22 × 5.1 µm, `TRANS` 5.9 × 9.4 to 22.3 × 9.4 µm.

The models are built the same way: fine at four mesh sizes (converged), `TRANS` and 5 µm footprint at h = 0.5 to
5 µm (open marks in the figure). `Rth_device` comes from their own fine models, as it would for any new device; the
footprint part is the formula above, unchanged.

`R_corr` (mean, K/W) with the `TRANS` footprint, from the FEM models / from the formula:

| Device | Nx | Rth fine (mean / peak) | `TRANS` | h = 0.5 µm | h = 1 µm | h = 2 µm | h = 5 µm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| npn13G2L | 1 | 4694 / 5113 | 6.0 × 6.9 µm | 3866 / 3869 | 3884 / 3888 | 3929 / 3924 | 4035 / 4034 |
| npn13G2L | 2 | 2699 / 2902 | 8.8 × 6.9 µm | 2013 / 2017 | 2024 / 2029 | 2057 / 2054 | 2121 / 2129 |
| npn13G2L | 4 | 1545 / 1700 | 14.4 × 6.9 µm | 1020 / 1024 | 1028 / 1032 | 1049 / 1047 | 1099 / 1091 |
| npn13G2V | 1 | 2863 / 3117 | 5.9 × 9.4 µm | 2155 / 2159 | 2168 / 2172 | 2203 / 2199 | 2292 / 2280 |
| npn13G2V | 2 | 1759 / 1902 | 8.3 × 9.4 µm | 1149 / 1153 | 1159 / 1163 | 1184 / 1183 | 1249 / 1241 |
| npn13G2V | 4 | 1083 / 1194 | 13.0 × 9.4 µm | 596 / 600 | 602 / 606 | 617 / 619 | 662 / 656 |
| npn13G2V | 8 | 660 / 734 | 22.3 × 9.4 µm | 301 / 305 | 305 / 308 | 314 / 315 | 340 / 336 |

- With `TRANS`, the formula gives the device temperature within 0.3 % (npn13G2L) and 0.6 % (npn13G2V) at
  h ≤ 2 µm, and 0.5 % and 0.6 % at h = 5 µm: as for the npn13G2 it was fitted to. The footprint part alone is
  within 2.2 % of the FEM footprints.
- With the 5 µm footprint it is within 1.6 % (npn13G2L) and 5.0 % (npn13G2V) at h ≤ 2 µm, and 1.9 % and 4.4 % at
  h = 5 µm. The formula makes these footprints up to 7.5 % too warm. Once the heat bars' box is wider than 5 µm (Nx ≥ 4
  for npn13G2V), this footprint sits tightly on the row of emitters: contacts cover 13 % (npn13G2L, Nx = 4) to 21 %
  (npn13G2V, Nx = 4) of it, and Metal1 about half. They carry heat up and away, which the formula leaves out. Under
  `TRANS` the contacts cover 4 % to 9 %. For a long emitter the footprint is also a large part of the device's Rth
  (69 % to 76 % for the npn13G2V with Nx = 4 at h ≤ 2 µm), so the error reaches the device temperature almost in full.
  The npn13G2V's emitter contacts also reach beyond this footprint, so they are not joined into a block (only
  contacts inside the footprint are) and stay as drawn; with `TRANS` they are inside.
- The device part: the fine models are 15 % to 19 % (npn13G2L) and 8 % to 13 % (npn13G2V) below the half-space value
  of their bars, against 12 % to 17 % for the npn13G2. Taking the npn13G2's ratio at the same Nx puts `Rth_device`
  1.2 % to 2.6 % too high for the npn13G2L and 4.7 % to 5.5 % too low for the npn13G2V. That is good enough for a
  first estimate of a device without a fine model, not for the method.
- All 56 coarse models meshed and solved. Before the refit, one had failed: npn13G2L, Nx = 2, 5 µm footprint,
  h = 5 µm, where ElmerGrid crashed while converting the mesh.

### Refit with device blocks and via rectangles

A whole chip with many transistors, the 180 GHz PA (`../../chips/FMD_QNC_Stacked_180GHz_PA`), didn't mesh in
coarse mode: gmsh's 3D Delaunay failed for every random seed. Each transistor still brought its small shapes into the
mesh: 0.07 µm emitter windows, 0.16 µm contacts, Metal1 strips. gds2palace's coarse mode now simplifies them, from
the device data (key `blocks`): the contacts and emitter windows inside the footprint become one block, the Metal1
inside the footprint another, each with a fill factor that keeps the metal's share; Metal1 outside the footprint, the
wiring, stays as drawn. Vias between the same two metal shapes become one rectangle each, with a fill factor that
keeps their vertical conductance (`via_rectangles`, on in coarse models). With that, the PA's whole chip meshes.

The blocks change the coarse model near the transistor, so the trans and fp5 models were built again in coarse mode
and solved, and the mesh factor fitted again. The fine models stay as they were: their layouts are the same exports,
checked with `gds_diff.py` (no differences).

- The mesh factor moved from 0.956 − 0.272 · h / √(W·L) to 0.953 − 0.267 · h / √(W·L). The footprints' Rth changed
  by less than 1 % in almost every model (−0.04 % for Nx = 4, `TRANS`, h = 2 µm); the largest change is +5 %, for
  the 5 µm footprint of Nx = 1 at h = 5 µm.
- With `TRANS` the accuracy is the same as before: the device temperature within 0.6 % (mean) and 0.9 % (peak) for
  the npn13G2, 0.6 % for the npn13G2L and npn13G2V.
- The 5 µm footprint on the npn13G2V got worse, 5.0 % instead of 4.4 %: its emitter contacts reach beyond that
  footprint and stay as drawn, while its Metal1 becomes a block.
- The coarse meshes are smaller: array30 has 56,000 nodes at h = 1 µm and 25,000 at h = 2 µm, against 67,000 and
  32,000. Every model meshed at the first random seed, also the two that failed at h = 5 µm before, and the one whose
  mesh ElmerGrid couldn't convert.

### The validation

![Error of coarse model plus R_corr against the fine model, per transistor](img/validation_error.png)

Each point is one transistor: the coarse model plus `P · R_corr`, against the fine model, in % of the fine model's
temperature rise. Squares are the `TRANS` footprint, circles the 5 µm footprint. The grey band is ±1 %. The top row is
the mean temperature, the bottom row the peak. "(off)" marks unheated transistors, whose temperature comes only from
their neighbours.

- **Heated transistors** are right with both footprints: within 0.5 % (mean) and 0.6 % (peak) at h = 2 µm, 0.6 % and
  0.8 % at h = 5 µm for `TRANS`, and 0.5 % and 0.4 % for the 5 µm footprint. This holds in the dense row (all six
  heated: 97 mK, 9.5 to 9.7 K per mW) and in the pair (141 mK, 1.41 K per mW).
- **Unheated transistors in the row** come out 0.5 % to 1.1 % too warm at h = 2 µm, also the far ones (0.7 % at
  55 µm). At h = 5 µm the neighbours of the heated one are up to 1.9 % (`TRANS`) and 1.8 % (5 µm footprint) too
  warm. That is 0.03 mK on 1.7 mK.
- **The unheated transistor of the pair** comes out 8.6 % (h = 2 µm) and 8.8 % (h = 5 µm) too warm with `TRANS`, and
  3.7 % and 2.3 % too cool with the 5 µm footprint. Its fine mean rise is 9.9 mK, so `TRANS` adds 0.9 mK. The `TRANS`
  rectangles of the pair face each other at 0.9 µm, which puts the heat closer to the neighbour than the bars are.
  The next section explains this.
- **The peak of the unheated Nx = 10 in the pair** is 15.6 mK in the fine model, against a mean of 9.9 mK: the emitters
  at the end facing the heated transistor are much warmer than those at the far end. The footprint's mean can't show
  that, so every footprint comes out 31 % to 39 % too low on the peak. The footprint's hottest node doesn't help
  either: +57 % to +58 % for `TRANS`, whose end reaches towards the heat. (For the 5 µm footprint it happens to be within
  3 %. These two are from the runs before the refit: the results command leaves an unheated source's hottest node
  out.)

`validation.csv` has every transistor of every case.

**A factor instead of `R_corr`.** Scaling the footprint's temperature rise by `F = Rth_fine / Rth_coarse` (3 to 12 for
these transistors) gives the right temperature for a transistor alone. Next to heated neighbours it also multiplies
their heat: with all six of the row heated, each comes out 36 % to 53 % too warm at h = 2 µm (up to 67 % at
h = 5 µm). The unheated transistors get 2.5 to 10 times their fine temperature rise at h = 2 µm (+149 % to +879 %), up
to 12 times at h = 5 µm.

### Thirty transistors in one model

![Error of coarse model plus R_corr against the fine model, for each of the 30 transistors of array30](img/array_error.png)

Each point is one transistor of array30, against the fine model: filled for the mean, open for the peak, blue for
h = 1 µm and violet for h = 2 µm. The fine model has 360,000 nodes, the coarse ones 56,000 (h = 1 µm) and 25,000
(h = 2 µm); before the refit, without the device blocks, they had 67,000 and 32,000.

- **All at the same power per emitter**: every transistor within 0.5 % (mean) and 0.7 % (peak), at both mesh
  sizes. That is as good as the single transistors and the row of six.
- **Mixed powers**: the mean stays within 0.5 %. The peak too, for transistors with at least their neighbours' power
  per emitter (within 0.5 %). Transistors with less come out too low: down to −1.1 % at half the power, and −3.5 %
  (h = 1 and 2 µm) for the Nx = 10 at a quarter of the power, at the edge of the array with its hotter neighbours all on one side
(in the row next to it).
  The reason is probably the same as for the unheated transistor of the pair: such a transistor's hottest emitter is
  warmed mostly by its neighbours, and more at one end than at the other. The footprint's mean doesn't show that. In
  temperature it is little here: 3 mK on 93 mK.
- The coarse mesh size doesn't matter: h = 1 and 2 µm differ by at most 0.1 points.

`array.csv` has every transistor. The fine array models ran with gds2palace 0.13.3 plus the seed retry of issue 134
(commit 58f45e4), the coarse ones with the refit's gds2palace (coarse mode, see "Refit with device blocks"), both with
the formulas from `gds2palace.util_thermal_devices` (via `testcase_tools`).

### How the footprint's shape changes the heat between neighbours

The footprint has three jobs:

1. **The transistor's own heating.** Any shape works here, because `R_corr` is calibrated with the same shape. The
   footprint only has to be a few mesh cells wide in its short direction, so that the coarse result doesn't depend on
   mesh details.
2. **Room.** It must not overlap another transistor's footprint, and should not reach over other devices, since it
   replaces the oxide below it with silicon. The `TRANS` rectangles don't overlap in either design. A 10 µm square
   would come within 1 µm of its neighbours in the LO core, and the device outlines (the outer edge of the collector
   ring) overlap in the PA.
3. **Heat between neighbours.** The coarse model releases the transistor's heat over the footprint, not at the bars,
   and reads a neighbour's temperature as the mean over its footprint. A footprint that reaches out towards a
   neighbour puts heat closer to it and raises the coupling; one that grows sideways lowers it.

The size of the third effect can be estimated without FEM, on a half-space of silicon.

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
the footprint's shape adds to the coupling. The margins of the `TRANS` rectangle and of the device outline (the bars'
box plus about 3.2 µm) are measured on the PDK pcell.

**Check against FEM.** With the real heat bars, the estimate gives the unheated neighbours' rise in the fine models of
the validation:

| Receiver | Estimate | Fine FEM model |
| --- | ---: | ---: |
| row6, 11 µm from the heated transistor | 174.2 K/W | 171.8 / 171.5 K/W |
| row6, 22 µm | 87.1 K/W | 85.8 / 85.8 K/W |
| pair, end to end | 99.1 K/W | 98.7 K/W |

(Two values: the receivers on both sides of the heated transistor.) The FEM values are 0.5 % to 1.5 % below the
estimate, which has no backside. The shape effect matches as well, except for a share of about 0.7 % that the
coarse row models have at every distance (also +0.7 % at 55 µm) and the estimate doesn't. With 1 mW per emitter
this share was 0.1 % to 0.2 %; its cause is not known. Error of the
coupling, estimate against the coarse FEM models at h = 2 µm:

| Unheated receiver | 5 µm footprint, estimate | 5 µm footprint, FEM | `TRANS`, estimate | `TRANS`, FEM |
| --- | ---: | ---: | ---: | ---: |
| row6, 11 µm | +1.8 % | +0.8 % to +1.1 % | +1.4 % | +0.5 % to +1.0 % |
| row6, 22 µm | +0.4 % | +0.6 % | +0.4 % | +0.5 % to +0.8 % |
| pair, end to end | −3.9 % | −3.7 % | +8.3 % | +8.6 % |

**What it leaves out.** The heat sink at the backside, 750 µm down, and the edges of the 1 mm model; the layers at
the surface (the heat bars sit 0.36 µm deep in `Activ`, between oxide, with contacts and metal above, which carry a
little heat sideways); the coarse mesh, which smears the footprint's heat; and the temperature dependence of k.
At distances of 5 to 35 µm these change the coupling in nearly the same way for the real bars and for a footprint:
the backside lowers both by 1 % to 2 %, the surface layers matter only within about 1 µm. So the ratio, the shape
effect, stays right. The estimate says nothing about a transistor's own heating, which depends on the 0.4 µm
structure under its bars. That is what `R_corr` is for.

**What it gives.** The error that each footprint rule would add to the coupling between two transistors, for the
situations found in the two designs:

| Situation | 5 µm footprint | 10 µm footprint | `TRANS` | Device outline |
| --- | ---: | ---: | ---: | ---: |
| Nx4 → Nx1 side by side, 10 µm gap | −0.4 % | +1.1 % | +1.3 % | +2.2 % |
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
comes only from their neighbours.

### A real design: the 60 GHz power amplifier

The transistors above have only the metal of their own pcell. A real design wires them up. As a check, the method
was run on the npn13G2 Nx = 10 of a 60 GHz power amplifier (MPA), a partner design that is not in the repo:

- **The cut-out** (`layout/mpa60_cutout.gds`): the thermal export of the whole chip (without its fill), cut down to
  200 µm × 200 µm around the transistor. It keeps all the chip's metal there, Metal1 to TopMetal2, and one rppd
  resistor about 30 µm away (0 W, meshed at 2 µm). The backside is at 298 K under the whole cut-out; its sides are
  adiabatic.
- **The transistor** is the plain pcell: its contacts match the PDK's exactly, rotated by 90° and mirrored. So it
  has the same `TRANS` (5.31 × 21.55 µm) and heat bars as Nx = 10 in the calibration. It gets 0.1 mW.
- **The wiring check** (`layout/mpa60_nowiring.gds`): the same cut-out, with all its metal and vias replaced by
  the isolated pcell's own metal, moved onto the transistor. It keeps all `Cont` and emitter contacts: at the
  transistor they are the pcell's own (in the calibration too), so only the chip's wiring from Metal1 up changes.

Fine models (heat bars, h = 0.25 to 0.03125 µm, extrapolated) and `TRANS` models (h = 0.5 to 5 µm), as in the
calibration:

![The 200 µm cut-out of the 60 GHz PA, and the transistor with the chip's wiring and with only the pcell's metal](img/mpa60_layouts.png)

| Layout | Fine (K/W) | Footprint at h = 2 µm | + `R_corr` (formula) | Error, mean | Error, peak |
| --- | --- | --- | --- | --- | --- |
| the transistor alone (1 mm, calibration) | 1364 | 430 | 1368 | +0.3 % | +0.2 % |
| the cut-out, only the pcell's own metal | 1551 | 613 | 1551 | −0.0 % | +0.3 % |
| the cut-out with the chip's wiring | 1434 | 572 | 1510 | +5.3 % | +6.2 % |

Over all h (0.5 to 5 µm), the error is +5.3 % to +5.5 % (mean) and +6.2 % to +6.4 % (peak) with the wiring, and
−0.1 % to +0.3 % and +0.3 % to +0.6 % with only the pcell's metal. `R_corr` from the isolated transistor's fine
models instead of the formula gives +4.9 % to +5.3 % and +5.9 % to +6.3 % with the wiring. `mpa60.csv` has every
value.

- **Far away works as intended.** Without the wiring, the cut-out raises the transistor's Rth by 14 % against the
  1 mm model: it is only 200 µm wide, with adiabatic sides. The footprint sees the same rise, and the method stays
  within 0.6 %.
- **The wiring on the transistor doesn't.** It lowers the transistor's Rth by 117 K/W (8 %), but the footprint's
  by only 41 K/W. In the chip, Metal1 covers 63 % of the `TRANS` area and Metal2 and Metal3 78 % each (the pcell
  alone: Metal1 21 %, Metal2 25 %), with vias up to Metal3, which covers 61 % of the 20 µm around the transistor.
  Heat from the emitters goes up through the emitter contacts into this metal and spreads. Heat born in the bars,
  right under the contacts, takes this path more than heat spread over the whole footprint. So `R_corr` from the
  isolated transistor is 8 % too large here, and the device comes out 5 % to 6.4 % too hot.

Each cut-out model took 45 to 70 s to mesh and solve; without the wiring 4 to 30 s.

#### The whole chip: meshes since the gds2palace fix

The models of this part are from before the refit: footprints drawn into the GDS by this folder's scripts, the
transistor's contacts and Metal1 as drawn, `R_corr` with the mesh factor of then (0.956 − 0.272 · h / √(W·L)). The
whole chip with the refit's gds2palace (coarse mode, device blocks) is in "The tools' route" below.

The same check on the whole chip (0.7 × 0.75 mm, `TRANS` footprint at h = 2 µm, the other heat sources at 0 W,
settings as for the cut-out) had no result with gds2palace 0.13.2:

- **As exported**, gmsh was still in the OCC boolean operations after 28 minutes, when it was stopped. The export has
  215,003 polygons, 99.9 % of them vias (Via3 and Via4 77,025 each, stacked; Via2 22,835; TopVia1 20,347; Via1
  11,655), and 1,721 repeated openings in the Metal2 (748) and Metal3 (973) ground planes. The run-time via merge
  (`merge_polygon_size` 2 µm) handles the vias; the openings stay, and each is a hole that OCC has to cut.
- **With the openings filled** (`simplify_layout` of the gds2palace MCP, `fill_ground_holes`, after
  `measure_holes`), the OCC step finished and the mesh was ready in under 5 minutes (27,841 nodes). Filling doesn't
  change the result: the cut-out with the wiring gives 578.5 K/W filled against 579.1 K/W (footprint, h = 2 µm,
  0.1 %; both with 10 mW, before the rerun at small power). But gds2palace stopped with 13 zero-volume elements in the oxide, and wrote no mesh.
- **With `meshsize_max` 25 µm instead of 100**, as gds2palace's error message suggests, gmsh's optimizer got stuck on
  one volume (17,885 swaps, the worst element still of quality 0) and was stopped.
- Pre-merging the vias (`simplify_layout`, `merge_vias`) was not meshed: it doesn't touch the cause below, and it
  loses the vias' fill factor.

The zero-volume elements sit at an octagonal structure of about 88 µm, where Metal3, TopMetal1 and TopMetal2 have
their 45° edges on the same line to 1 nm. The mesh points on these stacked edges lie in one vertical plane, which the
coarse mesh doesn't break, and gmsh's Delaunay leaves flat elements between them. Whether it does depends even on
the order of the polygons in the file: a 300 µm cut-out around the structure fails, and the same file with the
polygons in reverse order meshes. The reproducer and the tool issues are in `../../tool_issues/chip_mesh_slivers`
(gds2palace issue 131). Netgen's optimizer and gmsh's HXT algorithm crashed on it; shifting one layer's edge by
50 nm is not tried yet.

gds2palace has since been changed for this (commit ec40eca): in thermal models it refines the mesh at stacked
conductor edges to 5 µm (`settings['stacked_edge_refinement']`), and it retries the 3D mesh with another random
seed. With it, the chip with filled openings meshes and solves, same model and settings (`mpa60_filled_trans_h2`,
0.1 mW): 3584 stacked edges found, the first 3D mesh failed and the retry with seed 2 passed; 135,211 nodes,
436 s for mesh and solve.

| Layout | Footprint at h = 2 µm (K/W) | + `R_corr` (formula) |
| --- | ---: | ---: |
| the transistor alone (1 mm, calibration) | 430 | 1367 |
| the 200 µm cut-out with the chip's wiring | 573 | 1511 |
| the whole chip (0.7 × 0.75 mm), openings filled | 392 | 1329 |

The cut-out's adiabatic sides at 100 µm make the transistor 180 K/W warmer than it is in the chip.

**The fine reference of the whole chip.** The same layout with the transistor's ten heat bars in place of the
footprint (`mpa60_filled_fine_h<h>`, 0.1 mW), at h = 0.125, 0.0625 and 0.03125 µm. Rth in K/W, mean / peak:

| h at the heat bars | 200 µm cut-out | Whole chip | Difference |
| --- | ---: | ---: | ---: |
| 0.125 µm | 1338 / 1493 | 1160 / 1308 | −178 / −185 |
| 0.0625 µm | 1385 / 1543 | 1207 / 1365 | −178 / −178 |
| 0.03125 µm | 1409 / 1560 | 1231 / 1380 | −178 / −180 |
| converged | 1434 / 1568 | 1256 / 1390 | |
| `TRANS` footprint, h = 2 µm | 573 | 392 | −181 |
| footprint + `R_corr` (formula) | 1511 / 1667 | 1329 / 1486 | |
| error of the method | +5.3 % / +6.3 % | +5.9 % / +6.9 % | |

- The far part is right on the full layout: from the cut-out to the whole chip the fine model changes by −178 K/W
  and the coarse footprint by −181 K/W (0.2 % of Rth).
- The error is the wiring error of the cut-out, unchanged: 74 K/W too hot on the chip, 77 K/W in the cut-out. In
  percent it is larger only because the chip's Rth is lower. With `R_corr` from the isolated transistor's fine
  models instead of the formula it is +5.6 % / +6.8 %.
- The converged mean of the chip is its own extrapolation (1256 K/W); the cut-out's converged value plus the
  difference at the same mesh size gives 1255 K/W. The converged peak is the cut-out's (1568 K/W) plus the
  difference at the two finer meshes (−178 / −180 K/W): 1390 K/W. The chip's own extrapolation of the peak gives
  1385 K/W (+7.3 % instead of +6.9 %), but it is unsteady: at h = 0.125 µm the peak moved by 0.4 % with the mesh
  far away from the transistor (see the next point), the mean by 0.03 %.
- Meshing: 147,000 to 178,000 nodes and about 400 s per model. The model at h = 0.125 µm had 5 zero-volume
  elements in the oxide at another 45° structure (near x = 202, y = 625 µm) at the first 3D mesh. gmsh reported a
  finished mesh, and gds2palace 0.13.3 retried another random seed only after a failed mesh, so at first it needed
  `stacked_edge_refinement` 2 µm instead of 5 µm (393,000 nodes, 644 s, Rth 1160 / 1313 K/W). gds2palace newer than
  0.13.3 (issue 134, PR 135) retries on zero-volume elements too: with the default 5 µm, seed 2 meshed it (147,000
  nodes, 9 min for mesh and solve). The table has this run; the mean changed by 0.03 %, the peak by 0.4 %.

### The tools' route

Everything above was built by this folder's own scripts: they replace the heat bars by the footprint in the GDS and
add `P · R_corr` afterwards. The tools now do both themselves (work package 6 of
`setupThermal_integration_plan.md` in the repo root). The thermal export of klayout_em_export puts each transistor's
footprint into the thermal map. The setting `settings['device_heat_sources'] = 'coarse'` makes gds2palace put the
footprint in place of the heat bars when it builds the model. Its results command then writes the device
temperatures, with `R_corr` from its device data, to `<model>_temperatures.csv`. This section checks that the tools
give the same answer as the study.

The route models (`build_models.py --part routes`, in `models/routes/`) are fresh thermal exports of `npn13G2_Nx4`,
`row6` and `array30`, and of the 60 GHz PA (its 200 µm cut-out and its whole chip). Each is modelled with
`device_heat_sources = 'coarse'` at h = 2 µm and nothing else of the method. `routes.py` compares the device
temperatures with the fine models:

- Nx4: the fine model extrapolated to h → 0 (`formula.csv`).
- row6 and array30: the fine models at 0.0625 µm (`validation.csv`, `array.csv`). gds2palace's device data are
  converged values, so each transistor's own gap between 0.0625 µm and converged (the single transistor's, from
  `corrections.csv`, times its power) is added. The gap belongs to the transistor's own heat source; the heat of its
  neighbours is converged at 0.0625 µm already.
- The PA cut-out: its fine model, extrapolated (`mpa60.csv`).
- The whole chip: its fine model (see "The fine reference of the whole chip" above).

Largest error of the device temperature over the heated transistors of each model (`routes.csv`):

| Model | Heated transistors | Mean | Peak | Expected (the method's own error) |
| --- | ---: | ---: | ---: | --- |
| npn13G2 Nx = 4 | 1 | −0.40 % | −0.35 % | |
| row6, all heated | 6 | −0.12 % | −0.44 % | |
| row6, one heated | 1 | −0.08 % | −0.10 % | |
| array30, all at the same power per emitter | 30 | +0.45 % | −0.78 % | |
| array30, mixed power | 30 | +0.49 % | −3.41 % | peak −3.52 % at a quarter of the power (point 13 below) |
| PA, 200 µm cut-out | 1 | +5.38 % | +6.32 % | +5.30 % / +6.23 % (the wiring, point 11) |
| PA, whole chip | 1 | +6.08 % | +7.11 % | +5.9 % / +6.9 % (the study's chip models, before the refit) |

The route models were solved again after the refit (device blocks and via rectangles, gds2palace's `coarse-thermal`
branch, commit 1843b79); the table has these runs. The checks through setupThermal, EMStudio and on Linux below are
from before the refit: they compare the tools with each other on the same model, which the refit doesn't change.

The tools reproduce the study. Every transistor is within 0.8 %, apart from the two limits the study already
found: the peak of a transistor with much less power than its neighbours, and wiring on the transistor. The
remaining differences come from the mesh: the study's footprint models and the route models are different
meshes of the same model.

**The same model through setupThermal.** `routes_setupthermal.py` opens setupThermal's own window (offscreen) and
loads the route model's `.tsimcfg` without the setting. It sets "Device heat sources" to `coarse` as the combo box
does. For the whole chip it also removes the per-source mesh sizes, so that setupThermal has to give the resistors
their mesh itself. The model script setupThermal writes has the same settings and heat sources as the route model's.
The device table setupThermal makes from the solved run shows the same device temperatures as the CSV. This
was checked for Nx4, row6 (all heated), the PA cut-out and the whole chip (both models below; it gave the
three resistors their mesh sizes, note "finer mesh at 3 resistors"). `python -m setupEM.thermal_results`
and gds2palace's own results command (`python -m gds2palace.util_thermal_devices`) write identical CSVs for all
route models.

**The same model through EMStudio.** EMStudio (unmodified, commit 0e78504) writes a thermal model from its template
`scripts/elmer_thermal_model.py`: it fills in the top-level variables, writes its settings grid as `settings[...]`
lines and its thermal table as heat sources. `routes_emstudio.py` fills the template the same way from the route
models, with `device_heat_sources` as an extra settings line, and runs it through Elmer and the results command
(`models/routes_emstudio/`). The template reads only purpose 0 of the GDS (`read_gds(purposelist=[0])`); the thermal
export writes purposes 0 and 20. As it is, the device temperatures differ from setupThermal's by at most 0.09 %
(Nx4, row6 all and one heated). With `purposelist=[0, 20]` they are identical. Every transistor was coarse in both.

**Linux.** The six models without the whole chip, solved again on hpz2 (Ubuntu, Elmer 26.2, the same tool
branches): the heated transistors within 0.06 % of the Windows results. The unheated neighbours in row6 differ by
up to 0.2 %, on a rise of 1 to 2 mK.

**The whole chip with its resistors.** The PA has three resistors (one rhigh, two rppd) besides the transistor. In a
coarse model they stay detailed, and setupThermal gives each a mesh of an eighth of its width: 0.625, 0.312 and
0.375 µm here (`testcases/resistors/Rth_vs_PDK`, "How coarse the mesh at a resistor can be"). Two models of the chip
with its openings filled: the transistor alone heated (`route_mpa60_chip_one_h2`), and all four heat sources at
0.1 mW (`route_mpa60_chip_all_h2`). Both meshed and solved in 9 minutes (two at once on the laptop): the
first 3D mesh failed at the stacked edges and the retry with seed 2 passed, as for the study's chip model. 148,072
nodes with the refit's device blocks (152,227 before), against 135,211 for the study's model of the same chip with the
resistors at 2 µm: the three resistors cost about 17,000 nodes. The transistor's Rth is 1332 / 1488 K/W (mean / peak), the study's footprint + `R_corr` 1329 /
1486 K/W. With all four heated, the resistors rise by 0.33 K (rhigh), 0.43 and 0.75 K (rppd) at 0.1 mW, and the
transistor by 0.144 K, 0.010 K of it from the resistors. There is no fine reference for the resistors on the chip;
their mesh rule was checked on single resistors.

Tools: gds2palace, setupEM and klayout_em_export on their `coarse-thermal` branches (commits cbdc25b, dc39b62,
9acd2c6), Elmer 26.2.

**Which PA layout.** The study used `FMD_QNC_60_ghz_mpa_filled.gds` from
`P:/IHP/Palace_EM/testcases_klayout_plugin/FMD_60GHz_MPA/`. A file of the same name in
`D:/Palace_testcases/klayout_export/` has the openings of its ground planes filled, and its export is a different
layout (Metal2 175,654 µm² against 109,521 µm²). Set `MPA60_GDS` to the one on P:. With it, the route's fresh exports
are identical to the study's (`gds_diff.py`: no differences, the whole chip and the cut-out).

The chip layout with filled openings (`layout/thermal_mpa60_filled.gds`) is from 2026-12-07.
`fill_ground_holes` on the raw export finds no opening in Metal2. KLayout writes Metal2's ground mesh as one keyhole
polygon (3874 points), and gds_prepare_for_EM 1.10.0 dropped such a polygon when it measured the openings (fixed on
the branch `keyhole-ground-holes`: 853 openings filled, Metal2 175,626 µm²). On 2026-12-07 the fill ran on
`thermal_mpa60_trans.gds`, which the footprint step had broken into 151 valid pieces, and filled most of the
openings (Metal2 169,870 µm²). So `layout/thermal_mpa60_route_filled.gds` is that older file, with the thermal map of
the route export. The two exports are identical, and their maps differ only by the footprint.

## What we learn

1. A coarse mesh on the real heat bars makes the npn13G2 40 % to 50 % too cool at h = 2 µm, by an amount that
   depends on h.
2. The `TRANS` rectangle on `Activ` plus `R_corr` from the table gives every heated transistor within 0.6 % (mean)
   and 0.8 % (peak) of the fine model, at h = 2 and 5 µm, in the densest situations of an LO core and a PA.
3. The `TRANS` rectangle needs no rule: the PDK draws it around every npn13G2, it follows the transistor's shape and
   size, and it doesn't overlap in either design. Sizes not in the table can be interpolated in log-log over Nx,
   within 0.5 % at h ≤ 2 µm.
4. `R_corr` is most of the transistor's Rth: 90 % for Nx = 1, 68 % for Nx = 10. The coarse model only provides the
   part far from the transistor. That part is what changes in a larger chip, with neighbours, and with the chip size.
5. The shape of the footprint matters only for a transistor that is off or barely heated, right next to a heated one.
   End to end at 5.6 µm, `TRANS` puts 9 % too much heat into the unheated neighbour (8.5 K/W), the 5 µm
   footprint 2 % to 4 % too little. A half-space estimate predicts these shape effects within about 1 point, and can
   check a new layout's situations without FEM.
6. The peak temperature of an unheated transistor that is heated from one end can't come from a footprint mean: it
   is 31 % to 39 % too low.
7. A factor F instead of `R_corr` fails next to heated neighbours: up to 53 % too warm for heated transistors
   (h = 2 µm), 2.5 to 10 times the temperature rise of unheated ones.
8. At h = 5 µm, with the transistor's contacts as drawn, two of seven transistor sizes didn't mesh with `TRANS` in
   gds2palace 0.13.3. With the device blocks of the refit, all mesh at the first random seed. h = 5 µm is still
   less accurate (the interpolation over Nx, the unheated
   neighbours). Use h ≤ 2 µm.
9. `R_corr` needs no table: it is the transistor's own Rth minus the footprint's half-space Rth times a mesh factor
   that is linear in h / √(W·L). With `TRANS` this is within 0.6 % of the table (mean), and within 0.6 % for npn13G2L and
   npn13G2V, which were not in the fit. Only the transistor's own Rth needs a fine model (or a measurement): the
   half-space value of its heat bars is 9 % to 24 % too high, by an amount that depends on the device's contacts
   and metal.
10. The footprint needs a margin around the transistor, as `TRANS` has. A footprint that sits tightly on a long
    row of emitters is cooled by their contacts and Metal1, and the formula misses that by up to 5.0 %.
11. In a real design, metal wired onto the transistor makes the method too hot: 5 % to 6.4 % for the Nx = 10 of a
    60 GHz PA, with Metal1 to Metal3 over most of it. Without that wiring, in the same 200 µm cut-out, it is within
    0.6 %. Everything farther away (the cut-out's size, the other structures) is handled as intended.
12. A whole tape-out layout doesn't mesh as exported, independently of the transistors. Fill the repeated openings
    of the ground planes first (`fill_ground_holes`; changes the result by 0.1 %). Metal edges of several layers on
    one line (45° structures) left zero-volume elements in a coarse mesh with gds2palace 0.13.2; with its fix for
    stacked edges (commit ec40eca) the 60 GHz PA's chip meshes and solves in 7 minutes.
13. Thirty heated transistors of mixed size in one model come out as right as one: within 0.5 % (mean). The peak of
    a transistor with much less power than its neighbours is too low, by up to 3.5 % at a quarter of their power:
    a milder form of point 6.
14. The tools do the method themselves: a thermal export, `device_heat_sources = 'coarse'` and the results command
    give the study's device temperatures within 0.8 %, through a gds2palace script, setupThermal and EMStudio's
    template, on Windows and Linux. EMStudio's template should read purposes 0 and 20 (0.09 % with 0 only).

## Open questions

- The peak of unheated transistors: a temperature at the end of the footprint facing the heat (not the hottest
  node) might work. It would need a rule and a check.
- Meshing: since the refit, the transistor's contacts and Metal1 are one block each and the vias rectangles, and
  every model here meshed at the first random seed, also at h = 5 µm. The whole chip of the 180 GHz PA
  (`../../chips/FMD_QNC_Stacked_180GHz_PA`), which didn't mesh with the contacts as drawn, meshes with them. Whether
  that is enough for every layout is not known.
- A whole chip against a fine reference is done for one transistor of the 60 GHz PA (see above). Not done: several
  transistors heated at once on a whole chip, and a second design.
- Wiring on the transistor: `R_corr` from a fine model of the transistor with its typical wiring (e.g. a fine
  cut-out per transistor type) would remove the 5 % to 6.4 % of the 60 GHz PA. Whether the error stays on the safe
  side for every kind of wiring is not checked.
- Other devices: MOSFETs and resistors need their own `Rth_device` (a fine model each); the footprint part of the
  formula should carry over if their footprint has a margin like `TRANS`. Whether the PDK draws a `TRANS` for them
  is not checked.
- A fallback footprint for devices without `TRANS`: the heat bars' box grown by a margin of about 2.5 µm on every
  side, like `TRANS`, instead of to a minimum size of 5 µm. Not tried.
- `Rth_device` without a fine model: the half-space value of the heat bars times a factor for the contacts and
  metal on top. The npn13G2's factor gave the npn13G2L and npn13G2V within 6 %.
- The mesh factor (0.953 − 0.267 · h / √(W·L)) belongs to gds2palace's mesh (its growth rate around a heat source)
  and to this stackup. Another mesh setting or another stackup needs a new fit, from a few footprint models.
- At real power, the silicon's k(T) makes Rth depend on the temperature: 1 mW per emitter already adds 2 % to 3 %
  to Rth and 2 % to 4 % to `R_corr`. `R_corr` then needs a temperature correction (Kirchhoff transform). Done in
  `../npn13G2_Rth_vs_T_and_P`.
- Unheated transistors in the row: the coarse models are about 0.7 % above the fine one even 55 µm from the heated
  transistor, where the footprint's shape can't matter. With 1 mW per emitter it was 0.1 % to 0.2 %. Not understood.
- The 1 mm model is much smaller than a chiplet, but `R_corr` is a local quantity: it should not depend on what is
  far away. A check with a larger model or a thinner substrate would confirm this.

## Variants tried along the way

The method was found in three earlier studies, committed in c369f87 (meshes not committed) and replaced by this
folder. What they showed, besides what is above:

- Square footprints were tried first: the bars' bounding box itself, and the box grown to at least 2, 5 and 10 µm.
  The bounding box and the 2 µm square are only one or two mesh cells wide at h = 2 µm, and their `R_corr` still
  depends on the mesh. The 10 µm square has the flattest `R_corr` (within 1.7 % from h = 0.5 to 2 µm) but doesn't fit
  dense layouts.
- A validation with three transistors in a row (Nx = 1, 4, 10, outlines 10 and 30 µm apart) and the 5 and 10 µm
  squares: every transistor within 0.7 % (mean and peak), unheated neighbours within 2 %, and the factor F failing
  by up to 20 times.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`.

The tools used here: gds2palace 0.13.2 with the change for stacked conductor edges (commit ec40eca), setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622. The trans and fp5 models of the refit: gds2palace on its branch
`coarse-thermal` (commit 1843b79), with the device blocks and via rectangles.

```bash
# 1. Make the transistor and cluster layouts from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Thermal exports, footprint layouts and the 222 model folders
#    (or a part: --part calibration, validation, array, npn13G2L, npn13G2V or mpa60_cutout)
python build_models.py

# 3. Mesh, solve and write <model>_temperatures.csv (run_models.py goes on after a failure and lists the failed
#    models at the end). About 30 minutes.
python ../../../run_models.py models/*/*

# 4. Figures (img/), corrections.csv, validation.csv, array.csv, formula.csv and mpa60.csv
python make_figures.py

# 5. The half-space estimate (numpy only, about a minute)
python halfspace_estimate.py

# 6. The tools' route: fresh exports and models (KLayout as in step 1; with MPA60_GDS also the PA), solve,
#    compare; setupThermal's window; EMStudio's template (EMSTUDIO: the EMStudio repo; Elmer on the PATH)
python build_models.py --part routes
python ../../../run_models.py models/routes/*
python routes.py
python routes_setupthermal.py route_npn13G2_Nx4_h2 route_row6_all_h2 route_mpa60_cutout_h2 route_mpa60_chip_all_h2
python routes_emstudio.py
```

The model names are `npn13G2_Nx<N>_<variant>_h<h>` (variant fine, trans, fp5 or bars) in `models/Nx<N>/`, and
`<cluster>_<case>_<variant>_h<h>` (cluster row6 or pair, case all or one, variant fine, trans or fp5) in
`models/<cluster>/`, and `array30_<case>_<variant>_h<h>` (case all or mixed, variant fine or trans) in
`models/array30/`, and `<cell>_<variant>_h<h>` (cell `npn13G2L_le2.5_Nx<N>` or `npn13G2V_le5_Nx<N>`, variant
fine, trans or fp5) in `models/<cell>/`, and `<cutout>_<variant>_h<h>` (cutout mpa60_cutout or mpa60_nowiring,
variant fine or trans) in `models/<cutout>/`.

The 60 GHz PA: `--part mpa60_cutout` builds its models from the committed cut-outs (`layout/mpa60_cutout*.gds`)
and the pcell export `layout/thermal_npn13G2_Nx10.gds`; it doesn't need the design. The cut-outs themselves come
from `--part mpa60`, which needs the design: set the environment variable `MPA60_GDS` to the path of
`FMD_QNC_60_ghz_mpa_filled.gds`. It also exports the whole chip and writes its models to `models/mpa60/`. These and
the whole-chip layouts (`layout/thermal_mpa60*`) stay out of git (`.gitignore`); leave `models/mpa60` out of step 3.
The whole chip with filled openings (`layout/thermal_mpa60_trans_filled.gds`, models `mpa60_filled_trans_h2` and
`mpa60_filled_max25_trans_h2`) was made by hand: `simplify_layout` with `fill_ground_holes` on
`layout/thermal_mpa60_trans.gds`, then the same model settings. It is local too. Its fine reference
(`layout/thermal_mpa60_filled.gds`, models `mpa60_filled_fine_h<h>`) is that layout with the footprint replaced by the
heat bars of `layout/thermal_mpa60.gds`, and the settings of `mpa60_fine_h<h>` at 0.1 mW; the model at h = 0.125 µm
needs gds2palace newer than 0.13.3 (retry on zero-volume elements, issue 134), or `stacked_edge_refinement` 2.

What the files are:

| File | Content |
| --- | --- |
| `README.md` | the summary: the method, its assumptions and what it covers |
| `DETAILS.md` | this file |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_cells.py` | makes `layout/npn13G2_Nx<N>.gds`, `layout/row6.gds`, `layout/pair.gds`, `layout/array30.gds`, `layout/npn13G2L_le2.5_Nx<N>.gds` and `layout/npn13G2V_le5_Nx<N>.gds` from the PDK pcells |
| `build_models.py` | thermal exports, footprint layouts, the settings of this test case, the model folders |
| `layout/thermal_<cell>.gds` | the exported layout: heat bars on layers 202 and up (one per transistor), region outline on 201 |
| `layout/thermal_<cell>_trans.gds`, `_fp5.gds` | the same with each transistor's heat bars replaced by its footprint |
| `layout/*_thermalmap.json` | which heat source belongs to which transistor |
| `layout/mpa60_cutout.gds`, `_trans.gds` | the 60 GHz PA: 200 µm of its thermal export around the npn13G2 Nx = 10, with the heat bars and with the `TRANS` footprint |
| `layout/mpa60_nowiring.gds`, `_trans.gds` | the same with the chip's metal replaced by the pcell's own (the wiring check) |
| `.gitignore` | keeps the whole-chip layouts and models of the 60 GHz PA, and all meshes and result fields (`.msh`, `mesh/`, `.vtu`), out of git |
| `models/<device>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (Elmer input; the mesh and the result fields are not in git, step 3 makes them) |
| `make_figures.py`, `img/` | the figures; `img/checks_layouts.png` shows the layout of every check |
| `mpa60.csv` | the 60 GHz PA: footprint, `R_corr`, footprint + `R_corr` and the fine model, per h, with and without the wiring |
| `corrections.csv` | Rth_coarse, `R_corr` and F of both footprints, against the converged fine value and the one at 0.0625 µm |
| `validation.csv` | every transistor of the validation: fine, footprint, footprint + `P · R_corr`, F · footprint, errors |
| `array.csv` | every transistor of array30: fine, footprint, footprint + `P · R_corr`, errors |
| `formula.csv` | `R_corr` by calculation against the FEM models, npn13G2, npn13G2L and npn13G2V, every footprint, Nx and h |
| `routes.py`, `routes.csv` | the tools' route against the fine models |
| `routes_setupthermal.py` | the route models through setupThermal's window: script and device table |
| `routes_emstudio.py` | the route models through EMStudio's thermal template, with purposes 0 and 0, 20 |
| `models/routes/`, `models/routes_emstudio/` | the route models (the whole chip's are not in git) |
| `layout/thermal_route_<cell>.gds`, `layout/mpa60_cutout_route.gds` | the route's fresh exports, footprints in the map |
| `halfspace_estimate.py` | the half-space estimate of the coupling between neighbours |
| `../../../testcase_tools.py` | `r_corr`, `footprint_rth`, `halfspace_rth` and `rth_npn13G2`: `R_corr` by calculation (the formulas themselves are in `gds2palace.util_thermal_devices`) |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in
  `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`. All models use this one file.
- The thermal export doesn't keep layer 26/0. The `TRANS` rectangles are read from the layout the export was made
  from, and each is matched to the heat source whose bars it contains (`testcase_tools.trans_footprints`).
- The footprint replaces only the heat bars. The emitter contacts and all other shapes of the transistors stay.
- The model settings are those of `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`, except for the power: 1 mm export region and margin 0, backside at 298 K under the
  outline on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon. The 60 GHz PA's cut-outs have the same settings, with the 200 µm cut-out as region.
- `Rth_coarse` is the mean temperature rise of the footprint body divided by the power (`thermal_results`:
  volume-weighted mean over the body).
