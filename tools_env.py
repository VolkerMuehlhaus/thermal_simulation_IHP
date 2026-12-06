"""Where the tools outside this repo are, from environment variables (see SETUP.md).

The test case scripts import this module instead of naming absolute paths. It works in normal Python and in KLayout's
Python (only os is used).

  PDK_ROOT            folder that contains ihp-sg13g2 (an IHP-Open-PDK checkout); the IHP standard variable
  KLAYOUT_EM_EXPORT   optional: klayout_em_export folder (tools/em_cli.py, tests/pdk_env.py); unset: the package
                      installed by KLayout's package manager, in KLayout's salt folder
  KLAYOUT             optional: KLayout executable; em_cli.py also searches the PATH and the usual install folders
"""
import os


def _folder(variable, must_contain, example):
    path = os.environ.get(variable, "")
    if not path:
        raise RuntimeError(f"Environment variable {variable} is not set. Set it to {example}. See SETUP.md in the "
                           f"repo root.")
    if not os.path.exists(os.path.join(path, must_contain)):
        raise RuntimeError(f"{variable} = {path}, but {must_contain} is not in it. Set it to {example}.")
    return os.path.normpath(path)


def pdk_root():
    """The IHP-Open-PDK folder that contains ihp-sg13g2."""
    return _folder("PDK_ROOT", "ihp-sg13g2", "the IHP-Open-PDK checkout (the folder that contains ihp-sg13g2)")


def pdk_sg13g2():
    return os.path.join(pdk_root(), "ihp-sg13g2")


def salt_folders():
    """KLayout's package folders (salt) on this machine: KLAYOUT_HOME/salt if set, else ~/KLayout/salt (Windows)
    and ~/.klayout/salt (Linux)."""
    homes = [os.environ.get("KLAYOUT_HOME", ""), os.path.join(os.path.expanduser("~"), "KLayout"),
             os.path.join(os.path.expanduser("~"), ".klayout")]
    return [os.path.join(h, "salt") for h in homes if h]


def klayout_em_export():
    """The klayout_em_export plug-in folder: KLAYOUT_EM_EXPORT if set, else the package that KLayout's package manager
    installed (salt/klayout_em_export)."""
    marker = os.path.join("tools", "em_cli.py")
    if os.environ.get("KLAYOUT_EM_EXPORT"):
        return _folder("KLAYOUT_EM_EXPORT", marker, "the klayout_em_export folder")
    for salt in salt_folders():
        path = os.path.join(salt, "klayout_em_export")
        if os.path.isfile(os.path.join(path, marker)):
            return os.path.normpath(path)
    raise RuntimeError("klayout_em_export not found. Install it in KLayout (Tools > Manage Packages), or set "
                       "KLAYOUT_EM_EXPORT to a clone of it. Looked in: " + ", ".join(salt_folders())
                       + ". See SETUP.md in the repo root.")


def em_cli():
    """klayout_em_export's headless command line tool (finds KLayout itself: KLAYOUT, PATH, usual install folders)."""
    return os.path.join(klayout_em_export(), "tools", "em_cli.py")


def use_klayout_em_export_pdk_loader():
    """Make klayout_em_export's PDK loader (tests/pdk_env.py) importable, for the same PDK as pdk_root(). The loader
    reads IHP_PDK_ROOT; it is set from PDK_ROOT unless already set."""
    os.environ.setdefault("IHP_PDK_ROOT", pdk_root())
    import sys
    tests = os.path.join(klayout_em_export(), "tests")
    if tests not in sys.path:
        sys.path.insert(0, tests)
