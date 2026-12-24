# -*- mode: python ; coding: utf-8 -*-
# PyInstaller onedir spec: dist/DeFormer Studio/DeFormer Studio.exe + _internal/
# (small windowed launcher exe; shared Python/PyTorch/CUDA libraries live next to it).
from pathlib import Path
import os
from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parent

webview_datas, webview_binaries, webview_hidden = collect_all("webview")

datas = list(webview_datas) + [
    (str(ROOT / "static"), "static"),
    (str(ROOT / "docs" / "icon.ico"), "docs"),
    (str(ROOT / "vendor" / "deformer" / "LICENSE"), "vendor/deformer"),
    (str(ROOT / "vendor" / "deformer" / "README.md"), "vendor/deformer"),
]
binaries = list(webview_binaries)
hiddenimports = list(webview_hidden) + [
    "deformer",
    "deformer.model",
    "deformer.model.layers",
    "deformer.model.blocks",
    "deformer.model.deformer",
    "deformer.model.sparse",
    "deformer.inference",
    "torchaudio",
    "soundfile",
]

# Modules that are not used by the app and are not installed in the runtime venv.
excludes = [
    "tkinter", "pytest", "_pytest", "omegaconf", "matplotlib", "IPython",
    "jupyter", "notebook", "pandas", "scipy", "PyQt5", "PySide2", "PySide6",
    "gi", "objc",
]

a = Analysis(
    [str(ROOT / "desktop_app.py")],
    pathex=[str(ROOT), str(ROOT / "vendor" / "deformer")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

# On this machine PyInstaller's binary scan picked old MSVC/UCRT DLLs from an Eclipse
# Adoptium JDK on PATH (msvcp140 14.36). PyTorch's c10.dll then fails with WinError 1114.
# Drop everything sourced from a JDK and bundle the current Microsoft VC runtime instead.
jdk_tokens = ("adoptium", "jdk-")


def _not_jdk(entry) -> bool:
    text = " ".join(str(part) for part in entry).lower()
    return not any(token in text for token in jdk_tokens)


a.binaries = [entry for entry in a.binaries if _not_jdk(entry)]
_present = {Path(entry[0]).name.lower() for entry in a.binaries}
_sys32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
for _name in ("msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "concrt140.dll",
              "vcruntime140.dll", "vcruntime140_1.dll", "vcruntime140_threads.dll"):
    _src = _sys32 / _name
    if _src.exists() and _name.lower() not in _present:
        a.binaries.append((_name, str(_src), "BINARY"))

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="DeFormer Studio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "docs" / "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DeFormer Studio",
)
