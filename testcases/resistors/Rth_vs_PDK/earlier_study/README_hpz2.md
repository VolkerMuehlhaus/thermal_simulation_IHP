# Resistor thermal resistance: poly heads, Metal1 leads, cooled terminals (DUT sizes)

Follow-up of ../resistor_dut_routed, which left out the resistors' poly heads (README there).

## Why this folder

In ../resistor_dut_routed the heated body was the PolyRes box only. The pcells' poly heads under the contacts
(GatPoly outside the body, 0.35-0.43 µm long) were not modelled, so the body reached its contacts only through
0.07-0.15 µm of oxide (1 W/mK). That model barely let heat out through the terminals: holding them at 300 K
lowered Rth by only 3-8 %, less than the 8 µm strips. Here the heads are added as unheated HEAT_RESISTOR volumes
(poly, k 20, the body's z range and mesh), on GDS 204, as in overlay_test/conv_passiveheads.

## Variants (all with heads)

- `no_strips/`: the resistor alone.
- `strips/`: one Metal1 strip per terminal, 8 µm wide, 50 µm long, from the inner edge of the Metal1 head outwards.
- `isothermal/`: no strips, both terminals' Metal1 heads held at 300 K (top and bottom face): the ideal lead,
  i.e. the lowest Rth that cooling through the terminals can give.

Resistors, stackup, power, mesh and evaluation as in ../resistor_dut_routed (rhigh / rppd / rsil at DUT1-DUT4,
0.5×0.5, 1×1, 1×4, 4×4 µm; SiO2 k 1 W/mK; 750 µm silicon; 10 mW in the body; source and head mesh 0.125 and
0.0625 µm, Rth extrapolated). `run.sh`, `run_iso.sh`, `compare.py` -> `compare.txt`.

## Result (`compare.txt`, rhigh; rppd within 1 %, rsil a few % cooler)

| DUT (w × l) | PDK K/W | FEM/PDK, no strips | 8 µm strips | terminals at 300 K | without heads, strips |
|---|---|---|---|---|---|
| DUT1 0.5×0.5 | 181818 | 0.78 | 0.52 | 0.50 | 1.19 |
| DUT2 1×1 | 71429 | 1.11 | 0.72 | 0.67 | 1.36 |
| DUT3 1×4 | 22727 | 1.69 | 1.48 | 1.44 | 1.74 |
| DUT4 4×4 | 7812 | 1.94 | 1.58 | 1.44 | 1.92 |

- The heads matter most: on their own they lower Rth by 41 % (DUT1) to 8 % (DUT4) against the model without them.
- With heads, the terminals carry much of the heat of short resistors. 8 µm strips already take DUT1/DUT2 to
  0.52/0.72 of the PDK value, close to the ideal of 300 K terminals (0.50/0.67): the leads beyond the first tens
  of µm hardly matter.
- The trend over size does not match the PDK formula: the FEM is below the PDK for small resistors with leads and
  1.4-1.9 times above it for the larger ones, even with ideal terminals. Routing can explain the small DUTs, not
  the large ones; for those the oxide below the body (k 1 W/mK assumed) still sets the result.

## Bug found on the way (gds2palace)

`add_thermal_boundaries()` assigned the face list per polygon, so a constant-temperature layer with several
polygons kept only the last one's boundary. The first isothermal run here (both heads on 203) had only the upper
terminal at 300 K; its result is kept in `bug_one_terminal/`. Rerun with one layer per terminal (203, 205).
Fixed in gds2palace dev (working copy, 2026-11-24) with `tests/test_thermal_boundaries.py`.

## Limits

- Mesh step 0.125 -> 0.0625 µm: up to 5 % for DUT1, 1-2 % for DUT3/DUT4.
- The real test structure (two resistors in series sharing the middle terminal, wide Metal1 areas, a pad
  structure next to it) is not available, so its routing and the mutual heating of the pair are not modelled.
