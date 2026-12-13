# Stackup with a field oxide of 1.4 W/(m K): one value under investigation

This folder is no test case. It holds one file, an SG13G2 stackup with other thermal conductivities of the oxide
than the default: the values that the note in
[`fundamentals`](../../fundamentals/material_properties/SiO2_thermal_conductivity.md) puts up for discussion.

**These values are not a result.** 1.4 W/(m K) for the field oxide is one data point that we investigate, to see
what it does to the simulated devices. It may not be the value the stackup ends up with.

| File | What it is |
| --- | --- |
| [`SG13G2_FEM_200um.xml`](SG13G2_FEM_200um.xml) | the SG13G2 stackup for gds2palace, with a field oxide layer |

## What differs from the stackup of the other test cases

Compared with `SG13G2_FEM_200um.xml` in [`../resistors/Rth_vs_PDK`](../resistors/Rth_vs_PDK/README.md) (the stackup
the transistor test cases use, with 1.0 W/(m K) in all oxide):

| | Stackup of the other test cases | This stackup |
| --- | --- | --- |
| Oxide between the polysilicon and the silicon, 0.4 µm | part of `SiO2`, 1.0 W/(m K) | a layer of its own, `FOX`, 1.4 W/(m K) (permittivity 3.95) |
| Oxide above it | `SiO2`, 1.0 W/(m K) | `SiO2`, 1.1 W/(m K), as the stackup variable `oxide_thermalcond` |
| Everything else (metals, vias, silicon with its temperature table) | | the same |

Both values are literature values (1.4 from Goodson 1993, 1.1 from Kleiner 1996); none was measured on IHP oxide,
and the literature gives a band for each (1.0 to 1.4 and 1.0 to 1.25).
The `fundamentals` note gives the sources and the bands.

## Who uses it

Each test case keeps its own copy of the stackup it uses, so nothing reads this file when a model is built. It is
the source of these copies:

| Test case | Its copy |
| --- | --- |
| [`../resistors/Rth_vs_PDK`](../resistors/Rth_vs_PDK/README.md) | `SG13G2_FEM_200um_fox.xml`, the stackup `fox` there |
| [`../chips/FMD_QNC_Stacked_180GHz_PA`](../chips/FMD_QNC_Stacked_180GHz_PA/README.md) | `SG13G2_FEM_200um.xml` |
| [`../chips/radar24_lo_core`](../chips/radar24_lo_core/README.md) | `SG13G2_FEM_200um.xml` |

What these values do to the resistors is the subject of `../resistors/Rth_vs_PDK`: Rth comes out 7 % to 21 %
lower. [`../resistors/Rth_vs_PDK_localFOX`](../resistors/Rth_vs_PDK_localFOX/README.md) then shows that field
oxide only under the resistors gives the same result, with a stackup of its own
(`SG13G2_FEM_200um_localFOX.xml`).

Not checked: what this stackup does to the transistor results. The transistor test cases, and the device data of
the coarse models, were made with the stackup without field oxide.
