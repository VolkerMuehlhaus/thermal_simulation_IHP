# Transistors in coarse models

A model of a whole chip or chiplet can't use the fine mesh that the transistors' heat sources need (0.03 µm for an
npn13G2). With a mesh of 2 to 5 µm, the heat sources come out 40 % to 50 % too cool, by an amount that depends on
the mesh. The way around it, for the npn13G2:

1. Replace each transistor's heat bars by its `TRANS` rectangle (26/0), as a heat source on `Activ`.
2. Solve the coarse model (h ≤ 2 µm at the footprints), and take each footprint's mean temperature.
3. Add `P · R_corr` per heated transistor, with `R_corr = Rth_fine − Rth_coarse` from a table that is computed once
   per transistor size and mesh size, or from a formula: the transistor's own Rth minus the half-space Rth of its
   footprint times a mesh factor (`testcase_tools.r_corr`). Only the transistor's own Rth needs a fine model.

| Test case | Question | Result |
| --- | --- | --- |
| [`npn13G2_coarse_model`](npn13G2_coarse_model/README.md) | How can a chip model with a 2 to 5 µm mesh still give each transistor's temperature? | The method above, with `R_corr` for Nx = 1 to 10, as a formula and as a table (formula checked on npn13G2L and npn13G2V with 2.5 and 5 µm emitters). All at small power (0.01 mW per emitter, 298 K). Heated transistors within 0.8 % of the fine model, in layouts as dense as a real LO core and PA. Unheated transistors within 1.6 % in a row, 8 % end to end with a heated one. In a real 60 GHz PA layout 5 % to 6.5 % too hot, because of the wiring on the transistor. |
| [`npn13G2_Rth_vs_T_and_P`](npn13G2_Rth_vs_T_and_P/README.md) | What happens to Rth and to `R_corr` at real power and on a warm chip? | A fixed `R_corr` is 14 % to 30 % too low at 85 °C to 125 °C. Instead of `P · R_corr`, add its Kirchhoff transform from the footprint's temperature, with a silicon share of 0.89 (`testcase_tools.device_rise`): within 1 % (mean) and 3 % (peak) up to 125 °C and 3 mW per emitter. With 1 mW per emitter at 298 K, `R_corr` is already 2 % to 4 % above its small-power value. |
| [`npn13G2_mounting`](npn13G2_mounting/README.md) | Does `R_corr` still hold on a thinned die, on a die attach, and with cooling from the top? | Yes for silicon down to 20 µm and a die attach of 1 to 50 W/(m K): within 0.2 %. Yes for a pillar that is not wired to the transistor (within 0.8 %). A via stack and pillar on the emitters (assumed geometry) make the method 3 % to 7 % too hot; `R_corr` from the transistor with its wiring brings it within 2 % if the backside is cooled, not if the pillar is the only heat sink (5 %). |

The variants tried on the way there (square footprints of other sizes, a validation with three transistors in a row)
are in git history, commit c369f87, and summarized in the README of `npn13G2_coarse_model`.
