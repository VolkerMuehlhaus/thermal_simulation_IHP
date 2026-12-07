# Zero-volume mesh elements in a whole-chip thermal model

A reproducer for tool issues, not a thermal study. While checking the coarse-model method on a real chip (the 60 GHz
power amplifier in `../../transistor_meshsize/npn13G2_coarse_model`, DETAILS.md), the whole-chip model (0.7 ×
0.75 mm) did not mesh:

- the export as it is: gmsh was still in the OCC boolean operations after 28 min (215,003 polygons, 99.9 % of them
  vias; 1,721 repeated openings in the Metal2 and Metal3 ground planes);
- with the ground-plane openings filled (`simplify_layout`, `fill_ground_holes`): meshed in under 5 min, but gds2palace
  stopped with 13 zero-volume elements in SiO2 (z 737–741 µm);
- with `meshsize_max` 25 µm instead of 100, as the error message suggests: gmsh's optimizer got stuck on one volume
  (17,885 swaps, worst element quality still 0);
- with the vias pre-merged (`simplify_layout`, `merge_vias`): the sliver count below didn't change (295 against 298).

The zero-volume elements sit around an octagonal structure (about 88 µm across, Metal3, TopMetal1 and TopMetal2 with
45° edges). This test case cuts 300 × 300 µm around it out of the chip's thermal export.

## The model

- `layout/octagon300_raw.gds`: the thermal export, clipped to the window; 48,080 shapes.
- `layout/octagon300_filled.gds`: the same after `fill_ground_holes`; 48,188 shapes.
- A dummy heat source in both, 5 × 5 µm on layer 210 (→ `Activ`, 1 mW), in the lower left corner, about 140 µm from
  the octagon. Its fine mesh must not reach the octagon: a 150 µm cut-out with the source at its centre, where the
  2 µm refinement covered the octagon, meshed. The export's other heat sources (layer 202, a resistor) are left out.
- Settings of the coarse model: vias merged at 2 µm with `fill_factor_correction`, `meshsize_max` 100 µm, 750 µm
  silicon, backside at 298 K, `refined_cellsize` 2 µm at the source.

## Result

| Model | Mesh (mesh only) |
| --- | --- |
| `octagon300_raw_h2` | **fails**: 13 zero-volume elements in SiO2, along the octagon's lower left 45° edge, (x, y) = (−113…−71, 274…304) µm, z = 738–744 µm; same result on a second run; 50 s |
| `octagon300_filled_h2` | meshes: 3,733 nodes, 30 s |

The failure depends on small details. An earlier filled cut-out of the same window, still with the resistor source
on layer 202 and the dummy source on 202, failed with 16 elements at other places around the octagon (for example
(−102.6, 339.2, 738.0) µm). The whole filled chip failed too. So the filled model passing here doesn't mean that
filling fixes it.

## What the geometry shows

Checked with a sliver metric (thin parts and narrow gaps per layer, and near-miss edges between layers that share a
z plane: parts of their XOR narrower than 0.1 µm), on the whole chip:

1. **Hairline cracks and spikes under 10 nm** along 45° edges, already in the original export: TopMetal2 44 spikes /
   48 cracks, TopMetal1 16 / 8, Metal3 6 / 8 (all vertices on the 5 nm grid). Each crack is a pair of nearly
   coincident edges that gmsh must resolve.
2. **Merged via blocks with staircase outlines** near the diagonal metal edges: `merge_polygon_size` grows each via by
   half the spacing, joins them and shrinks the result back, but doesn't clip it to the metal above and below. Next
   to a 45° metal edge, the block's steps end a few nm to 0.1 µm from that edge: about 300 near-miss pieces under
   0.1 µm. `merge_vias` of `simplify_layout` clips to the metal overlap, but makes the same steps (295 pieces).
3. The error message suggests a finer mesh. Here a finer `meshsize_max` made it worse: gmsh's optimizer no longer
   finished.

## Tool issues

Filed with a link to this folder (the tool repos are public, the layout is not attached):

- gds2palace: [VolkerMuehlhaus/gds2palace_ihp_sg13g2#131](https://github.com/VolkerMuehlhaus/gds2palace_ihp_sg13g2/issues/131)
- gds_prepare_for_EM: [VolkerMuehlhaus/gds_prepare_for_EM#18](https://github.com/VolkerMuehlhaus/gds_prepare_for_EM/issues/18)
- gds2palace_mcp: [VolkerMuehlhaus/gds2palace_mcp#22](https://github.com/VolkerMuehlhaus/gds2palace_mcp/issues/22)

## Open questions

- Does healing the layout (closing cracks and removing spikes under 10 nm, and pulling the merged via blocks back by
  about 0.2 µm from the metal edges) make the whole chip mesh?
- Is it the cracks or the via staircases? Healing one of them at a time in this cut-out would tell.

## How to repeat this

In this folder, with the venv active:

```bash
python build_models.py                                    # model folders from the committed layouts
python ../../../run_models.py --mesh-only models/octagon300/*
```

`python build_models.py --part cutout` makes the two layouts again. It needs the whole-chip exports, which are not in
the repo: `build_models.py --part mpa60` in `../../transistor_meshsize/npn13G2_coarse_model` (with `MPA60_GDS` set)
writes `layout/thermal_mpa60_trans.gds` there, and `simplify_layout` with `fill_ground_holes` (gds2palace MCP, or
`gds_simplify_for_em.run_simplify(..., fill_ground_holes=True)`) makes `thermal_mpa60_trans_filled.gds` from it.

Tools: gds2palace 0.13.2 (commit 2dcf7fc), gds2palace_mcp 0.11.1, setupEM 0.22.0, Elmer 26.2.

## Files

| File | What it is |
| --- | --- |
| `build_models.py` | the cut-outs (`--part cutout`) and the model folders |
| `SG13G2_FEM_200um.xml` | the stackup, a copy of the one in `../../transistor_meshsize/npn13G2_coarse_model` (from gds2palace `XML_stackup/latest/IHP`, commit b29ab36) |
| `layout/octagon300_raw.gds`, `layout/octagon300_filled.gds` | the two cut-outs, with the dummy source |
| `models/octagon300/octagon300_raw_h2/` | the failing model (no mesh file: gds2palace doesn't write it) |
| `models/octagon300/octagon300_filled_h2/` | the model that meshes, with its mesh |
