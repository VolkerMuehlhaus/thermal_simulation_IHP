# npn13G2 in a coarse thermal model: footprint plus R_corr

A thermal model of a whole chip or chiplet needs a mesh of about 2 µm at the transistors. Otherwise it gets too
large. The heat source of an npn13G2 is much smaller: one bar of 0.17 × 1.0 µm per emitter. On a 2 µm mesh the
transistors come out 40 % to 50 % too cool, by an amount that depends on the mesh. This test case gives a way to get
each transistor's temperature from such a coarse model anyway.

The models, all results and how to repeat them: [DETAILS.md](DETAILS.md).

## The method

1. **Footprint.** In the chip model, replace each transistor's heat bars by its `TRANS` rectangle (layer 26/0, drawn
   by the PDK around every npn), as a heat source on `Activ`. For a device without `TRANS`: the heat bars' bounding
   box, grown to at least 5 µm in x and y (less accurate, see the limits).
2. **Coarse model.** Mesh size h ≤ 2 µm at the footprints. Read each footprint's mean temperature rise ΔT_footprint.
3. **Correction.** Add each transistor's own power P times a fixed resistance `R_corr`:

   ```text
   ΔT_device = ΔT_footprint + P · R_corr

   R_corr = Rth_device − R_halfspace(W, L) · (0.964 − 0.277 · h / √(W·L))
   ```

   - `Rth_device`: the transistor's own Rth, alone and with a fine mesh. For npn13G2: 9778 K/W · Nx^−0.842 (from the
     mean temperature of its heat bars).
   - `R_halfspace(W, L)`: the Rth of a uniformly heated W × L rectangle on silicon, a closed formula. W and L are the
     footprint's size, h the mesh size.
   - In code: `testcase_tools.r_corr(rth_device, W, L, h)` (repo root).

   A transistor that is off gets no correction (P = 0).

## Why it works

- **Heat adds up.** At small power, heat conduction is linear: a transistor's temperature rise is its own plus
  that from its neighbours.
- **Near and far are separate.** Most of a small transistor's Rth sits in the first few µm around its heat bars.
  That part is the same in every layout, so `R_corr` is computed once per device, alone. Everything farther away
  (neighbours, chip size, metal, backside) comes from the coarse model.
- **The footprint is resolved.** A footprint several mesh cells wide has an Rth in the coarse model that follows
  the half-space formula, times a mesh factor that is linear in h / √(W·L). Only that part of `R_corr` depends on h.
- **The device's own Rth is not a formula.** The emitter contact and Metal1 sit directly on the heat bars and carry
  part of the heat away. How much depends on each device's layout, so `Rth_device` needs one fine model (or a
  measurement) per device type.

## What has been checked

| Check | Result |
| --- | --- |
| Heated transistors in the densest spots of two real designs (a row of six Nx = 1 at 11 µm pitch, two Nx = 10 end to end) | within 0.6 % of the fine model, mean and peak, at h = 2 and 5 µm (with `R_corr` from the fine models; the formula adds up to 0.6 %) |
| The formula for `R_corr` against fine models: npn13G2, Nx = 1 to 10 (the fit) | within 0.6 % of the device temperature |
| The same on devices not in the fit: npn13G2L (emitter 0.07 × 2.5 µm, Nx = 1 to 4) and npn13G2V (0.12 × 5 µm, Nx = 1 to 8) | with `TRANS` within 0.6 % (npn13G2L) and 0.9 % (npn13G2V); with the 5 µm fallback footprint within 1.7 % and 4.5 % |
| Mesh sizes | h = 0.5 to 5 µm |

## Limits

- **Transistors that are off, next to a heated one.** Their mean temperature is off by 1 % to 10 %, depending on
  how close the footprints are. Their peak temperature can't be read from a footprint at all.
- **One fine model per device type**, for `Rth_device`.
- **The footprint needs a margin around the transistor.** `TRANS` covers the whole transistor and reaches 2 to 3 µm
  beyond its heat bars; contacts cover at most 9 % of it. A footprint that sits tightly on a long row of emitters
  is up to 21 % covered by contacts (and half by Metal1). They carry heat away, and the formula doesn't know that.
  The 5 µm fallback footprint does this for npn13G2V and misses by up to 4.5 %. Use `TRANS` where the PDK draws it.
- **The mesh factor belongs to this setup:** gds2palace's mesh and the SG13G2 stackup used here. Another mesher
  setting or stackup needs a new fit, from a few footprint models.
- **h = 5 µm** works where it meshes, but some models fail to mesh at that size. Use h ≤ 2 µm.

Not covered, not tested:

- High power: silicon's conductivity falls with temperature, and `R_corr` would need a correction for it.
- MOSFETs and resistors.
- A whole chip against a fine reference model. So far only the two dense spots above.
- Transients.

## Don't

- Don't scale ΔT_footprint by a factor `Rth_fine / Rth_coarse` instead of adding `P · R_corr`. The factor also
  multiplies the neighbours' heat: in a dense row, heated transistors come out 35 % to 66 % too warm, and unheated
  ones get several times their real temperature rise.
- Don't put the footprint on `HEAT_TRANSISTOR`, the heat bars' own layer. It is only 40 nm of `Activ`, and a
  footprint larger than the drawn `Activ` would lie on oxide.
