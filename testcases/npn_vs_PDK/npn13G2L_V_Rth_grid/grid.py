"""The device grid of this test case, shared by make_cells.py (KLayout) and build_models.py (venv): plain Python.

CELLS: {cell name: (pcell, emitter length in um, Nx)}, cell name <pcell>_le<length>_Nx<Nx> as in ../npn13G2L_V_vs_PDK.
"""

LENGTHS = {"npn13G2L": (1.0, 1.5, 2.0, 2.5),
           "npn13G2V": (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)}
NX_MAX = {"npn13G2L": 4, "npn13G2V": 8}        # the pcells' RangeConstraint(1, ...)

CELLS = {f"{pcell}_le{le:g}_Nx{nx}": (pcell, le, nx)
         for pcell, lengths in LENGTHS.items() for le in lengths for nx in range(1, NX_MAX[pcell] + 1)}
