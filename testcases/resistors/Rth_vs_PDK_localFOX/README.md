# Resistors: field oxide only under the resistor instead of everywhere

**In short**

- Field oxide only under the resistors, 2 µm beyond them, gives the same resistor Rth as field oxide everywhere:
  within 0.5 % for every size, type and wiring here.
- The thermal models get a few percent smaller, and a layout without resistors has no field oxide at all, so EM
  models are as large and as fast as without it.
- The PDK comparison of `../Rth_vs_PDK` holds for this stackup as it is.

## The question

`../Rth_vs_PDK` gave the field oxide below the polysilicon its own conductivity, 1.4 W/(m K) against 1.1 W/(m K) in
the oxide above. That stackup (`fox`) has the field oxide as a 0.4 µm layer under the whole model. The same stackup
is used for EM models, and there the extra layer makes the models bigger and slower, for very little change in the
results.

The field oxide matters where a heat source sits on it, i.e. under the resistors. Can it be placed there only, so
that every other model is as it was without it? Does the resistors' Rth stay the same?

## The model

- **Stackup `lfox`:** `SG13G2_FEM_200um_localFOX.xml`. SiO2 at 1.1 W/(m K) from the EPI up. The derived layer `FOX`
  (GDS 315) is the resistor layers RHIGH, RPPD and RSIL grown by 2 µm; it is drawn as the dielectric
  `FOX_below_RES`, 0.4 µm on the EPI, at 1.4 W/(m K). A drawn dielectric takes its volume from the SiO2 around it.
  In a layout without resistors, the layer is empty and the model has no field oxide at all.
- **Everything else** as in `../Rth_vs_PDK` with stackup `fox`: the same 12 resistors (rhigh, rppd, rsil at
  0.5 × 0.5, 1 × 1, 1 × 4 and 4 × 4 µm), the three variants (alone, Metal1 strips, terminals cooled), the same
  layouts and settings, mesh sizes 0.125, 0.0625 and 0.03125 µm at the body. 108 models.

In the 1 × 4 µm rhigh, the field oxide block reaches from x = −2 to 3 µm and y = −2.43 to 6.43 µm: the polysilicon
with its heads (y = −0.43 to 4.43 µm) and 2 µm around it.

## Results

Rth from the mean temperature of the body, local field oxide against field oxide everywhere, both at the finest mesh
size (0.03125 µm):

![Difference in Rth between local field oxide and field oxide everywhere, per resistor and variant](img/localfox_vs_fox.png)

- Every resistor and variant is within −0.03 to +0.44 % of the `fox` model; the peak temperature within −0.06 to
  +0.50 %. At the two coarser mesh sizes the differences are the same size (−0.34 to +0.23 % for the mean), with
  either sign: that is mesh noise, the two models have different meshes.
- The largest values are for the smallest rhigh and rppd alone (0.5 × 0.5 µm: +0.24 % and +0.44 %). Even these
  change sign between the mesh sizes (rppd: −0.34, +0.07, +0.44 %).
- The Metal1 strips (8 × 50 µm) lie on 1.1 W/(m K) oxide outside the border, not on 1.4 W/(m K) field oxide. That
  raises the oxide resistance under them by about 9 % (1.04 µm of oxide between Metal1 and the EPI). Rth changes by at
  most 0.1 %, because the strips are nearly ideal heat sinks either way: with ideally cooled terminals Rth is only 3
  to 9 % lower than with the strips (`../Rth_vs_PDK`).
- The models get smaller: 0.2 to 9 % fewer mesh nodes, median 4 %.

With the extrapolated values (`results.csv`, as in `../Rth_vs_PDK`), the mean is within −1.35 to +0.93 %. The
outliers there come from the extrapolation, not from the models: for rsil 0.5 × 0.5 µm alone, the steps between the
three mesh sizes grow (peak: +1720, then +1857 K/W), and the geometric series then gives a peak of 96,126 K/W, below
all three computed values (−22.7 % against `fox`). Compare at one mesh size instead.

## What we learn

1. Field oxide only under the resistors, 2 µm beyond them, gives the same resistor Rth as field oxide everywhere:
   within 0.5 % for every size, type and wiring here.
2. The thermal models get a few percent smaller. EM models of layouts without resistors have no field oxide at all,
   so they are as large and as fast as with the stackup without it.
3. The PDK comparison of `../Rth_vs_PDK` (stackup `fox`) holds for this stackup as it is.

## Open questions

- Transistors: in `fox`, the field oxide also lies around the transistors (between Activ areas). Here it is only
  under resistors. The transistor test cases were fitted without field oxide, so this stackup is closer to them, but
  it was not checked.
- The 2 µm border was not varied. A smaller one would probably do for the larger resistors.
- EM models with resistors get a small field oxide block (permittivity 3.95 instead of 4.1) under each. Its effect
  on EM model size and results was not measured.

## How to repeat this

Set up the tools as in `SETUP.md` in the repo root. The layouts are those of `../Rth_vs_PDK/layout` (committed); this
folder only has its own stackup, scripts and models. Run in this folder, with the venv active:

```bash
# 1. The 108 model folders
python build_models.py

# 2. Mesh, solve and write <model>_temperatures.csv: 7 minutes with 6 lanes on a 16-thread laptop
python ../../../run_models.py --lanes 6 "models/*/*"

# 3. Figure (img/) and results.csv; prints the table, also the difference at each mesh size
python make_figures.py
```

The tools used: gds2palace branch `coarse-thermal` (commit 82643d1), setupEM branch `coarse-thermal` (commit
e5adc82), Elmer 26.2 (Windows). The `fox` results compared with are those committed in `../Rth_vs_PDK`.

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um_localFOX.xml` | stackup `lfox`: `../Rth_vs_PDK/SG13G2_FEM_200um_fox.xml` with the `FOX` layer replaced by the derived dielectric `FOX_below_RES`, SiO2 from the EPI up at a fixed 1.1 W/(m K) (no variable `oxide_thermalcond`) |
| `build_models.py` | the 108 model folders, from `../Rth_vs_PDK/build_models.py` with this stackup |
| `models/<device>/<model>/` | one model, named `<type>_w<w>_l<l>_<variant>_lfox_h<h>` |
| `make_figures.py`, `img/` | the figure and the table |
| `results.csv` | per resistor and variant: Rth at the three mesh sizes and extrapolated, the difference to `fox` at each mesh size and extrapolated |
| `.gitignore` | keeps meshes and `.vtu` files out of git |
