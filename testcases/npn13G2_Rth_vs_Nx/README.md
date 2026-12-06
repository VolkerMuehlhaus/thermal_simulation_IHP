# npn13G2: thermal resistance for 1, 4 and 10 emitters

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

Why 1 mm wide? The heat spreads out sideways in the substrate. If the side walls are close to the transistor, they
block this spreading and the transistor gets too warm. At 500 µm distance this effect is below 1 % (estimate, not
simulated). The backside boundary covers the full 1 mm × 1 mm.

The mesh size at the heat sources is 0.125 µm. The heat rectangles are only 0.17 µm wide, so the mesh there must be
fine. A coarser mesh spreads the heat over a larger volume, and the transistor comes out too cool.

## The temperature

The top view shows the temperature rise in the silicon surface. Each emitter is a hot spot; between the emitters the
silicon is warmer than outside the transistor. All three plots use the same color scale.

![Temperature rise in the silicon surface for Nx = 1, 4, 10](img/temperature_top.png)

The vertical cut shows where the heat goes. Most of it flows down into the substrate. A part flows up through the
emitter contacts into the metal above the transistor, which also warms up.

![Vertical cut through the transistor with 4 emitters](img/temperature_section.png)

## The thermal resistance

From the temperature rise ΔT of the heat source and the power P we get Rth = ΔT / P. The temperature is not the same
everywhere in the heat source, so there are two choices for ΔT:

- the mean over the heat source volume
- the peak, at its hottest point

The figure shows both, together with the PDK model. Nx = 8 is added as an extra point.

![Thermal resistance vs. number of emitters](img/rth_vs_nx.png)

| Nx | Power | Rth (mean) | Rth (peak) | Rth (PDK) | Mean vs. PDK | Peak vs. PDK |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 mW | 8711 K/W | 9895 K/W | 11352 K/W | −23 % | −13 % |
| 4 | 4 mW | 2777 K/W | 3169 K/W | 3260 K/W | −15 % | −3 % |
| 8 | 8 mW | 1561 K/W | 1787 K/W | 1747 K/W | −11 % | +2 % |
| 10 | 10 mW | 1294 K/W | 1473 K/W | 1429 K/W | −9 % | +3 % |

How accurate are these numbers? We repeated Nx = 8 with half the mesh size (0.0625 µm). Rth rose by 4 % (mean
1631 K/W, peak 1859 K/W). So the values in the table are at least 4 % too low.

## What we learn

1. For 4 to 10 emitters, the simulation and the PDK model agree within a few percent if we use the peak
   temperature.
2. For a single emitter, the simulation gives a clearly lower Rth than the PDK model: 13 % lower with the peak, 23 %
   lower with the mean.
3. The reason is the slope. In the simulation, Rth falls as Nx^−0.83; the PDK model assumes Nx^−0.9. Both curves
   meet at large Nx and move apart towards small Nx.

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
Rth than the measured 9040 to 9170 K/W is therefore expected. The simulation gives 8711 to 9895 K/W, plus about 4 %
for a finer mesh. The PDK model gives 11352 K/W, about 25 % above the measured SG13S emitter of similar length.

This is only a hint, because the process and the emitter width differ. But it suggests that for a single emitter
the simulation is closer to measured values than the PDK model.

Three limits of this calibration:

1. It covers single heated emitters only. No measurement checks the case where many emitters heat together, as in
   our Nx = 4 and 10.
2. The fit used a different heat source than our model: the real emitter size from SEM and TEM pictures, with a
   height from TCAD, in Keysight ADS. Our heat source is the PDK's heat rectangle of 0.17 × 1.0 µm, 40 nm thick.
   The fitted 83 W/m·K also absorbs whatever their model did differently from reality, so it does not carry over
   exactly to our model.
3. The papers do not state the wafer thickness, the chip size or how the backside was cooled.

References:

1. F. Korndörfer, A. Datsuk, M. Kaynak, "Layout based electro-thermal simulation setup", IEEE SiRF 2018,
   pp. 68–70.
2. A. Datsuk, M. Kaynak, T. Krupkina, "Automation of electro-thermal simulations based on thermal conductivity
   optimization", EuroSimE 2018, DOI 10.1109/EuroSimE.2018.8369872.

## Open questions

- Which temperature does the PDK's Rth stand for, the mean or the peak? The PDK model was fitted to electrical
  measurements, so it describes some average junction temperature. This decides whether the simulation is a few
  percent above or about 10 % below the PDK for large transistors.
- Where do the results converge with a finer mesh? So far we know only that 0.0625 µm gives 4 % more than
  0.125 µm.
- The gds2palace stackup README reports 1748 K/W for Nx = 8 with a fine mesh. Our values at 0.0625 µm are 1631 K/W
  (mean) and 1859 K/W (peak). Its model size and the choice of mean or peak are not documented, so we cannot yet
  compare them directly.
- Measurements of SG13G2 npn13G2 transistors, with one emitter and with all emitters heated, would show which of
  the simulation and the PDK model is right, and whether the silicon value also holds for many emitters.

## How to repeat this

The tools: gds2palace 0.13.2, setupEM 0.19 (setupThermal), klayout_em_export (headless thermal export),
gds2palace_mcp 0.11.1, Elmer 26.2, KLayout. Python scripts run in `D:\venv\palace`.

```bash
# 1. Make the transistor layouts from the PDK pcell (KLayout batch mode)
IHP_PDK_ROOT='D:\github\IHP-Open-PDK' D:/KLayout/klayout_app.exe -zz -nc -rx -r make_npn_cells.py

# 2. Thermal export and model scripts (default Nx = 1 4 10; options --nx 8, --cellsize 0.0625)
D:/venv/palace/Scripts/python.exe build_models.py

# 3. Mesh one model (or use generate_model of the gds2palace MCP server)
#    without a gmsh window: uncomment settings['no_gui'] = True in the script
D:/venv/palace/Scripts/python.exe npn13G2_Nx4_thermal.py

# 4. Solve
cd elmer_model/npn13G2_Nx4_thermal_data && ElmerSolver && cd ../..

# 5. Temperature of the heat source, also written to npn13G2_Nx4_thermal_temperatures.csv
D:/venv/palace/Scripts/python.exe -m setupEM.thermal_results npn13G2_Nx4_thermal.tsimcfg

# 6. Figures for this README
D:/venv/palace/Scripts/python.exe -m gds_viewer npn13G2_Nx4.gds --screenshot img/layout_Nx4_raw.png --width 1400 --fill-alpha 0.3
D:/venv/palace/Scripts/python.exe make_figures.py
```

Meshing and solving take a few seconds per model.

What the files are:

| File | Content |
| --- | --- |
| `make_npn_cells.py` | makes `npn13G2_Nx<N>.gds` from the PDK pcell |
| `build_models.py` | thermal export of each layout, the settings of this test case, the model script |
| `thermal_Nx<N>.gds` | the exported layout: heat sources on layer 202, region outline on layer 201 |
| `thermal_Nx<N>_thermalmap.json` | which heat source belongs to which device |
| `npn13G2_Nx<N>_thermal.py` | model script, written by setupThermal's script writer |
| `npn13G2_Nx<N>_thermal.tsimcfg` | the same model as a setupThermal file (opens in setupThermal) |
| `npn13G2_Nx<N>_thermal_temperatures.csv` | mean and peak temperature of the heat source |
| `elmer_model/npn13G2_Nx<N>_thermal_data/` | mesh, Elmer input `case.sif`, results |
| `make_figures.py`, `img/` | the figures of this README |

Details of the setup that are not mentioned above:

- The thermal export comes from the klayout_em_export plug-in (command `export_thermal`). It puts the heat source on
  the stackup layer `HEAT_TRANSISTOR` and the emitter contacts on `EMITTER_CONTACT`.
- Stackup: `SG13G2_FEM_200um.xml` from gds2palace, with `total_thickness` set to 750 µm.
- The model size comes from the export region (1 mm box); the margin is 0. The fixed temperature applies only under
  the outline polygon on layer 201. With the export's default region (the transistor's own outline), only a small
  patch under the transistor would be held at 298 K.
- Vias are merged at 2 µm with `fill_factor_correction`, as in the stackup README's npn13G2 check.
- Coarsest mesh size 100 µm; iterative solver; temperature-dependent thermal conductivity of silicon.
