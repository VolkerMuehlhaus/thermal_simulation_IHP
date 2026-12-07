# npn13G2 in a coarse thermal model: details

The summary is in [README.md](README.md): the method, its assumptions, and what it covers. This file has the
models, all results, and how to repeat them.

## The model

The models are those of `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`: npn13G2 from the PDK pcell in a 1 mm × 1 mm piece of a
750 µm silicon wafer, 1 mW per emitter, backside at 298 K. Only the heat source and the mesh at the heat source
(`refined_cellsize`, h) change:

- **fine**: the PDK's heat bars on `HEAT_TRANSISTOR`, at h = 0.25, 0.125, 0.0625 and 0.03125 µm, and the value
  extrapolated from them ("converged"). This is the reference.
- **trans**: the heat bars replaced by the `TRANS` rectangle on `Activ`, at h = 0.5, 1, 2 and 5 µm.
- **fp5**: the heat bars replaced by their bounding box grown to at least 5 µm in x and y, on `Activ`, at the same h.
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

The contacts and Metal1 above the transistor stay in every model.

**Calibration**, one transistor per model, for every size in two real designs (an LO core and a 180 GHz PA): Nx = 1,
2, 4, 6, 8, 9 and 10. The fine models of Nx = 1, 4, 8 and 10 are taken from `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`,
which has the same settings; the bars models are made for these four only.

**Validation**, the two densest situations of those designs, each with two power cases:

![The two validation layouts with the TRANS and the 5 µm footprints](img/clusters.png)

- **row6**: six Nx = 1 in a row at 11 µm pitch, as in the LO core. Their heat bars are 10.8 µm apart. Either all six
  are heated (1 mW each), or only the third.
- **pair**: two Nx = 10 end to end, as in the PA. Their heat bars are 5.6 µm apart, their `TRANS` rectangles 0.9 µm,
  and they share their collector ring. Either both are heated (10 mW each), or only the left one.

Each case is modelled as fine (heat bars, 0.0625 µm), trans and fp5 (h = 2 and 5 µm). Here `R_corr` is taken against
the single transistor's fine model at 0.0625 µm, so that the fine model's own mesh error cancels.

**A real design**: the npn13G2 Nx = 10 of a 60 GHz PA, in a 200 µm cut-out with all its wiring, and the same
cut-out with only the pcell's own metal ([its own section](#a-real-design-the-60-ghz-power-amplifier)).

## Results

### What a coarse mesh does

![Rth of the coarse heat source vs mesh size, against the fine reference](img/coarse_vs_h.png)

The dashed line is the fine reference. Without a footprint, the heat bars come out far too cool on a coarse mesh:
at h = 2 µm, 42 % for Nx = 4 (1775 instead of 3056 K/W) and 49 % for Nx = 1. The error depends on h, so it can't be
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
rises by 1 % to 2.4 % up to h = 2 µm and by 3 % to 7 % up to h = 5 µm. Take it at the h of the coarse model.

`R_corr` in K/W for the `TRANS` footprint, from the mean / peak temperature of the converged fine model:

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

`R_corr` for the fallback, the 5 µm footprint, at the mesh sizes of a chip model:

| Nx | h = 2 µm | h = 5 µm |
| ---: | ---: | ---: |
| 1 | 8812 / 9874 | 8999 / 10060 |
| 2 | 4474 / 5025 | 4664 / 5215 |
| 4 | 2154 / 2493 | 2263 / 2601 |
| 6 | 1454 / 1707 | 1544 / 1797 |
| 8 | 1100 / 1295 | 1170 / 1365 |
| 9 | 988 / 1158 | 1049 / 1219 |
| 10 | 888 / 1053 | 947 / 1112 |

For Nx = 1 the two footprints are about the same size, and so is `R_corr`. For Nx = 10 the `TRANS` rectangle is longer
(21.6 µm against 16.8 µm), and `R_corr` is 9 % larger.

`corrections.csv` has all values: Rth_coarse, `R_corr` and F for both footprints and every Nx and h, against the
converged fine model and against the one at 0.0625 µm.

**Sizes in between.** For the `TRANS` footprint, `R_corr` follows a smooth line over Nx in log-log scale.
Interpolated in log-log from Nx = 1, 4, 8 and 10, it gives the computed values of Nx = 2, 6 and 9 within 0.5 % at
h ≤ 2 µm. At h = 5 µm the worst is −1.7 % (Nx = 2), because Nx = 4 is missing there. The 5 µm footprint
interpolates less well for Nx = 2 (−2.6 % to −3.2 %): for Nx = 1 and 2 it is the same 5 × 5 µm square, and only from
Nx = 3 on it grows with the transistor.

**Meshing.** Two of the 28 `TRANS` models failed in gmsh, both at h = 5 µm: Nx = 4 and Nx = 9. The failing elements
have zero volume and sit in the oxide next to the transistor's own small shapes, at the top of the contacts, where a
5 µm mesh must fit around features of 0.1 to 0.6 µm. The same can happen in a chip model at h = 5 µm. All 5 µm
footprint models meshed.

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
k = 83 W/(m K), the stackup's silicon at 300 K:

```text
R_halfspace = ψ(ε) / (k · √(W·L)),   ε = L / W
ψ(ε) = (√ε / π) · [ asinh(1/ε) + asinh(ε)/ε + (ε/3) · (1 − (1 + 1/ε²)^1.5) + 1/(3ε²) ]
       (ψ = 0.4732 for a square)
```

The FEM footprint comes out below that. Its ratio to the half-space value falls on one straight line in
h / √(W·L) for both footprint rules, all Nx and all h (the 54 npn13G2 footprint models, filled marks):

![The footprint's Rth over the half-space value, and the device temperature with R_corr from the formula](img/rcorr_formula.png)

```text
Rth_footprint(h) = R_halfspace · (0.964 − 0.277 · h / √(W·L))
```

- At h → 0 the footprint is 3.6 % below the half-space value. It is a 0.4 µm block of silicon on the EPI, under
  the contacts and Metal1, not a flat source on bare silicon.
- The slope is the coarse mesh's own error: the cooler, the larger h is against the footprint.
- The line meets the FEM footprints within 1.6 % at h ≤ 2 µm, and within 2.2 % (`TRANS`) and 5.3 % (5 µm
  footprint) at h = 5 µm. The footprint is a small part of the device's Rth, so this is at most 0.5 % of the
  device temperature, and 1.4 % for the 5 µm footprint at h = 5 µm.

**The device part is not.** The same half-space solution applied to the heat bars (all bars of the transistor, one
heat flux) gives 11 % (Nx = 10) to 18 % (Nx = 1) more than the fine model. The emitter contact and Metal1 sit
directly on the 0.17 µm bars and carry heat up and sideways, and that is a matter of each device's layout. So
`Rth_device` stays one number per device type: from a fine model, a measurement or the PDK model. For npn13G2 a
power law fits the converged fine models of Nx = 1 to 10 within 0.4 % (mean) and 0.9 % (peak):

```text
Rth_device = 9778 K/W · Nx^−0.842   (mean)        10802 K/W · Nx^−0.838   (peak)
```

The PDK's own Rth, 3260 K/W · (4 / Nx)^0.9, is 2 % to 16 % higher (see `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`).

**Together**, for npn13G2:

```text
R_corr = 9778 K/W · Nx^−0.842 − R_halfspace(W, L) · (0.964 − 0.277 · h / √(W·L))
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

| Device | Nx | P | Rth fine (mean / peak) | `TRANS` | h = 0.5 µm | h = 1 µm | h = 2 µm | h = 5 µm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| npn13G2L | 1 | 1 mW | 4749 / 5175 | 6.0 × 6.9 µm | 3917 / 3915 | 3934 / 3934 | 3987 / 3972 | 4087 / 4086 |
| npn13G2L | 2 | 2 mW | 2725 / 2933 | 8.8 × 6.9 µm | 2036 / 2035 | 2048 / 2048 | 2079 / 2074 | 2149 / 2152 |
| npn13G2L | 4 | 4 mW | 1564 / 1723 | 14.4 × 6.9 µm | 1037 / 1038 | 1044 / 1046 | 1065 / 1061 | 1117 / 1107 |
| npn13G2V | 1 | 1 mW | 2867 / 3119 | 5.9 × 9.4 µm | 2156 / 2154 | 2171 / 2168 | 2204 / 2196 | 2283 / 2280 |
| npn13G2V | 2 | 2 mW | 1771 / 1913 | 8.3 × 9.4 µm | 1158 / 1158 | 1168 / 1169 | 1194 / 1189 | 1261 / 1250 |
| npn13G2V | 4 | 4 mW | 1093 / 1206 | 13.0 × 9.4 µm | 603 / 605 | 610 / 611 | 626 / 624 | 673 / 663 |
| npn13G2V | 8 | 8 mW | 668 / 745 | 22.3 × 9.4 µm | 306 / 309 | 310 / 312 | 319 / 320 | 344 / 341 |

- With `TRANS`, the formula gives the device temperature within 0.3 % (npn13G2L) and 0.4 % (npn13G2V) at
  h ≤ 2 µm, and 0.6 % and 0.9 % at h = 5 µm: as for the npn13G2 it was fitted to. The footprint part alone is
  within 2.3 % of the FEM footprints.
- With the 5 µm footprint it is within 1.3 % (npn13G2L) and 4.5 % (npn13G2V) at h ≤ 2 µm, and 1.7 % and 3.7 % at
  h = 5 µm. The formula makes these footprints up to 6 % too warm. Once the heat bars' box is wider than 5 µm (Nx ≥ 4
  for npn13G2V), this footprint sits tightly on the row of emitters: contacts cover 13 % (npn13G2L, Nx = 4) to 21 %
  (npn13G2V, Nx = 4) of it, and Metal1 about half. They carry heat up and away, which the formula leaves out. Under
  `TRANS` the contacts cover 4 % to 9 %. For a long emitter the footprint is also a large part of the device's Rth
  (75 % for the npn13G2V with Nx = 4), so the error reaches the device temperature almost in full.
- The device part: the fine models are 13 % to 18 % (npn13G2L) and 7 % to 12 % (npn13G2V) below the half-space value
  of their bars, against 10 % to 16 % for the npn13G2. Taking the npn13G2's ratio at the same Nx puts `Rth_device`
  2.4 % to 3.4 % too high for the npn13G2L and 3.3 % to 4.1 % too low for the npn13G2V. That is good enough for a
  first estimate of a device without a fine model, not for the method.
- One of the 56 coarse models failed: npn13G2L, Nx = 2, 5 µm footprint, h = 5 µm. ElmerGrid crashed while
  converting the mesh.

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
  The next section explains this.
- **The peak of the unheated Nx = 10 in the pair** is 1.57 K in the fine model, against a mean of 0.99 K: the emitters
  at the end facing the heated transistor are much warmer than those at the far end. The footprint's mean can't show
  that, so every footprint comes out 31 % to 39 % too low on the peak. The footprint's hottest node doesn't help
  either: +57 % for `TRANS`, whose end reaches towards the heat. (For the 5 µm footprint it happens to be within 3 %.)

`validation.csv` has every transistor of every case.

**A factor instead of `R_corr`.** Scaling the footprint's temperature rise by `F = Rth_fine / Rth_coarse` (3 to 12 for
these transistors) gives the right temperature for a transistor alone. Next to heated neighbours it also multiplies
their heat: with all six of the row heated, each comes out 35 % to 53 % too warm at h = 2 µm (up to 66 % at
h = 5 µm). The unheated transistors get 2.5 to 10 times their fine temperature rise at h = 2 µm (+150 % to +890 %), up
to 12 times at h = 5 µm.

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
| row6, 11 µm from the heated transistor (1 mW) | 0.174 K | 0.1725 / 0.1726 K |
| row6, 22 µm | 0.087 K | 0.0864 / 0.0865 K |
| pair, end to end (10 mW) | 0.991 K | 0.990 K |

(Two values: the receivers on both sides of the heated transistor.) The shape effect matches as well. Error of the
coupling, estimate against the coarse FEM models at h = 2 µm:

| Unheated receiver | 5 µm footprint, estimate | 5 µm footprint, FEM | `TRANS`, estimate | `TRANS`, FEM |
| --- | ---: | ---: | ---: | ---: |
| row6, 11 µm | +1.8 % | +1.0 % to +1.1 % | +1.4 % | +0.4 % to +0.9 % |
| row6, 22 µm | +0.4 % | +0.1 % | +0.4 % | +0.1 % to +0.2 % |
| pair, end to end | −3.9 % | −4.0 % | +8.3 % | +8.3 % |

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
  has the same `TRANS` (5.31 × 21.55 µm) and heat bars as Nx = 10 in the calibration. It gets 10 mW.
- **The wiring check** (`layout/mpa60_nowiring.gds`): the same cut-out, with all its metal and vias replaced by
  the isolated pcell's own metal, moved onto the transistor. It keeps all `Cont` and emitter contacts: at the
  transistor they are the pcell's own (in the calibration too), so only the chip's wiring from Metal1 up changes.

Fine models (heat bars, h = 0.25 to 0.03125 µm, extrapolated) and `TRANS` models (h = 0.5 to 5 µm), as in the
calibration:

![The 200 µm cut-out of the 60 GHz PA, and the transistor with the chip's wiring and with only the pcell's metal](img/mpa60_layouts.png)

| Layout | Fine (K/W) | Footprint at h = 2 µm | + `R_corr` (formula) | Error, mean | Error, peak |
| --- | --- | --- | --- | --- | --- |
| the transistor alone (1 mm, calibration) | 1403 | 434 | 1407 | +0.3 % | +0.1 % |
| the cut-out, only the pcell's own metal | 1601 | 621 | 1594 | −0.4 % | −0.2 % |
| the cut-out with the chip's wiring | 1472 | 579 | 1552 | +5.4 % | +6.1 % |

Over all h (0.5 to 5 µm), the error is +5.4 % to +5.7 % (mean) and +6.1 % to +6.4 % (peak) with the wiring, and
−0.1 % to −0.5 % and −0.3 % to +0.1 % with only the pcell's metal. `R_corr` from the isolated transistor's fine
models instead of the formula gives +5.0 % to +5.4 % and +5.9 % to +6.3 % with the wiring. `mpa60.csv` has every
value.

- **Far away works as intended.** Without the wiring, the cut-out raises the transistor's Rth by 14 % against the
  1 mm model: it is only 200 µm wide, with adiabatic sides. The footprint sees the same rise, and the method stays
  within 0.8 %.
- **The wiring on the transistor doesn't.** It lowers the transistor's Rth by 129 K/W (8 %), but the footprint's
  by only 46 K/W. In the chip, Metal1 covers 63 % of the `TRANS` area and Metal2 and Metal3 78 % each (the pcell
  alone: Metal1 21 %, Metal2 25 %), with vias up to Metal3, which covers 61 % of the 20 µm around the transistor.
  Heat from the emitters goes up through the emitter contacts into this metal and spreads. Heat born in the bars,
  right under the contacts, takes this path more than heat spread over the whole footprint. So `R_corr` from the
  isolated transistor is 8 % too large here, and the device comes out 5 % to 6 % too hot.

Each cut-out model took 45 to 70 s to mesh and solve; without the wiring 4 to 30 s.

#### The whole chip doesn't mesh yet

The same check on the whole chip (0.7 × 0.75 mm, `TRANS` footprint at h = 2 µm, the other heat sources at 0 W,
settings as for the cut-out) has no result:

- **As exported**, gmsh was still in the OCC boolean operations after 28 minutes, when it was stopped. The export has
  215,003 polygons, 99.9 % of them vias (Via3 and Via4 77,025 each, stacked; Via2 22,835; TopVia1 20,347; Via1
  11,655), and 1,721 repeated openings in the Metal2 (748) and Metal3 (973) ground planes. The run-time via merge
  (`merge_polygon_size` 2 µm) handles the vias; the openings stay, and each is a hole that OCC has to cut.
- **With the openings filled** (`simplify_layout` of the gds2palace MCP, `fill_ground_holes`, after
  `measure_holes`), the OCC step finished and the mesh was ready in under 5 minutes (27,841 nodes). Filling doesn't
  change the result: the cut-out with the wiring gives 578.5 K/W filled against 579.1 K/W (footprint, h = 2 µm,
  0.1 %). But gds2palace stopped with 13 zero-volume elements in the oxide, and wrote no mesh.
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

## What we learn

1. A coarse mesh on the real heat bars makes the npn13G2 40 % to 50 % too cool at h = 2 µm, by an amount that
   depends on h.
2. The `TRANS` rectangle on `Activ` plus `R_corr` from the table gives every heated transistor within 0.4 % (mean)
   and 0.6 % (peak) of the fine model, at h = 2 and 5 µm, in the densest situations of an LO core and a PA.
3. The `TRANS` rectangle needs no rule: the PDK draws it around every npn13G2, it follows the transistor's shape and
   size, and it doesn't overlap in either design. Sizes not in the table can be interpolated in log-log over Nx,
   within 0.5 % at h ≤ 2 µm.
4. `R_corr` is most of the transistor's Rth: 90 % for Nx = 1, 69 % for Nx = 10. The coarse model only provides the
   part far from the transistor. That part is what changes in a larger chip, with neighbours, and with the chip size.
5. The shape of the footprint matters only for a transistor that is off or barely heated, right next to a heated one.
   End to end at 5.6 µm, `TRANS` puts 8 % too much heat into the unheated neighbour (0.08 K at 10 mW), the 5 µm
   footprint 2 % to 4 % too little. A half-space estimate predicts these shape effects within about 1 point, and can
   check a new layout's situations without FEM.
6. The peak temperature of an unheated transistor that is heated from one end can't come from a footprint mean: it
   is 31 % to 39 % too low.
7. A factor F instead of `R_corr` fails next to heated neighbours: up to 53 % too warm for heated transistors
   (h = 2 µm), 2.5 to 10 times the temperature rise of unheated ones.
8. At h = 5 µm, two of seven transistor sizes didn't mesh with `TRANS`. Use h ≤ 2 µm, or check the mesh.
9. `R_corr` needs no table: it is the transistor's own Rth minus the footprint's half-space Rth times a mesh factor
   that is linear in h / √(W·L). With `TRANS` this is within 0.6 % of the table, and within 0.9 % for npn13G2L and
   npn13G2V, which were not in the fit. Only the transistor's own Rth needs a fine model (or a measurement): the
   half-space value of its heat bars is 8 % to 22 % too high, by an amount that depends on the device's contacts
   and metal.
10. The footprint needs a margin around the transistor, as `TRANS` has. A footprint that sits tightly on a long
    row of emitters is cooled by their contacts and Metal1, and the formula misses that by up to 4.5 %.
11. In a real design, metal wired onto the transistor makes the method too hot: 5 % to 6 % for the Nx = 10 of a
    60 GHz PA, with Metal1 to Metal3 over most of it. Without that wiring, in the same 200 µm cut-out, it is within
    0.8 %. Everything farther away (the cut-out's size, the other structures) is handled as intended.
12. A whole tape-out layout doesn't mesh as exported, independently of the transistors. Fill the repeated openings
    of the ground planes first (`fill_ground_holes`; changes the result by 0.1 %). Metal edges of several layers on
    one line (45° structures) can still leave zero-volume elements in a coarse mesh; a finer mesh made it worse.

## Open questions

- The peak of unheated transistors: a temperature at the end of the footprint facing the heat (not the hottest
  node) might work. It would need a rule and a check.
- Meshing at h = 5 µm: a footprint that also removes the transistor's small front-end shapes under it (contacts,
  Metal1) would give gmsh nothing small to mesh around. The emitter contacts carry some heat upward, so this needs
  its own `R_corr` and a check.
- A model of a whole chip, coarse with `TRANS` footprints. So far the check on a real design used a 200 µm cut-out,
  coarse and fine; the whole chip of the 60 GHz PA doesn't mesh yet (stacked edges, see above).
- Wiring on the transistor: `R_corr` from a fine model of the transistor with its typical wiring (e.g. a fine
  cut-out per transistor type) would remove the 5 % to 6 % of the 60 GHz PA. Whether the error stays on the safe
  side for every kind of wiring is not checked.
- Other devices: MOSFETs and resistors need their own `Rth_device` (a fine model each); the footprint part of the
  formula should carry over if their footprint has a margin like `TRANS`. Whether the PDK draws a `TRANS` for them
  is not checked.
- A fallback footprint for devices without `TRANS`: the heat bars' box grown by a margin of about 2.5 µm on every
  side, like `TRANS`, instead of to a minimum size of 5 µm. Not tried.
- `Rth_device` without a fine model: the half-space value of the heat bars times a factor for the contacts and
  metal on top. The npn13G2's factor gave the npn13G2L and npn13G2V within 4 %.
- The mesh factor (0.964 − 0.277 · h / √(W·L)) belongs to gds2palace's mesh (its growth rate around a heat source)
  and to this stackup. Another mesh setting or another stackup needs a new fit, from a few footprint models.
- At large power, the silicon's k(T) makes Rth depend on the temperature. `R_corr` then needs a temperature
  correction (Kirchhoff transform). Done in `../npn13G2_Rth_vs_T_and_P`, which also shows that the 1 mW per emitter
  used here already adds 2 % to 3 % to Rth and 2 % to 4 % to `R_corr`.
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

The fine models of Nx = 1, 4, 8 and 10 come from `../../npn_vs_PDK/npn13G2_Rth_vs_Nx` (all four mesh sizes; its
results are committed with it).

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622.

```bash
# 1. Make the transistor and cluster layouts from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Thermal exports, footprint layouts and the 200 model folders
#    (or a part: --part calibration, validation, npn13G2L, npn13G2V or mpa60_cutout)
python build_models.py

# 3. Mesh, solve and write <model>_temperatures.csv (3 models fail, see above; run_models.py goes on and lists
#    them at the end). About 35 minutes.
python ../../../run_models.py models/*/*

# 4. Figures (img/), corrections.csv, validation.csv, formula.csv and mpa60.csv
python make_figures.py

# 5. The half-space estimate (numpy only, about a minute)
python halfspace_estimate.py
```

The model names are `npn13G2_Nx<N>_<variant>_h<h>` (variant fine, trans, fp5 or bars) in `models/Nx<N>/`, and
`<cluster>_<case>_<variant>_h<h>` (cluster row6 or pair, case all or one, variant fine, trans or fp5) in
`models/<cluster>/`, and `<cell>_<variant>_h<h>` (cell `npn13G2L_le2.5_Nx<N>` or `npn13G2V_le5_Nx<N>`, variant
fine, trans or fp5) in `models/<cell>/`, and `<cutout>_<variant>_h<h>` (cutout mpa60_cutout or mpa60_nowiring,
variant fine or trans) in `models/<cutout>/`.

The 60 GHz PA: `--part mpa60_cutout` builds its models from the committed cut-outs (`layout/mpa60_cutout*.gds`)
and the pcell export `layout/thermal_npn13G2_Nx10.gds`; it doesn't need the design. The cut-outs themselves come
from `--part mpa60`, which needs the design: set the environment variable `MPA60_GDS` to the path of
`FMD_QNC_60_ghz_mpa_filled.gds`. It also exports the whole chip and writes its models to `models/mpa60/`. These and
the whole-chip layouts (`layout/thermal_mpa60*`) stay out of git (`.gitignore`); leave `models/mpa60` out of step 3.
The whole chip with filled openings (`layout/thermal_mpa60_trans_filled.gds`, models `mpa60_filled_trans_h2` and
`mpa60_filled_max25_trans_h2`) was made by hand: `simplify_layout` with `fill_ground_holes` on
`layout/thermal_mpa60_trans.gds`, then the same model settings. It is local too.

What the files are:

| File | Content |
| --- | --- |
| `README.md` | the summary: the method, its assumptions and what it covers |
| `DETAILS.md` | this file |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_cells.py` | makes `layout/npn13G2_Nx<N>.gds`, `layout/row6.gds`, `layout/pair.gds` `layout/npn13G2L_le2.5_Nx<N>.gds` and `layout/npn13G2V_le5_Nx<N>.gds` from the PDK pcells |
| `build_models.py` | thermal exports, footprint layouts, the settings of this test case, the model folders |
| `layout/thermal_<cell>.gds` | the exported layout: heat bars on layers 202 and up (one per transistor), region outline on 201 |
| `layout/thermal_<cell>_trans.gds`, `_fp5.gds` | the same with each transistor's heat bars replaced by its footprint |
| `layout/*_thermalmap.json` | which heat source belongs to which transistor |
| `layout/mpa60_cutout.gds`, `_trans.gds` | the 60 GHz PA: 200 µm of its thermal export around the npn13G2 Nx = 10, with the heat bars and with the `TRANS` footprint |
| `layout/mpa60_nowiring.gds`, `_trans.gds` | the same with the chip's metal replaced by the pcell's own (the wiring check) |
| `.gitignore` | keeps the whole-chip layouts and models of the 60 GHz PA out of git |
| `models/<device>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (mesh, Elmer input, results) |
| `make_figures.py`, `img/` | the figures; `img/checks_layouts.png` shows the layout of every check |
| `mpa60.csv` | the 60 GHz PA: footprint, `R_corr`, footprint + `R_corr` and the fine model, per h, with and without the wiring |
| `corrections.csv` | Rth_coarse, `R_corr` and F of both footprints, against the converged fine value and the one at 0.0625 µm |
| `validation.csv` | every transistor of the validation: fine, footprint, footprint + `P · R_corr`, F · footprint, errors |
| `formula.csv` | `R_corr` by calculation against the FEM models, npn13G2, npn13G2L and npn13G2V, every footprint, Nx and h |
| `halfspace_estimate.py` | the half-space estimate of the coupling between neighbours |
| `../../../testcase_tools.py` | `r_corr`, `footprint_rth`, `halfspace_rth` and `rth_npn13G2`: `R_corr` by calculation |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in
  `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`. All models use this one file.
- The thermal export doesn't keep layer 26/0. The `TRANS` rectangles are read from the layout the export was made
  from, and each is matched to the heat source whose bars it contains (`testcase_tools.trans_footprints`).
- The footprint replaces only the heat bars. The emitter contacts and all other shapes of the transistors stay.
- The model settings are those of the fine reference: 1 mm export region and margin 0, backside at 298 K under the
  outline on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon. The 60 GHz PA's cut-outs have the same settings, with the 200 µm cut-out as region.
- `Rth_coarse` is the mean temperature rise of the footprint body divided by the power (`thermal_results`:
  volume-weighted mean over the body).
