"""Collects the license texts that have to travel with the installer (called by build.ps1).

    .venv\\Scripts\\python.exe tools\\collect_licenses.py "dist\\League Watcher\\licenses"

The installer bundles Python and several packages. Their licenses (BSD, MIT, PSF) ask that the
copyright notice and the license text come along with every binary copy. This script puts them
into one folder next to the app:

    LICENSE.txt, THIRD_PARTY_NOTICES.md      League Watcher itself and the list of third-party parts
    Python/                                  the interpreter
    <package>-<version>/                     every bundled package, straight from its distribution
    WebView2-SDK/                            Microsoft's libraries that pywebview brings along

The build stops if a bundled package has no license file, so a new dependency cannot slip in
without its text. Keep PACKAGES in step with the table in THIRD_PARTY_NOTICES.md.
"""
from __future__ import annotations

import shutil
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Everything PyInstaller packs into the app. "pyinstaller" stands for its bootloader, which is
# the .exe that starts the app.
PACKAGES = [
    "pywebview", "pythonnet", "clr_loader", "bottle", "proxy_tools", "cffi", "pycparser",
    "typing_extensions", "segno", "pyinstaller",
]

# Packages whose distribution carries no license file. The text written instead says only what
# the package itself declares.
NO_LICENSE_FILE = {
    "proxy_tools": "proxy_tools declares the MIT license in its package metadata and ships no license file.\n"
                   "Author according to the metadata: Jonathan Tushman.\n"
                   "Project: https://github.com/jtushman/proxy_tools\n",
}

LICENSE_NAMES = ("license", "licence", "copying", "notice", "authors")


def license_files(dist: metadata.Distribution) -> list[Path]:
    found = []
    for entry in dist.files or []:
        parts = entry.parts
        if not parts or not parts[0].endswith(".dist-info"):
            continue
        if entry.name.lower().startswith(LICENSE_NAMES):
            path = Path(dist.locate_file(entry))
            if path.is_file():
                found.append(path)
    return sorted(found)


def main(target: Path):
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)

    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE.txt")
    shutil.copyfile(ROOT / "THIRD_PARTY_NOTICES.md", target / "THIRD_PARTY_NOTICES.md")

    python = target / "Python"
    python.mkdir()
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        shutil.copyfile(python_license, python / "LICENSE.txt")
    else:
        version = ".".join(str(part) for part in sys.version_info[:2])
        (python / "LICENSE.txt").write_text(
            f"Python {version} is under the PSF License Agreement.\n"
            f"Full text: https://docs.python.org/{version}/license.html\n", encoding="utf-8", newline="\n")
        print(f"collect_licenses: no LICENSE.txt in {sys.base_prefix}, wrote a pointer instead")

    for name in PACKAGES:
        dist = metadata.distribution(name)
        folder = target / f"{name}-{dist.version}"
        folder.mkdir()
        files = license_files(dist)
        if files:
            for path in files:
                shutil.copyfile(path, folder / path.name)
        elif name in NO_LICENSE_FILE:
            (folder / "LICENSE.txt").write_text(NO_LICENSE_FILE[name], encoding="utf-8", newline="\n")
        else:
            sys.exit(f"collect_licenses: {name} {dist.version} has no license file in its distribution. "
                     f"Add its text by hand (NO_LICENSE_FILE) before building.")

    webview2 = target / "WebView2-SDK"
    webview2.mkdir()
    for path in sorted((ROOT / "build" / "licenses").glob("WebView2-SDK-*.txt")):
        shutil.copyfile(path, webview2 / path.name.removeprefix("WebView2-SDK-"))
    if not (webview2 / "LICENSE.txt").is_file():
        sys.exit("collect_licenses: build/licenses/WebView2-SDK-LICENSE.txt is missing.")

    count = sum(1 for path in target.rglob("*") if path.is_file())
    print(f"License texts: {count} files in {target}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
