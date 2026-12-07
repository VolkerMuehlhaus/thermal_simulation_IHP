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

The zero-volume elements sit at an octagonal structure (about 88 µm across, Metal3, TopMetal1 and TopMetal2 with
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

Whether a given layout fails depends on details that change no geometry:

| Variant of `octagon300_raw` (mesh only) | Result |
| --- | --- |
| as committed | 13 zero-volume elements, twice |
| the same polygons in reverse order | meshes |
| Metal2 and Metal3 joined (5 polygons instead of 80, no fracture cut lines, same area) | 8 zero-volume elements, along another 45° edge (y − x = 317.3 µm) |
| every layer closed and opened at 20 nm ("healed"); the area of every layer stays exactly the same, only Metal2 and Metal3 are cut into pieces differently | meshes |
| healed, and the vias merged and clipped to the metal overlap shrunk by 0.2 µm | meshes, also in 5 of 5 random polygon orders |
| a random polygon order (stopped after the first of 5) | meshes |

An earlier filled cut-out of the same window (with a different dummy source and the export's resistor) failed with 16
elements, and the whole filled chip failed too. So one model that meshes proves nothing; a change to the layout has to
be checked over several polygon orders. The raw layout meshed in its one random order too, so the 5 of 5 of
the via variant doesn't show that the vias matter.

## The cause: metal edges stacked on one line

17 of the 18 failure points of the two failing variants above lie exactly on a 45° edge of the octagon (or the
horizontal edge next to it) that Metal3, TopMetal1 and TopMetal2 share: the three layers have their edges on the same
line to 1 nm (x + y = 193.385 µm on the lower left, y − x = 317.325 µm on the lower right). The 18th point is 4–7 µm
from those edges. The nearest via is at least 0.67 µm from every point.

The mesh points on these edges all lie in one vertical plane. With the coarse mesh (100 µm away from the source),
nothing else is there to break that plane, and gmsh's 3D Delaunay leaves flat tetrahedra between the stacked edges in
the oxide (z = 738–744 µm). Which of those it removes depends on the order of the entities, hence the table above.

Suspected first, and wrong:

- **Hairline cracks and spikes under 10 nm** along 45° edges (reported by a sliver check on the whole chip): in this
  window, closing and opening every layer at 20 nm doesn't change any area. The "cracks and spikes" were the check's
  own artefacts at the 45° corners of the miter offset.
- **Merged via blocks with staircase outlines** next to the diagonal metal edges: they exist (about 300 pieces under
  0.1 µm on the whole chip, with run-time or pre-merged vias), but the failure points aren't at vias.

What doesn't help:

- A finer `meshsize_max` (25 µm instead of 100) on the whole chip: gmsh's optimizer got stuck on one volume (17,885
  swaps, worst element quality still 0).
- On this cut-out, `gmsh.model.mesh.optimize("Netgen")` after the 3D mesh: access violation inside gmsh.
- HXT (`Mesh.Algorithm3D` 10) from the start: gmsh stops without a message during its Delaunay step.

## Tool issues

Filed with a link to this folder (the tool repos are public, the layout is not attached). Each has a comment that
corrects the first diagnosis (cracks and via staircases) to the stacked edges:

- gds2palace: [VolkerMuehlhaus/gds2palace_ihp_sg13g2#131](https://github.com/VolkerMuehlhaus/gds2palace_ihp_sg13g2/issues/131)
- gds_prepare_for_EM: [VolkerMuehlhaus/gds_prepare_for_EM#18](https://github.com/VolkerMuehlhaus/gds_prepare_for_EM/issues/18)
- gds2palace_mcp: [VolkerMuehlhaus/gds2palace_mcp#22](https://github.com/VolkerMuehlhaus/gds2palace_mcp/issues/22)

## Open questions

- Does moving one of the stacked layers' edges (e.g. TopMetal1 shrunk by 50 nm) make the model mesh, over several
  polygon orders? This was started and not finished.
- Would a local mesh refinement along edges that several layers share (a gmsh distance field) be a general fix for
  gds2palace?

The variants in the tables were made by hand (scripts not kept in the repo); `build_models.py` makes only the raw and
the filled cut-out.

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
