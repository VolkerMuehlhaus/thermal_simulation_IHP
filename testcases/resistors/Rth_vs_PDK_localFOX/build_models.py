"""Build the models of the local field oxide check: the resistor models of ../Rth_vs_PDK again, with the field oxide
only under the resistors instead of as a layer everywhere.

Stackup lfox: SG13G2_FEM_200um_localFOX.xml. SiO2 at 1.1 W/(m K) from the EPI up; the derived layer FOX (GDS 315,
the resistor layers RHIGH, RPPD and RSIL grown by 2 um) is a drawn dielectric FOX_below_RES, 0.4 um on the EPI at
1.4 W/(m K). Compared with stackup fox of ../Rth_vs_PDK, where FOX is a 0.4 um layer under the whole model.

Everything else is taken from ../Rth_vs_PDK/build_models.py: its layouts (thermal exports in ../Rth_vs_PDK/layout),
the three variants a, s, t, the settings and h = 0.125, 0.0625 and 0.03125 um at the heated body. 108 models,
model name <type>_w<w>_l<l>_<variant>_lfox_h<h>, in models/<type>_w<w>_l<l>/.

Run with the palace venv:  python build_models.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "Rth_vs_PDK")
sys.path.insert(0, BASE)
import build_models as base  # noqa: E402
from build_models import testcase_tools  # noqa: E402

STACKUP = "lfox"
STACKUP_FILE = os.path.join(HERE, "SG13G2_FEM_200um_localFOX.xml")


if __name__ == "__main__":
    for pcell in base.TYPES:
        for w, l in base.SIZES:
            device = base.device_name(pcell, w, l)
            for variant in base.VARIANTS:
                gds = base.thermal_gds(device, variant)
                for h in base.H_FINE:
                    config, _ = testcase_tools.thermalmap_config(gds, base.T_BACKSIDE)
                    source, = [r for r in config["thermal"] if r["type"] == "source"]
                    source["power"] = base.POWER
                    if variant == "t":
                        config["thermal"].append({"source_layernum": base.TERMINALS, "target_layername": "Metal1",
                                                  "type": "constanttemp", "temp": base.T_BACKSIDE})
                    values = dict(config["saved_values"])
                    values.update(base.SETTINGS)
                    values["refined_cellsize"] = h
                    model = base.model_name(device, variant, STACKUP, h)
                    testcase_tools.write_model(HERE, device, model, config, values, gds, STACKUP_FILE)
                    print(f"  models/{device}/{model}")
