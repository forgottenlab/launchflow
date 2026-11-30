"""Align PyInstaller Qt plugin collection with the imported PySide6 package.

A sidecar qt6.conf next to some Windows interpreters can make
QLibraryInfo point at a different Qt than the imported PySide6 wheel.
The official hook then collects mismatched platform plugins. This hook
patches the shared Qt library info first, then applies the official
PySide6 hook.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import PyInstaller
import PySide6
from PyInstaller.utils.hooks.qt import pyside6_library_info


def _align_qt_paths_with_imported_pyside6() -> None:
    if pyside6_library_info.version is None:
        return
    pyside_root = Path(PySide6.__file__).resolve().parent
    plugins = pyside_root / "plugins"
    if not plugins.is_dir():
        return
    pyside6_library_info.location["PrefixPath"] = str(pyside_root)
    pyside6_library_info.location["PluginsPath"] = str(plugins)
    pyside6_library_info.qt_lib_dir = pyside_root
    pyside6_library_info.qt_inside_package = True


_align_qt_paths_with_imported_pyside6()

_official = Path(PyInstaller.__file__).resolve().parent / "hooks" / "hook-PySide6.py"
_spec = importlib.util.spec_from_file_location("_launchflow_official_hook_pyside6", _official)
if _spec is None or _spec.loader is None:
    raise RuntimeError(f"cannot load official PySide6 hook: {_official}")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
hiddenimports = getattr(_module, "hiddenimports", [])
binaries = getattr(_module, "binaries", [])
datas = getattr(_module, "datas", [])
