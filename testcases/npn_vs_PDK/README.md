# npn transistors: simulated thermal resistance against the PDK and a measurement

A transistor's thermal resistance Rth tells how much warmer it runs than the chip's backside: ΔT = P · Rth. The
PDK's circuit models hold a formula for Rth of each npn type. The four test cases here simulate the transistors'
layouts (gds2palace and Elmer) and ask how far simulation, PDK formula and measurement agree.

## The answers at a glance

| Device | Compared with | Simulation against it |
| --- | --- | --- |
| **npn13G2** (emitter 0.07 × 0.9 µm, Nx = 1 to 10) | PDK formula | 🟢 within 3 % for 8 and 10 emitters, 🟡 14 % below for one emitter |
| **npn13G2L** (0.07 µm wide, 1 to 2.5 µm long) | PDK formula | 🟢 within 5 % at 2.5 µm, 🟡 22 % below for one 1 µm emitter |
| **npn13G2V** (0.12 µm wide, 1 to 5 µm long) | PDK formula | 🔴 from 37 % below (one 1 µm emitter) to 57 % above (eight 5 µm emitters) |
| **SG13S HBTs** MFT1, MFT2 (one emitter heated) | measurement | 🟢 1 % and 6 % below |

All percentages are for the mean temperature of the heat sources; each README also gives the peak.

## The four test cases

Read them in this order: each one builds on the one before.

### 1. [`npn13G2_Rth_vs_Nx`](npn13G2_Rth_vs_Nx/README.md): the standard transistor against the PDK

<img src="npn13G2_Rth_vs_Nx/img/rth_vs_nx.png" width="520" alt="Rth of the npn13G2 against the number of emitters: simulation and PDK model">

- **Question:** does the simulated Rth of the npn13G2 with 1, 4, 8 and 10 emitters match the PDK formula?
- **Answer:** within 3 % for 8 and 10 emitters, 14 % below the PDK for one. The simulation falls as Nx^−0.84, the
  PDK formula as Nx^−0.9.
- **Also in there:** how the model is built (start here if the flow is new to you), and the mesh size the heat
  sources need: 0.125 µm is 6 % to 11 % too cool, use about 0.03 µm or extrapolate from several mesh sizes.

### 2. [`SG13S_HBT_paper_check`](SG13S_HBT_paper_check/README.md): the check against a measurement

<img src="SG13S_HBT_paper_check/img/rth_convergence.png" width="700" alt="Simulated Rth of the two measured SG13S HBTs against the mesh size, with the measured values">

- **Question:** the stackup's silicon conductivity (83 W/(m K)) was fitted by IHP to measured SG13S HBTs, in
  another simulator. Does our flow reproduce those measured values?
- **Answer:** yes, 1 % and 6 % below the measurement. The measured value lies between the simulated mean and peak.
- **Mind:** this is not an independent validation, because the silicon value comes from these same measurements.

### 3. [`npn13G2L_V_vs_PDK`](npn13G2L_V_vs_PDK/README.md): the other two npn types against the PDK

<img src="npn13G2L_V_vs_PDK/img/rth_vs_pdk.png" width="900" alt="Rth of npn13G2, npn13G2L and npn13G2V against the number of emitters: PDK model and simulation">

- **Question:** does the simulated Rth of the npn13G2L and npn13G2V match their PDK formulas?
- **Answer:** npn13G2L with 2.5 µm emitters: within 5 %. npn13G2V: no, from 37 % below to 57 % above the PDK.
- **Why:** the PDK formulas fall much faster with the emitter length than the simulation and the SG13S measurement
  do. Better silicon below the EPI (148 W/(m K), tried as a test) doesn't explain it. Without a measured npn13G2V
  we can't say which side is right.

### 4. [`npn13G2L_V_Rth_grid`](npn13G2L_V_Rth_grid/README.md): Rth of every npn13G2L and npn13G2V size

<img src="npn13G2L_V_Rth_grid/img/rth_vs_nx.png" width="800" alt="Simulated Rth of npn13G2L and npn13G2V against the number of emitters, one line per emitter length">

- **Question:** since the PDK formula is no substitute for these two types, what is Rth over their whole pcell
  range, and can sizes between two simulated ones be interpolated?
- **Answer:** 88 sizes simulated (264 models). One power law in Nx per emitter length fits within 0.6 %; a
  left-out emitter length is predicted from its neighbours within 0.9 %.
- **Use:** the device data for transistors in chip models, in `power_laws.csv`.

## Where the results are used

Chip models can't mesh a transistor finely. They take each transistor's own Rth from here and correct the coarse
model with it: [`../transistor_meshsize`](../transistor_meshsize/README.md).

| Device | Rth of the device alone |
| --- | --- |
| npn13G2 | `testcase_tools.rth_npn13G2(nx)` (repo root) |
| npn13G2L, npn13G2V | [`npn13G2L_V_Rth_grid/power_laws.csv`](npn13G2L_V_Rth_grid/power_laws.csv), interpolated in the emitter length |

Two things differ between the test cases, so compare their numbers with care:

- **Power:** test cases 1 and 2 use 1 mW per emitter, 3 and 4 use 0.01 mW. At 1 mW the silicon's temperature
  dependence already adds 2 % to 3 % to Rth. At 0.01 mW the npn13G2 is 16 % (Nx = 1) to 5 % (Nx = 10) below the
  PDK, instead of 14 % to 2 %.
- **Mean or peak:** Rth from the mean temperature of the heat sources is below Rth from their peak temperature
  (npn13G2 with 10 emitters: 2 % below the PDK with the mean, 10 % above with the peak). The READMEs give both.
