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
| [`npn13G2_coarse_model`](npn13G2_coarse_model/README.md) | How can a chip model with a 2 to 5 µm mesh still give each transistor's temperature? | The method above, with `R_corr` for Nx = 1 to 10, as a formula and as a table (formula checked on npn13G2L and npn13G2V with 2.5 and 5 µm emitters). Heated transistors within 0.6 % of the fine model, in layouts as dense as a real LO core and PA. Unheated transistors within 1 % in a row, 8 % end to end with a heated one. In a real 60 GHz PA layout 5 % to 6 % too hot, because of the wiring on the transistor. |
| [`npn13G2_Rth_vs_T_and_P`](npn13G2_Rth_vs_T_and_P/README.md) | What happens to Rth and to `R_corr` at real power and on a warm chip? | A fixed `R_corr` is 14 % to 30 % too low at 85 °C to 125 °C. Instead of `P · R_corr`, add its Kirchhoff transform from the footprint's temperature, with a silicon share of 0.89 (`testcase_tools.device_rise`): within 1 % (mean) and 3 % (peak) up to 125 °C and 3 mW per emitter. Gives `R_corr` and the transistor's Rth at small power (the reference); the values of `npn13G2_coarse_model` are for 1 mW per emitter and 2 % to 4 % higher. |

The variants tried on the way there (square footprints of other sizes, a validation with three transistors in a row)
are in git history, commit c369f87, and summarized in the README of `npn13G2_coarse_model`.
