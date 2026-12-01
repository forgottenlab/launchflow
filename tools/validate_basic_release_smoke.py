"""Smoke-test a packaged LaunchFlow Basic release artifact.

This script does not build a Professional exe, does not read licenses or
hardware identity, and does not write to the real user LaunchFlow data
directories. The startup probe uses a temporary LOCALAPPDATA and leaves
LAUNCHFLOW_DATA_DIR unset, so a frozen Basic release exe must choose
LaunchFlow-Basic rather than LaunchFlow-Basic-Dev or LaunchFlow.

A short visible workbench window may appear on the interactive desktop.
Prefer an already-built official artifact; this script does not invoke
PyInstaller unless --build is passed.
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
    DEFAULT_BASIC_EXE_NAME,
    SHA256_FILENAME,
    parse_sha256_file,
    public_basic_asset_name,
    public_professional_asset_name,
    sha256_digest,
)
from tools.validate_release_smoke import _check_forbidden_release_files, _stop_process_tree


FORBIDDEN_LOG_MARKERS = (
    "License check result:",
    "Legacy migration:",
)
REQUIRED_LOG_MARKERS = ("工作台已启动。",)
VISIBLE_REQUIRED_NAMES = ("LaunchFlow Basic 工作台", "+ 应用", "+ 网页")
VISIBLE_FORBIDDEN_NAMES = ("+ 命令", "+ 等待")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _resolve_basic_exe(explicit: Path | None) -> Path:
    if explicit is not None:
        path = Path(explicit)
        require(path.is_file(), f"Basic release exe not found: {path}")
        return path
    candidates = (
        PROJECT_ROOT / "dist" / public_basic_asset_name(),
        PROJECT_ROOT / "dist" / DEFAULT_BASIC_EXE_NAME,
    )
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Basic release exe not found. Build it with "
        "python tools/build_editor_release.py --edition basic --non-interactive "
        "or pass --exe"
    )


def _check_public_package_helpers() -> None:
    require(APP_VERSION == "0.2.0-beta.1", f"APP_VERSION is not the public Basic version: {APP_VERSION}")
    require(
        public_basic_asset_name() == "LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe",
        "public Basic asset name drifted",
    )
    require(
        public_basic_asset_name("0.2.0-beta.1") == "LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe",
        "versioned public Basic asset name drifted",
    )


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _process_snapshot() -> list[dict[str, object]]:
    completed = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,ExecutablePath | ConvertTo-Json -Compress",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != 0 or not (completed.stdout or "").strip():
        return []
    data = json.loads(completed.stdout)
    if isinstance(data, dict):
        return [data]
    return list(data)


def _related_pids(root_pid: int, exe_path: Path | None = None) -> list[int]:
    snapshot = _process_snapshot()
    by_parent: dict[int, list[int]] = {}
    exe_pids: list[int] = []
    target = os.path.normcase(os.path.abspath(str(exe_path))) if exe_path is not None else ""
    for item in snapshot:
        pid = int(item.get("ProcessId") or 0)
        parent = int(item.get("ParentProcessId") or 0)
        if pid:
            by_parent.setdefault(parent, []).append(pid)
        path = str(item.get("ExecutablePath") or "")
        if target and path and os.path.normcase(os.path.abspath(path)) == target:
            exe_pids.append(pid)

    pids = [root_pid]
    queue = [root_pid]
    while queue:
        current = queue.pop(0)
        for child in by_parent.get(current, []):
            if child not in pids:
                pids.append(child)
                queue.append(child)
    for pid in exe_pids:
        if pid not in pids:
            pids.append(pid)
    return pids


def _inspect_window_names(pid: int, timeout_seconds: float, exe_path: Path | None = None) -> dict[str, object]:
    script = r"""
param([Parameter(Mandatory=$true)][string]$ProcessId, [int]$TimeoutMs)
$ProcessIds = @($ProcessId.Split(',') | ForEach-Object { [int]$_ })
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$deadline = [DateTime]::UtcNow.AddMilliseconds($TimeoutMs)
$root = [System.Windows.Automation.AutomationElement]::RootElement
$window = $null
$matchedId = 0
while ([DateTime]::UtcNow -lt $deadline) {
    foreach ($candidate in $ProcessIds) {
        $pidCond = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ProcessIdProperty,
            $candidate
        )
        $window = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $pidCond)
        if ($null -eq $window) {
            $window = $root.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $pidCond)
        }
        if ($null -ne $window) {
            $matchedId = $candidate
            break
        }
    }
    if ($null -ne $window) { break }
    Start-Sleep -Milliseconds 200
}
if ($null -eq $window) {
    @{ found = $false; window = ""; visible_names = @(); all_names = @() } | ConvertTo-Json -Compress
    exit 0
}
$condition = [System.Windows.Automation.Condition]::TrueCondition
$nodes = $window.FindAll([System.Windows.Automation.TreeScope]::Subtree, $condition)
$all = New-Object System.Collections.Generic.List[string]
$visible = New-Object System.Collections.Generic.List[string]
foreach ($node in $nodes) {
    $name = $node.Current.Name
    if ([string]::IsNullOrWhiteSpace($name)) { continue }
    $all.Add($name)
    if (-not $node.Current.IsOffscreen) {
        $visible.Add($name)
    }
}
@{
    found = $true
    window = $window.Current.Name
    visible_names = $visible
    all_names = $all
} | ConvertTo-Json -Compress -Depth 5
"""
    pids = _related_pids(pid, exe_path)
    script_path = Path(tempfile.gettempdir()) / f"launchflow-basic-uia-{os.getpid()}-{uuid.uuid4().hex}.ps1"
    script_path.write_text(script, encoding="utf-8")
    try:
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-File",
                str(script_path),
                "-ProcessId",
                ",".join(str(value) for value in pids),
                "-TimeoutMs",
                str(max(1, int(timeout_seconds * 1000))),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    finally:
        script_path.unlink(missing_ok=True)
    if completed.returncode != 0:
        raise RuntimeError(
            "UI Automation inspection failed: "
            + (completed.stderr or completed.stdout or f"exit {completed.returncode}")
        )
    raw = (completed.stdout or "").strip()
    if not raw:
        raise RuntimeError("UI Automation inspection returned no JSON")
    return json.loads(raw)


def _short_basic_startup_probe(exe_path: Path, timeout_seconds: float = 20.0) -> dict[str, object]:
    probe_root = Path(tempfile.gettempdir()) / f"launchflow-basic-release-smoke-{os.getpid()}-{uuid.uuid4().hex}"
    desktop_dir = probe_root / "desktop"
    local_app_data = probe_root / "LocalAppData"
    desktop_dir.mkdir(parents=True)
    local_app_data.mkdir(parents=True)
    desktop_exe = desktop_dir / exe_path.name
    shutil.copy2(exe_path, desktop_exe)

    env = os.environ.copy()
    env.pop(APP_DATA_ENV, None)
    env["LOCALAPPDATA"] = str(local_app_data)
    # A packaged release already bundles Qt plugins; do not point the probe
    # at a development interpreter plugin path.
    env.pop("QT_QPA_PLATFORM", None)

    basic_root = local_app_data / "LaunchFlow-Basic"
    professional_root = local_app_data / "LaunchFlow"
    basic_dev_root = local_app_data / "LaunchFlow-Basic-Dev"
    professional_dev_root = local_app_data / "LaunchFlow-Dev"
    log_path = basic_root / "logs" / "launchflow.log"
    proc: subprocess.Popen | None = None
    inspection: dict[str, object] = {}
    try:
        proc = subprocess.Popen([str(desktop_exe)], cwd=str(desktop_dir), env=env)
        deadline = time.monotonic() + timeout_seconds
        log_text = ""
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise AssertionError(f"Basic release exe exited early with code {proc.returncode}")
            if all((basic_root / name).is_dir() for name in APP_SUBDIRECTORIES):
                log_text = _read_text(log_path)
                if all(marker in log_text for marker in REQUIRED_LOG_MARKERS):
                    break
            time.sleep(0.25)
        else:
            missing = [name for name in APP_SUBDIRECTORIES if not (basic_root / name).is_dir()]
            raise AssertionError(
                "Basic release startup did not initialize LaunchFlow-Basic: "
                f"missing={missing}; log={log_path if log_path.is_file() else 'absent'}"
            )

        require(basic_root.is_dir(), "Basic release did not use LaunchFlow-Basic")
        require(not professional_root.exists(), "Basic release created the Professional data directory")
        require(not basic_dev_root.exists(), "Basic release used LaunchFlow-Basic-Dev instead of the release data dir")
        require(not professional_dev_root.exists(), "Basic release created LaunchFlow-Dev")
        log_text = _read_text(log_path)
        for marker in REQUIRED_LOG_MARKERS:
            require(marker in log_text, f"Basic workbench log is missing {marker!r}")
        for marker in FORBIDDEN_LOG_MARKERS:
            require(marker not in log_text, f"Basic release log contains Professional startup marker {marker!r}")
        require("License" not in log_text and "license" not in log_text, "Basic release log mentions licensing")

        remaining = max(2.0, deadline - time.monotonic())
        inspection = _inspect_window_names(proc.pid, remaining, desktop_exe)
        require(bool(inspection.get("found")), "Basic workbench window was not found")
        visible = [str(name) for name in inspection.get("visible_names") or []]
        window_title = str(inspection.get("window") or "")
        named = set(visible)
        named.add(window_title)
        for expected in VISIBLE_REQUIRED_NAMES:
            require(
                expected in named or expected in visible,
                f"visible Basic workbench is missing {expected!r}; visible={visible!r} window={window_title!r}",
            )
        for forbidden in VISIBLE_FORBIDDEN_NAMES:
            require(
                forbidden not in visible,
                f"visible Basic workbench still shows {forbidden!r}; visible={visible!r}",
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
        "data_dir": "LaunchFlow-Basic",
        "log": "workbench-started, no license check",
        "window": inspection.get("window"),
        "visible_names": inspection.get("visible_names"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=None, help="Packaged Basic exe to probe")
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build LaunchFlow-Basic.exe first (slow; official builds should pass --exe instead)",
    )
    args = parser.parse_args(argv)

    _check_public_package_helpers()
    if args.build:
        from tools.build_editor_release import (
            basic_editor_entry_script,
            build_editor_release,
            clean_old_build,
            ensure_pyinstaller,
            ensure_runtime_data,
        )

        ensure_pyinstaller()
        clean_old_build(PROJECT_ROOT, "LaunchFlow-Basic")
        entry_script = basic_editor_entry_script(PROJECT_ROOT)
        ensure_runtime_data(PROJECT_ROOT, entry_script=entry_script)
        exe_path = build_editor_release(PROJECT_ROOT, "LaunchFlow-Basic", entry_script=entry_script)
    else:
        exe_path = _resolve_basic_exe(args.exe)

    _check_forbidden_release_files(exe_path.parent)
    public_name = public_basic_asset_name()
    public_exe = exe_path.parent / public_name
    if exe_path.name == public_name or public_exe.is_file():
        hashed = public_exe if public_exe.is_file() else exe_path
        sha_file = hashed.parent / SHA256_FILENAME
        require(sha_file.is_file(), f"public SHA256.txt is missing next to {hashed}")
        entries = parse_sha256_file(sha_file)
        by_name = {name: digest for digest, name in entries}
        digest = sha256_digest(hashed)
        require(hashed.name in by_name, f"SHA256.txt does not list {hashed.name}")
        require(by_name[hashed.name] == digest, f"SHA256.txt does not match {hashed.name}")
        listed = []
        for name in (public_basic_asset_name(), public_professional_asset_name()):
            sibling = hashed.parent / name
            if sibling.is_file():
                listed.append(sibling)
        if len(listed) == 2:
            expected = [(sha256_digest(path), path.name) for path in listed]
            require(entries == expected, "combined SHA256.txt does not list both public assets in order")

    probe = _short_basic_startup_probe(exe_path)
    print("basic release smoke ok")
    print(f"exe_path={exe_path}")
    print(f"exe_size_bytes={exe_path.stat().st_size}")
    print(f"exe_sha256={sha256_digest(exe_path)}")
    print(f"app_version={APP_VERSION}")
    print("edition=basic")
    print("data_dir=LaunchFlow-Basic")
    print("license_check=absent")
    print("command_wait_buttons=absent")
    print(f"probe={probe['log']}; window_may_have_appeared=yes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
