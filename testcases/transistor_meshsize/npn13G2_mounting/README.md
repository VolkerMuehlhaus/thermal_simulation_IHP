# npn13G2 in a coarse thermal model: thinned die, die attach, cooling from the top

**In short**

- `R_corr` does not depend on the mounting: unchanged within 0.2 % for silicon down to 20 µm and on a die attach,
  and within 0.8 % under a pillar that is not wired to the transistor.
- A via stack and pillar on the emitters (assumed geometry) make the method 3 % to 7 % too hot, the safe side.

## The question

The coarse-model method of [`../npn13G2_coarse_model`](../npn13G2_coarse_model/README.md) replaces each transistor's
heat bars by its `TRANS` footprint and adds `P · R_corr` to the footprint's temperature. `R_corr` comes from the
transistor alone on 734 µm of silicon with the backside at a fixed temperature. In a package the die is thinned, sits
on a die attach, or is cooled from the top through bumps or pillars.

Does the same `R_corr` still hold when only the mounting changes?

The method assumes that `R_corr` belongs to the first few µm around the heat bars and that the coarse model handles
everything farther away. So the mounting should not matter, unless it changes the heat's path right at the
transistor.

## The model

npn13G2 with Nx = 1, 4 and 10, alone in a 1 mm × 1 mm model, 0.01 mW per emitter (small power, so the silicon's
k(T) plays no part), 298 K at every fixed-temperature plane. The layouts are the thermal exports of the coarse-model
test case. Each case has:

- **fine** models: the heat bars at h = 0.125, 0.0625 and 0.03125 µm;
- **trans** models: the `TRANS` footprint on `Activ` at h = 1 and 2 µm.

`R_corr` is taken once, from the reference case (734 µm of silicon, backside at 298 K), and used unchanged in every
other case. The error is `(Rth_footprint + R_corr) / Rth_fine − 1`.

| Group | Cases |
| --- | --- |
| A. Thinned die | silicon (substrate and EPI) of 734 (reference), 200, 50 and 20 µm; backside at 298 K |
| B. Die attach | a 25 µm layer between the silicon and the 298 K plane, with 1 W/(m K) (epoxy) and 50 W/(m K) (solder), under 734 µm and under 50 µm of silicon |
| C. Cooling from the top | a copper pillar on a TopMetal2 pad, 298 K at its top, in three positions; see below |

**Group C is exploratory: its geometry is an assumption, not a real package.** A 50 µm × 50 µm TopMetal2 pad carries
a copper pillar of 40 µm × 40 µm, 40 µm high (390 W/(m K)). Three positions:

- **on**: the pad over the transistor and connected to its emitter. A stack of via arrays and metal plates goes from
  the pcell's emitter Metal2 up to the pad (Via2 to Via4 of 0.19 µm at 0.41 µm pitch, TopVia1 0.42 µm at 0.84 µm,
  TopVia2 0.9 µm at 1.96 µm; plates as wide as the emitter's Metal2).
- **over**: the pad over the transistor, not connected. Oxide lies between the transistor's Metal2 and the pad.
- **side**: the pad 60 µm beside the transistor, not connected.

Each position is run with a backside that is not cooled, so all heat leaves through the pillar (flip-chip). Position
on is also run with the backside at 298 K (`pon_bs`), and without the pillar, as wiring only, with the backside at 298
K (`pstack_bs`).

## Results

![Rth of the fine model and the error of footprint plus R_corr for every case](img/mounting_error.png)

### A and B: thinned die and die attach

Rth of the fine model in K/W (mean temperature of the heat bars), and the largest error of the method over Nx and h:

| Case | Nx = 1 | Nx = 4 | Nx = 10 | Error, mean | Error, peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| silicon 734 µm (reference) | 9591 | 2982 | 1364 | — | — |
| silicon 200 µm | 9585 | 2973 | 1356 | 0.03 % | 0.03 % |
| silicon 50 µm | 9579 | 2954 | 1338 | 0.19 % | 0.17 % |
| silicon 20 µm | 9541 | 2916 | 1301 | 0.14 % | 0.15 % |
| 734 µm on die attach, 1 W/(m K) | 9622 | 3009 | 1390 | 0.09 % | 0.10 % |
| 734 µm on die attach, 50 W/(m K) | 9596 | 2984 | 1365 | 0.08 % | 0.10 % |
| 50 µm on die attach, 1 W/(m K) | 9646 | 3033 | 1414 | 0.10 % | 0.10 % |
| 50 µm on die attach, 50 W/(m K) | 9580 | 2968 | 1350 | 0.08 % | 0.08 % |

- The method holds: within 0.2 % in every case, also for 20 µm of silicon, which is as thin as the largest
  footprint is long (21.6 µm).
- Rth itself changes by up to 5 % (Nx = 10: 1301 to 1414 K/W). All of that change is in the footprint's
  temperature, which the coarse model computes. `R_corr` stays the same within 0.2 %.
- With `R_corr` from the formula (`testcase_tools.r_corr`) instead of the reference models, the error is the
  formula's own (up to 0.6 %), unchanged by the mounting.

### C: cooling from the top

Rth of the fine model (mean) and the error of the method, mean / peak, at h = 2 µm:

| Case | Nx = 1 | Nx = 4 | Nx = 10 |
| --- | ---: | ---: | ---: |
| pillar beside, backside not cooled | 12053 K/W, +0.0 % / +0.0 % | 5440, +0.1 % / +0.1 % | 3824, +0.0 % / +0.0 % |
| pillar over, not connected, backside not cooled | 11879, +0.4 % / +0.4 % | 5271, +0.6 % / +0.8 % | 3654, +0.7 % / +0.8 % |
| pillar on the emitter stack, backside not cooled | 11330, +4.0 % / +4.7 % | 4647, +6.5 % / +7.7 % | 2829, +6.9 % / +8.5 % |
| pillar on the emitter stack, backside at 298 K | 9308, +2.9 % / +3.4 % | 2821, +4.8 % / +5.6 % | 1265, +5.8 % / +7.0 % |
| stack and pad without a pillar, backside at 298 K | 9331, +2.7 % / +3.2 % | 2853, +3.9 % / +4.7 % | 1302, +3.9 % / +4.8 % |

- **A pillar that is not connected to the transistor doesn't disturb the method**, even when it is the only way out
  for the heat: within 0.1 % beside the transistor, within 0.8 % right above it. Rth is then 1.2 to 2.8 times the
  reference, and the footprint follows.
- **A stack on the emitter does**, with or without a pillar. The method comes out 3 % to 7 % too hot (mean) and up
  to 8.8 % (peak). This is the wiring effect of the 60 GHz PA in the coarse-model test case (5 % to 6.5 % there):
  heat from the bars goes up through the emitter contacts into the metal, more than heat that is spread over the
  footprint. The `R_corr` that the case would need is 3 % to 5 % (stack, backside cooled), 3 % to 8 % (pillar and
  backside) and 5 % to 21 % (pillar only) below the reference, for Nx = 1 to 10.
- **Most of it is the wiring, not the pillar.** With the backside cooled, the stack and pad alone give +2.7 % to
  +3.9 %; the pillar on top adds 0.2 to 1.9 points.
- **The error is on the safe side** (too hot) in every case.

**The remedy for wiring, and its limit.** `R_corr` taken from the transistor with its stack and pad (case
`pstack_bs`) instead of the bare transistor:

| Case | Nx = 1 | Nx = 4 | Nx = 10 |
| --- | ---: | ---: | ---: |
| pillar on the stack, backside at 298 K | +0.2 % / +0.2 % | +0.8 % / +0.8 % | +1.8 % / +2.1 % |
| pillar on the stack, backside not cooled | +1.8 % / +2.0 % | +4.1 % / +4.7 % | +5.1 % / +6.2 % |

(mean / peak, h = 2 µm.) With the backside cooled, an `R_corr` that includes the transistor's wiring brings the
method back within 2 %. When the pillar is the only heat sink, it doesn't: the heat then flows up through the stack
instead of down into the silicon, and `R_corr` depends on that direction. A single `R_corr` per device is not enough
for a flip-chip die that is cooled only through pillars on its transistors.

## What we learn

1. Thinning the die to 20 µm and a die attach of 1 to 50 W/(m K) don't change `R_corr`: the method stays within
   0.2 %. A system-level model needs the right stackup and boundary, nothing else.
2. Cooling from the top through a pillar that is not wired to the transistor is covered as well (within 0.8 %).
3. Metal wired onto the emitters is the one thing that breaks the assumption, as in the 60 GHz PA. A via stack up to
   a TopMetal2 pad makes the method 3 % to 4 % too hot, a pillar on that pad 3 % to 7 %.
4. With the backside cooled, `R_corr` from a fine model of the transistor with its typical wiring removes most of it
   (within 2 %).
5. If the heat leaves only through pillars on the transistors, `R_corr` depends on the split of the heat between
   the way up and the way down. The method is then 5 % too hot even with the wiring in `R_corr`. It stays on the
   safe side.

## Open questions

- Group C uses an assumed pillar and stack. The numbers need a rerun with the real mounting: pillar or bump size and
  material, whether pillars sit on the emitters, and the real emitter wiring.
- An `R_corr` for flip-chip: two values per device (heat going down, heat going up through the wiring), weighted by
  the coarse model's own heat split at the footprint, might cover the pillar-only case. Not tried.
- Solid plates and the via arrays' fill factor (`fill_factor_correction`) stand for the real stack. Not compared with
  a model of single vias.
- Everything here is at small power and 298 K. The rule for a warm chip (`testcase_tools.device_rise`, silicon share
  0.89) is not checked with a top-side path, where more of `R_corr` is in metal.
- Other devices, and transistors next to each other under one pillar.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. KLayout and the PDK are not needed: the layouts come
from the committed thermal exports of `../npn13G2_coarse_model/layout`.

The tools used here: gds2palace 0.13.3, setupEM 0.22.0, Elmer 26.2.

```bash
# 1. The pillar layouts (layout/) and the 195 model folders
#    (or a part: --part thickness, attach or top)
python build_models.py

# 2. Mesh, solve and write <model>_temperatures.csv. About 25 minutes.
python ../../../run_models.py models/*/*

# 3. results.csv, img/mounting_error.png and the printed tables
python make_figures.py
```

The model names are `npn13G2_Nx<N>_<case>_<variant>_h<h>` in `models/npn13G2_Nx<N>/`: case `si<silicon µm>`,
`si<silicon µm>_a<die attach W/(m K)>`, `pon`, `pover`, `pside`, `pon_bs` or `pstack_bs`; variant fine or trans.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `SG13G2_FEM_attach1.xml`, `SG13G2_FEM_attach50.xml` | the same with a die attach layer under the substrate (`DieAttach`, 25 µm, 1 or 50 W/(m K)) and the fixed-temperature plane `ATTACHGND` at its bottom |
| `SG13G2_FEM_pillar.xml` | the same with the copper pillar (`Pillar`, GDS layer 400, 40 µm on TopMetal2) and the plane `PILLARTOP` at its top |
| `build_models.py` | the model folders of groups A and B; calls `top_models.py` for group C |
| `top_models.py` | group C: adds pad, pillar and emitter stack to the thermal exports (`layout/`), and the model settings |
| `layout/thermal_npn13G2_Nx<N>_<position>[_trans].gds` | the pillar layouts: position on, over, side or stack (as on, without the pillar) |
| `models/npn13G2_Nx<N>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (Elmer input; meshes and result fields are not in git) |
| `make_figures.py`, `img/` | the figure and the tables |
| `results.csv` | every case, Nx and h: Rth of the fine model and the footprint, `R_corr` of the reference and of the case itself, the errors |
| `.gitignore` | keeps meshes and result fields (`.msh`, `mesh/`, `.vtu`) out of git |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml` is a copy of the file in gds2palace (`XML_stackup/latest/IHP`, last changed in
  commit b29ab36 of 2026-12-01), the same as in `../npn13G2_coarse_model`. The three variants are made from it for
  this test case; their added materials are assumptions (die attach 1 and 50 W/(m K), copper 390 W/(m K), textbook
  values, not measured on IHP material).
- The silicon thickness is set with the stackup's `total_thickness` (silicon plus 16.13 µm of back end), per model.
- The model settings are those of the coarse-model test case: 1 mm region and margin 0, vias merged at 2 µm with
  `fill_factor_correction`, coarsest mesh 100 µm, iterative solver.
- Rth of the fine model: the reference case is extrapolated from the three mesh sizes. Every other case is the
  reference plus its difference to the reference at h = 0.03125 µm, where the mesh error at the heat bars is the
  same in both and cancels. Extrapolating each case alone scatters by a few K/W from the far part of the mesh
  (`rth_fine_extrapolated` in `results.csv`). For the cases with the emitter stack this assumes that the stack
  doesn't change the mesh error at the bars. It does, slightly: with the stack the last mesh step is 5 % to 6 %
  smaller than in the reference, which is 0.1 % to 0.2 % of Rth; the cases extrapolated alone agree with the values
  used here within 0.5 %.
- Group C, mesh: the pad is a 0 W heat source on TopMetal2 with a mesh of 2 µm (`refined_cellsize_override`).
  Without it the pad and the oxide under it get the coarsest mesh, and the result changes from mesh to mesh by more
  than the fine models' own steps.
- Group C, model extent: gds2palace takes the extent from the shapes it uses. Without the backside boundary the
  region outline is not among them, so a 2 µm TopMetal2 square in each corner of the region keeps the model at 1 mm.
- A fixed temperature can be put on any stackup layer (`constanttemp` with a marker layer and a target layer); a
  backside without one lets no heat through.
