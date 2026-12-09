"""Download the full run of pa180_coarse_h2 and unpack it into models/pa180/pa180_coarse_h2/.

git holds the model and its small results. The full run adds what is too large for git: the gmsh mesh
(pa180_coarse_h2.msh), Elmer's mesh folder (mesh/) and the result field (thermal_results_t0001.vtu), about
400 MB unpacked. It is an asset of the release RELEASE_TAG of this repo. With it, setupThermal shows the
results without running anything: open models/pa180/pa180_coarse_h2/pa180_coarse_h2.tsimcfg, or view the field
with setupEM's field viewer (fieldViewer <..._data>/thermal_results_t0001.vtu --source elmer_thermal).

Run with any Python 3:  python get_full_run.py
It uses the GitHub CLI (gh) when it is installed, so that it works while the repo is private, else a plain
download. The archive is checked against its SHA-256 before it is unpacked; files of the same name are replaced.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

REPO = "VolkerMuehlhaus/thermal_simulation_IHP"
RELEASE_TAG = "pa180-full-run-2026-12-09"
ASSET = "pa180_coarse_h2_full_run.zip"
SHA256 = "fe68561c3b691fd21234e11a3701967df029880d008206290bc8f29a84a6adb7"
HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "models", "pa180")         # the archive holds the folder pa180_coarse_h2/


def download(folder):
    path = os.path.join(folder, ASSET)
    if shutil.which("gh"):
        subprocess.run(["gh", "release", "download", RELEASE_TAG, "-R", REPO, "-p", ASSET, "-D", folder],
                       check=True)
    else:
        url = f"https://github.com/{REPO}/releases/download/{RELEASE_TAG}/{ASSET}"
        print("downloading", url)
        urllib.request.urlretrieve(url, path)
    return path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = download(folder)
        got = sha256(path)
        if got != SHA256:
            sys.exit(f"{ASSET}: SHA-256 {got}, expected {SHA256}")
        with zipfile.ZipFile(path) as z:
            z.extractall(TARGET)
            print(f"unpacked {len(z.namelist())} files into {os.path.relpath(TARGET, HERE)}")


if __name__ == "__main__":
    main()
