# npn13G2 in a coarse model: three transistors that heat each other (validation)

> **Part 2 of 3: the method holds between neighbours.** The footprints here are the squares of part 1. For a chip
> model, use the `TRANS` rectangle as the footprint, with its `R_corr` table from part 3,
> `../npn13G2_trans_footprint`, which also checks transistors closer together than here.

## The question

Part 1, `../npn13G2_footprint`, calibrated a correction for transistors in a coarse model. Each transistor's heat
goes into a *footprint*, a rectangle of 5 or 10 µm that a mesh of 2 to 5 µm can resolve. Its temperature is then

```text
T_device = T_footprint,mean + P_device · R_corr          (additive, R_corr from the single transistor)
```

or, as the simpler alternative, `ΔT_device = F · ΔT_footprint,mean`.

Both were calibrated on single transistors. In a chip, transistors sit next to each other and heat each other. Does
the correction still hold there? And do the transistors that dissipate nothing get the right temperature?

## The model

Three npn13G2 from the PDK pcell, with Nx = 1, 4 and 10 emitters, in a row. The gap between their outlines is
10 µm in one layout and 30 µm in the other:

![The row with 10 µm gaps, with the heat bars and the footprints](img/layout_g10.png)

Everything else is as in part 1: a 1 mm × 1 mm piece of a 750 µm silicon wafer with the row in the middle, and the
backside at 298 K. Two power cases:

- **all**: every transistor dissipates 1 mW per emitter (1, 4 and 10 mW)
- **mid**: only the middle transistor (Nx = 4) dissipates 4 mW. The two others are unheated. Their temperature rise
  comes only from their neighbour, and they get no additive correction (P = 0).

Each case is modelled twice:

- **fine**: the PDK's heat bars on `HEAT_TRANSISTOR` with a 0.0625 µm mesh. This is the reference.
- **coarse**: each transistor's heat bars replaced by its footprint on `Activ`, the rule from part 1. Footprints of
  at least 5 µm and 10 µm, each at h = 2 and 5 µm.

What a footprint is, in a top view and in a cut through one emitter (the sketch is from part 1; the bottom cut is the
footprint used here):

![Top view of one transistor with its footprints, and cuts through the heat bar and the footprint](../npn13G2_footprint/img/footprint_sketch.png)

The coarse model gives the mean temperature of each footprint. With the `R_corr` and F of the single transistor
(part 1, `corrections.csv`, same footprint and h), each transistor's temperature follows. For the comparison,
`R_corr` and F are taken against the single transistor at the same 0.0625 µm mesh as the fine reference here, so the
fine mesh's own error (about 6 % too cool) cancels. In real use, take the values against the converged fine model
(the table in part 1).

## Results

### How good the additive correction is

Each dot is one transistor in one coarse model: the error of `ΔT_footprint + P · R_corr` against the fine model.
The top row is the mean temperature, the bottom row the peak. The grey band is ±1 %:

![Error of the coarse model with R_corr, every transistor, mean and peak temperature](img/rcorr_error.png)

| Transistors | Mean temperature | Peak temperature |
| --- | --- | --- |
| Heated (28 results) | worst 0.7 % (about 0.1 K of 13.9 K), rms 0.3 % | worst 0.7 % (0.12 K of 15.7 K), rms 0.25 % |
| Unheated (16 results) | worst 2 % (8 mK of 0.39 K) | Nx = 1: worst 1.7 %; Nx = 10: 15 % to 27 % too low (see below) |

- Every heated transistor is within ±1 %, in both power cases and at both gaps. That includes Nx = 1, where the
  correction is 95 % of the temperature rise.
- The mesh size hardly matters: the worst error of a heated transistor is 0.6 % at h = 2 µm and 0.7 % at h = 5 µm.
  The 10 µm footprint (worst 0.4 %) is a bit better than the 5 µm one (0.7 %).
- Most errors are slightly negative, by a few tenths of a percent.
- One point is missing: Nx = 4 with the 10 µm footprint at h = 5 µm. All 20 cluster models meshed, but the single
  transistor of part 1 with this footprint and h didn't, so there is no `R_corr` for it.

### Why it works: an example

Nx = 1, gap 10 µm, all transistors heated, 10 µm footprints at h = 2 µm. Nx = 1 dissipates 1 mW, its neighbours 4
and 10 mW.

| | Temperature rise |
| --- | --- |
| Fine model (the reference) | **10.10 K** |
| Coarse model, mean of the footprint | 1.32 K |
| Coarse + P · R_corr = 1.32 K + 1 mW · 8747 K/W | 1.32 + 8.75 = **10.07 K** (−0.3 %) |

The temperature rise has two parts:

| | Fine model | Coarse model |
| --- | --- | --- |
| Own heating (its own 1 mW) | 9.25 K | 0.50 K |
| Heat from the neighbours | 0.85 K | 0.82 K |
| Total | 10.10 K | 1.32 K |

The coarse model already gets the heat from the neighbours right. That heat comes from 10 µm and more away, where a
2 µm mesh is fine enough. What it misses is the transistor's own heating close to its bars: 9.25 K in the fine
model, 0.50 K in the footprint. `R_corr` adds exactly this difference per milliwatt, measured on the single
transistor in part 1. The neighbour part is left alone.

An unheated transistor has no own heating, so it needs no correction. In the "mid" case Nx = 1 rises by 0.394 K in
the fine model and by 0.397 K in its footprint (+0.7 %).

### The peak of an unheated long transistor

The unheated Nx = 10 is the one weak spot. Its heat bars span 17 µm, and the end next to the heated neighbour is
warmer than the far end: the peak is 15 % (gap 30 µm) to 27 % (gap 10 µm) above the mean. The footprint gives one
mean value and can't show that. In kelvin it is small: at most 0.1 K, on a rise of 0.39 K. The hottest node of the
footprint (`T_max` in the coarse model's `_temperatures.csv`) fits this transistor within 1.4 %. For the small
Nx = 1, though, it is 6 % to 35 % too high, because the 10 µm footprint reaches closer to the heated neighbour than
the bars do. So for an unheated transistor, the footprint's mean is its mean temperature, and the footprint's peak
is an upper bound for its peak.

### A factor instead of R_corr fails

The alternative `ΔT_device = F · ΔT_footprint,mean`, with `F = Rth_fine / Rth_coarse` of the single transistor, is
right only when a transistor is heated alone, as in its calibration. With neighbours, F multiplies their heat too. In
the example above F is 18.3: the neighbours' 0.82 K becomes 15 K, and the transistor comes out at 24.2 K instead of
10.1 K (+139 %). An unheated neighbour gets 0.397 K × 18.3 = 7.3 K instead of 0.39 K. Over all models (bottom row,
log scale):

![Error of the coarse model with R_corr (top) and with F (bottom), mean temperature](img/error_mean.png)

- Heated transistors with heated neighbours: 2 % to 155 % too warm, the worst for the small Nx = 1, whose F is
  largest (18 to 21).
- Unheated transistors: 2.6 to 20 times too warm.
- Only the heated Nx = 4 in the "mid" case is right (±1 %).

### All results

Mean ΔT unless stated, as the range over the 4 coarse models (5 and 10 µm footprints at h = 2 and 5 µm):

| Gap | Case | Nx | P | ΔT fine, mean / peak | Footprint alone | + P · R_corr | + P · R_corr, peak | × F |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 µm | all | 1 | 1 mW | 10.10 / 11.40 K | −87.3 to −82.4 % | −0.4 to −0.1 % | −0.4 to −0.2 % | +68.2 to +155.1 % |
| 10 µm | all | 4 | 4 mW | 12.51 / 14.13 K | −76.9 to −64.8 % | −0.6 to −0.1 % | −0.3 to +0.1 % | +13.5 to +29.6 % |
| 10 µm | all | 10 | 10 mW | 13.85 / 15.68 K | −70.5 to −60.4 % | −0.1 to +0.7 % | +0.0 to +0.7 % | +3.8 to +7.1 % |
| 30 µm | all | 1 | 1 mW | 9.71 / 11.00 K | −90.8 to −85.6 % | −0.3 to −0.2 % | −0.3 to −0.2 % | +37.9 to +84.7 % |
| 30 µm | all | 4 | 4 mW | 12.13 / 13.72 K | −79.0 to −66.6 % | −0.5 to −0.2 % | +0.0 to +0.3 % | +7.9 to +17.5 % |
| 30 µm | all | 10 | 10 mW | 13.70 / 15.55 K | −71.2 to −61.0 % | −0.1 to +0.2 % | −0.1 to +0.2 % | +2.1 to +4.5 % |
| 10 µm | mid | 1 | 0 | 0.39 / 0.40 K | −0.8 to +2.0 % | −0.8 to +2.0 % | −1.0 to +1.7 % | +850 to +1951 % |
| 10 µm | mid | 4 | 4 mW | 11.65 / 13.28 K | −82.2 to −69.3 % | −0.3 to +0.2 % | −0.1 to +0.3 % | −0.8 to +0.9 % |
| 10 µm | mid | 10 | 0 | 0.29 / 0.39 K | −1.7 to −0.5 % | −1.7 to −0.5 % | −27.1 to −26.2 % | +158 to +260 % |
| 30 µm | mid | 1 | 0 | 0.20 / 0.20 K | −0.3 to +0.1 % | −0.3 to +0.1 % | −0.4 to −0.1 % | +855 to +1912 % |
| 30 µm | mid | 4 | 4 mW | 11.65 / 13.24 K | −82.1 to −69.2 % | −0.3 to −0.0 % | +0.1 to +0.4 % | −1.1 to +0.1 % |
| 30 µm | mid | 10 | 0 | 0.16 / 0.19 K | −0.7 to −0.1 % | −0.7 to −0.1 % | −15.7 to −15.2 % | +160 to +262 % |

`validation.csv` has every transistor in every model. `img/error_peak.png` is the F comparison for the peak.

### What this test does and doesn't show

It shows that `R_corr` from a single transistor still holds next to others: the coarse model handles the heat
between the transistors, and `R_corr` adds the local self-heating. The comparison is against a fine model at the same
0.0625 µm mesh as the `R_corr` used here. For real use, `R_corr` against the converged fine model (part 1) carries
the uncertainty of that extrapolation (2 % to 3 %), and the flow itself agreed with measured SG13S devices within 6 %
(`../../npn_vs_PDK/SG13S_HBT_paper_check`). The footprint method adds little to that.

## What we learn

1. The additive correction works next to other transistors. With `R_corr` from the single transistor, the coarse
   model gives every transistor's mean and peak temperature within 0.7 %, and the unheated neighbours' mean within
   2 %. This holds for 5 and 10 µm footprints and for h = 2 and 5 µm, as long as `R_corr` was taken with the same
   footprint and h.
2. A factor F doesn't work. It is right only for a transistor without neighbours. With neighbours it overstates
   their heating by up to F times, and F is 2.7 to 21 for these transistors.
3. Unheated transistors need no correction: the footprint's mean is their mean temperature.
4. The coarse cluster models solve in 5 to 6 s, the fine ones in 25 s. In this 1 mm model most of the mesh is far
   from the transistors, so the gain is small. In a chip with many transistors, the fine mesh around each heat bar
   is what makes a model too large, and the footprint removes it.

The method in short, for a chip or chiplet model with a mesh of h = 2 to 5 µm:

1. Replace each transistor's heat bars by a footprint on `Activ`: the bars' bounding box, grown to at least 5 or
   10 µm and centred on them.
2. Solve the coarse model, and take each footprint's mean temperature.
3. Add `P · R_corr` for each heated transistor, with `R_corr` from the table in part 1 (same footprint rule and h,
   converged values).

## Open questions

- The test is a row of three transistors at 10 and 30 µm. Closer transistors, whose footprints touch or overlap,
  are not covered. Overlapping footprints can't be modelled this way: each transistor needs its own footprint.
- Metal over the row (wiring between the transistors) would change the far field, which the coarse model should
  handle, but it isn't tested.
- The footprint rule needs `R_corr` for every transistor size in a design. The PDK has more npn13G2 sizes than the
  four calibrated ones, and other devices. An analytical `R_corr` or an interpolation in Nx would help.
- Meshing at h = 5 µm fails for some single transistors in part 1. Here all 20 models meshed, but the problem may
  come back in other layouts.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`. Part 1 (`../npn13G2_footprint`) must be finished first: `make_figures.py` here reads its
`corrections.csv`.

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622.

```bash
# 1. Make the two rows from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Thermal export, footprint layouts and the 20 model folders
python build_models.py

# 3. Mesh, solve and write <model>_temperatures.csv, for all models
python ../../../run_models.py models/*/*

# 4. Figures for this README and validation.csv
python make_figures.py
```

The model names are `cluster_g<gap>_<case>_<variant>_h<h>`, for example `cluster_g10_all_fp10_h2`, with `<case>`
all or mid and `<variant>` fine, fp5 or fp10. Each model has its own folder `models/g<gap>/<model>/`.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_cells.py` | makes `layout/cluster_g<gap>.gds`: npn13G2 Nx = 1, 4, 10 in a row |
| `build_models.py` | thermal export, footprint layouts, the settings of this test case, the model folders |
| `layout/thermal_g<gap>.gds` | the exported layout: heat bars on layers 202 to 204, one per transistor, region outline on 201 |
| `layout/thermal_g<gap>_fp<L>.gds` | the same with each transistor's heat bars replaced by its footprint |
| `layout/*_thermalmap.json` | which heat source belongs to which transistor (layer 202: Nx = 1, 203: Nx = 4, 204: Nx = 10) |
| `models/g<gap>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv` (one row per transistor), `elmer_model/` (mesh, Elmer input, results) |
| `make_figures.py`, `img/` | the figures of this README |
| `validation.csv` | every transistor in every coarse model: fine ΔT, footprint ΔT, the two corrections and their errors |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in part 1 and in
  `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`. All models use this one file.
- The footprints replace only the heat bars. The emitter contacts (`EMITTER_CONTACT`) and all other shapes of the
  transistors stay.
- 1 mm export region centred on the row and margin 0, backside at 298 K under the outline on layer 201, vias merged
  at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver, temperature-dependent silicon.
- A heat source with 0 W still gets its row in `_temperatures.csv`, with the mean and peak temperature of its body.
