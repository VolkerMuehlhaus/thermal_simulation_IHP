# Resistors against the PDK's thermal model, with wiring and with another oxide conductivity

**In short**

- The oxide values under test (1.4 W/(m K) in the field oxide, 1.1 above) lower the simulated Rth of the resistors by
  7 % to 21 %.
- Resistors of 1 × 4 and 4 × 4 µm are then 1.2 to 1.5 times the PDK value (before 1.4 to 1.9); those of 0.5 × 0.5
  and 1 × 1 µm are 0.4 to 0.9 times.
- Metal1 strips on the terminals take 11 % to 32 % off Rth, close to what ideally cooled terminals would do.

## The question

The PDK's resistor models (rhigh, rppd, rsil) carry a thermal resistance. An earlier study (November 2026, on the
simulation server, not in this repo) compared it with simulation: for small resistors the simulation was
below the PDK value, for larger ones up to 1.9 times above it, and most of the temperature rise was across the
0.4 µm of oxide below the polysilicon. That study used 1.0 W/(m K) for all oxide.

Here the same resistors are simulated again with a modified stackup, which takes the oxide values that
`fundamentals/material_properties/SiO2_thermal_conductivity.md` puts up for discussion: 1.4 W/(m K) in the field
oxide below the polysilicon and 1.1 W/(m K) in the oxide above. These are one data point under investigation, at
the upper end of the literature's band for the field oxide, not a final value for the stackup. How much closer does this bring the simulation to the PDK model,
alone and with wiring on the terminals?

## The model

- **Resistors:** the PDK pcells rhigh, rppd and rsil with w × l = 0.5 × 0.5, 1 × 1, 1 × 4 and 4 × 4 µm (the sizes
  of IHP's thermal test structures, DUT1 to DUT4 in the earlier study).
- **Heat source:** the resistor body (the PDK's `HeatRes` shape) on `HEAT_RESISTOR`: polysilicon, 0.16 µm thick,
  20 W/(m K), on the 0.4 µm of field oxide. The unheated polysilicon heads under the contacts are drawn on the same
  layer by the thermal export, so the body reaches its contacts through polysilicon.
- **Three variants:**
  - `a`: the resistor alone, as the pcell draws it.
  - `s`: with a Metal1 strip on each terminal, 8 µm wide and 50 µm long, centred on the resistor's axis, from the
    inner edge of the pcell's Metal1 head outwards. The strips end in the oxide; there are no pads.
  - `t`: alone, with both Metal1 heads held at the backside temperature. This is the most that cooling through
    the terminals can do.
- **Two stackups:**
  - `ox1`: `SG13G2_FEM_200um.xml`, SiO2 at 1.0 W/(m K) everywhere, as in the earlier study.
  - `fox`: `SG13G2_FEM_200um_fox.xml`, a new dielectric `FOX` (0.4 µm on the EPI, 1.4 W/(m K)) and SiO2 above it
    at 1.1 W/(m K) (variable `oxide_thermalcond`).
- **Settings:** 0.01 mW in the body, 1 mm region, 750 µm silicon, backside at 298 K, mesh size at the body 0.125,
  0.0625 and 0.03125 µm, extrapolated as a geometric series. 216 models.
- **PDK value:** the resistors are `r3_cmc` models with `gtha` = 6·10⁻⁶ W/K per µm² and `gthp` = 2·10⁻⁶ W/K per
  µm, the same for all three types: Rth = 1 / (gtha · w·l + gthp · 2(w + l)), with the drawn w and l. The model's
  width offset (`xw`, 0.006 to 0.04 µm) is left out.

## Results

Rth from the mean temperature of the body, as a multiple of the PDK value (rhigh; rppd is within 1 % of it):

| w × l (µm) | PDK (K/W) | Alone, `ox1` | Alone, `fox` | Strips, `ox1` | Strips, `fox` | Terminals cooled, `ox1` | Terminals cooled, `fox` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 × 0.5 | 181,818 | 0.73 | 0.63 | 0.48 | 0.44 | 0.45 | 0.42 |
| 1 × 1 | 71,429 | 1.06 | 0.89 | 0.67 | 0.61 | 0.61 | 0.56 |
| 1 × 4 | 22,727 | 1.66 | 1.34 | 1.45 | 1.19 | 1.40 | 1.16 |
| 4 × 4 | 7,812 | 1.90 | 1.50 | 1.54 | 1.27 | 1.40 | 1.17 |

![Simulated Rth over the PDK value for the three resistor types, three variants and two stackups](img/rth_vs_pdk.png)

The same in K/W, with the new stackup (`fox`):

| w × l (µm) | rhigh alone | rhigh strips | rhigh terminals cooled | rsil alone | rsil strips | rsil terminals cooled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 × 0.5 | 114,664 | 80,407 | 76,018 | 114,219 | 70,164 | 65,123 |
| 1 × 1 | 63,806 | 43,654 | 40,148 | 64,167 | 39,299 | 35,578 |
| 1 × 4 | 30,343 | 27,152 | 26,457 | 30,297 | 26,457 | 25,691 |
| 4 × 4 | 11,684 | 9,941 | 9,115 | 11,726 | 9,709 | 8,770 |

All values, also from the peak temperature and for rppd: `results.csv`.

- **Effect of the oxide values under test:** Rth drops by 20 % for the two larger resistors alone (factor 0.79 to
  0.80) and by 13 to 16 % for the two smaller ones. With strips the drop is 17 % (larger) and 7 to 9 % (smaller):
  where the terminals carry much of the heat, the field oxide counts less.
- **Larger resistors (1 × 4, 4 × 4 µm):** the simulation is still above the PDK model, but the gap is halved or
  better: 1.34 to 1.50 times alone (was 1.66 to 1.90), 1.19 to 1.27 with strips (was 1.45 to 1.54), 1.16 to 1.17
  with cooled terminals.
- **Small resistors (0.5 × 0.5, 1 × 1 µm):** the simulation is below the PDK model in every variant with the new
  stackup, and wiring moves it further away: 0.44 and 0.61 with strips.
- **Wiring:** the strips lower Rth by 30 % (0.5 × 0.5), 32 % (1 × 1), 11 % (1 × 4) and 15 % (4 × 4) with the
  new stackup. They get within 3 to 9 % of ideally cooled terminals, so longer or wider wiring would change little.
- **rsil:** alone it equals rhigh within 1 %. With strips it is 13 % (0.5 × 0.5) to 2 % (4 × 4) lower, because
  its Metal1 heads are closer to the body (0.07 µm against 0.15 µm).
- **Peak temperature:** Rth from the hottest point of the body is 9 to 21 % above the mean value alone, 13 to
  30 % with strips and 14 to 32 % with cooled terminals (rhigh, `fox`; the larger the resistor, the more).
- **Mesh:** the last halving of the mesh size changes Rth by 0.3 to 1.5 % (1.9 % for one rsil model).

### Against the earlier study

The `ox1` models repeat the earlier study with this repo's settings. rhigh, Rth over the PDK value:

| w × l (µm) | Alone, earlier | Alone, here | Strips, earlier | Strips, here | Terminals cooled, earlier | Terminals cooled, here |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 × 0.5 | 0.78 | 0.73 | 0.52 | 0.48 | 0.50 | 0.45 |
| 1 × 1 | 1.11 | 1.06 | 0.72 | 0.67 | 0.67 | 0.61 |
| 1 × 4 | 1.69 | 1.66 | 1.48 | 1.45 | 1.44 | 1.40 |
| 4 × 4 | 1.94 | 1.90 | 1.58 | 1.54 | 1.44 | 1.40 |

The values here are 2 to 10 % lower. The set-up differs in four points, which were not separated:

- The earlier study extrapolated linearly from two mesh sizes (0.125 and 0.0625 µm); here it is a geometric series
  from three, which gives a lower value.
- It cooled the backside only under the layout's outline plus 20 µm, in a model 100 µm wider than that; here the
  backside is cooled over the whole 1 mm region.
- It used 10 mW (a rise of up to 1400 K in the model) and a 300 K backside; here 0.01 mW and 298 K.
- It used an older gds2palace and drew the heads by hand; here the thermal export draws them.

### How coarse the mesh at a resistor can be

A coarse thermal model of a whole chip has a 2 µm mesh at its heat sources. Transistors get their footprint there
(`testcases/transistor_meshsize/npn13G2_coarse_model`); resistors have no such model and keep their heat shape. How
fine must the mesh at a resistor be? The same 72 `fox` models were run again with 2, 1, 0.5 and 0.25 µm at the body
(`build_models.py --coarse`, `coarse_mesh.py`, `coarse_mesh.csv`). Rth from the mean temperature, against the value
for h → 0; the range covers rhigh, rppd and rsil, alone, with strips and with cooled terminals:

| h at the body (µm) | 0.5 × 0.5 | 1 × 1 | 1 × 4 | 4 × 4 |
| --- | ---: | ---: | ---: | ---: |
| 2 | −46 to −35 % | −41 to −37 % | −43 to −35 % | −24 to −19 % |
| 1 | −39 to −33 % | −36 to −27 % | −25 to −23 % | −12 to −10 % |
| 0.5 | −31 to −24 % | −20 to −17 % | −15 to −14 % | −6 to −5 % |
| 0.25 | −16 to −12 % | −11 to −9 % | −9 % | −4 to −3 % |
| 0.125 | −8 to −5 % | −6 to −3 % | −4 to −3 % | −2 to −1 % |
| 0.0625 | −5 to −2 % | −4 to −1 % | −2 to −1 % | −1 to −0.1 % |

- The error depends on the mesh size relative to the body width w, not on the wiring: at a mesh size of w/8 every
  size is 2 to 6 % low (with `ox1`, where the fine runs have it: 2 to 4 %), at w/4 5 to 12 % low. The variants
  differ by about 2 points from 0.25 µm down, by up to about 10 points at 1 to 2 µm.
- Cost, mesh nodes added to the model (about 4,000 at 2 µm) by one resistor with strips: 0.5 × 0.5 µm +2,200 at w/4
  and +3,400 at w/8; 1 × 4 µm +2,700 and +5,400; 4 × 4 µm +800 and +2,100. A fixed 0.0625 µm would add 37,000 for
  the 4 × 4 µm resistor.
- gds2palace takes h = w/8 for resistors that stay detailed in a coarse model (device data `detailed_mesh`), and
  setupThermal enters it when coarse is chosen. Not checked: many such resistors in one large layout.

## What we learn

1. With 1.4 W/(m K) in the field oxide and 1.1 W/(m K) above, the simulated Rth of the larger resistors comes
   down from 1.4–1.9 times the PDK value to 1.2–1.5 times; with ideally cooled terminals to 1.17 times.
2. No single oxide value can match the PDK model for all sizes. The PDK formula and the simulation scale
   differently with size: for 0.5 × 0.5 µm the simulation is already 37 % below the PDK alone and 56 % below with
   strips, and a higher oxide conductivity moves it further down.
3. For small resistors the terminals carry much of the heat (Rth −30 % with strips), so their Rth depends on the
   wiring and is not a property of the resistor alone. For 4 × 4 µm the wiring still takes 15 %.
4. A resistor in a coarse model needs a mesh of an eighth of its width at its body: then Rth is 2 to 6 % low
   for every size. At 2 µm it is 19 to 46 % low.
5. Still no measurement decides: IHP's measured values and the geometry of the test structures are not available
   here.

## Open questions

- The real test structure: the earlier study notes two resistors in series sharing the middle terminal, wide
  Metal1 areas and pads next to it. With that layout the wiring variant would stop being an assumption.
- What the PDK's `gtha` and `gthp` were fitted to (which sizes, which wiring).
- The polysilicon value (20 W/(m K), Datsuk, Kaynak, Krupkina, EuroSimE 2018) sets how well the body reaches its
  heads. It was not varied.
- The oxide values are literature values, none measured on IHP oxide (see the `fundamentals` note).
- The effect of the modified stackup on the transistor results of the other test cases was not checked.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active. On Linux, KLayout is `klayout` instead of
`klayout_app`.

The tools used here: gds2palace 0.13.3 (fork branch `zero-volume-seed-retry`, commit 58f45e4), setupEM 0.22.1,
klayout_em_export 0.6.1, Elmer 26.2, IHP-Open-PDK `dev` commit 0d4bb622 (pcells and `resistors_mod.lib`).

```bash
# 1. The 24 layouts from the PDK pcells, alone and with strips (KLayout batch mode)
klayout_app -zz -nc -rx -r make_cells.py

# 2. Their thermal exports and the 216 model folders. Without --export: the committed exports, no KLayout needed.
python build_models.py --export

# 3. Mesh, solve and write <model>_temperatures.csv. About 30 minutes with three runs in parallel
#    (e.g. "models/rhigh_*/*", "models/rppd_*/*", "models/rsil_*/*"); the 4 x 4 um models at 0.03125 um take 2 minutes each.
python ../../../run_models.py "models/*/*"

# 4. Figure (img/) and results.csv; prints the table
python make_figures.py

# 5. The coarse mesh sizes (fox only, 144 models, under a minute on hpz2 with 16 lanes), then coarse_mesh.csv.
#    The node counts in coarse_mesh.csv need the meshes, so run coarse_mesh.py where the models were meshed.
python build_models.py --coarse
python ../../../run_models.py --lanes 16 "models/*/*_fox_h[0-9]" "models/*/*_fox_h0.[25]*"
python coarse_mesh.py
```

Meshes and result fields (`.msh`, `mesh/`, `.vtu`) stay out of git (`.gitignore`); they are 5 GB. The model
scripts, the Elmer input and every `<model>_temperatures.csv` are committed, so step 4 works from a fresh clone.

The model names are `<type>_w<w>_l<l>_<variant>_<stackup>_h<h>` in `models/<type>_w<w>_l<l>/`: variant `a`, `s` or
`t`, stackup `ox1` or `fox`, h the mesh size at the body in µm.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | stackup `ox1`: a copy from gds2palace (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), SiO2 1.0 W/(m K) |
| `SG13G2_FEM_200um_fox.xml` | stackup `fox`: a copy of `testcases/sio2_thermalcond/SG13G2_FEM_200um.xml` (last changed 2026-12-08), with the `FOX` layer |
| `.gitignore` | keeps meshes and `.vtu` files out of git |
| `make_cells.py` | makes `layout/<type>_w<w>_l<l>.gds` and `..._strips.gds` from the PDK pcells |
| `build_models.py` | the thermal exports (`layout/thermal_<cell>.gds`), the layouts with the terminal markers (`..._term.gds`), the settings of this test case, the model folders |
| `models/<device>/<model>/` | one model: script, `.tsimcfg`, layout copy, `<model>_temperatures.csv`, `elmer_model/` (Elmer input and scalar results; mesh and `.vtu` after a run) |
| `make_figures.py`, `img/` | the figure and the table |
| `coarse_mesh.py`, `coarse_mesh.csv` | how coarse the mesh at a resistor can be: error per mesh size, mesh nodes |
| `results.csv` | every resistor, variant and stackup: Rth mean at the three mesh sizes, Rth mean and peak extrapolated, the PDK value |
