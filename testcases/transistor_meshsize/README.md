# Transistors in coarse models

A model of a whole chip or chiplet can't use the fine mesh that the transistors' heat sources need (0.03 µm for an
npn13G2). With a mesh of 2 to 5 µm, the heat sources come out 40 % to 50 % too cool, by an amount that depends on
the mesh. These test cases develop and check a way around that:

1. Replace each transistor's heat source by a *footprint*: a rectangle on `Activ` that the coarse mesh can resolve.
   For the npn13G2, the PDK's `TRANS` rectangle (26/0): it is in every layout, follows the transistor's shape and
   fits dense layouts. The bars' box grown to at least 5 µm works as well.
2. Solve the coarse model, and take each footprint's mean temperature.
3. Add `P · R_corr` per transistor. `R_corr = Rth_fine − Rth_coarse` comes from a single transistor, once for each
   transistor type, footprint rule and mesh size.

Read them in this order. To use the method, take the `R_corr` table of part 3.

| Part | Test case | Question | Result |
| ---: | --- | --- | --- |
| 1 | [`npn13G2_footprint`](npn13G2_footprint/README.md) | The method, calibrated: which footprint gives a coarse result that doesn't depend on the mesh, and what is `R_corr`? | A footprint on `Activ`, about 10 µm for h = 2 µm. `R_corr` for npn13G2 Nx = 1, 4, 8, 10. |
| 2 | [`npn13G2_cluster`](npn13G2_cluster/README.md) | The method, validated: does `R_corr` from a single transistor hold when transistors heat each other? | Yes: three transistors in a row, 10 and 30 µm apart, all within 0.7 % (mean and peak), unheated neighbours within 2 %. A factor F instead fails by up to 20 times. |
| 3 | [`npn13G2_trans_footprint`](npn13G2_trans_footprint/README.md) | The footprint to use: can the `TRANS` rectangle be the footprint, in layouts as dense as a real LO core and PA? | Yes: `R_corr` for Nx = 1, 2, 4, 6, 8, 9, 10; heated transistors within 0.6 %. **The table to use.** An unheated transistor end to end with a heated one comes out 8 % too warm. Use h ≤ 2 µm (two models didn't mesh at 5 µm). |
