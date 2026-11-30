"""Create the public LaunchFlow Basic GitHub Release asset and SHA256.txt.

The official editor packager still writes dist/LaunchFlow-Basic.exe. This
helper copies that executable to the versioned public name used on GitHub
Releases and writes a SHA256.txt in the same format as v0.1.0-beta.2.

It does not tag, publish, or attach a Professional build.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.app_info import APP_VERSION


PUBLIC_BASIC_ASSET_TEMPLATE = "LaunchFlow-Basic-v{version}-win-x64.exe"
DEFAULT_BASIC_EXE_NAME = "LaunchFlow-Basic.exe"
SHA256_FILENAME = "SHA256.txt"


def public_basic_asset_name(version: str | None = None) -> str:
    """Return the public Basic asset filename for a version string."""

    value = str(version or APP_VERSION).strip()
    if not value:
        raise ValueError("a non-empty version is required for the public Basic asset name")
    return PUBLIC_BASIC_ASSET_TEMPLATE.format(version=value)


def sha256_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest().upper()


def write_sha256_file(artifact: Path, output: Path | None = None) -> Path:
    """Write SHA256.txt as uppercase digest, a blank line, then the filename."""

    digest = sha256_digest(artifact)
    text = f"{digest}\r\n\r\n{artifact.name}"
    target = output if output is not None else artifact.parent / SHA256_FILENAME
    target.write_bytes(text.encode("ascii"))
    return target


def package_basic_public_release(
    source_exe: Path,
    dist_dir: Path | None = None,
    *,
    version: str | None = None,
) -> tuple[Path, Path, str]:
    """Copy LaunchFlow-Basic.exe to the public asset name and write SHA256.txt."""

    source = Path(source_exe)
    if not source.is_file():
        raise FileNotFoundError(f"Basic editor executable not found: {source}")

    destination_dir = Path(dist_dir) if dist_dir is not None else source.parent
    destination_dir.mkdir(parents=True, exist_ok=True)
    public_exe = destination_dir / public_basic_asset_name(version)
    shutil.copy2(source, public_exe)
    sha_path = write_sha256_file(public_exe, destination_dir / SHA256_FILENAME)
    return public_exe, sha_path, sha256_digest(public_exe)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build LaunchFlow-Basic.exe with tools/build_editor_release.py first",
    )
    parser.add_argument(
        "--exe",
        type=Path,
        default=None,
        help="Path to an already-built LaunchFlow-Basic.exe",
    )
    parser.add_argument(
        "--dist",
        type=Path,
        default=None,
        help="Directory for the public asset and SHA256.txt (defaults to the exe directory)",
    )
    args = parser.parse_args(argv)

    source_exe = args.exe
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
        source_exe = build_editor_release(
            PROJECT_ROOT,
            "LaunchFlow-Basic",
            entry_script=entry_script,
        )
    elif source_exe is None:
        source_exe = PROJECT_ROOT / "dist" / DEFAULT_BASIC_EXE_NAME

    public_exe, sha_path, digest = package_basic_public_release(
        source_exe,
        args.dist,
    )
    print("basic public release package ok")
    print(f"source_exe={source_exe}")
    print(f"public_exe={public_exe}")
    print(f"public_exe_size_bytes={public_exe.stat().st_size}")
    print(f"sha256={digest}")
    print(f"sha256_file={sha_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
