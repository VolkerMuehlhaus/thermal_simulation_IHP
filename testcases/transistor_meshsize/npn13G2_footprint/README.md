# npn13G2 in a coarse model: footprint and correction (calibration)

> **Part 1 of 3: the method.** For a chip model, use the `TRANS` rectangle as the footprint, with its `R_corr` table
> from part 3, `../npn13G2_trans_footprint`. This part shows why the method works and why the footprint goes on
> `Activ`. Its 5 µm footprint is the fallback for devices without a `TRANS` rectangle.

## The question

In a model of a whole chip or chiplet, the mesh at the heat sources can't be finer than about 2 to 5 µm. Otherwise
the model gets too large. The heat sources of an npn13G2 are bars of 0.17 × 1.0 µm, one per emitter. In
`../../npn_vs_PDK/npn13G2_Rth_vs_Nx` they needed a mesh of 0.03 µm, or an extrapolation from several mesh sizes.

What happens if we use a coarse mesh anyway? And can we still get each transistor's temperature right, with a fixed
correction that we compute once?

This is part 1 of three. It calibrates the correction on single transistors. Part 2, `../npn13G2_cluster`, checks
it on several transistors that heat each other. Part 3, `../npn13G2_trans_footprint`, uses the PDK's `TRANS`
rectangle as the footprint and checks it in layouts as dense as a real LO core and PA.

## The idea

In the coarse model, each transistor's power goes into a *footprint*: one rectangle around its heat bars, large
enough for the coarse mesh to resolve. The coarse model then gives the mean temperature of the footprint. The
transistor itself is warmer, because its heat starts in the small bars and spreads out before it fills the
footprint. We add that difference as a fixed thermal resistance:

```text
T_device = T_footprint,mean + P_device · R_corr

R_corr = Rth_fine − Rth_coarse
         Rth_fine:   the single transistor with its real heat bars and a fine mesh
         Rth_coarse: the same transistor as a footprint in the coarse model (mean temperature of the footprint)
```

Heat conduction is linear at small power, so the two parts add up. The coarse model handles everything far from the
transistor: the backside, the size of the chip, the metal, the neighbours. `R_corr` adds the spreading between the
bars and the footprint. It depends on the transistor, the footprint rule and the mesh size, and it is a fixed table
for each combination. In a circuit simulator it is a series resistor between the transistor's thermal node and the
chip model.

We also check the obvious alternative, a factor:

```text
ΔT_device = F · ΔT_footprint,mean        F = Rth_fine / Rth_coarse
```

It costs nothing extra, because it comes from the same results. We expect it to fail when neighbours heat the
transistor, because it multiplies their heat too. Part 2 tests this.

## The model

The models are those of `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`, with a coarse mesh at the heat source:

- npn13G2 with Nx = 1, 4, 8, 10 from the PDK pcell, in a 1 mm × 1 mm piece of a 750 µm silicon wafer
- 1 mW per emitter
- backside at 298 K

Only the heat source changes:

- **bars**: the PDK's heat bars on `HEAT_TRANSISTOR`, as in the fine models. This shows what a coarse mesh does
  without any correction.
- **footprint**: the heat bars replaced by one rectangle. The rectangle is the bars' bounding box, grown to at least
  L µm in x and y and centred on the bars. We use L = 2, 5 and 10 µm, plus the bounding box itself (`fpbox`). The bars
  of all four transistors are 1.0 µm long, and their row is 0.17 µm (Nx = 1) to 16.8 µm (Nx = 10) wide. So a
  footprint of at least 10 µm is 10 × 10 µm for Nx = 1 and 4, and 16.8 × 10 µm for Nx = 10.
- **target layer** of the footprint: `Activ`. gds2palace gives the footprint box the z range and the material of its
  target layer, so the footprint is 0.4 µm of silicon down to the EPI, as under the real transistor. The bars'
  own layer, `HEAT_TRANSISTOR`, is only the top 40 nm of `Activ`. A footprint on it would lie on oxide wherever it
  reaches beyond the transistor's drawn `Activ`, which is most of its area.

The sketch shows the transistor with 4 emitters and where the heat goes in. On the left is the top view, with the
transistor's `Activ` (blue), its four heat bars (orange) and the two largest footprints. On the right are two cuts
along the dashed line, through one emitter:

![Top view of the npn13G2 with Nx = 4 and its footprints, and cuts through the heat bar and the footprint](img/footprint_sketch.png)

- **Top cut, the fine model:** the heat bar is the top 40 nm of the `Activ` silicon, under the emitter contact. Its
  heat flows down through 0.36 µm of silicon into the EPI.
- **Bottom cut, the footprint:** a 10 µm wide block of silicon, 0.4 µm high, heated as a whole. It sits on the EPI
  everywhere. Under the footprint it replaces both the transistor's own `Activ` and the oxide between the `Activ`
  shapes. `R_corr` takes care of that, since it is calibrated with the same footprint.

The contacts and Metal1 above the transistor stay in every model.

The mesh size at the heat source is h = 0.5, 1, 2 and 5 µm (`refined_cellsize`). For the bars, it is h = 1, 2
and 5 µm.

The reference is the fine model from `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`, with two values:

- the converged value, extrapolated from its four mesh sizes: this one is for real use
- the value at 0.0625 µm: part 2 uses this one to compare with a fine model at the same mesh

## Results

### What a coarse mesh does

![Rth of the coarse heat source vs mesh size, against the fine reference](img/rth_vs_h.png)

The dashed line is the fine reference. Without a footprint, the bars come out far too cool on a coarse mesh: at
h = 2 µm, 42 % for Nx = 4 (1775 instead of 3056 K/W) and 49 % for Nx = 1. A footprint is cooler still, since its
heat is spread over a larger area. That's expected: the correction adds the difference back.

What matters is whether the footprint's value stays put when h changes:

- Footprints that are a few mesh cells wide change little. For L ≥ 10 µm, Rth_coarse falls by 4 % to 8 % from
  h = 0.5 to h = 2 µm and by 11 % to 16 % up to h = 5 µm. In absolute terms that is small (Nx = 4: 547, 540, 519 K/W
  at h = 0.5, 1, 2 µm), because the footprint's own Rth is only a small part of the device's.
- The bounding box and the 2 µm footprint are only one or two cells wide at h = 2 µm, and they still depend
  strongly on the mesh.

### The correction

![R_corr vs mesh size](img/rcorr_vs_h.png)

`R_corr` is the gap between the dashed line and each curve above. For the 10 µm footprint it is almost the same at
every mesh size: for Nx = 4 it is 2508, 2516 and 2536 K/W at h = 0.5, 1 and 2 µm, and over all Nx it changes by less
than 1.7 % up to h = 2 µm and by at most 5 % up to h = 5 µm. For the 5 µm footprint it rises by about 4 % from
h = 0.5 to 2 µm and 9 % to 10 % up to 5 µm. That doesn't matter as long as `R_corr` is taken at the same h as
the coarse model, which part 2 confirms. A flat curve only means that one value serves several mesh sizes.

The correction is large. For Nx = 1 and a 10 µm footprint, `R_corr` is 95 % of the device's Rth, and F is 18 to 21:
the coarse model sees only about a twentieth of the device's temperature rise. Most of a small transistor's Rth sits in the
first few µm around the bars.

`R_corr` in K/W for the 5 and 10 µm footprints on `Activ`, from the mean / peak temperature of the converged fine
model (use these; `corrections.csv` has all variants, F, and the values against the fine model at 0.0625 µm):

| Nx | P | 5 µm, h = 2 µm | 5 µm, h = 5 µm | 10 µm, h = 2 µm | 10 µm, h = 5 µm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 mW | 8812 / 9874 | 8999 / 10060 | 9273 / 10335 | 9318 / 10380 |
| 4 | 4 mW | 2154 / 2492 | 2263 / 2601 | 2536 / 2875 | — |
| 8 | 8 mW | 1100 / 1295 | 1170 / 1365 | 1239 / 1434 | 1282 / 1477 |
| 10 | 10 mW | 888 / 1053 | 947 / 1112 | 1001 / 1166 | 1031 / 1196 |

— : the model didn't mesh (see below).

### Models that didn't mesh

5 of the 76 models failed in gmsh (zero-volume elements): Nx4 fpbox, fp2 and fp10 and Nx10 fp2 at h = 5 µm, and
Nx8 fp2 at h = 2 µm.

The bad elements sit in the oxide just above the silicon, between the transistor's own small shapes (emitter
contacts, Cont, Metal1) and the footprint box, where a 5 µm mesh must fit around features of 0.1 to 0.6 µm. The
footprint size alone doesn't decide whether a model meshes.

## What we learn

1. A coarse mesh on the real heat bars makes the npn13G2 40 % to 50 % too cool at h = 2 µm. The error depends on h,
   so it can't be corrected with a fixed value.
2. A footprint on `Activ`, a few mesh cells wide (10 µm for h = 2 µm), gives a coarse value that hardly depends on
   the mesh. The correction `R_corr = Rth_fine − Rth_coarse` is then a fixed number per transistor, footprint rule
   and mesh size: the table above.
3. The correction is most of the transistor's Rth: 95 % for Nx = 1, 70 % to 85 % for Nx = 4 to 10 with a 10 µm
   footprint. The coarse model only provides the part far from the transistor. That part is what changes in a larger
   chip, with neighbours, and with the chip size.
4. At h = 5 µm, meshing fails for some footprints. This must be solved before the method is used at h = 5 µm (see
   open questions).

Part 2 checks whether `R_corr` from the single transistor also holds next to other transistors.

## Open questions

- Meshing at h = 5 µm: a footprint that also removes the transistor's small front-end shapes under it (contacts,
  Metal1) would give gmsh nothing small to mesh around. The emitter contacts carry some heat upward, so this needs
  its own `R_corr` and a check.
- Other devices: MOSFETs and resistors have different heat sources (the channel, a poly body) and need their own
  `R_corr` table.
- An analytical `R_corr` (spreading resistance of a rectangle on a half space) would cover new transistor sizes
  without fine models. It can be checked against this table.
- At large power, the silicon's k(T) makes Rth depend on the temperature. `R_corr` would then need a temperature
  correction (Kirchhoff transform).
- The 1 mm model is much smaller than a chiplet, but `R_corr` is a local quantity: it should not depend on what is
  far away. A check with a larger model or a thinner substrate would confirm this.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`.

The fine reference must be solved first: `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`, all four mesh sizes (its results are
committed with it).

The tools used here: gds2palace 0.13.2, setupEM 0.22.0, klayout_em_export (commit ae8b3f5), Elmer 26.2, KLayout
0.30.12, IHP-Open-PDK `dev` commit 0d4bb622.

```bash
# 1. Make the transistor layouts from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_npn_cells.py

# 2. Thermal export, footprint layouts and the 76 model folders (or a part: --nx 4 --variants fp5 --h 2)
python build_models.py

# 3. Mesh, solve and write <model>_temperatures.csv (5 models fail to mesh, see above; run_models.py goes on and
#    lists them at the end)
python ../../../run_models.py models/*/*

# 4. Figures for this README and corrections.csv
python make_figures.py
```

Each model takes 5 to 10 s. The model names are `npn13G2_Nx<N>_<variant>_<target>_h<h>`, for example
`npn13G2_Nx4_fp10_Activ_h2`, with `<variant>` bars, fpbox, fp2, fp5 or fp10 and `<target>` the layer of the heat
source: HT (`HEAT_TRANSISTOR`) for the bars, Activ for the footprints. Each model has its own folder
`models/Nx<N>/<model>/`.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_npn_cells.py` | makes `layout/npn13G2_Nx<N>.gds` from the PDK pcell (copy from `npn13G2_Rth_vs_Nx`) |
| `build_models.py` | thermal export, footprint layouts, the settings of this test case, the model folders |
| `layout/thermal_Nx<N>.gds` | the exported layout: heat bars on layer 202, region outline on layer 201 |
| `layout/thermal_Nx<N>_<variant>.gds` | the same with the heat bars replaced by the footprint |
| `layout/*_thermalmap.json` | which heat source belongs to which device |
| `models/Nx<N>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (mesh, Elmer input, results) |
| `make_figures.py`, `img/` | the figures of this README |
| `corrections.csv` | Rth_coarse, `R_corr` and F for every model, against the converged fine value and the one at 0.0625 µm |

Details of the setup that are not mentioned above:

- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), the same as in
  `../../npn_vs_PDK/npn13G2_Rth_vs_Nx`. All models use this one file.
- The footprint replaces only the heat bars (layer 202). The emitter contacts (`EMITTER_CONTACT`) and all other
  shapes of the transistor stay.
- The model settings are those of the fine reference: 1 mm export region and margin 0, backside at 298 K under the
  outline on layer 201, vias merged at 2 µm with `fill_factor_correction`, coarsest mesh 100 µm, iterative solver,
  temperature-dependent silicon.
- `Rth_coarse` is the mean temperature rise of the footprint body divided by the power (`thermal_results`:
  volume-weighted mean over the body).
