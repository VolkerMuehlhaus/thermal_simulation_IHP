# npn13G2: thermal resistance for 1, 4, 8 and 10 emitters

**In short**

- The simulated thermal resistance of the npn13G2 matches the PDK model within 3 % for 8 and 10 emitters (mean
  temperature of the heat sources).
- For one emitter it is 14 % below the PDK model: the simulation falls as Nx^−0.84, the PDK model as Nx^−0.9.
- The mesh at the emitters must be fine: 0.125 µm gives a temperature rise 6 % to 11 % too low; use about 0.03 µm,
  or several mesh sizes and extrapolate.

## The question

A transistor that dissipates power gets warmer than the chip around it. The thermal resistance Rth tells how much
warmer: a transistor with Rth = 2000 K/W that dissipates 5 mW is 10 K warmer than the chip backside.

The PDK's circuit model of the npn13G2 contains such a thermal resistance. It depends only on the number of
emitters Nx:

```text
Rth = 3260 K/W · (4 / Nx)^0.9
```

We want to know whether a thermal simulation of the layout (gds2palace and Elmer) gives the same values. We
simulate the smallest, a medium and the largest transistor: Nx = 1, 4 and 10.

## The transistor

We take the layouts directly from the PDK (pcell `npn13G2`, IHP-Open-PDK, `dev` branch, commit 0d4bb622). This is
the transistor with 4 emitters:

![Layout of the npn13G2 with Nx = 4](img/layout_Nx4.png)

Each emitter is 0.07 µm wide and 0.9 µm long. The heat is generated in a small volume right below each emitter. The
PDK marks this volume on its own layer (HeatTrans), as a rectangle of 0.17 × 1.0 µm per emitter. The transistors
with 1 and 10 emitters look the same, with fewer or more emitters in the row.

## The model

The model is a 1 mm × 1 mm piece of the chip with the transistor in the middle:

![Sketch of the model](img/model_sketch.png)

- The silicon substrate is 750 µm thick, a full wafer.
- The heat source is the PDK's heat rectangle of each emitter, in the top 40 nm of the silicon.
- Above each emitter, a thin tungsten contact connects the silicon to Metal1. Heat can also leave upward through
  this contact into the metal.
- All metal, contacts and vias of the transistor are in the model, because they also carry heat away.
- The backside is held at 298 K. This is the heat sink.
- The side walls and the top let no heat through.

Each emitter dissipates 1 mW. The transistor with 10 emitters therefore dissipates 10 mW. We use a small power on
purpose: the thermal conductivity of silicon falls as it gets warmer, so a large temperature rise would change the
result.

Note (added later): 1 mW per emitter is not small enough for that. The heat source is 10 to 14 K warmer than the
backside, and this adds 1.9 % (Nx = 1) to 2.9 % (Nx = 10) to every Rth below. The values at 0.01 mW per emitter are
9591, 2982, 1650 and 1364 K/W (mean) for Nx = 1, 4, 8 and 10: 16 %, 9 %, 6 % and 5 % below the PDK model. See
`../../transistor_meshsize/npn13G2_Rth_vs_T_and_P`. The numbers in this README are for 1 mW per emitter and are not
changed.

Why 1 mm wide? The heat spreads out sideways in the substrate. If the side walls are close to the transistor, they
block this spreading and the transistor gets too warm. At 500 µm distance this effect is below 1 % (estimate, not
simulated). The backside boundary covers the full 1 mm × 1 mm.

The mesh at the heat sources must be fine, because the heat rectangles are only 0.17 µm wide. A coarse mesh spreads
the heat over a larger volume, and the transistor comes out too cool. We ran each transistor with four mesh sizes at
the heat source, from 0.25 µm down to 0.031 µm, and extrapolated to an infinitely fine mesh (see below).

## The temperature

The top view shows the temperature rise in the silicon surface. Each emitter is a hot spot; between the emitters the
silicon is warmer than outside the transistor. All three plots use the same color scale. The maps come from the
finest mesh (0.031 µm).

![Temperature rise in the silicon surface for Nx = 1, 4, 10](img/temperature_top.png)

The vertical cut shows where the heat goes. Most of it flows down into the substrate. A part flows up through the
emitter contacts into the metal above the transistor, which also warms up.

![Vertical cut through the transistor with 4 emitters](img/temperature_section.png)

## The thermal resistance

From the temperature rise ΔT of the heat source and the power P we get Rth = ΔT / P. The temperature is not the same
everywhere in the heat source, so there are two choices for ΔT:

- the mean over the heat source volume
- the peak, at its hottest point

Nx = 8 is added as an extra point in all results.

### How fine must the mesh be?

We ran each transistor with four mesh sizes at the heat source: 0.25, 0.125, 0.0625 and 0.031 µm. Each halving
raises Rth, but by less each time. For the mean, each step is about half the step before; for the peak, about a
third. Such a sequence runs towards a limit, and from the last three values we can compute that limit (a geometric
series). We call it the converged value. It is the diamond at the right end of each curve:

![Thermal resistance vs. mesh size, for each transistor](img/rth_convergence.png)

The mesh of 0.125 µm, which the first version of this test case used, gives 8 % to 11 % less than the converged
value with the mean, 6 % to 9 % less with the peak. The extrapolation adds 2 % to 3 % to the finest mesh for the
mean, and less than 1 % for the peak. That is also about how uncertain the converged values of the mean are.

The peak is less certain than that. Its steps shrink by a factor of 0.5 to 0.6 from the first to the second halving
and by 0.3 on the last one, so they are not yet a geometric series. Extrapolated from the first three mesh sizes
instead of the last three, the peak comes out 2 % to 6 % higher (the mean: within 1.6 %).

### Simulation vs. PDK

The converged values next to the PDK model:

![Thermal resistance vs. number of emitters](img/rth_vs_nx.png)

| Nx | Power | Rth (mean) | Rth (peak) | Rth (PDK) | Mean vs. PDK | Peak vs. PDK |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 mW | 9778 K/W | 10840 K/W | 11352 K/W | −14 % | −5 % |
| 4 | 4 mW | 3056 K/W | 3394 K/W | 3260 K/W | −6 % | +4 % |
| 8 | 8 mW | 1696 K/W | 1890 K/W | 1747 K/W | −3 % | +8 % |
| 10 | 10 mW | 1403 K/W | 1568 K/W | 1429 K/W | −2 % | +10 % |

The values for each mesh size are in the table at the end.

## What we learn

1. The mesh matters. With 0.125 µm at the heat source, the transistor comes out 6 % to 11 % too cool. For HBT heat
   sources, use 0.03 µm or extrapolate from several mesh sizes. This is cheap: the largest model (Nx = 10, 0.031 µm,
   290,000 tetrahedra) solves in 16 s.
2. For large transistors (Nx = 8 and 10), the mean agrees with the PDK model within 3 %. The peak is 8 % to 10 %
   above it.
3. For a single emitter, the simulation is below the PDK model: 14 % with the mean, 5 % with the peak.
4. The reason is the slope. In the simulation, Rth falls as Nx^−0.84 (mean and peak alike); the PDK model assumes
   Nx^−0.9. The mean curve meets the PDK curve near Nx = 10, and they move apart towards small Nx.
5. Which temperature should we compare? In the SG13S paper check (`../SG13S_HBT_paper_check`), the mean matched the
   measured Rth of single SG13S emitters (1 % and 6 % below), while the peak was 4 % to 11 % above. If this holds
   here too, the mean is the right choice. Then the PDK model fits large transistors well, and is too high for a
   single emitter: by 16 %, or by about 10 % if our flow is as much below reality as in the SG13S check.

## Where the silicon value comes from

Most of the heat flows through the silicon substrate, so its thermal conductivity decides the result. Textbooks
give 130 to 156 W/m·K at room temperature. The stackup uses 83 W/m·K at 300 K, falling to 42 W/m·K at 220 °C. IHP
found this lower value by fitting simulations to measurements [1, 2]. The reason given is the doping of the
silicon.

The measured devices:

- HBTs in the older SG13S process, not SG13G2.
- Five emitters in a row: either one transistor with five emitter fingers (1.7 µm apart) or five single transistors
  (5.8 µm apart).
- Drawn emitter 0.12 µm wide and 0.48 µm or 0.84 µm long.
- Only one emitter was heated at a time. Each measured Rth therefore belongs to a single heated emitter.

With textbook silicon, their simulation gave about 30 % too low Rth. With 83 W/m·K, simulation and measurement
agreed within 5 %.

How does this compare with our transistor? The single heated emitter is closest to our Nx = 1:

![One heated emitter: measurements in SG13S, simulation and PDK model of the npn13G2](img/single_emitter_vs_papers.png)

Our emitter is a bit longer than the 0.84 µm SG13S emitter (0.9 µm) but narrower (0.07 µm drawn). A somewhat higher
Rth than the measured 9040 to 9170 K/W is therefore expected. The simulation gives 9778 K/W (mean) to 10840 K/W
(peak), 7 % to 20 % above that measurement. The PDK model gives 11352 K/W, about 25 % above.

This is only a hint, because the process and the emitter width differ. But it suggests that for a single emitter
the simulation is closer to measured values than the PDK model. A separate test case, `../SG13S_HBT_paper_check`,
models the measured SG13S devices directly. There our flow reproduces the measurements within 6 % with the mean
temperature.

Three limits of this calibration:

1. It covers single heated emitters only. No measurement checks the case where many emitters heat together, as in
   our Nx = 4 and 10.
2. The fit used a different heat source than our model: the real emitter size from SEM and TEM pictures, with a
   height from TCAD, in Keysight ADS. Our heat source is the PDK's heat rectangle of 0.17 × 1.0 µm, 40 nm thick.
   The fitted 83 W/m·K also absorbs whatever their model did differently from reality, so it does not carry over
   exactly to our model. The SG13S paper check shows that the difference is small: with our heat source and a
   converged mesh, we are within 6 % of the measurements.
3. The papers do not state the wafer thickness, the chip size or how the backside was cooled.

References:

1. F. Korndörfer, A. Datsuk, M. Kaynak, "Layout based electro-thermal simulation setup", IEEE SiRF 2018,
   pp. 68–70.
2. A. Datsuk, M. Kaynak, T. Krupkina, "Automation of electro-thermal simulations based on thermal conductivity
   optimization", EuroSimE 2018, DOI 10.1109/EuroSimE.2018.8369872.

## Open questions

- Which temperature does the PDK's Rth stand for, the mean or the peak? The SG13S check points to the mean, but it
  covers single heated emitters only. This decides whether large transistors agree with the PDK within 3 % (mean)
  or come out 8 % to 10 % above it (peak).
- The gds2palace stackup README reports 1748 K/W for Nx = 8 with a fine mesh. Our converged values are 1696 K/W
  (mean) and 1890 K/W (peak); 1748 K/W lies between them, 3 % above the mean. Its mesh, model size and the choice of
  mean or peak are not documented, so we cannot compare more closely.
- Measurements of SG13G2 npn13G2 transistors, with one emitter and with all emitters heated, would show which of
  the simulation and the PDK model is right, and whether the silicon value also holds for many emitters.

## How to repeat this

First set up the tools as described in `SETUP.md` in the repo root, and check with `python check_setup.py` there.
Then run these commands in this folder, with the venv active (`python` is its Python). On Linux, KLayout is
`klayout` instead of `klayout_app`.

The tools used here: gds2palace 0.13.2, setupEM 0.19 (setupThermal), klayout_em_export (headless thermal export),
gds2palace_mcp 0.11.1, Elmer 26.2, KLayout 0.30.12. The model files as they are now need setupEM 0.22.0 or newer
(see below); `build_models.py` and `check_setup.py` check that.

```bash
# 1. Make the transistor layouts from the PDK pcell (KLayout batch mode)
klayout_app -zz -nc -rx -r make_npn_cells.py

# 2. Thermal export and model scripts, for each mesh size (without --cellsize: 0.125 µm)
python build_models.py --nx 1 4 8 10
python build_models.py --nx 1 4 8 10 --cellsize 0.25
python build_models.py --nx 1 4 8 10 --cellsize 0.0625
python build_models.py --nx 1 4 8 10 --cellsize 0.03125

# 3. Mesh, solve and write <model>_temperatures.csv, for all models (or a single one: models/Nx4/npn13G2_Nx4_thermal)
#    (run_models.py is in the repo root, see the README there)
python ../../../run_models.py models/*/*

# 4. Figures for this README
python -m gds_viewer layout/npn13G2_Nx4.gds --screenshot img/layout_Nx4_raw.png --width 1400 --fill-alpha 0.3
python make_figures.py
```

Meshing and solving take a few seconds per model, up to 30 s for the finest mesh. The model names are
`npn13G2_Nx<N>_thermal` for 0.125 µm and `npn13G2_Nx<N>_thermal_mesh<size>` for the other mesh sizes. Each model has
its own folder `models/Nx<N>/<model>/`. Each `build_models.py` run writes the thermal export `layout/thermal_Nx<N>.gds`
and its copies in the model folders again; only their time stamps change.

Step 3 by hand, for one model, in its folder (this is what `run_models.py` does; `generate_model` of the gds2palace
MCP server can do the meshing instead):

```bash
cd models/Nx4/npn13G2_Nx4_thermal
python npn13G2_Nx4_thermal.py        # without a gmsh window: uncomment settings['no_gui'] = True in the script
cd elmer_model/npn13G2_Nx4_thermal_data && ElmerSolver && cd ../..
python -m setupEM.thermal_results npn13G2_Nx4_thermal.tsimcfg
```

All results (Rth in K/W, mean / peak; converged = extrapolated):

| Nx | 0.25 µm | 0.125 µm | 0.0625 µm | 0.031 µm | Converged | PDK |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 7740 / 8819 | 8711 / 9895 | 9252 / 10544 | 9519 / 10747 | 9778 / 10840 | 11352 |
| 4 | 2515 / 2874 | 2777 / 3169 | 2910 / 3321 | 2980 / 3371 | 3056 / 3394 | 3260 |
| 8 | 1431 / 1645 | 1561 / 1787 | 1631 / 1859 | 1664 / 1881 | 1696 / 1890 | 1747 |
| 10 | 1191 / 1364 | 1294 / 1473 | 1350 / 1536 | 1378 / 1557 | 1403 / 1568 | 1429 |

`make_figures.py` prints this table again.

What the files are:

| File | Content |
| --- | --- |
| `SG13G2_FEM_200um.xml` | the stackup, a copy from gds2palace (see below) |
| `make_npn_cells.py` | makes `layout/npn13G2_Nx<N>.gds` from the PDK pcell |
| `build_models.py` | thermal export of each layout, the settings of this test case, the model folders |
| `layout/thermal_Nx<N>.gds` | the exported layout: heat sources on layer 202, region outline on layer 201 |
| `layout/thermal_Nx<N>_thermalmap.json` | which heat source belongs to which device |
| `models/Nx<N>/<model>/` | one model: the files below and copies of `thermal_Nx<N>.gds` and its thermal map |
| `<model>.py` | model script, written by setupThermal's script writer |
| `<model>.tsimcfg` | the same model as a setupThermal file (opens in setupThermal) |
| `<model>_temperatures.csv` | mean and peak temperature of the heat source |
| `elmer_model/<model>_data/` | gmsh mesh `<model>.msh`, Elmer input `case.sif`, results (`thermal_results_t0001.vtu`, opens in ParaView) |
| `make_figures.py`, `img/` | the figures of this README |

Details of the setup that are not mentioned above:

- The thermal export comes from the klayout_em_export plug-in (command `export_thermal`). It puts the heat source on
  the stackup layer `HEAT_TRANSISTOR` and the emitter contacts on `EMITTER_CONTACT`.
- Stackup: `SG13G2_FEM_200um.xml`, with `total_thickness` set to 750 µm. It is a copy of the file in gds2palace
  (`XML_stackup/latest/IHP`, last changed in commit b29ab36 of 2026-12-01), kept here so that the test case always
  uses the stackup its results were made with. All models use this one file.
- The model files hold no absolute paths. Each model folder has its own copy of the layout and names it without a
  folder; the stackup is `../../../SG13G2_FEM_200um.xml`. setupThermal and `thermal_results` take these paths from the
  folder of the `.tsimcfg` from setupEM 0.22.0 on; older versions took them from the current directory and, when
  started elsewhere, used the stackup bundled with gds2palace instead. `sim_path` in the `.tsimcfg` is empty:
  setupThermal then uses the folder of the GDS file, i.e. the model folder.
- The model size comes from the export region (1 mm box); the margin is 0. The fixed temperature applies only under
  the outline polygon on layer 201. With the export's default region (the transistor's own outline), only a small
  patch under the transistor would be held at 298 K.
- Vias are merged at 2 µm with `fill_factor_correction`, as in the stackup README's npn13G2 check.
- Coarsest mesh size 100 µm; iterative solver; temperature-dependent thermal conductivity of silicon.
