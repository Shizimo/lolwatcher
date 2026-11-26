# PyInstaller spec for League Watcher (folder build, no console window).
# Built by build.ps1 — run that instead of calling PyInstaller directly.
from pathlib import Path

ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "app.pyw")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "ui"), "ui"),
        (str(ROOT / "assets" / "icon.ico"), "assets"),
        (str(ROOT / "assets" / "icon.png"), "assets"),  # phone page icon
    ],
    excludes=["PIL", "tkinter", "unittest", "pydoc", "test"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="League Watcher",
    icon=str(ROOT / "assets" / "icon.ico"),
    version=str(ROOT / "build" / "version_info.txt"),
    console=False,
    upx=False,  # UPX-packed exes trigger more antivirus false positives
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    upx=False,
    name="League Watcher",
)
