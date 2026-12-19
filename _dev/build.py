"""Builds the portable app with PyInstaller in --onedir mode.

Run:      python _dev/build.py          (GitHub Actions runs the same)
Result:   dist/SpiritIslandRandomizer/SpiritIslandRandomizer.exe
          dist/SpiritIslandRandomizer-<version>-windows.zip   (the release)
          Start.bat in the project root finds the exe automatically.

Shipped: the code, content.json and the seal - none of the game's pictures
and no userdata. The app copies the pictures from the user's own game on the
first start (app/extract.py, hence UnityPy in the bundle).

Then a size and MD5 check run and write _dev/build-report.txt.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.version import APP_NAME, VERSION  # noqa: E402

NAME = "SpiritIslandRandomizer"
SEP = ";" if os.name == "nt" else ":"


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str]) -> None:
    print("\n$", " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"Aborted, exit code {result.returncode}")


def main() -> int:
    print(f"{APP_NAME} {VERSION} - Build (PyInstaller --onedir)")

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        raise SystemExit("PyInstaller is missing.  pip install -r _dev/requirements.txt")

    for folder in (ROOT / "build", ROOT / "dist"):
        if folder.exists():
            print(f"cleaning up {folder.name}/")
            shutil.rmtree(folder)

    run([
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean",
        "--onedir",
        "--windowed",                       # no console window in the background
        "--name", NAME,
        # content.json and the seal only: data/icons, boards and ships are
        # the game's art and stay out
        # (absolute: PyInstaller reads them relative to the spec in _dev/)
        "--add-data", f"{ROOT / 'data' / 'content.json'}{SEP}data",
        "--add-data", f"{ROOT / 'data' / 'app.ico'}{SEP}data",
        # the picture extractor and its native helpers
        "--collect-all", "UnityPy",
        "--collect-all", "texture2ddecoder",
        "--collect-all", "etcpak",
        "--collect-all", "astc_encoder",
        "--collect-all", "fmod_toolkit",
        "--collect-all", "tpk_ar",
        "--collect-all", "archspec",        # astc_encoder reads its CPU tables
        # Qt parts the app never uses
        *(x for m in ("PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
                      "PySide6.Qt3DCore", "PySide6.QtQuick", "PySide6.QtQml",
                      "PySide6.QtPdf", "PySide6.QtMultimedia", "tkinter",
                      # big libraries some optional UnityPy parts reach for
                      "numpy", "scipy", "pandas", "matplotlib", "lxml",
                      "cryptography", "IPython")
          for x in ("--exclude-module", m)),
        *(["--icon", str(ROOT / "data" / "app.ico")]  # the seal for the exe
          if (ROOT / "data" / "app.ico").is_file() else []),
        "--specpath", "_dev",
        "--workpath", "build",
        "--distpath", "dist",
        str(ROOT / "app" / "main.py"),
    ])

    out_dir = ROOT / "dist" / NAME
    exe = out_dir / (NAME + (".exe" if os.name == "nt" else ""))
    if not exe.exists():
        raise SystemExit(f"exe not found: {exe}")

    # also place content.json as an editable copy next to the exe
    target_data = out_dir / "data"
    target_data.mkdir(exist_ok=True)
    shutil.copy2(ROOT / "data" / "content.json", target_data / "content.json")
    (out_dir / "userdata").mkdir(exist_ok=True)

    # the release: one zip, folder inside, userdata left empty
    zip_path = ROOT / "dist" / f"{NAME}-{VERSION}-windows.zip"
    made = shutil.make_archive(str(zip_path.with_suffix("")), "zip",
                               root_dir=ROOT / "dist", base_dir=NAME)
    zip_path = Path(made)

    total = sum(f.stat().st_size for f in out_dir.rglob("*") if f.is_file())
    report = [
        f"{APP_NAME} {VERSION}",
        f"Build: {datetime.now():%Y-%m-%d %H:%M}",
        f"Python: {sys.version.split()[0]}",
        "",
        f"exe:        {exe.relative_to(ROOT)}",
        f"exe size:    {exe.stat().st_size:,} bytes",
        f"exe MD5:    {md5(exe)}",
        "",
        f"folder:     {out_dir.relative_to(ROOT)}",
        f"folder total: {total:,} bytes ({total / 1048576:.1f} MB)",
        f"files:      {sum(1 for f in out_dir.rglob('*') if f.is_file())}",
        "",
        f"zip:        {zip_path.relative_to(ROOT)}",
        f"zip size:    {zip_path.stat().st_size:,} bytes",
        f"zip MD5:    {md5(zip_path)}",
        "",
        "content.json also sits in dist/<App>/data/ and takes precedence -",
        "add new spirits there without rebuilding.",
    ]
    text = "\n".join(report)
    (ROOT / "_dev" / "build-report.txt").write_text(text + "\n", encoding="utf-8")
    print("\n" + text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
