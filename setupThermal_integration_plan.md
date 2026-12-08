# Plan: device temperatures from coarse chip models in setupThermal

Status: plan, nothing implemented. Written 2026-12-08.

## Goal

A user exports a chip (or a large region) from KLayout, meshes it coarsely (2 µm at the transistors) in setupThermal,
and gets the temperature of every transistor as if each had been meshed finely (0.03 µm). Today that works only
through helper functions in the study repo `thermal_simulation_IHP` (`testcase_tools.py`). This plan moves the method
into the tools: klayout_em_export (export), setupEM (results) and, if needed, gds2palace.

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
| `Rth_device` per device type and size, mean and peak | 9594 · Nx^−0.846, 10593 · Nx^−0.842 (npn13G2) | per technology and stackup (device data) |
| Substrate conductivity at the reference and its k(T) table | 83 W/(m K), `Si_vs_T_IHP` | per stackup: read from the stackup, named in the device data as what the values were fitted to |
| Share of the substrate's k(T) in `R_corr` | 0.89 | per technology (device data), may differ per device type |
| Reference conditions of the data | 298 K, 0.01 mW per emitter | per data set |
| Mesh factor (0.956, 0.272), largest `h` | fitted to gds2palace meshes, h ≤ 2 µm | per data set: depends on the mesher and on what lies above the footprint; refit and check for each technology |

Rules that follow:

- A device data file is keyed by technology name (as in the thermal map's `technology`) and names the stackups it
  holds for. With no data set for the model's technology or stackup, the tools offer only detailed models and say
  why. They never fall back to SG13G2 values.
- The device data file also records how its values were made (which fine models, which fits), so that the same
  recipe can be run for a new technology. The recipe for SG13G2 is the test cases named above: one fine model per
  device type and size (`Rth_device`), a set of footprints at several `h` (mesh factor), a sweep of power and
  backside temperature (share). Whether the half-space form of the footprint term holds must be checked again where
  the substrate differs (e.g. SOI, a thin or layered substrate): it is validated for bulk silicon only.
- No SG13G2 device or layer names in setupEM code or in generic klayout_em_export code, only in
  `tech/ihp_sg13.py` and in the data file.

## Choosing between detailed and coarse models

The user chooses in setupThermal, not at export time, so that one export serves both and a model can be switched
without going back to KLayout.

- **Export writes both.** Per device: the detailed heat shapes on its marker layer (as today) and the footprint on
  a second marker layer, recorded in the thermal map (`footprint_layer`, `footprint_um`, `footprint_target_layer`).
  Devices without a footprint rule have none.
- **setupThermal has one setting**, "Device heat sources": `detailed` (default, today's behaviour) or `coarse`
  (footprints, with correction). Stored in the `.tsimcfg`. When the model script is written, each device's source
  row uses the detailed layer and target or the footprint layer and target accordingly. `coarse` is offered only
  when the thermal map has footprints and a device data set fits the technology and stackup.
- **Per device** as a later step: a column in the heat source table to keep single devices detailed in a coarse
  model (the device under study fine, the rest of the chip coarse). The physics allows it; it has not been
  validated in the study repo, so validate before offering it.
- **Guidance next to the setting:** detailed needs about 0.03 µm at the heat shapes (0.125 µm is 6–11 % too
  cool) and suits single devices and cells up to a few hundred µm; coarse needs 2 µm and suits chips. The mesh
  size field should follow the choice: propose 2 µm for coarse, and warn at detailed sources meshed coarser than
  about 0.06 µm. `thermal_results` records the choice per device in the CSV (`method`).
- Open point for work package 1: whether the emitter windows on `EMITTER_CONTACT` must be absent in a coarse
  model. They are drawn on a stackup layer, so they can't be switched by a source row. If the validated coarse
  models had none, setupThermal must leave that layer out in coarse mode (or the export puts them on a marker
  layer that only detailed mode maps).

## What exists in the tools today

Repos on this machine (forks, see "Rules" below):

| Repo | Path | Relevant code |
| --- | --- | --- |
| klayout_em_export 0.6.1 | `D:\github-claude\klayout_em_export` | `python/klayout_em_export/thermal.py` (`heat_sources`, `export_thermal`, thermal map), `tech/ihp_sg13.py` (`heat_area`, `heat_targets`, `emitter_contacts`), `tools/em_cli.py` (`export_thermal` command) |
| setupEM 0.22.1 | `D:\github-claude\setupEM` | `src/setupEM/thermal_results.py` (`source_temperatures`, `device_temperatures`, CSV), `setupThermal.py` (GUI), `script_writer.py`, tests `tests/test_thermal_results.py` |
| gds2palace 0.13.3 | `D:\github-claude\gds2palace_ihp_sg13g2` | `workflow/gds2palace/util_thermal_map.py`, `util_simulation_setup.py` |
| thermal_simulation_IHP | `D:\github\thermal_simulation_IHP` | `testcase_tools.py`: `trans_footprints`, `halfspace_rth`, `footprint_rth`, `r_corr`, `rth_npn13G2`, `kirchhoff_rise`, `device_rise`, `stackup_table` |

- The thermal export writes one marker layer per device (202, 203, …) with the PDK's heat shapes, a `.tsimcfg` and
  `<name>_thermalmap.json`. Each source in the map has `pcell`, `params` (Nx, le, we), `bbox_um`, `area_um2`,
  `heat_area_from` (`shapes`, `rule`, `bbox`) and `target_layer`. The export drops layer 26/0.
- `thermal_results.device_temperatures` gives, per source, the volume-weighted mean and the hottest node of the
  source body, and writes `<model>_temperatures.csv` (columns `instance, device, pcell, layer, power_W, T_mean_K,
  T_max_K, dT_mean_K, dT_max_K`). The study repo reads these columns; they must keep their meaning.

## Work packages

Do them in this order. Each ends with tests and can be merged on its own.

### 1. klayout_em_export: footprint export

- The export writes the footprint of each device next to its detailed heat shapes (see "Choosing between detailed
  and coarse models"). No mode switch in KLayout.
  - Technology interface, optional per technology module: `footprint_area(layout, device)` returning (Region, how)
    or nothing, and `FOOTPRINT_TARGET`. For `tech/ihp_sg13.py`: the device's `TRANS` (26/0) rectangle on `Activ`;
    fallback without `TRANS`: the heat shapes' bounding box grown to at least 5 µm in x and y (up to 4.4 % off on
    long emitter rows: report it in the export result). A technology without the function exports as today.
  - Footprints go on their own marker layers, after the detailed ones; the `.tsimcfg` written by the export stays
    detailed.
  - Emitter windows: check `npn13G2_coarse_model/build_models.py` (`footprint_layouts`, `TARGET`) for what the
    validated coarse models did, and do the same.
- Thermal map: per source add `footprint_layer`, `footprint_um` `[x1, y1, x2, y2]`, `footprint_target_layer` and
  `footprint_from` (`shape` or `bbox`). Raise `MAP_FORMAT` only if a reader would misread the new file; update
  `MAP_NOTE`.
- `em_cli.py` (`export_thermal`): the result lists the devices with and without a footprint.
- Tests: `tests/test_thermal.py`, `tests/test_cli.py`. The footprint of an exported `npn13G2` Nx = 4 must give
  the same rectangle as `testcase_tools.trans_footprints` in the study repo. The generic technology
  (`tech/generic.py`) must export unchanged.

### 2. setupEM: device temperatures from footprints

- New module `src/setupEM/thermal_devices.py`, no Qt, numpy only. Port from `testcase_tools.py` without changing
  the numerics: `_rect_pair_integral`, `halfspace_rth`, `footprint_rth`, `r_corr`, `stackup_table`, `table_value`,
  `kirchhoff_rise`, `device_rise`.
- The setting "Device heat sources" (`detailed` / `coarse`) in setupThermal and in the `.tsimcfg`
  (`script_writer.thermal_script_text` picks the layers and targets from the thermal map); see "Choosing between
  detailed and coarse models". Older `.tsimcfg` files without it are `detailed`.
- Device data in a JSON file per technology (e.g. `thermal_devices_ihp_sg13.json`; location: decision 1), found by
  the thermal map's `technology` and checked against the model's stackup, with every item of the table in
  "Technology dependence" and, for each pcell, the `Rth_device` rule (mean and peak), its range of
  validity, the silicon share, the reference conditions (298 K, 0.01 mW per emitter), the mesh factor
  (0.956, 0.272), k = 83 and the silicon table's name. Give the source of every value (test case and commit of
  `thermal_simulation_IHP`).
  - npn13G2: the power law above, Nx = 1–10.
  - npn13G2L and npn13G2V: values exist only for a few sizes (`testcases/npn_vs_PDK/npn13G2L_V_vs_PDK`, and the
    `npn13G2_coarse_model` results for 2.5 µm and 5 µm emitters). Enter them as a table keyed by Nx and emitter
    length. Outside the table: no correction, and say so. Do not use the PDK's Rth formula for npn13G2V (37 %
    below to 57 % above simulation).
- `thermal_results.device_temperatures`: for a source that the model ran as a footprint and whose
  pcell has device data, add columns `T_device_mean_K`, `T_device_max_K`, `dT_device_mean_K`,
  `dT_device_max_K`, `R_corr_mean_K_per_W`, `R_corr_max_K_per_W` and `method`. The existing columns stay as they
  are (the footprint's own mean and maximum). `method` says what was done: `fine` (no correction needed),
  `footprint`, `footprint, no device data`, `footprint, unheated` (mean only, peak empty).
  - `h` per source: `refined_cellsize_override` for `source_<layer>` if set, else `refined_cellsize`, from the
    `.tsimcfg`.
  - Substrate table: the one the device data names, read from the stackup in the `.tsimcfg` (`SubstrateFile`,
    relative to the `.tsimcfg`). No material or table name in code.
- Warnings in the log and as CSV comment lines, not as errors:
  - `h` > 2 µm at a footprint;
  - stackup silicon is not the table the constants were fitted to;
  - footprint from the fallback (`footprint_from` = `bbox`);
  - device outside the range of its data;
  - always one line on the wiring error (5–7 % too hot when metal is wired onto the transistor).
- setupThermal GUI (`_append_device_temperatures`): show the device columns when present. The only new input is
  the "Device heat sources" setting.
- Tests (`tests/test_thermal_results.py`, new `tests/test_thermal_devices.py`): no Elmer run needed. The study repo
  commits `<model>_temperatures.csv` for every model. Take the footprint temperatures of a few coarse models from
  there as fixtures (npn13G2 Nx = 1, 4, 10 at h = 1 and 2 µm; one heated case from `npn13G2_Rth_vs_T_and_P` at
  125 °C) and check the device temperature against the fine models' converged values in the READMEs. Expected:
  within 0.8 % at 298 K, 1 % (mean) and 3 % (peak) heated.

### 3. End-to-end check

- With the released packages from 1 and 2: export `npn13G2` Nx = 4 and the 6-transistor row of
  `npn13G2_coarse_model` through `em_cli.py`, set "Device heat sources" to `coarse`, mesh at 2 µm, solve, run
  `python -m setupEM.thermal_results`. The CSV's device columns must match that test case's tables within 0.8 %.
- Repeat for the PA cut-out (`models/mpa60/` of `npn13G2_coarse_model`): expected +5.3 % (mean), +6.3 % (peak)
  against the fine model. This layout is a partner design: it stays on this machine, nothing of it goes into a
  repo, a test fixture or an issue.

### 4. Study repo uses the tools

- `thermal_simulation_IHP/testcase_tools.py` imports the ported functions from `setupEM.thermal_devices` and
  keeps thin wrappers under the old names; raise `SETUPEM_MINIMUM` there, in `check_setup.py` and `SETUP.md`.
- `make_figures.py` of `npn13G2_coarse_model` must print the same results table as before.

### 5. Documentation

- setupEM `doc/setupEM_userguide.md`, section "setupThermal": detailed or coarse device heat sources and when to use which, the mesh size rule
  (h ≤ 2 µm), the accuracy table above, what is not covered.
- klayout_em_export user guide: the footprints in the export and the thermal map.
- A short guide "device data for a new technology": the recipe and the file format.
- Change logs and version bumps as each repo does them.

## Decisions to get from the user before coding

1. **Where the device data lives:** in setupEM (proposed above), or next to the stackup in gds2palace. It depends
   on stackup and PDK version, which speaks for gds2palace (the stackups ship there, and each new technology
   brings its stackup and its device data together); setupEM is simpler and is where it is used.
2. **Default of "Device heat sources":** `detailed` (proposed), or `coarse` for regions above a size.
3. **Devices without data** (npn13G2L and npn13G2V sizes outside the table): report the uncorrected footprint
   temperature with a warning (proposed), or run the missing fine models first. One fine model per size takes
   minutes; the recipe is in `npn13G2_coarse_model`.
4. **Wiring error:** accept 5–7 % too hot and document it (proposed), or work out an `R_corr` from the transistor
   with its wiring (cut it to 2 % in `npn13G2_mounting`; no general rule yet).

## Known limits to carry into the tools

- Resistors and MOSFETs: no method. They keep fine heat shapes; in a coarse mesh their temperature comes out too
  low. The CSV must mark them (`method` = `fine` is only true if the mesh there is fine: say `not corrected` when
  `h` at that source is above about 0.06 µm).
- An unheated transistor: mean within 1–10 %, peak not usable.
- A pillar or bump connected to the emitters: 3–7 % too hot, with assumed geometry.
- Whole tape-out layouts: fill the repeated ground-plane openings first (gds2palace MCP `measure_holes`,
  `simplify_layout`), use gds2palace 0.13.3 or newer. gds2palace newer than 0.13.3 retries other random seeds on zero-volume elements
  (issue #134); with 0.13.3, set `stacked_edge_refinement` to 2 if the mesh has zero-volume elements.
- Don't scale by `Rth_fine / Rth_coarse`: that multiplies the neighbours' heat too.

## Rules for the agent

- Read `D:\github-claude\CLAUDE.md` and each repo's `AGENTS.md` / `CLAUDE.md` first. `origin` is the fork
  (`volkermuehlhaus-claude`); push only there. Pull requests to `upstream` only when the user asks, each time.
- setupEM `main` is 2 commits ahead of `origin/main`, klayout_em_export 19 (state 2026-12-08): check with the
  user before building on them.
- Work on a branch per work package; commit and push only when the user asks.
- Tools are installed in editable mode in `D:\venv\palace`; Elmer 26.2 is on the PATH. Setup check:
  `python check_setup.py` in `thermal_simulation_IHP`.
- Never read or search inside OneDrive folders or scan `C:\Users\volker` recursively.
- In `thermal_simulation_IHP`, model folders are generated: change `build_models.py`, not the generated files.
