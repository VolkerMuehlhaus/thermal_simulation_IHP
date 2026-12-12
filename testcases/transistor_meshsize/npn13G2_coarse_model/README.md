# npn13G2 in a coarse thermal model: footprint plus R_corr

A thermal model of a whole chip or chiplet needs a mesh of about 2 µm at the transistors. Otherwise it gets too
large. The heat source of an npn13G2 is much smaller: one bar of 0.17 × 1.0 µm per emitter. On a 2 µm mesh the
transistors come out 40 % to 50 % too cool, by an amount that depends on the mesh. This test case gives a way to get
each transistor's temperature from such a coarse model anyway.

The models, all results and how to repeat them: [DETAILS.md](DETAILS.md).

**In short**

- In a chip model, each npn13G2 becomes its `TRANS` rectangle as a heat source, and a fixed `R_corr` times its power
  is added to that footprint's temperature.
- `R_corr` comes from a table for Nx = 1 to 10, or from a formula: the transistor's own Rth minus the footprint's
  half-space Rth times a mesh factor.
- Heated transistors are within 0.8 % of the fine model in layouts as dense as a real LO core and PA.
- In a real 60 GHz PA the method is 5 % to 6.5 % too hot (the safe side), because the wiring cools the transistor.

## The method

1. **Footprint.** In the chip model, replace each transistor's heat bars by its `TRANS` rectangle (layer 26/0, drawn
   by the PDK around every npn), as a heat source on `Activ`. For a device without `TRANS`: the heat bars' bounding
   box, grown to at least 5 µm in x and y (less accurate, see the limits). gds2palace does this with
   `settings['device_heat_sources'] = 'coarse'`. It also draws the transistor's contacts (with the emitter windows)
   and its Metal1 as one block each, and the vias as rectangles, with fill factors that keep the heat paths: small
   shapes that would otherwise set the mesh at every transistor. The values below were fitted with that.
2. **Coarse model.** Mesh size h ≤ 2 µm at the footprints. Read each footprint's mean temperature rise ΔT_footprint.
3. **Correction.** Add each transistor's own power P times a fixed resistance `R_corr`:

   ```text
   ΔT_device = ΔT_footprint + P · R_corr

   R_corr = Rth_device − R_halfspace(W, L) · (0.953 − 0.267 · h / √(W·L))
   ```

   - `Rth_device`: the transistor's own Rth, alone, with a fine mesh and at small power. For npn13G2:
     9594 K/W · Nx^−0.846 (from the mean temperature of its heat bars).
   - `R_halfspace(W, L)`: the Rth of a uniformly heated W × L rectangle on silicon, a closed formula. W and L are the
     footprint's size, h the mesh size.
   - In code: `testcase_tools.r_corr(rth_device, W, L, h)` (repo root).

   A transistor that is off gets no correction (P = 0).

All values here are for small power (0.01 mW per emitter) and a backside at 298 K. At real power or on a warm
chip, silicon conducts less: then add the Kirchhoff transform of `P · R_corr` instead (`testcase_tools.device_rise`,
[`../npn13G2_Rth_vs_T_and_P`](../npn13G2_Rth_vs_T_and_P/README.md)).

The fine model has the PDK's heat bars; the coarse model has the `TRANS` footprint instead. In the coarse model
the transistor's contacts are one block and its Metal1 another, each with the share of its box that the shapes
fill (gds2palace's device blocks):

![Top view of an npn13G2 with its heat bars and footprints, and cuts through the heat bar and the TRANS footprint](img/footprint_sketch.png)

## Why it works

- **Heat adds up.** At small power, heat conduction is linear: a transistor's temperature rise is its own plus
  that from its neighbours.
- **Near and far are separate.** Most of a small transistor's Rth sits in the first few µm around its heat bars.
  That part is nearly the same in every layout, so `R_corr` is computed once per device, alone. Everything farther
  away (neighbours, chip size, metal, backside) comes from the coarse model. The exception is metal wired onto the
  transistor itself (see the limits).
- **The footprint is resolved.** A footprint several mesh cells wide has an Rth in the coarse model that follows
  the half-space formula, times a mesh factor that is linear in h / √(W·L). Only that part of `R_corr` depends on h.
- **The device's own Rth is not a formula.** The emitter contact and Metal1 sit directly on the heat bars and carry
  part of the heat away. How much depends on each device's layout, so `Rth_device` needs one fine model (or a
  measurement) per device type.

## What has been checked

Each check compares the coarse model plus `P · R_corr` with a fine model of the same layout (heat bars, mesh
extrapolated to 0). These are the layouts:

![Top views of the layouts behind each check, with heat bars, TRANS footprints and metal](img/checks_layouts.png)

| Check | Result |
| --- | --- |
| (a) The formula for `R_corr` against fine models: npn13G2 alone, Nx = 1 to 10 (the fit) | within 0.6 % (mean) and 0.9 % (peak) of the device temperature |
| (b), (c) The same on devices not in the fit: npn13G2L (emitter 0.07 × 2.5 µm, Nx = 1 to 4) and npn13G2V (0.12 × 5 µm, Nx = 1 to 8) | with `TRANS` within 0.3 % (npn13G2L) and 0.9 % (npn13G2V); with the 5 µm fallback footprint within 1.5 % and 4.5 % |
| (d) A real design: the npn13G2 Nx = 10 of a 60 GHz PA, in a 200 µm cut-out with all its wiring | 5 % to 6.8 % too hot (mean 5.3 % to 5.9 %, peak 6.2 % to 6.8 %). With only the pcell's own metal in the same cut-out: within 0.6 %. |
| (e), (f) Heated transistors in the densest spots of two real designs (a row of six Nx = 1 at 11 µm pitch, two Nx = 10 end to end) | within 0.7 % of the fine model at h = 2 and 5 µm, mean and peak (with `R_corr` from the fine models; the formula adds up to 0.5 %) |
| (g) 30 heated transistors in one model (Nx = 1 to 10 mixed, 26 × 10 µm pitch), all at the same power per emitter or each at 0.25 to 2 times that | within 0.5 % (mean) at h = 1 and 2 µm; peak within 0.7 %, except for transistors with much less power than their neighbours: down to −3.5 % at a quarter of the power |
| (h) The tools themselves: thermal export with footprints, `device_heat_sources = 'coarse'` and gds2palace's results command, through a gds2palace script, setupThermal and EMStudio's template, Windows and Linux (the models of (a), (e) and (g), the PA cut-out and the whole PA) | the same as above: within 0.8 %, except for the two limits (low power, wiring) |
| Mesh sizes | h = 0.5 to 5 µm |

## Limits

- **Transistors that are off, next to a heated one.** Their mean temperature is off by 1 % to 10 %, depending on
  how close the footprints are. Their peak temperature can't be read from a footprint at all.
- **Transistors with much less power than their neighbours.** Their mean is right, but their peak comes out too low:
  by 3.5 % for an Nx = 10 at a quarter of its neighbours' power per emitter, 1 % at half. Their hottest emitter
  is warmed mostly by the neighbours, unevenly along the footprint, and the footprint's mean doesn't show that.
- **Wiring on the transistor.** `R_corr` comes from the transistor with only its own metal. In a real layout,
  wide metal wired onto the emitters carries part of their heat away, and that cools the heat bars more than the
  footprint. In the 60 GHz PA (Metal1 to Metal3 over most of the transistor), this made the method 5 % to 6.8 % too hot.
  The error is on the safe side: more metal only adds heat paths.
- **One fine model per device type**, for `Rth_device`.
- **The footprint needs a margin around the transistor.** `TRANS` covers the whole transistor and reaches 2 to 3 µm
  beyond its heat bars; contacts cover at most 9 % of it. A footprint that sits tightly on a long row of emitters
  is up to 21 % covered by contacts (and half by Metal1). They carry heat away, and the formula doesn't know that.
  The 5 µm fallback footprint does this for npn13G2V and misses by up to 4.5 %. Use `TRANS` where the PDK draws it.
- **The mesh factor belongs to this setup:** gds2palace's mesh and the SG13G2 stackup used here. Another mesher
  setting or stackup needs a new fit, from a few footprint models.
- **h = 5 µm** is less accurate, and two `TRANS` models (Nx = 4 and 9) didn't mesh at that size with gds2palace
  0.13.3; newer gds2palace meshes them with another random seed. Use h ≤ 2 µm.
- **A whole tape-out layout needs preparation**, for reasons that have nothing to do with the transistors. Fill the
  repeated ground-plane openings first (`fill_ground_holes`, changes the result by 0.1 %), and use a gds2palace
  with the fixes for stacked metal edges and the device blocks (0.14.0 or newer). With them the 60 GHz PA's
  chip meshes and solves in 9 minutes (DETAILS.md), the 180 GHz PA in 22 minutes
  (`../../chips/FMD_QNC_Stacked_180GHz_PA`).

Not covered, not tested:

- High power and a warm chip, in this test case: silicon's conductivity falls with temperature. With 1 mW per
  emitter `R_corr` is already 2 % to 4 % higher than the values here, and on a backside at 85 °C to 125 °C a fixed
  `R_corr` is 14 % to 30 % too low. [`../npn13G2_Rth_vs_T_and_P`](../npn13G2_Rth_vs_T_and_P/README.md) has the
  correction (a Kirchhoff transform of `P · R_corr`, `testcase_tools.device_rise`) and its check.
- Thinned dies, die attach and cooling from the top: [`../npn13G2_mounting`](../npn13G2_mounting/README.md).
  `R_corr` holds, except with metal or a pillar wired onto the emitters.
- MOSFETs and resistors.
- Several heated transistors on a whole chip against a fine reference model. Done for one: the 60 GHz PA's
  Nx = 10 on the whole chip (0.7 × 0.75 mm) is 5.9 % too hot (mean), the same wiring error as in the 200 µm
  cut-out; the step from cut-out to chip is right within 0.2 % (DETAILS.md).
- Transients.

## Don't

- Don't scale ΔT_footprint by a factor `Rth_fine / Rth_coarse` instead of adding `P · R_corr`. The factor also
  multiplies the neighbours' heat: in a dense row, heated transistors come out 37 % to 66 % too warm, and unheated
  ones get several times their real temperature rise.
- Don't put the footprint on `HEAT_TRANSISTOR`, the heat bars' own layer. It is only 40 nm of `Activ`, and a
  footprint larger than the drawn `Activ` would lie on oxide.
