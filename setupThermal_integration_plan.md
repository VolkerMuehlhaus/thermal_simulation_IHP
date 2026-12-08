# Plan: device temperatures from coarse chip models, for gds2palace scripts, setupThermal and EMStudio

Status: plan, nothing implemented. Written 2026-12-08; rewritten the same day so that the method doesn't need
setupEM (see "Decisions").

## Goal

A user exports a chip (or a large region) from KLayout, meshes it coarsely (2 µm at the transistors) and gets the
temperature of every transistor as if each had been meshed finely (0.03 µm). Today that works only through helper
functions in the study repo `thermal_simulation_IHP` (`testcase_tools.py`). This plan moves the method into the
tools, so that it works on three routes:

1. **A plain gds2palace model script**, run from the command line, then one results command.
2. **setupThermal** (setupEM): a setting in the GUI, the device table after the run.
3. **IHP EMStudio**: a thermal model built in EMStudio, the device table after the run.

The method and its device data therefore live in gds2palace, which all three routes already use. setupEM and
EMStudio only offer the choice and show the result. Users who do only EM simulation must not see any of it: no
new stackup files or folders, no new settings in EM models, nothing in the EM documentation.

Out of scope for now: several chips in one model, resistors and MOSFETs, transient runs.

## The method, as validated

Source: `thermal_simulation_IHP`, test cases under `testcases/transistor_meshsize/`: `npn13G2_coarse_model`
(README.md, DETAILS.md), `npn13G2_Rth_vs_T_and_P`, `npn13G2_mounting`. Read the project `CLAUDE.md` there first,
section "Results so far that affect new work". The code is in `testcase_tools.py` in that repo's root.

1. **Footprint instead of heat bars.** In the coarse model each transistor's heat bars are replaced by one
   rectangle: the pcell's `TRANS` shape (GDS 26/0), as a heat source on the stackup layer `Activ` (not
   `HEAT_TRANSISTOR`: that is 40 nm on STI oxide outside the drawn `Activ`). The transistor's power goes into it.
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

Accuracy to state in the tools' documentation:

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

## Technology dependence

Everything validated so far is for IHP SG13G2 with one stackup. Other technologies will follow and need their own
values. So the tools must hold no SG13G2 number or layer name in code: the method's code is generic, and all that
follows comes from a data set per technology.

| Item | SG13G2 value | Generic or per technology |
| --- | --- | --- |
| Half-space formula, Kirchhoff transform, `R_corr` = `Rth_device` − footprint term | | generic (code) |
| Footprint shape of a device | `TRANS` 26/0 rectangle; fallback bars' box grown to ≥ 5 µm | per technology (klayout_em_export `tech/<name>.py`) |
| Stackup layer of a footprint | `Activ` | per technology |
| Stackup layer of the detailed heat shapes | `HEAT_TRANSISTOR` | per technology (exists: `heat_targets`) |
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
- No SG13G2 device or layer names in generic code of any tool (gds2palace, setupEM, EMStudio, klayout_em_export),
  only in klayout_em_export's `tech/ihp_sg13.py` and in the device data file.

## Who does what

The pipeline splits into parts that live in different places:

| Part | Where | Used by |
| --- | --- | --- |
| Footprint geometry in the export | klayout_em_export (tech module), thermal map key `footprints` | all routes |
| Model uses footprints instead of heat bars | the script writer: setupThermal, EMStudio's thermal table, a hand-written script (helper in gds2palace) | per route |
| Temperature per heat source after the solve | gds2palace: written by every thermal run | all routes |
| `R_corr` and Kirchhoff transform per device, device data | gds2palace, hidden thermal layer | all routes |
| Results command and CSV | gds2palace (`python -m ...`) | command line; setupEM and EMStudio call it |
| Choice detailed/coarse, device table | setupThermal, EMStudio | GUIs |

Keeping it out of sight of EM users:

- The device data lives inside the gds2palace package (e.g. `gds2palace/thermal_data/ihp_sg13.json`), not in
  `XML_stackup/` and not next to the stackups: the stackup choice looks as it does today.
- The module (`gds2palace/thermal_devices.py`) and the results command are documented only in the thermal guide
  (`more_examples/thermal_simulation_using_Elmer/Elmer_Thermal_Workflow.md`), not in the EM user guide or AGENTS.md's
  EM sections.
- Only thermal runs write the new files, into their own run folder. EM models get no new settings.

## Choosing between detailed and coarse models

The user chooses when the model is set up, not at export time, so that one export serves both and a model can be
switched without going back to KLayout.

- **Export writes both.** Per device: the detailed heat shapes on its marker layer (as today) and the footprint on
  a second marker layer. The footprints go under a separate key `footprints` in the thermal map, not into `sources`
  and not as source rows in the `.tsimcfg`: there they would show up as missing or ambiguous devices in gds2palace's
  `apply_powers` and as extra devices in today's temperature table. The `.tsimcfg` written by the export stays
  detailed. Devices without a footprint rule have none.
- **setupThermal** has one setting, "Device heat sources": `detailed` (default, today's behaviour) or `coarse`
  (footprints, with correction), stored in the `.tsimcfg`. `coarse` is offered only when the thermal map has
  footprints and a device data file exists for its technology.
- **EMStudio**: the same choice when its thermal table is filled from a thermal map (work package 4).
- **A hand-written script**: a gds2palace helper turns the thermal map into heat-source rows, detailed or
  footprints, with the powers by device name (as `util_thermal_map` does today for powers).
- **Per device** as a later step: keep single devices detailed in a coarse model (the device under study fine, the
  rest of the chip coarse). The physics allows it; it has not been validated in the study repo, so validate before
  offering it.
- **Guidance next to the choice:** detailed needs about 0.03 µm at the heat shapes (0.125 µm is 6–11 % too cool)
  and suits single devices and cells up to a few hundred µm; coarse needs 2 µm and suits chips. Propose 2 µm for
  coarse, and warn at detailed sources meshed coarser than about 0.06 µm. The results record the choice per device
  in the CSV (`method`).
- Open point for work package 1: whether the emitter windows on `EMITTER_CONTACT` must be absent in a coarse
  model. They are drawn on a stackup layer, so they can't be switched by a source row. If the validated coarse
  models had none, coarse mode must leave that layer out (or the export puts them on a marker layer that only
  detailed mode maps).

## What exists in the tools today

Code survey of 2026-12-08. Repos on this machine:

| Repo | Path | Relevant code |
| --- | --- | --- |
| klayout_em_export 0.6.1 | `D:\github-claude\klayout_em_export` | `python/klayout_em_export/thermal.py` (`heat_sources`, `export_thermal`, `write_tsimcfg`, thermal map `MAP_FORMAT = 1`), `tech/ihp_sg13.py` (`heat_area`, `heat_targets`, `emitter_contacts`), `tools/em_cli.py` (`export_thermal`) |
| gds2palace 0.13.3 | `D:\github-claude\gds2palace_ihp_sg13g2` | `workflow/gds2palace/util_thermal_map.py`, `util_elmer.py` (`write_elmer_thermal_file`), `util_simulation_setup.py` (`create_elmer_thermal`), `scripts/thermal_summary.py` |
| setupEM 0.22.1 | `D:\github-claude\setupEM` | `src/setupEM/thermal_results.py` (`source_temperatures`, `device_temperatures`, CSV), `setupThermal.py` (GUI), `script_writer.py` |
| EMStudio | `D:\github\EMStudio` (IHP-GmbH; `main` = GitHub 0e78504) | `src/elmerThermalUi.cpp`, `scripts/elmer_thermal_model.py`, `src/runPalace.cpp`, `scripts/field_io.py` |
| thermal_simulation_IHP | `D:\github\thermal_simulation_IHP` | `testcase_tools.py`: `trans_footprints`, `halfspace_rth`, `footprint_rth`, `r_corr`, `rth_npn13G2`, `kirchhoff_rise`, `device_rise`, `stackup_table` |

- **Dependencies:** setupEM, EMStudio and gds2palace_mcp use gds2palace; gds2palace uses none of them.
  klayout_em_export uses neither (it starts setupThermal as a program). setupEM installs only with its whole GUI
  stack (PySide6, pyvista, ...), so code in setupEM can't be the base for the other routes.
- **klayout_em_export** writes one marker layer per device (202, 203, …) with the PDK's heat shapes, a `.tsimcfg`
  (`application: setupThermal`, `data_format 1.0`) and `<name>_thermalmap.json` (`format 1`; per source `layer`,
  `device`, `pcell`, `params`, `bbox_um`, `area_um2`, `heat_area_from`, `target_layer`, `instance`, `lvs_name`, ...).
  The export drops layer 26/0. Nothing uses `TRANS` today.
- **gds2palace** already reads the sidecars: `util_thermal_map.py` (standard library only) reads the thermal map
  (refuses a newer `format`), matches a power list to devices and writes the powers into a `.tsimcfg`
  (`python -m gds2palace.util_thermal_map`). A thermal model names its Elmer bodies `source_<layer>` and
  `constanttemp_<layer>`; `write_elmer_thermal_file` writes `thermal_results.dat` (min/max temperature, SaveScalars),
  `thermal_heatflow.dat` (heat flow per boundary) and `thermal_results*.vtu`. `thermal_summary` prints min/max,
  input power and heat flow per boundary; nothing per heat source.
- **setupEM**: `thermal_results.py` is Qt-free. `source_temperatures` gives the volume-weighted mean and the
  hottest node of each `source_*` body from `mesh/mesh.names` and the VTU (meshio); `device_temperatures` joins
  them with the map and the `.tsimcfg` powers; `python -m setupEM.thermal_results <model>.tsimcfg` writes
  `<model>_temperatures.csv` (columns `instance, device, pcell, layer, power_W, T_mean_K, T_max_K, dT_mean_K,
  dT_max_K`). The study repo reads these columns; they must keep their meaning. `script_writer.thermal_script_text`
  is Qt-free but has no command line. `read_thermal_map` and the heat-flow reader exist in both setupEM and
  gds2palace.
- **EMStudio** runs gds2palace Elmer thermal models from a script template (`scripts/elmer_thermal_model.py`) and a
  thermal objects table (type, power or temperature, source layer, target layer; `src/elmerThermalUi.cpp`). When
  the table is written back into the script, each `add_heatsource` keeps only `power`, `source_layernum` and
  `target_layername`: device information must not live in extra arguments of these calls. It reads no `.tsimcfg`
  or thermal map (it writes `.simcfg` for its own EM export; a `.simcfg` import with a GUI-free reader and a
  command line, PR #53, was closed unmerged). Thermal results are field views of the VTU only. Its thermal keywords
  lack `refined_cellsize_override`, `stacked_edge_refinement` and `mesh_random_seed`.
- No document describes the sidecar formats (`.tsimcfg`, `_thermalmap.json`) for all their readers.

## Work packages

Do them in this order. Each ends with tests and can be merged on its own.

### 1. klayout_em_export: footprint export

- The export writes the footprint of each device next to its detailed heat shapes. No mode switch in KLayout.
  - Technology interface, optional per technology module: `footprint_area(layout, device)` returning (Region, how)
    or nothing, and `FOOTPRINT_TARGET`. For `tech/ihp_sg13.py`: the device's `TRANS` (26/0) rectangle on `Activ`;
    fallback without `TRANS`: the heat shapes' bounding box grown to at least 5 µm in x and y (up to 4.4 % off on
    long emitter rows: report it in the export result). A technology without the function exports as today.
  - Footprints go on their own marker layers, after the detailed ones; the `.tsimcfg` stays detailed.
  - Emitter windows: check `npn13G2_coarse_model/build_models.py` (`footprint_layouts`, `TARGET`) for what the
    validated coarse models did, and do the same.
- Thermal map: a new top-level list `footprints`, one entry per footprint: `layer`, the device it belongs to (same
  `device`/`instance` as in `sources`), `footprint_um` `[x1, y1, x2, y2]`, `target_layer`, `footprint_from`
  (`shape` or `bbox`). `sources` stays unchanged, so today's readers keep working; `MAP_FORMAT` stays 1 if they
  ignore the new key (check gds2palace `util_thermal_map` and setupEM `thermal_results`). Update `MAP_NOTE`.
- `em_cli.py` (`export_thermal`): the result lists the devices with and without a footprint.
- Tests: `tests/test_thermal.py`, `tests/test_cli.py`. The footprint of an exported `npn13G2` Nx = 4 must give the
  same rectangle as `testcase_tools.trans_footprints` in the study repo. The generic technology (`tech/generic.py`)
  must export unchanged.

### 2. gds2palace: temperatures per heat source and device temperatures

Hidden thermal layer: nothing changes for EM models.

- **Temperature per heat source in every thermal run.** First check whether Elmer can compute it: SaveScalars
  operators per body, restricted to the `source_*` bodies, giving the volume-weighted mean and the maximum per
  body, also with several MPI processes. If yes, `write_elmer_thermal_file` adds them and every run writes
  `thermal_sources.dat` (+ `.names`), whatever GUI or script started it. If not, move setupEM's
  `source_temperatures` (VTU via meshio) into gds2palace, with meshio as an optional install for thermal users.
  Either way the result must equal setupEM's `source_temperatures` on the committed models. (This is only about the
  numbers for the device table; the 3D display keeps reading the VTU as today.)
- **`thermal_sources.json` in the run folder**, written when the model is built: per heat source the body name,
  source layer, target layer, power, bounding box and the mesh size used there (`refined_cellsize` or its
  `refined_cellsize_override`). Post-processing then needs nothing but the run folder, and no GUI has to pass the
  mesh size on.
- **`gds2palace/thermal_devices.py`**: port from `testcase_tools.py` without changing the numerics:
  `_rect_pair_integral`, `halfspace_rth`, `footprint_rth`, `r_corr`, `stackup_table`, `table_value`,
  `kirchhoff_rise`, `device_rise`. Generic: no technology value in code.
- **Device data** `gds2palace/thermal_data/<technology>.json` (package data, not in `XML_stackup/`), found by the
  thermal map's `technology` (no check of the model's stackup), with every item of the table in "Technology
  dependence" and, for each pcell, the `Rth_device` rule (mean and peak), its range of validity, the silicon
  share, the reference conditions (298 K, 0.01 mW per emitter), the mesh factor (0.956, 0.272), k = 83 and the
  silicon table's name. Give the source of every value (test case and commit of `thermal_simulation_IHP`).
  - npn13G2: the power law above, Nx = 1–10.
  - npn13G2L and npn13G2V: values exist only for a few sizes (`testcases/npn_vs_PDK/npn13G2L_V_vs_PDK`, and the
    `npn13G2_coarse_model` results for 2.5 µm and 5 µm emitters). Enter them as a table keyed by Nx and emitter
    length. Outside the table: no correction, and say so. Do not use the PDK's Rth formula for npn13G2V (37 %
    below to 57 % above simulation).
- **Results command**: `python -m gds2palace.scripts.thermal_summary <run folder> [--map <name>_thermalmap.json]
  --csv` writes `<model>_temperatures.csv`: setupEM's columns (same meaning), and for a footprint with device data
  `T_device_mean_K`, `T_device_max_K`, `dT_device_mean_K`, `dT_device_max_K`, `R_corr_mean_K_per_W`,
  `R_corr_max_K_per_W` and `method` (`fine`, `not corrected`, `footprint`, `footprint, no device data`,
  `footprint, unheated`). The device identity comes from the map's `footprints` and `sources`; without a map, from
  a small device list by layer (JSON or CSV). The substrate table is read from the model's stackup.
- **Warnings** in the output and as CSV comment lines, not as errors: `h` > 2 µm at a footprint; footprint from the fallback (`footprint_from` = `bbox`); device outside the
  range of its data; always one line on the wiring error (5–7 % too hot when metal is wired onto the transistor).
- **Helper for scripts**: from a thermal map, the heat-source rows (detailed or footprints) with powers by device
  name, for hand-written scripts and for EMStudio.
- **One reader each**: `read_thermal_map` and the heat-flow reader in gds2palace; setupEM uses them.
- **Sidecar spec**: a short section in the thermal guide describing `.tsimcfg`, `_thermalmap.json` (with
  `footprints`) and the run-folder files (`thermal_sources.dat`, `thermal_sources.json`, the CSV), for setupEM,
  EMStudio and klayout_em_export.
- Tests (no Elmer run needed for the method): the study repo commits `<model>_temperatures.csv` for every model.
  Take the footprint temperatures of a few coarse models as fixtures (npn13G2 Nx = 1, 4, 10 at h = 1 and 2 µm; one
  heated case from `npn13G2_Rth_vs_T_and_P` at 125 °C) and check the device temperature against the fine models'
  converged values. Expected: within 0.8 % at 298 K, 1 % (mean) and 3 % (peak) heated. With Elmer: the per-source
  temperatures of one small thermal model against setupEM's `source_temperatures`.

### 3. setupEM: the choice and the table (thin)

- The setting "Device heat sources" (`detailed` / `coarse`) in setupThermal and in the `.tsimcfg`
  (`script_writer.thermal_script_text` picks the layers and targets from the map's `sources` or `footprints`, with
  the gds2palace helper). Older `.tsimcfg` files without it are `detailed`.
- `setupEM.thermal_results` and the GUI table (`_append_device_temperatures`) call gds2palace's results code. The
  CLI `python -m setupEM.thermal_results <model>.tsimcfg` and the CSV stay as they are, plus the device columns.
- Raise setupEM's minimum gds2palace version.
- Tests (`tests/test_thermal_results.py`): the same fixtures as work package 2, through setupEM.

### 4. EMStudio: the same choice and table

A pull request to IHP-GmbH/EMStudio, only when the user asks.

- After a thermal run, run the gds2palace results command in the run folder and show the device table (next to
  the field view), with the CSV path.
- Fill the thermal table from a thermal map: detailed or footprint sources, powers by device name (gds2palace
  helper). A `.tsimcfg` import (thermal counterpart of the closed `.simcfg` import, PR #53) is the alternative.
- Thermal keywords: `refined_cellsize_override`, `stacked_edge_refinement`, `mesh_random_seed`.
- Tests in EMStudio's Qt and Python golden tests: a thermal model script from a thermal map with footprints, and
  the device table from a stored run folder.

### 5. End-to-end check, per route

With the released packages:

- **gds2palace script:** export `npn13G2` Nx = 4 and the 6-transistor row of `npn13G2_coarse_model` through
  `em_cli.py`, write the model with the helper (footprints), mesh at 2 µm, solve, run the results command.
- **setupThermal:** the same exports, "Device heat sources" = `coarse`, run, device table.
- **EMStudio:** the same exports through its thermal table, run, device table.

Each must match that test case's tables within 0.8 %. Repeat one route for the PA cut-out (`models/mpa60/` of
`npn13G2_coarse_model`): expected +5.3 % (mean), +6.3 % (peak) against the fine model. This layout is a partner
design: it stays on this machine, nothing of it goes into a repo, a test fixture or an issue.

### 6. Study repo uses the tools

- `thermal_simulation_IHP/testcase_tools.py` imports the ported functions from `gds2palace.thermal_devices` and
  keeps thin wrappers under the old names; raise the gds2palace minimum there, in `check_setup.py` and `SETUP.md`.
- `make_figures.py` of `npn13G2_coarse_model` must print the same results table as before.

### 7. Documentation

- gds2palace thermal guide: coarse device models, the results command, the device data and the sidecar spec. Not
  in the EM user guide.
- setupEM `doc/setupEM_userguide.md`, section "setupThermal": detailed or coarse device heat sources and when to
  use which, the mesh size rule (h ≤ 2 µm), the accuracy table above, what is not covered.
- klayout_em_export reference: the footprints in the export and the thermal map.
- EMStudio README (with work package 4).
- A short guide "device data for a new technology": the recipe and the file format.
- Change logs and version bumps as each repo does them.

## Decisions

Settled with the user on 2026-12-08:

1. **The method and its device data live in gds2palace**, hidden from EM users (package-internal data, thermal
   guide only), not in setupEM: all three routes use gds2palace, and setupEM can't be installed without its GUI.
2. **Temperature per heat source**: from Elmer itself if it can compute the volume-weighted mean per body, else
   setupEM's VTU reader moves into gds2palace.
3. **Device information in sidecar files**, not in model script arguments: the map's `footprints` and the run
   folder's `thermal_sources.json`. This survives any script writer, EMStudio's included.
4. **EMStudio gets its own work package** (pull request only when the user asks).
5. **Device data is chosen by the technology alone** (the thermal map's `technology`), and the model's stackup is
   not checked against it: no stackup property check, no technology tag in the stackup files.

Still to decide before coding:

1. **Default of "Device heat sources":** `detailed` (proposed), or `coarse` for regions above a size.
2. **Devices without data** (npn13G2L and npn13G2V sizes outside the table): report the uncorrected footprint
   temperature with a warning (proposed), or run the missing fine models first. One fine model per size takes
   minutes; the recipe is in `npn13G2_coarse_model`.
3. **Wiring error:** accept 5–7 % too hot and document it (proposed), or work out an `R_corr` from the transistor
   with its wiring (cut it to 2 % in `npn13G2_mounting`; no general rule yet).

## Known limits to carry into the tools

- Resistors and MOSFETs: no method. They keep fine heat shapes; in a coarse mesh their temperature comes out too
  low. The CSV must mark them (`method` = `fine` is only true if the mesh there is fine: say `not corrected` when
  `h` at that source is above about 0.06 µm).
- An unheated transistor: mean within 1–10 %, peak not usable.
- A pillar or bump connected to the emitters: 3–7 % too hot, with assumed geometry.
- Whole tape-out layouts: fill the repeated ground-plane openings first (gds2palace MCP `measure_holes`,
  `simplify_layout`), use gds2palace 0.13.3 or newer. gds2palace newer than 0.13.3 retries other random seeds on
  zero-volume elements (issue #134); with 0.13.3, set `stacked_edge_refinement` to 2 if the mesh has zero-volume
  elements.
- Don't scale by `Rth_fine / Rth_coarse`: that multiplies the neighbours' heat too.

## Rules for the agent

- Read `D:\github-claude\CLAUDE.md` and each repo's `AGENTS.md` / `CLAUDE.md` first. `origin` is the fork
  (`volkermuehlhaus-claude`); push only there. Pull requests to `upstream` only when the user asks, each time.
  EMStudio is the exception: `origin` is IHP-GmbH, `fork` is volkermuehlhaus-claude; push only to `fork`.
- setupEM `main` is 2 commits ahead of `origin/main`, klayout_em_export 19 (state 2026-12-08): check with the
  user before building on them.
- Work on a branch per work package; commit and push only when the user asks.
- Tools are installed in editable mode in `D:\venv\palace`; Elmer 26.2 is on the PATH. Setup check:
  `python check_setup.py` in `thermal_simulation_IHP`.
- Never read or search inside OneDrive folders or scan `C:\Users\volker` recursively.
- In `thermal_simulation_IHP`, model folders are generated: change `build_models.py`, not the generated files.
