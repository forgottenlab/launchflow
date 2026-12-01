"""Smoke-test a packaged LaunchFlow Professional release artifact.

This script does not read real user licenses, private keys, or hardware
identity files. The startup probe uses a temporary LOCALAPPDATA, leaves
LAUNCHFLOW_DATA_DIR unset, and plants only a synthetic invalid license
under that isolated tree. A frozen Professional release exe must therefore
choose LaunchFlow rather than LaunchFlow-Dev or LaunchFlow-Basic.

A short visible activation window may appear on the interactive desktop.
Prefer an already-built official artifact; this script does not invoke
PyInstaller unless --build is passed. Building does not require a real
.lic file.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.app_info import APP_VERSION
from shared.app_paths import APP_DATA_ENV, APP_SUBDIRECTORIES
from tools.package_basic_public_release import (
    DEFAULT_PROFESSIONAL_EXE_NAME,
    SHA256_FILENAME,
    parse_sha256_file,
    public_basic_asset_name,
    public_professional_asset_name,
    sha256_digest,
)
from tools.validate_basic_release_smoke import (
    _inspect_window_names,
    _read_text,
    _related_pids,
)
from tools.validate_release_smoke import _check_forbidden_release_files, _stop_process_tree


REQUIRED_LOG_MARKERS = ("License check result: invalid_signature",)
VISIBLE_REQUIRED_NAMES = ("Launch Flow 激活", "Launch Flow 离线激活")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _resolve_professional_exe(explicit: Path | None) -> Path:
    if explicit is not None:
        path = Path(explicit)
        require(path.is_file(), f"Professional release exe not found: {path}")
        return path
    candidates = (
        PROJECT_ROOT / "dist" / public_professional_asset_name(),
        PROJECT_ROOT / "dist" / DEFAULT_PROFESSIONAL_EXE_NAME,
    )
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Professional release exe not found. Build it with "
        "python tools/build_editor_release.py --edition professional --non-interactive "
        "or pass --exe"
    )


def _check_public_package_helpers() -> None:
    require(APP_VERSION == "0.2.0-beta.1", f"APP_VERSION is not the public version: {APP_VERSION}")
    require(
        public_professional_asset_name() == "LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe",
        "public Professional asset name drifted",
    )
    require(
        public_basic_asset_name() == "LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe",
        "public Basic asset name drifted",
    )


def _require_sha256_for_artifact(sha_file: Path, artifact: Path) -> None:
    require(sha_file.is_file(), f"public SHA256.txt is missing next to {artifact}")
    entries = parse_sha256_file(sha_file)
    by_name = {name: digest for digest, name in entries}
    digest = sha256_digest(artifact)
    require(artifact.name in by_name, f"SHA256.txt does not list {artifact.name}")
    require(by_name[artifact.name] == digest, f"SHA256.txt does not match {artifact.name}")
    listed = []
    for name in (public_basic_asset_name(), public_professional_asset_name()):
        sibling = artifact.parent / name
        if sibling.is_file():
            listed.append(sibling)
    if len(listed) == 2:
        expected = [(sha256_digest(path), path.name) for path in listed]
        require(entries == expected, "combined SHA256.txt does not list both public assets in order")


def _write_synthetic_invalid_license(licenses_dir: Path) -> None:
    licenses_dir.mkdir(parents=True, exist_ok=True)
    (licenses_dir / "license.lic").write_text(
        json.dumps(
            {
                "license_id": "example-license",
                "tester_name": "Smoke Test",
                "machine_id": "EXAMPLE-MACHINE-ID",
                "edition": "beta",
                "expire_at": "2099-01-01 00:00:00",
                "created_at": "2026-01-01 00:00:00",
                "signature": "AA==",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def _short_professional_startup_probe(exe_path: Path, timeout_seconds: float = 20.0) -> dict[str, object]:
    probe_root = Path(tempfile.gettempdir()) / f"launchflow-professional-release-smoke-{os.getpid()}-{uuid.uuid4().hex}"
    desktop_dir = probe_root / "desktop"
    local_app_data = probe_root / "LocalAppData"
    desktop_dir.mkdir(parents=True)
    local_app_data.mkdir(parents=True)
    desktop_exe = desktop_dir / exe_path.name
    shutil.copy2(exe_path, desktop_exe)

    professional_root = local_app_data / "LaunchFlow"
    basic_root = local_app_data / "LaunchFlow-Basic"
    professional_dev_root = local_app_data / "LaunchFlow-Dev"
    basic_dev_root = local_app_data / "LaunchFlow-Basic-Dev"
    _write_synthetic_invalid_license(professional_root / "licenses")

    env = os.environ.copy()
    env.pop(APP_DATA_ENV, None)
    env["LOCALAPPDATA"] = str(local_app_data)
    env.pop("QT_QPA_PLATFORM", None)

    log_path = professional_root / "logs" / "launchflow.log"
    proc: subprocess.Popen | None = None
    inspection: dict[str, object] = {}
    try:
        proc = subprocess.Popen([str(desktop_exe)], cwd=str(desktop_dir), env=env)
        deadline = time.monotonic() + timeout_seconds
        log_text = ""
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise AssertionError(f"Professional release exe exited early with code {proc.returncode}")
            if all((professional_root / name).is_dir() for name in APP_SUBDIRECTORIES):
                log_text = _read_text(log_path)
                if all(marker in log_text for marker in REQUIRED_LOG_MARKERS):
                    break
            time.sleep(0.25)
        else:
            missing = [name for name in APP_SUBDIRECTORIES if not (professional_root / name).is_dir()]
            raise AssertionError(
                "Professional release startup did not initialize LaunchFlow: "
                f"missing={missing}; log={log_path if log_path.is_file() else 'absent'}"
            )

        require(professional_root.is_dir(), "Professional release did not use LaunchFlow")
        require(not basic_root.exists(), "Professional release created the Basic data directory")
        require(not professional_dev_root.exists(), "Professional release used LaunchFlow-Dev instead of the release data dir")
        require(not basic_dev_root.exists(), "Professional release created LaunchFlow-Basic-Dev")
        log_text = _read_text(log_path)
        for marker in REQUIRED_LOG_MARKERS:
            require(marker in log_text, f"Professional log is missing {marker!r}")

        remaining = max(2.0, deadline - time.monotonic())
        inspection = _inspect_window_names(proc.pid, remaining, desktop_exe)
        require(bool(inspection.get("found")), "Professional activation window was not found")
        visible = [str(name) for name in inspection.get("visible_names") or []]
        window_title = str(inspection.get("window") or "")
        named = set(visible)
        named.add(window_title)
        require(
            any(expected in named for expected in VISIBLE_REQUIRED_NAMES),
            f"visible Professional window is missing activation title; visible={visible!r} window={window_title!r}",
        )

        related = _related_pids(proc.pid, desktop_exe)
        _stop_process_tree(proc)
        for extra_pid in related:
            subprocess.run(["taskkill", "/PID", str(extra_pid), "/T", "/F"], capture_output=True, check=False)
        proc = None
        desktop_entries = sorted(path.name for path in desktop_dir.iterdir())
        require(desktop_entries == [desktop_exe.name], f"desktop directory polluted: {desktop_entries}")
    finally:
        if proc is not None:
            _stop_process_tree(proc)
        shutil.rmtree(probe_root, ignore_errors=True)

    return {
        "data_dir": "LaunchFlow",
        "log": "invalid synthetic signature rejected; activation window remained alive",
        "window": inspection.get("window"),
        "visible_names": inspection.get("visible_names"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=None, help="Packaged Professional exe to probe")
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build LaunchFlow.exe first (slow; official builds should pass --exe instead)",
    )
    args = parser.parse_args(argv)

    _check_public_package_helpers()
    if args.build:
        from tools.build_editor_release import (
            build_editor_release,
            clean_old_build,
            ensure_pyinstaller,
            ensure_runtime_data,
        )

        ensure_pyinstaller()
        clean_old_build(PROJECT_ROOT, "LaunchFlow")
        entry_script = PROJECT_ROOT / "editor" / "main.py"
        ensure_runtime_data(PROJECT_ROOT, entry_script=entry_script)
        exe_path = build_editor_release(PROJECT_ROOT, "LaunchFlow", entry_script=entry_script)
    else:
        exe_path = _resolve_professional_exe(args.exe)

    _check_forbidden_release_files(exe_path.parent)
    public_name = public_professional_asset_name()
    public_exe = exe_path.parent / public_name
    if exe_path.name == public_name or public_exe.is_file():
        hashed = public_exe if public_exe.is_file() else exe_path
        _require_sha256_for_artifact(hashed.parent / SHA256_FILENAME, hashed)

    probe = _short_professional_startup_probe(exe_path)
    print("professional release smoke ok")
    print(f"exe_path={exe_path}")
    print(f"exe_size_bytes={exe_path.stat().st_size}")
    print(f"exe_sha256={sha256_digest(exe_path)}")
    print(f"app_version={APP_VERSION}")
    print("edition=professional")
    print("data_dir=LaunchFlow")
    print("license_check=synthetic_invalid_signature_rejected")
    print(f"probe={probe['log']}; window_may_have_appeared=yes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
