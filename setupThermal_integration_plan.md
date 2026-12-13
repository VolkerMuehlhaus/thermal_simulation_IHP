# Plan: device temperatures from coarse chip models, for gds2palace scripts, setupThermal and EMStudio

**Status on 2026-12-13: the plan is carried out.** This file is kept as the record of how the method came into
the tools; it is not open work.

- Work packages 0 to 6 are done and released (gds2palace 0.14.0, setupEM 0.23.0, KLayout EM Export 0.7.0,
  gds2openEMS 0.9.0, gds_prepare_for_EM 1.10.1, all on 10 December 2026; gds2palace and setupEM have newer
  versions since).
- Work package 8 (documentation): the gds2palace thermal guide now has its section "Coarse device models". Left:
  a short guide "device data for a new technology" (today only the file format in `thermal_model_files.md` and
  the recipe in `npn13G2_coarse_model`), and the EMStudio README with work package 7.
- Open by decision: work package 7 (EMStudio), only when asked. The route works without it.

The text below is the plan as written, not the current state. Two things to know when reading it:

- The mesh factor it quotes (0.956, 0.272) is the first fit. Since the refit with device blocks and via
  rectangles it is 0.953 − 0.267 · h / √(W·L), in gds2palace's device data and in this repo's `CLAUDE.md`.
- The "Done on" paragraphs name commits of the then branch `coarse-thermal`, which is merged and deleted.

Written 2026-12-08; rewritten the same day so that the method doesn't need
setupEM, revised the same day after a review against the code of all five repos (see "Decisions", 6 to 9), and the
open decisions settled the same day (10 to 15). The fine models for npn13G2L and npn13G2V of work package 1 are
done.

## Goal

A user exports a chip (or a large region) from KLayout, meshes it coarsely (2 µm at the transistors) and gets the
temperature of every transistor as if each had been meshed finely (0.03 µm). Today that works only through helper
functions in the study repo `thermal_simulation_IHP` (`testcase_tools.py`). This plan moves the method into the
tools, so that it works on three routes:

1. **A plain gds2palace model script**, run from the command line: one setting in the script, then one results
   command.
2. **setupThermal** (setupEM): the same setting in the GUI, the device table after the run.
3. **IHP EMStudio**: the same setting in the model script, the results command after the run.

The method and its device data therefore live in gds2palace, which all three routes already use. gds2palace also
builds the coarse model itself, so that no script writer has to. setupEM and EMStudio only offer the choice and
show the result. Users who do only EM simulation must not see any of it: no new stackup files or folders, no new
settings in EM models, nothing in the EM documentation.

Out of scope for now: several chips in one model, resistors and MOSFETs, transient runs.

## The method, as validated

Source: `thermal_simulation_IHP`, test cases under `testcases/transistor_meshsize/`: `npn13G2_coarse_model`
(README.md, DETAILS.md), `npn13G2_Rth_vs_T_and_P`, `npn13G2_mounting`. Read the project `CLAUDE.md` there first,
section "Results so far that affect new work". The code is in `testcase_tools.py` in that repo's root.

1. **Footprint instead of heat bars.** In the coarse model each transistor's heat bars are replaced by one
   rectangle: the pcell's `TRANS` shape (GDS 26/0), as a heat source on the stackup layer `Activ` (not
   `HEAT_TRANSISTOR`: that is 40 nm on STI oxide outside the drawn `Activ`). The transistor's power goes into it.
   Nothing else changes: the emitter windows (on `Cont` since 10 December 2026, before on `EMITTER_CONTACT`) and all other shapes of the transistor stay, as
   in the validated models.
2. **Correction per transistor.** The device's temperature rise is the footprint's mean rise plus `P · R_corr`:

   ```text
   R_corr = Rth_device − R_halfspace(W, L) · (0.956 − 0.272 · h / √(W·L))
   ```

   - `W`, `L`: footprint size in µm. `h`: mesh size at the footprint in µm (`refined_cellsize`, or the
     `refined_cellsize_override` of that source).
   - `R_halfspace`: mean-temperature spreading resistance of a uniformly heated rectangle on a half-space, k = 83
     W/(m K) (`testcase_tools.halfspace_rth`, exact formula).
   - `Rth_device`: the transistor alone, fine model, 0.01 mW per emitter, 298 K backside. One value for the mean
     and one for the peak temperature. npn13G2: 9594 · Nx^−0.846 K/W (mean), 10593 · Nx^−0.842 K/W (peak), Nx = 1–10.
3. **Real power and warm chip.** The coarse model is solved at the real power and backside temperature with the
   silicon's k(T). `P · R_corr` (a 298 K, small-power value) is then scaled with a Kirchhoff transform from the
   footprint's temperature, with k(T)^0.89 instead of k(T) (`testcase_tools.device_rise`, `kirchhoff_rise`,
   `SILICON_SHARE`). A fixed `R_corr` is 14–30 % too low at 85–125 °C, on the unsafe side.

The code is about 120 lines (`_rect_pair_integral`, `halfspace_rth`, `footprint_rth`, `r_corr`, `device_rise`,
`kirchhoff_rise`, `stackup_table`, `table_value`) and needs only `math`, `numpy` and `xml.etree`.

Results of the test cases. They go into the guides as results of these named cases, with a link to the study, not
as the accuracy of the tool, and not into any tool message (decision 9):

| Case | Error of the device temperature |
| --- | --- |
| Heated npn13G2, npn13G2L, npn13G2V, single or in rows | within 0.8 % |
| Up to 125 °C backside and 3 mW per emitter | within 1 % (mean), 3 % (peak) |
| Metal wired onto the transistor (real PA layout) | 5–7 % too hot (safe side) |
| Thinned die (20 µm), die attach 1–50 W/(m K) | `R_corr` unchanged within 0.2 % |
| Unheated transistor next to a heated one | 1–10 % (mean); the peak is not usable |
| h = 5 µm | not supported: use h ≤ 2 µm |

The constants are fitted to gds2palace meshes and to the IHP SG13G2 stackup whose silicon follows the table
`Si_vs_T_IHP` (83 W/(m K) at 300 K). They don't transfer to another stackup or mesher without a new fit.

Fit conditions (they go into the device data file): gds2palace 0.13.2 with commit ec40eca, the mesh growth around
heat sources `THERMAL_MESH_GROWTH = 0.3`, `merge_polygon_size` 2 with `fill_factor_correction`, `meshsize_max` 100, stackup variable
`total_thickness` 750 µm, region 1 mm. A later change to gds2palace's meshing around heat sources shifts the mesh factor without any
error, so it needs the guard of work package 4.

## Technology dependence

Everything validated so far is for IHP SG13G2 with one stackup. Other technologies will follow and need their own
values. So the tools must hold no SG13G2 number or layer name in code: the method's code is generic, and all that
follows comes from a data set per technology.

| Item | SG13G2 value | Generic or per technology |
| --- | --- | --- |
| Half-space formula, Kirchhoff transform, `R_corr` = `Rth_device` − footprint term | | generic (code) |
| Footprint shape of a device | `TRANS` 26/0 rectangle; fallback bars' box grown to ≥ 5 µm | per technology (klayout_em_export `tech/<name>.py`), written into the thermal map |
| Stackup layer of a footprint | `Activ` | per technology (klayout_em_export tech module), written into the thermal map |
| Stackup layer of the detailed heat shapes | `HEAT_TRANSISTOR` | per technology (exists: `heat_targets` in the klayout_em_export tech module) |
| Which devices have a coarse model | npn13G2, npn13G2L, npn13G2V | per technology (device data) |
| `Rth_device` per device type and size, mean and peak | 9594 · Nx^−0.846, 10593 · Nx^−0.842 (npn13G2) | per technology (device data), fitted on one stackup |
| Substrate conductivity at the reference and its k(T) table | 83 W/(m K), `Si_vs_T_IHP` | read from the model's stackup for the Kirchhoff transform; the device data names the table it was fitted with |
| Share of the substrate's k(T) in `R_corr` | 0.89 | per technology (device data), may differ per device type |
| Reference conditions of the data | 298 K, 0.01 mW per emitter | per data set |
| Mesh factor (0.956, 0.272), largest `h` | fitted to gds2palace meshes, h ≤ 2 µm | per data set: depends on the mesher and on what lies above the footprint; refit and check for each technology |

Rules that follow:

- The device data file is chosen by the technology alone: the thermal map's `technology`, which klayout_em_export
  takes from the layout's devices or its KLayout technology (`ihp_sg13` covers SG13G2 and SG13CMOS5L), so the file
  is `ihp_sg13.json`. The pcell name chooses the device type inside it. With no data file for the technology, or no
  entry for a device, the tools offer only detailed models for it and say why. They never fall back to SG13G2
  values.
- The model's stackup is not checked against the data. Stackup files carry no technology name, and the values
  hold for any thickness of the substrate and any mounting below it (`npn13G2_mounting`: `R_corr` within 0.2 %).
  The data file names the stackup it was fitted to; the thermal guide says that the values hold only for that
  stackup's silicon, EPI and footprint layer, and that changing those is the user's responsibility. The Kirchhoff
  transform reads k(T) from the model's own stackup, as it does today.
- Technologies without footprints or device data work as today, with detailed models only: SG13CMOS5L (no HBTs;
  MOSFETs would need their own data), stackups without devices (`IntM4TM2`, PCB), other fabs until they have a
  klayout_em_export technology module and a data file made with the recipe below.
- The device data file also records how its values were made (which fine models, which fits), so that the same
  recipe can be run for a new technology. The recipe for SG13G2 is the test cases named above: one fine model per
  device type and size (`Rth_device`), a set of footprints at several `h` (mesh factor), a sweep of power and
  backside temperature (share). Whether the half-space form of the footprint term holds must be checked again where
  the substrate differs (e.g. SOI, a thin or layered substrate): it is validated for bulk silicon only.
- Each device entry of the data file names the correction model it uses (`halfspace_footprint` today). A later
  device class with other physics (resistors: the heat is in the oxide) then adds a model, not a new file format.
- No SG13G2 device or layer names in generic code of any tool (gds2palace, setupEM, EMStudio, klayout_em_export),
  only in klayout_em_export's `tech/ihp_sg13.py` and in the device data file.

## Who does what

The pipeline splits into parts that live in different places:

| Part | Where | Used by |
| --- | --- | --- |
| Footprint rectangle of each device | klayout_em_export (tech module), key `footprint` in the device's entry of the thermal map | all routes |
| Coarse model: footprints instead of heat shapes | gds2palace, when the model is built, from the setting `device_heat_sources` and the thermal map | all routes |
| Device identity, method and mesh size per heat source | gds2palace: `thermal_sources.json` in the run folder, written when the model is built | all routes |
| Temperature per heat source after the solve | gds2palace: written by every thermal run | all routes |
| `R_corr` and Kirchhoff transform per device, device data | gds2palace, hidden thermal layer | all routes |
| Results command and CSV | gds2palace (`python -m gds2palace.util_thermal_devices <run folder>`) | command line; setupEM and EMStudio call it |
| The setting, the device table | setupThermal (combo box, table), EMStudio (settings grid, log) | GUIs |

What goes into the GDS and what into the thermal map (decision 7): the GDS holds what is physically there and what
a person places or has to see (stackup layers, the detailed heat shapes, hand-drawn markers and boundaries). The
map holds what belongs to a device and follows from a rule (identity, parameters, the footprint rectangle).
gds2palace builds such derived shapes itself. Model scripts get no shape lines: setupEM writes the script from its
GUI state and EMStudio patches it by regex, so shape lines would have no home in either GUI.

Keeping it out of sight of EM users:

- The device data lives inside the gds2palace package (`workflow/gds2palace/thermal_data/ihp_sg13.json`, so that
  a wheel and a checkout find it the same way), not in `XML_stackup/` and not next to the stackups: the stackup
  choice looks as it does today.
- The module (`workflow/gds2palace/util_thermal_devices.py`, not re-exported by the package, like
  `util_thermal_map`) is documented only in the thermal guide
  (`more_examples/thermal_simulation_using_Elmer/Elmer_Thermal_Workflow.md`), not in the EM user guide or AGENTS.md's
  EM sections.
- The setting `device_heat_sources` is read only by `create_elmer_thermal`. Only thermal runs write the new files,
  into their own run folder. EM models get no new settings.

## Choosing between detailed and coarse models

The user chooses when the model is set up, not at export time, so that one export serves both and a model can be
switched without going back to KLayout.

- **One setting, in gds2palace:** `settings['device_heat_sources'] = 'detailed'` (default, today's behaviour) or
  `'coarse'` (footprints, with correction).
- **The heat source rows don't change with the mode.** The thermal table (setupThermal, EMStudio) and the
  `add_heatsource` lines of a script always name the devices' own marker layers with their powers, as the export
  writes them. So everything that joins by the device's layer keeps working in both modes: Load powers
  (`util_thermal_map.apply_to_tsimcfg`), the re-export in KLayout (it carries the powers by `sources[].layer`), the
  "(missing in layout)" hints, the device table.
- **What gds2palace does with `coarse`:** for each heat source whose layer has a `footprint` in the thermal map,
  it replaces the polygons of that layer by the footprint rectangle and takes the target layer from the footprint
  (`Activ` for SG13G2), before it builds the source boxes (`add_thermal_sources` uses the bounding box of each
  polygon, so the model is the same as the validated ones; work package 0 proves it). The body keeps its name
  `source_<layer>`. All other shapes stay, the emitter windows included.
- **Checks when the model is built**, as errors: the thermal map is missing (the message names the path); a
  device's heat shapes in the GDS don't lie inside its footprint (stale or wrong map; the test `trans_footprints`
  uses in the study); two footprints overlap or touch (never validated). Reported, not errors: devices without a
  footprint, or with a footprint cut by the region box, stay detailed.
- **Finding the map** (decision 13): `<gds stem>_thermalmap.json` next to the GDS, the convention setupEM already
  uses in three places. `read_gds` stores the file name and its `mirror`, `offset_x`, `offset_y` on the polygon
  object it returns, which reaches `create_elmer_thermal` through `settings['allpolygons']`; so no route needs a
  new line. `settings['thermal_map']` overrides the path. The stored transform is kept for the later "several
  chips" step (decision 7); for now a map with a GDS read with an offset or mirror is refused with a message.
- **setupThermal:** a combo box "Device heat sources", stored like any other setting (setupEM writes every saved
  value into the script as `settings[...]`, which is the mechanism here). `coarse` is offered only when the
  thermal map has footprints and a device data file exists for its technology. Older `.tsimcfg` files without it
  are `detailed`.
- **EMStudio:** its settings grid shows every setting found in the script, so the line works without any EMStudio
  change; a line in `keywords/elmer_thermal.csv` adds the tooltip and the "Add setting" entry (work package 7).
- **A hand-written script:** the one line.
- **Per device** as a later step: a second setting that lists devices kept detailed in a coarse model (the device
  under study fine, the rest of the chip coarse). The swap is per source, so nothing else changes. The study has
  this only with unheated detailed resistors next to a footprint (the PA models); a heated detailed device next to
  a heated footprint must be validated before it is offered.
- **Default** (decision 10): `detailed`, also for new models. No automatic switch and no hint by region size.
- **Guidance next to the choice** (no study figures in GUI text): detailed needs a fine mesh at the heat shapes,
  whose size the user checks by a convergence run, and suits single devices and cells; coarse needs `h` ≤ 2 µm at
  the footprints (the range of the fitted data) and suits chips. Propose 2 µm for coarse. No warning with a mesh
  size limit for detailed sources: the study measured such a limit for npn13G2 only, so a number in the tool would
  be a guess (decision 10). The results record the choice per device in the CSV (`method`).

## What exists in the tools today

Code survey of 2026-12-08, before the work packages (versions of that day; released since: see the status at the
top). Repos on this machine:

| Repo | Path | Relevant code |
| --- | --- | --- |
| klayout_em_export 0.6.1 | `D:\github-claude\klayout_em_export` | `python/klayout_em_export/thermal.py` (`heat_sources`, `export_thermal`, `write_tsimcfg`, thermal map `MAP_FORMAT = 1`), `tech/ihp_sg13.py` (`heat_area`, `heat_targets`, `emitter_contacts`), `tools/em_cli.py` (`export_thermal`) |
| gds2palace 0.13.3 | `D:\github-claude\gds2palace_ihp_sg13g2` | `workflow/gds2palace/util_thermal_map.py`, `util_elmer.py` (`write_elmer_thermal_file`), `util_simulation_setup.py` (`create_elmer_thermal`, `add_thermal_sources`), `scripts/thermal_summary.py` |
| setupEM 0.22.1 | `D:\github-claude\setupEM` | `src/setupEM/thermal_results.py` (`source_temperatures`, `device_temperatures`, CSV), `setupThermal.py` (GUI), `script_writer.py` |
| EMStudio | `D:\github\EMStudio` (IHP-GmbH; `main` = GitHub 0e78504) | `src/elmerThermalUi.cpp`, `scripts/elmer_thermal_model.py`, `keywords/elmer_thermal.csv`, `src/runPalace.cpp`, `scripts/field_io.py` |
| thermal_simulation_IHP | `D:\github\thermal_simulation_IHP` | `testcase_tools.py`: `trans_footprints`, `halfspace_rth`, `footprint_rth`, `r_corr`, `rth_npn13G2`, `kirchhoff_rise`, `device_rise`, `stackup_table` |

- **Dependencies:** setupEM, EMStudio and gds2palace_mcp use gds2palace; gds2palace uses none of them.
  klayout_em_export uses neither (it starts setupThermal as a program). setupEM installs only with its whole GUI
  stack (PySide6, pyvista, ...), so code in setupEM can't be the base for the other routes.
- **klayout_em_export** writes one marker layer per device (202, 203, …; no upper limit, stackup numbers skipped)
  with the PDK's heat shapes, a `.tsimcfg` (`application: setupThermal`, `data_format 1.0`) and
  `<name>_thermalmap.json` (`format 1`, top-level `technology`; per source `layer`, `device`, `pcell`, `params`,
  `bbox_um`, `area_um2`, `heat_area_from`, `target_layer`, `cut_by_region`, `instance`, `lvs_name`, ...). `params`
  are strings with units and differ between pcells and static cells (`'0.9u'`, `'0.90u'`). The export drops layer
  26/0. Nothing uses `TRANS` today. The emitter windows go onto the stackup layer `Cont` (before 10 December 2026: `EMITTER_CONTACT`, 322), not onto
  a marker layer. `tests/test_thermal.py` fixes the source layers (line 90) and refuses any other layer in 201..299
  (line 101); `panel.py` repeats the export's layer count.
- **gds2palace** already reads the sidecars: `util_thermal_map.py` (standard library only) reads the thermal map
  (refuses a newer `format`, ignores unknown keys), matches a power list to devices and writes the powers into a
  `.tsimcfg` (`python -m gds2palace.util_thermal_map`). A thermal model names its Elmer bodies `source_<layer>`
  (one body per source layer) and `constanttemp_<layer>`; `write_elmer_thermal_file` writes `thermal_results.dat`
  (min/max temperature, SaveScalars), `thermal_heatflow.dat` (heat flow per boundary) and `thermal_results*.vtu`.
  `thermal_summary` prints min/max, input power and heat flow per boundary; nothing per heat source.
  - The model script reads the GDS itself; `create_elmer_thermal` gets the polygons, not the file name. Shapes can
    be added by code (`all_polygons_list.add_rectangle`, `add_polygon`; used in tests only).
  - A thermal run folder holds no record of the GDS, the stackup, the map or the powers (the EM path has
    `port_information.json`).
  - An Elmer model stops at 999 volume groups, heat sources and stackup layers together.
  - `scripts/` is not a package: `gds2palace.scripts.*` exists only in an installed wheel (a hand-kept list in
    `pyproject.toml`), not in a checkout, and `thermal_summary.py` is standard library only on purpose.
  - AGENTS.md and CHANGES tell users to put heat sources on `HEAT_TRANSISTOR`, not on `Activ`.
- **setupEM**: `thermal_results.py` is Qt-free. `source_temperatures` gives the volume-weighted mean and the
  hottest node of each `source_*` body from `mesh/mesh.names` and the VTU (meshio); `device_temperatures` joins
  them with the map and the `.tsimcfg` powers; `python -m setupEM.thermal_results <model>.tsimcfg` writes
  `<model>_temperatures.csv` (columns `instance, device, pcell, layer, power_W, T_mean_K, T_max_K, dT_mean_K,
  dT_max_K`). The study repo reads these columns; they must keep their meaning. `script_writer.thermal_script_text`
  is Qt-free but has no command line; it writes every saved value into the script as `settings[...]`.
  `read_thermal_map` and the heat-flow reader exist in both setupEM and gds2palace, and the two map readers differ
  (gds2palace raises and refuses a newer format; setupEM returns `None` for any problem).
  - `source_temperatures` reads the single newest `thermal_results*.vtu`. With MPI Elmer writes one per partition,
    so from the code the device table then covers one partition only. Not run yet: check it in work package 0.
  - A `.tsimcfg` loses unknown keys inside a `thermal[]` row on every save, and `data_format` is never checked.
- **EMStudio** runs gds2palace Elmer thermal models from a script template (`scripts/elmer_thermal_model.py`) and a
  thermal objects table (type, power or temperature, source layer, target layer; `src/elmerThermalUi.cpp`). When
  the table is written back into the script (on load and on every Save and Run), each `heatsource` keeps only
  `power`, `source_layernum` and `target_layername`: device information must not live in extra arguments of these
  calls. Its settings grid shows every setting found in the script; a keyword needs one line in a CSV file
  (`heat_flux_output` was added that way, commit 77b6999). It reads no `.tsimcfg` or thermal map (it writes
  `.simcfg` for its own EM export; a `.simcfg` import, PR #53, was closed unmerged after the maintainer disliked
  it). Thermal results are field views of the VTU only; there is no table or CSV view, and the Results page is
  hidden for thermal. Its thermal keywords lack `refined_cellsize_override`, `stacked_edge_refinement` and
  `mesh_random_seed`. Its thermal template reads `purposelist=[0]`, the export writes purposes 0 and 20. One
  maintainer pushes to `main` daily; there are no releases.
- No document describes the sidecar formats (`.tsimcfg`, `_thermalmap.json`) for all their readers.

## Work packages

Do them in this order. Each ends with tests and can be merged on its own.

### 0. Checks before coding, and the sidecar specification

Three checks, about half a day. They decide the design; if one fails, come back to the user.

1. **Footprint from coordinates.** Build npn13G2 Nx = 4 at h = 2 µm from the detailed export, with the `TRANS`
   rectangle put in by code in place of the heat shapes. It must give the footprint temperature of the study's
   `trans` model.
2. **Temperature per body from Elmer.** SaveScalars per `source_*` body, volume-weighted mean and maximum, with 1
   and 4 MPI processes, against setupEM's `source_temperatures`. The same runs show whether setupEM's VTU reader
   misses partitions with MPI. If it does, tell the user: that is a bug in released setupEM.
   Result for the VTU part (2026-12-08, npn13G2V 5 µm Nx = 8, h = 0.031 µm, 150k nodes): it does. With MPI,
   `source_temperatures` reads the newest partition file only (mean rise +4.3 % with 4 ranks, −8.3 % with 8). Read
   the pieces listed in the run's `.pvtu` (an index without data) instead: then all rank counts match serial within
   0.03 %.
   Result for SaveScalars (2026-12-08, `row6_all_trans_h2`, six sources): Elmer can. One mask per `source_*` body,
   `body int mean` and `body max`, `Parallel Reduce`: serial equal to setupEM's `source_temperatures` (0.0000 %),
   4 ranks equal to the merged partitions; serial against 4 ranks 0.005 % (the parallel solve). `body int mean`
   reduces integral and volume before dividing (Elmer source, SaveScalars.F90). With MPI the max columns' names end
   in `: mpi_max`. So decision 2 takes the Elmer way: `thermal_sources.dat`, no VTU reader, no meshio.
   Result of check 1 (2026-12-08): passed. The detailed export of npn13G2 Nx = 4 with the heat bars replaced in code
   after `read_gds` by the `TRANS` rectangle (`allpolygons.polygons` filtered, `add_rectangle`) gives a mesh byte
   for byte identical to the study's `trans` model at h = 2 µm, and the same temperatures to all digits.
   Result of check 3 (2026-12-08): passed. EMStudio `main` 0e78504 built on hpz2 (Qt 5), a local test in
   `tst_elmer` (not for the repo): the setupThermal-written script with `settings['device_heat_sources'] = 'coarse'`
   through load, Save, a grid change, a thermal row added and removed, the setting changed in the grid and back,
   and reload. The line stays, once, and the grid shows it as a text property. Run saves the same way first and then
   runs the file; the saved script meshes and solves. Two older tests of the suite fail there because no Palace is
   configured (`fdump_neverWrittenAsBoolAfterToolSwitch`, `toolSwitch_warnsOnlyForUserChoiceWithOpenModel`).
   Specification and fixture: gds2palace branch `thermal-sidecar-spec` (worktree `D:\github-claude\gds2palace_spec`,
   from upstream main fad8e20): `more_examples/thermal_simulation_using_Elmer/thermal_model_files.md` (its own file
   next to the thermal guide, because most of it describes files that don't exist yet) and
   `tests/data/thermalmap_footprints.json`. The klayout_em_export copy and the sibling-copy entry come with work
   package 3, when the export can write the footprint.
3. **EMStudio.** A thermal script with `settings['device_heat_sources'] = 'coarse'` through load, Save and Run in
   the unmodified EMStudio: the line must survive.

Then the specification, before any code, as a section of the gds2palace thermal guide:

- `.tsimcfg`, `_thermalmap.json` (with `footprint`), `thermal_sources.json`, `thermal_sources.dat`, the device
  data file, the CSV. For each: who writes it, who reads it, its `format` number.
- One rule for all: readers ignore unknown keys; a writer raises `format` only when an old reader would compute
  something wrong.
- One example thermal map with footprints as a test fixture in klayout_em_export (the export must produce it) and
  the same file in gds2palace (the reader and the coarse model must accept it), kept identical by the existing
  `tests/test_sibling_copies.py`.

### 1. gds2palace: the method and the device data

No dependency on the other packages.

- **`workflow/gds2palace/util_thermal_devices.py`**: port from `testcase_tools.py` without changing the numerics:
  `_rect_pair_integral`, `halfspace_rth`, `footprint_rth`, `r_corr`, `stackup_table`, `table_value`,
  `kirchhoff_rise`, `device_rise`. Generic: no technology value in code. Not re-exported by the package.
- **Device data** `workflow/gds2palace/thermal_data/<technology>.json` (package data, not in `XML_stackup/`;
  add it to `pyproject.toml` and `tests/test_package_data.py`), found by the thermal map's `technology` (no check
  of the model's stackup). It has a `format` number, every item of the table in "Technology dependence", the fit
  conditions, and for each pcell: the correction model (`halfspace_footprint`), the `Rth_device` rule (mean and
  peak), its range of validity, the silicon share, the reference conditions (298 K, 0.01 mW per emitter), the mesh
  factor (0.956, 0.272), k = 83 and the silicon table's name. Give the source of every value (test case and commit
  of `thermal_simulation_IHP`). One rule type: `power_law` in Nx, with one (a, p) per device, or one per emitter
  length for devices with a length parameter (interpolated in the length).
  - npn13G2: the power law above, Nx = 1–10.
  - npn13G2L and npn13G2V (decision 11): fine models exist only for a few sizes
    (`testcases/npn_vs_PDK/npn13G2L_V_vs_PDK`: npn13G2L 2.5 µm Nx = 1, 2, 4 and 1.0 µm Nx = 1; npn13G2V 5 µm
    Nx = 1, 2, 4, 8 and 1.0, 2.5 µm Nx = 1). Done on 2026-12-08: `testcases/npn_vs_PDK/npn13G2L_V_Rth_grid` has
    fine models of the whole pcell range (layout rules 6.1.1: npn13G2L 1.0–2.5 µm, Nx 1–4; npn13G2V 1.0–5.0 µm,
    Nx 1–8; lengths in 0.5 µm steps; 88 cells). Enter them as a power law in Nx per emitter length, as for
    npn13G2 (`power_laws.csv` of that test case: a and p, mean and peak; the cells within 0.6 % mean, 1.6 % peak),
    interpolated between grid lengths with log(a) and p linear over log(length) (left-out test across 1 µm: within
    0.9 % mean, 1.6 % peak). The rule type is then `power_law` with a length table of (a, p); no `table` of cells.
    Outside the PDK range: no correction (decision 11). Do not use the PDK's Rth formula for npn13G2V (37 % below to
    57 % above simulation).
  - Device parameters come from the map as strings with units: parse them in one place
    (`util_thermal_map.parse_power` already reads `0.9u`).
- Tests (no Elmer run): the study repo commits `<model>_temperatures.csv` for every model. Take the footprint
  temperatures of a few coarse models as fixtures (npn13G2 Nx = 1, 4, 10 at h = 1 and 2 µm; one heated case from
  `npn13G2_Rth_vs_T_and_P` at 125 °C) and check the device temperature against the fine models' converged values.
  Expected: within 0.8 % at 298 K, 1 % (mean) and 3 % (peak) heated.

### 2. Study repo uses the ported functions

The proof of the port, so it comes right after it.

- `thermal_simulation_IHP/testcase_tools.py` imports the ported functions from `gds2palace.util_thermal_devices`
  and keeps thin wrappers under the old names; raise the gds2palace minimum there, in `check_setup.py` and
  `SETUP.md`.
- `make_figures.py` of `npn13G2_coarse_model` must print the same results table as before.
- Add a model with many heated footprints (a few tens of npn13G2 from the open PDK) to `npn13G2_coarse_model`:
  the largest validated model has 6 heated transistors, and the chip is the goal.

Done on 2026-12-08. `testcase_tools` calls `gds2palace.util_thermal_devices` (branch `coarse-thermal`, rebased on
main after PR #135); `check_setup.py` and `SETUP.md` ask for a gds2palace with that module. The four `make_figures.py`
that use the formulas (`npn13G2_coarse_model`, `npn13G2_Rth_vs_T_and_P`, `npn13G2_mounting`, `npn13G2L_V_vs_PDK`)
print the same as before, line for line, and write the same CSVs. New part `array` of `npn13G2_coarse_model`: 30
npn13G2 (Nx = 1 to 10 mixed, 26 x 10 um pitch), fine (360k nodes) and `TRANS` at h = 1 and 2 um. Same power per
emitter: within 0.5 % (mean) and 0.7 % (peak). Mixed powers (0.25 to 2 times): mean within 0.5 %; the peak of a
transistor with much less power than its neighbours comes out too low, down to -3.6 % at a quarter (new limit below).

### 3. klayout_em_export: the footprint in the thermal map

- No new layers and no mode switch in KLayout. The exported GDS and `.tsimcfg` stay as they are.
- Technology interface, optional per technology module: `footprint_area(layout, device)` returning (Region, how)
  or nothing, and `FOOTPRINT_TARGET`. For `tech/ihp_sg13.py`: the device's `TRANS` (26/0) rectangle on `Activ`;
  fallback without `TRANS`: the heat shapes' bounding box grown to at least 5 µm in x and y. A technology without
  the function exports as today.
- Thermal map: each entry of `sources` gets an optional key
  `"footprint": {"rect_um": [x1, y1, x2, y2], "target_layer": "Activ", "from": "shape" | "bbox"}`, and
  `"cut_by_region": true` inside it when the region box cut the footprint. `MAP_FORMAT` stays 1 (both readers
  ignore unknown keys). Update `MAP_NOTE`.
- The export result (`em_cli.py` `export_thermal`, and the report in the panel) lists: devices with and without a
  footprint, footprints from the fallback, footprints that overlap or touch, footprints cut by the region, and the
  number of heat sources (gds2palace's limit is 999 volume groups per model).
- Tests: `tests/test_thermal.py`, `tests/test_cli.py`. The footprint of an exported `npn13G2` Nx = 4 must give the
  same rectangle as `testcase_tools.trans_footprints` in the study repo. The generic technology (`tech/generic.py`)
  must export unchanged. The shared fixture of work package 0.

Done on 2026-12-08, branch `coarse-thermal` of klayout_em_export (from upstream main ae8b3f5). The technology
function is `footprint_area(layout, device, heat)` (the heat area is passed for the fallback), with `TRANS_LAYER`,
`FOOTPRINT_PCELLS` (the three npn), `FOOTPRINT_TARGET` and `FOOTPRINT_MINIMUM` in `tech/ihp_sg13.py`. The result's
`footprints` (`thermal.footprint_summary`): with, without, from_bbox, cut, touching; the panel and the export dialog
show it in the heat sources' tooltip only (detailed stays the default). New test `tests/test_thermal_footprint.py`:
the exported map of an npn13G2 Nx = 4 equals the shared fixture (now with the new `MAP_NOTE`, the same file in
gds2palace's `tests/data`, registered in its `tests/test_sibling_copies.py`), GDS and `.tsimcfg` unchanged, npn13G2L
and V, resistor without, fallback, cut, touching, generic. The CLI export of the study's npn13G2V 5 um Nx = 8,
npn13G2L 2.5 um Nx = 4 and array30 gives the same 32 rectangles as `testcase_tools.trans_footprints`. All batch
tests: 45 ok, 1 failed (the old `test_density` case), 1 skipped. No limit warning at 999 heat sources: the count is
in the result, and the limit is gds2palace's (work package 4).

### 4. gds2palace: coarse models, run-folder files and the results command

Hidden thermal layer: nothing changes for EM models.

- **The setting `device_heat_sources`** and the swap, as described in "Choosing between detailed and coarse
  models", with its checks. The map reader is `util_thermal_map.read_thermal_map` (give it UTF-8).
- **`thermal_sources.json` in the run folder**, written when the model is built, with a `format` number: the
  stackup file, the thermal map used (if any), the lowest boundary temperature, and per heat source the body name,
  source layer, target layer, power, method (`detailed` or `coarse`), footprint W and L, the mesh size used there
  (`refined_cellsize` or its `refined_cellsize_override`), and from the map `instance`, `device`, `pcell`,
  `params`, `technology` and where the footprint came from. Post-processing then needs nothing but the run folder,
  and no GUI has to pass anything on. Keyed by device and instance, the layer is one more field: this keeps the
  door open for a later step away from one layer per device.
- **Temperature per heat source in every thermal run**, by the way work package 0 found: `write_elmer_thermal_file`
  adds SaveScalars per `source_*` body and every run writes `thermal_sources.dat` (+ `.names`); or, if Elmer can't,
  setupEM's `source_temperatures` (VTU via meshio) moves into gds2palace, reads all partitions, and meshio becomes
  an optional install for thermal users. Either way the result must equal setupEM's `source_temperatures` on the
  committed models. (This is only about the numbers for the device table; the 3D display keeps reading the VTU.)
- **Results command**: `python -m gds2palace.util_thermal_devices <run folder> [--csv <path>]`, and the same as a
  function that returns the rows (setupEM calls it; later the way back to the circuit simulator does). It writes
  `<model>_temperatures.csv` into the run folder unless a path is given: setupEM's columns (same meaning), and for
  a coarse device `T_device_mean_K`, `T_device_max_K`, `dT_device_mean_K`, `dT_device_max_K`,
  `R_corr_mean_K_per_W`, `R_corr_max_K_per_W`. Two more columns for all rows: `method` (`detailed` or `coarse`) and
  `note` (empty, or the reason why a value is missing or uncertain, without commas: `no device data`, `outside the
  data range`, `unheated`, `footprint from bounding box`, `detailed source in a coarse model`). A coarse device
  without data keeps its footprint temperature in `T_mean_K`/`T_max_K` (the body's temperature, as for every row)
  and leaves all `T_device_*`, `dT_device_*` and `R_corr_*` columns empty: an uncorrected footprint temperature is
  too cool and must never appear as a device temperature (decision 11). The peak columns of an unheated device stay
  empty. The substrate table is read from the model's stackup. A hand-made model
  without a KLayout export uses a hand-written thermal map; there is no second device list format.
- **Messages** in the output and as CSV comment lines, not as errors, and without figures the tool didn't compute
  for this model (decision 9): `h` > 2 µm at a footprint; footprint from the fallback; device without data or
  outside the range of its data; detailed sources in a coarse model (their temperature depends on the mesh); and
  always one line that metal connected to a transistor is not part of the correction and that the result is then
  on the hot side, with a pointer to the thermal guide (decision 12).
- **Finding the map** as in decision 13: `read_gds` stores the file name and transform on the returned object
  (a few attribute assignments, nothing else changes). It is one of the shared functions of the two GDS readers:
  add the same lines to the openEMS copy and run `tests/test_sibling_copies.py`.
- **Guard for the mesh factor**: one test with the marker `elmer` (it exists): the Nx = 4 footprint model at
  h = 2 µm against its stored device temperature. Run it before a release that touched the meshing around heat
  sources. A comment at `THERMAL_MESH_GROWTH` and a line in AGENTS.md name the refit (`build_models.py --part
  calibration`, `run_models.py`, `make_figures.py` in the study repo).
- **One reader each**: `read_thermal_map` and the heat-flow reader in gds2palace; setupEM uses them.
- Tests: the swap on the shared fixture (boxes, target, body names, each check); `thermal_sources.json`; the
  results command on a stored run folder; with Elmer, the per-source temperatures of one small thermal model
  against setupEM's `source_temperatures`.

Done on 2026-12-08, commit 2e96101 on branch `coarse-thermal` of gds2palace (2397ecb in gds2openEMS; the `read_gds` lines also in
gds2openEMS, new branch `coarse-thermal` from upstream main, both its copies). `util_thermal_devices.plan_sources`
does the swap and its checks (no map, mirror/offset/layer offset, map of another cell, shapes outside the footprint,
footprints that overlap or touch: errors; not in the map, no footprint, cut, footprint layer not in the stackup:
stays detailed, listed); `create_model` builds a copy of the thermal objects, the user's stay unchanged.
`thermal_sources.json` also holds `footprint_rect_um`, a `note` per source and the substrate k(T) table as the
model's stackup has it (variables resolved), so the results command needs no stackup. The 999-group limit already
stops with a message in gds2palace. Checks:
- array30 mixed, rebuilt from a new export through the setting: footprint temperatures equal the study's hand-built
  `trans` model exactly (0.0 K); `R_corr` from the device data within 0.9 % of the study's converged values (the
  power-law and mesh-factor residuals). Against `array.csv` the device rise is 4-6 % higher: that table corrects
  against the fine model at 0.0625 um, the device data against the converged one.
- npn13G2 Nx = 4 at h = 2 um: footprint 655.7 K/W (study 655.67), device 2969 K/W against 2981.5 converged.
- `thermal_sources.dat` equals setupEM's `source_temperatures` to 1e-9 on both models.
- Tests `tests/test_coarse_thermal.py` (29, two with marker `elmer`, which solve the Nx = 4 model in 2 s and compare
  with the stored run `tests/data/thermal_run_npn13G2_Nx4`); `test_elmer_thermal_output.py` updated for the new
  solver. gds2palace 384 passed, `-m elmer` 2 passed; gds2openEMS 160 passed; setupEM 478 passed. On hpz2 (WP4
  applied as a patch to `coarse-thermal`): 382 passed, `-m elmer` 2 passed; the 2 sibling-copy failures there come
  from its klayout_em_export (main) and gds2openEMS (other branch, local changes) checkouts.

### 5. setupEM: the choice and the table (thin)

- The combo box "Device heat sources" (`detailed` / `coarse`) in setupThermal, offered as described above. The
  thermal table and `script_writer.thermal_script_text` don't change: the setting reaches the script like every
  other saved value.
- `setupEM.thermal_results` and the GUI table (`_append_device_temperatures`) call gds2palace's results function.
  The CLI `python -m setupEM.thermal_results <model>.tsimcfg` and the CSV (name, place, columns) stay as they are,
  plus the new columns.
- Raise setupEM's minimum gds2palace version.
- Tests (`tests/test_thermal_results.py`): the same fixtures as work package 1, through setupEM; the golden
  scripts get the setting line.

Done on 2026-12-08: setupEM branch `coarse-thermal` (new, from upstream main 32ed21d; the
working copy was on `stackup-preview-decimals`, PR #79, left as is). Mesh tab: "Device heat sources" between the
mesh size and the maximum size, hidden without a gds2palace that has `util_thermal_devices.plan_sources`; `coarse`
enabled only with a map with footprints and device data for its technology (a grey note says what is missing; a
model that already has `coarse` keeps it); choosing `coarse` sets the mesh size at heat sources to 2 um if larger;
always saved, so the golden thermal scripts get `settings['device_heat_sources'] = 'detailed'`.
`thermal_results.device_results` calls gds2palace's results function when the run folder has `thermal_sources.json`
and `.dat` (MPI-correct), else the old `.vtu` reader (rows get `method` `detailed`); `device_temperatures` keeps its
signature. CSV: the old columns in their old positions, the new ones after them (gds2palace's `COLUMNS` reordered
the same way), messages as comments; the log table gets Method, Device T mean/max and Note only when a row is
coarse. `read_thermal_map` uses gds2palace's reader. `temperatures_from_tsimcfg` now also returns the messages.
User's guide (Mesh tab, Temperature per device) and CHANGES ("next version"). The stored coarse run is a sibling copy
in `tests/fixtures/thermal_run_npn13G2_Nx4` (registered in gds2palace's `test_sibling_copies.py`). The minimum
gds2palace version is raised at the release (no version exists yet; the code detects the feature). Tests: setupEM
482 passed (laptop), 463 passed (hpz2); gds2palace sibling copies 31 passed.

Added the same day, after a coarse run of the St_Core cascode on hpz2 left its resistors 25 to 35 K too cold at
2 um: resistors stay detailed in a coarse model, and choosing `coarse` gives each resistor of the map a mesh of an
eighth of its body width (`source_<layer>` in `refined_cellsize_override`; a value the user set for that source
stays). The rule is measured, not guessed (`testcases/resistors/Rth_vs_PDK`, `build_models.py --coarse`,
`coarse_mesh.py`: at w/8 2 to 6 % low for every size, at 2 um 19 to 46 % low, cost about 2,000 to 5,000 mesh
nodes per resistor) and ships as `detailed_mesh` (pcells rhigh, rppd, rsil; `width_fraction` 0.125) in
`thermal_data/ihp_sg13.json`; gds2palace `heat_shape_widths` (narrowest side of the heat shapes in the export's
GDS) and `detailed_mesh_sizes`. Not checked yet: many such resistors in one large layout (the 60 GHz PA), part of
work package 6. Tests: setupEM 483 passed, gds2palace 388 passed. Commits: setupEM dc39b62 (branch
`coarse-thermal`, pushed to the fork), gds2palace cbdc25b, this repo 8330b74.

### 6. End-to-end check, per route

With the released packages:

- **gds2palace script:** export `npn13G2` Nx = 4 and the 6-transistor row of `npn13G2_coarse_model` through
  `em_cli.py`, write the model script with the setting, mesh at 2 µm, solve, run the results command.
- **setupThermal:** the same exports, "Device heat sources" = `coarse`, run, device table.
- **EMStudio, unmodified:** the same exports, the heat sources entered in its thermal table, the setting added in
  the settings grid, run, the results command in the run folder. This shows whether the template's
  `purposelist=[0]` (the export writes purposes 0 and 20) changes the result.

Each must match that test case's tables within 0.8 %. Repeat one route for the many-transistor model of work
package 2 and for the PA cut-out (`models/mpa60_cutout/` of `npn13G2_coarse_model`): expected +5.3 % (mean),
+6.3 % (peak) against the fine model. The PA is a partner design. Its cut-out is committed in the study repo; the
whole chip (`models/mpa60/`, +5.9 % and +6.9 %) stays on this machine. Nothing of either goes into the tool repos,
a test fixture, an issue or a pull request (decision 14).

Done on 2026-12-08, with the `coarse-thermal` branches (no release yet): gds2palace cbdc25b, setupEM dc39b62,
klayout_em_export 9acd2c6, EMStudio main 0e78504 unmodified. In `npn13G2_coarse_model`: `build_models.py --part
routes` (fresh exports, footprints in the map; models in `models/routes/`), `routes.py` (against the fine models,
`routes.csv`), `routes_setupthermal.py` (setupThermal's window, offscreen: script and device table),
`routes_emstudio.py` (EMStudio's template, filled as EMStudio fills it). Results (DETAILS.md, "The tools' route"):

- gds2palace script, coarse at 2 µm: Nx4 −0.43 / −0.38 % (mean / peak), row6 within 0.4 %, array30 within 0.8 %
  apart from the known low-power peak (−3.42 %, the study −3.51 %), PA cut-out +5.32 / +6.26 % (expected +5.35 /
  +6.28 %), whole PA +6.03 / +7.07 % (expected +5.9 / +6.9 %).
- setupThermal: same script as the route model (settings and heat sources), same device temperatures in its table;
  `setupEM.thermal_results` and gds2palace's results command write identical CSVs.
- EMStudio: with the template's `purposelist=[0]` at most 0.09 % from setupThermal's result; with `[0, 20]`
  identical. Worth a line in the work package 7 pull request (the template should read purpose 20 too).
- hpz2 (Linux): the six route models within 0.06 % of the laptop's (heated transistors).
- The whole PA with its three resistors detailed (mesh w/8: 0.625, 0.312, 0.375 µm): meshes and solves in 9 minutes
  (152,227 nodes, about 17,000 more than with the resistors at 2 µm; first 3D mesh failed, seed 2 passed);
  setupThermal gives the resistors these mesh sizes itself, and its script and table match.
- Found on the way: the study's PA must be the file on P: (`D:/Palace_testcases/klayout_export/` has a copy with
  filled openings); `fill_ground_holes` found no Metal2 opening in the raw chip export: gds_prepare_for_EM
  1.10.0 dropped KLayout's keyhole polygon of the mesh (fixed in gds_prepare_for_EM 1.10.1).

### 7. EMStudio: keywords and the results call

A pull request to IHP-GmbH/EMStudio, only when the user asks. The route already works without it (work
package 6), so the pull request is small and nothing waits for it.

- `keywords/elmer_thermal.csv`: `device_heat_sources`, and the missing `refined_cellsize_override`,
  `stacked_edge_refinement`, `mesh_random_seed`.
- After a thermal run, one asynchronous call of the results command in the run folder (the interpreter of
  `resolveElmerPythonLaunch`, not the field viewer's), its text appended to the simulation log, with the CSV
  path. Gated by `gds2palaceVersion`, as `supportsConductorModel` does. No new source file, so the build lists
  stay untouched.
- Test in `tst_elmer` with the existing solver stubs.
- Not in this plan: filling the thermal table from a file (the same kind of feature as the closed PR #53). If it
  is wanted later, EMStudio reads rows that a gds2palace command prints as JSON (as it reads `field_io.py
  --list`), so that the map's format is never parsed in C++.

### 8. Documentation

State on 2026-12-13: see the status at the top; the thermal guide's section exists now. State on 2026-12-10:
done with the releases, except two items. Open then: the gds2palace thermal guide
(`Elmer_Thermal_Workflow.md`) has no section "Coarse device models", although the header of
`<model>_temperatures.csv` points to it; today the content is in gds2palace's `AGENTS.md`, in
`thermal_model_files.md` and in setupEM's user guide. Open with work package 7: the EMStudio README. The guide
"device data for a new technology" exists only as the file format (`thermal_model_files.md`, section 5) and
the recipe in `npn13G2_coarse_model`.

- gds2palace thermal guide: coarse device models, the setting, the results command, the device data and the
  sidecar specification. Why footprints sit on `Activ` while detailed sources belong on `HEAT_TRANSISTOR`. Not in
  the EM user guide.
- setupEM `doc/setupEM_userguide.md`, section "setupThermal": detailed or coarse device heat sources and when to
  use which, the mesh size rule (h ≤ 2 µm), the results of the test cases (named, with a link to the study), what
  is not covered.
- klayout_em_export reference: the footprint in the thermal map, the new lines of the export report.
- EMStudio README (with work package 7).
- A short guide "device data for a new technology": the recipe and the file format.
- Change logs and version bumps as each repo does them.

## Decisions

Settled with the user on 2026-12-08; 6 to 9 after the review of the same day, 10 to 14 (the former open points)
after that:

1. **The method and its device data live in gds2palace**, hidden from EM users (package-internal data, thermal
   guide only), not in setupEM: all three routes use gds2palace, and setupEM can't be installed without its GUI.
2. **Temperature per heat source**: from Elmer itself if it can compute the volume-weighted mean per body, else
   setupEM's VTU reader moves into gds2palace.
3. **Device information in sidecar files**, not in model script arguments: the thermal map and the run folder's
   `thermal_sources.json`. This survives any script writer, EMStudio's included.
4. **EMStudio gets its own work package** (pull request only when the user asks).
5. **Device data is chosen by the technology alone** (the thermal map's `technology`), and the model's stackup is
   not checked against it: no stackup property check, no technology tag in the stackup files.
6. **gds2palace builds the coarse model**, from the one setting `device_heat_sources`. The heat source rows of
   every script and GUI stay the devices' own layers in both modes. Before: each script writer was to swap the
   layers, which meant three implementations (one in C++) and rows that no longer matched the map's devices.
7. **Derived shapes only come from the map.** The footprint is a rectangle in the device's map entry, and
   gds2palace builds it. The detailed heat shapes and hand-drawn markers stay in the GDS. No second set of marker
   layers. The price: the map's coordinates don't follow a GDS that is read with an offset or mirrored (several
   chips in one model, out of scope); the same transform must then be applied to the map.
8. **EMStudio stays minimal**: the route works with the unmodified EMStudio; the pull request is keyword lines and
   one results call. No table import in this plan.
9. **No accuracy figure in a tool message** unless the tool computed it for this model, and the guides give the
   study's figures as results of the named test cases (the user's rule of 2026-11-08).
10. **Default `detailed`**, for old and new models; no automatic switch, no hint by region size. No warning with a
    mesh size limit for detailed sources: the study measured one for npn13G2 only, and the user does not want a
    guessed number in the tools.
11. **Missing device data: run the fine models first.** The missing npn13G2L and npn13G2V sizes get fine models in
    the study repo before the device data is written (work package 1). Where data is still missing, the device
    columns stay empty with a note; the uncorrected footprint temperature never appears as a device temperature.
12. **Wiring error accepted and documented**: on the hot side; the tool prints a fixed line without figures, the
    guides give the PA results as a named case. No `R_corr` with wiring in this plan.
13. **Finding the map: both.** `read_gds` stores the GDS file name and its transform on the returned object, and
    the map is found next to the GDS; `settings['thermal_map']` overrides it. No route needs a new line, EMStudio
    included.
14. **Partner design (60 GHz PA):** nothing of it (geometry, model files, images, device lists or names) in the
    tool repos, their test fixtures, issues or pull requests. `mpa60_nowiring` counts as PA material. The cut-out
    stays committed in the private study repo. Public guides may name it as a 60 GHz PA layout, with its results.

15. **The npn13G2L and npn13G2V fine models cover the whole pcell range** (done: `npn13G2L_V_Rth_grid`). Study runs
    with many models go to hpz2 with `run_models.py --lanes 16`, one core per model, not one model on many MPI
    ranks (meshing is half the time and uses one core).

## Known limits to carry into the tools

- Resistors and MOSFETs: no method. They keep their detailed heat shapes; in a coarse mesh their temperature comes
  out too low. The CSV marks every detailed source in a coarse model (`note` = `detailed source in a coarse model`),
  without a mesh size limit (decision 10).
- An unheated transistor: mean within 1–10 %, peak not usable.
- A transistor with much less power than its neighbours: mean right, peak too low (−3.6 % at a quarter of their power
  per emitter, `npn13G2_coarse_model` array30). The guides name it; no tool message with a figure.
- A pillar or bump connected to the emitters: 3–7 % too hot, with assumed geometry.
- Footprints that overlap or touch: not validated (smallest gap in the study 0.9 µm). The export reports them,
  gds2palace refuses them.
- A footprint cut by the region box: no correction (its W and L are wrong); the device stays detailed.
- About 950 heat sources per model: gds2palace stops an Elmer model at 999 volume groups, heat sources and stackup
  layers together.
- Several chips in one model: the map's coordinates and layer numbers need each chip's offset (decision 7).
- Whole tape-out layouts: fill the repeated ground-plane openings first (gds2palace MCP `measure_holes`,
  `simplify_layout`), with gds_prepare_for_EM 1.10.1 or newer, and use gds2palace 0.14.0 or newer (first 3D mesh without gmsh's random
  node move, retries with other seeds, device blocks and via rectangles).
- Don't scale by `Rth_fine / Rth_coarse`: that multiplies the neighbours' heat too.

## Rules for the agent

- Read `D:\github-claude\CLAUDE.md` and each repo's `AGENTS.md` / `CLAUDE.md` first. `origin` is the fork
  (`volkermuehlhaus-claude`); push only there. Pull requests to `upstream` only when the user asks, each time.
  EMStudio is the exception: `origin` is IHP-GmbH, `fork` is volkermuehlhaus-claude; push only to `fork`.
- Since 2026-12-10 every fork's `main` equals upstream `main` and the working copies are on `main`. Work on a
  topic branch from upstream `main` (the same name in every repo it touches), deleted after its pull request is
  merged; no `dev` branch. Commit and push only when the user asks.
- Tools are installed in editable mode in `D:\venv\palace`; Elmer 26.2 is on the PATH. Setup check:
  `python check_setup.py` in `thermal_simulation_IHP`.
- Never read or search inside OneDrive folders or scan `C:\Users\volker` recursively.
- In `thermal_simulation_IHP`, model folders are generated: change `build_models.py`, not the generated files.
- Hand copies across repos (stackup reader, the shared functions of the two GDS readers, bundled stackups): run
  `python -m pytest tests/test_sibling_copies.py` in gds2palace after touching one.
