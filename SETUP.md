# Setup: what you need before you reproduce the test cases

The test cases in this repo use several tools that live outside it. This file says which tools, where to get them,
and how to tell the scripts where they are. It works the same on Windows and Linux; only the commands differ.

## What the test cases use

```text
 test case scripts (this repo)
   │
   ├── Python venv ......... gds2palace, setupEM, gds_viewer, pyvista   builds the model, reads results, plots
   ├── KLayout ............. with the IHP-Open-PDK                       makes the transistor layouts (pcells)
   ├── klayout_em_export ... a KLayout package, run headless            thermal export of a layout
   └── Elmer ............... ElmerGrid, ElmerSolver                      solves the thermal model
```

| Tool | Where to get it | Version used here |
| --- | --- | --- |
| Python packages | PyPI: `gds2palace`, `setupEM`, `gds-viewer`, `pyvista`, `meshio` (and `gds2palace-mcp` for Claude Code) | Python 3.13, gds2palace after 0.13.3, with `util_thermal_devices` (the R_corr formulas; until released, branch `thermal-devices` of the fork; the test cases ran on 0.13.2; whole tape-out layouts need 0.13.3), setupEM 0.22.0 or later |
| KLayout | <https://www.klayout.de> | 0.30.12 |
| IHP-Open-PDK | <https://github.com/IHP-GmbH/IHP-Open-PDK>, branch `dev` | commit 0d4bb622 |
| klayout_em_export | KLayout's package manager, or <https://github.com/VolkerMuehlhaus/klayout_em_export> | commit ae8b3f5 |
| Elmer | <https://www.elmerfem.org>, sources at <https://github.com/ElmerCSC/elmerfem> | 26.2 |

The stackup is not on this list: each test case keeps its own copy.

## Step 1: Python

Make a virtual environment and install the packages. The folder of the venv is up to you.

Windows (PowerShell):

```powershell
python -m venv D:\venv\palace
D:\venv\palace\Scripts\activate
pip install gds2palace setupEM gds-viewer pyvista meshio gds2palace-mcp
```

Linux:

```bash
python3 -m venv ~/venv/palace
source ~/venv/palace/bin/activate
pip install gds2palace setupEM gds-viewer pyvista meshio gds2palace-mcp
```

setupEM also installs PySide6 for its GUIs. The test case scripts don't open windows, so a Linux server without a
display is fine.

## Step 2: KLayout, the PDK and klayout_em_export

Install KLayout from klayout.de.

- Windows: the installer puts `klayout_app.exe` into a folder of your choice. Add that folder to the PATH, or set
  the variable `KLAYOUT` to the executable (step 4).
- Linux: the packages for Ubuntu, Debian, Fedora and others install `klayout` on the PATH.

Then the plug-in klayout_em_export: in KLayout, **Tools > Manage Packages**, tab **Install New Packages**, select
**klayout_em_export**, press **Apply**, restart KLayout. KLayout puts the package into its `salt` folder
(`%USERPROFILE%\KLayout\salt` on Windows, `~/.klayout/salt` on Linux). The test case scripts look for it there.
Only if you use a clone of the plug-in somewhere else, tell them with `KLAYOUT_EM_EXPORT` (step 4).

Then the PDK, in any folder:

```bash
git clone https://github.com/IHP-GmbH/IHP-Open-PDK.git
cd IHP-Open-PDK && git checkout dev
```

For the exact layouts of the test cases, check out commit 0d4bb622 of the PDK. Newer commits should give the same
transistors, but the pcells can change.

## Step 3: Elmer

- Windows: the installer from elmerfem.org. It puts `ElmerGrid` and `ElmerSolver` on the PATH.
- Linux (Ubuntu): the Elmer team's PPA, or a build from source:

  ```bash
  sudo add-apt-repository ppa:elmer-csc-ubuntu/elmer-csc-ppa
  sudo apt install elmerfem-csc
  ```

Check with `ElmerSolver -v` in a new terminal.

## Step 4: Tell the scripts where the tools are

The scripts hold no paths to these tools. They find them on the PATH, in KLayout's package folder, or through
environment variables:

| Variable | Set it to | Needed |
| --- | --- | --- |
| `PDK_ROOT` | the IHP-Open-PDK folder (the one that contains `ihp-sg13g2`) | yes |
| `KLAYOUT` | the KLayout executable | only if KLayout is not on the PATH or in its usual install folder |
| `KLAYOUT_EM_EXPORT` | a klayout_em_export clone | only if it is not installed as a KLayout package |
| `GDS2PALACE_PYTHON` | the Python of the venv from step 1 | only for Claude Code (see below) |

`PDK_ROOT` is IHP's own variable; IHP's KLayout setup uses it too, together with `PDK=ihp-sg13g2`.

Windows: set them once for your user, then open a new terminal (and restart VS Code):

```powershell
setx PDK_ROOT "D:\github\IHP-Open-PDK"
setx GDS2PALACE_PYTHON "D:\venv\palace\Scripts\python.exe"
setx KLAYOUT "D:\KLayout\klayout_app.exe"     # only if needed, see the table
```

Linux: add them to `~/.bashrc`, then open a new terminal:

```bash
export PDK_ROOT=~/github/IHP-Open-PDK
export GDS2PALACE_PYTHON=~/venv/palace/bin/python
```

## Step 5: Check

With the venv active, in the folder of this repo:

```bash
python check_setup.py
```

It lists each package and tool with `ok` or `MISSING` and says what to do for each missing one. When it ends with
"Ready: all tools found." you can run the test cases.

## Step 6: Reproduce a test case

Each test case has a README with a section "How to repeat this". Run its commands in the test case folder, with the
venv active. The commands are written for bash: on Linux as they are, on Windows in Git Bash. Two differences:

- KLayout is `klayout` on Linux and `klayout_app` on Windows (or its full path, if it is not on the PATH).
- On Windows in PowerShell, a `cd ... && ... && cd ../..` line becomes three commands. `models/*/*` works as it is:
  `run_models.py` expands it itself.

Each model of a test case has its own folder, `models/<device>/<model>/`, with a copy of its layout. All models of a
test case share its stackup, named relative to the model folder (`../../../<stackup>.xml`), so the models run wherever
the repo is. setupThermal and `python -m setupEM.thermal_results` take these paths from the folder of the `.tsimcfg`
from setupEM 0.22.0 on; with an older setupEM, `check_setup.py` reports setupEM as MISSING and `build_models.py`
stops. `run_models.py` in the repo root meshes, solves and reads out model folders from any directory.

## Claude Code

The repo's `.mcp.json` starts the gds2palace MCP server with `GDS2PALACE_PYTHON`, or with `python` on the PATH if
that variable is not set. `CLAUDE.md` describes the tool locations on the machine where this repo was started (Windows,
`D:\`); on another machine, the environment variables above are what counts.
