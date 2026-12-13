# SiO2 thermal conductivity for IHP SG13G2 thermal simulation

Status: under investigation, 2026-12-06 (reworded 2026-12-13). The values below are
candidates taken from literature, to see what they do to the simulated devices. They
are not a final choice for the stackup, and none of them was measured on IHP oxide.

## Candidate values (room temperature)

| Oxide in the stackup | Value | Band | Based on |
|---|---|---|---|
| Oxide between poly and silicon (0.4 um) | 1.4 W/(m K) | 1.0 to 1.4 | Goodson 1993 |
| Inter-metal oxide (all layers above poly) | 1.1 W/(m K) | 1.0 to 1.25 | Kleiner 1996 |

If the stackup allows only one oxide material, the same two candidates apply: 1.1
is the closer one for a chip-level model, where most oxide is inter-metal oxide,
and 1.4 for a poly resistor, whose heat crosses the oxide below the poly. Neither
is settled; where the result depends on it, run both and give the range.

For layers thinner than about 50 nm, keep the conductivity and add an interface
resistance of 2e-8 K m^2/W per interface (Lee and Cahill 1997).

## What each source reports and how it is used

### Goodson, Flik, Su, Antoniadis (1993)
"Annealing-temperature dependence of the thermal conductivity of LPCVD
silicon-dioxide layers", IEEE Electron Device Letters 14, 490-492.

- Thermally grown oxide and SIMOX oxide: equal to bulk fused silica within
  experimental error.
- LPCVD oxide, 0.03 to 0.7 um: between about 50 % and 100 % of bulk.
- Annealing LPCVD oxide at 1150 C raises its conductivity by 23 %.

Use: the oxide under the poly is formed in the front end and sees the
high-temperature steps, so it is taken as bulk-like: 1.4 W/(m K). The paper
gives ratios to bulk, not absolute values. The bulk value of about 1.38 W/(m K)
follows from Kleiner (below).

### Kleiner, Kuehn, Weber (1996)
"Thermal conductivity measurements of thin silicon dioxide films in integrated
circuits", IEEE Trans. Electron Devices 43(9), 1602-1609,
doi:10.1109/16.535354.

- Inter-metal oxide in an IC process, 0.57 to 2.28 um thick: about 1.1 W/(m K)
  at room temperature.
- This is stated as about 20 % below bulk fused silica, which puts bulk at
  about 1.38 W/(m K).
- No dependence on film thickness in that range.
- Conductivity rises with temperature, following bulk fused silica.
- Thermal boundary resistance between oxide and metal was insignificant.

Use: direct basis for 1.1 W/(m K) in the inter-metal oxide. It is the only
source here that was measured on inter-metal oxide of an IC process.

### Lee and Cahill (1997)
"Heat transport in thin dielectric films", J. Appl. Phys. 81(6), 2590.

- Plasma-deposited (PECVD) oxide thicker than 100 nm: about 10 % below
  thermally grown oxide. With bulk at 1.38 this is about 1.25 W/(m K).
- Below 50 nm the apparent conductivity drops with thickness. The cause is an
  interface resistance of about 2e-8 K m^2/W, equivalent to about 20 nm of
  oxide.

Use: upper end of the inter-metal band (1.25), and the interface resistance
for very thin layers.

### Korndoerfer, Datsuk, Kaynak (2018), IHP
"Layout based electro-thermal simulation setup", IEEE SiRF 2018, Table IV.

- SiO2: 1 W/(m K), in the material stack used for IHP's SG13S electro-thermal
  model. This is a model parameter, not a measurement of the oxide.

Use: lower end of both bands (1.0), as IHP's own working value.

## Assumptions that are not verified

- The 0.4 um between poly and silicon is assumed to be entirely dense,
  annealed trench oxide. This follows common CMOS practice, not IHP
  documentation.
- The inter-metal oxide is assumed to be ordinary undoped plasma oxide. Doped
  or fluorinated oxides would be lower.
- Temperature dependence is not included in the candidate values.

## Effect on results

For a poly resistor on 0.4 um oxide, the oxide carries most of the thermal
resistance. Changing it from 1.4 to 1.0 W/(m K) raises the resistor's thermal
resistance by about 30 to 40 % (own estimate). Run both values and report the
pair as the uncertainty band.

Only abstracts were read for Goodson, Kleiner, and Lee and Cahill. Check the
full papers before citing exact numbers.
