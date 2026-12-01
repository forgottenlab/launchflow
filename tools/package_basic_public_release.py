"""Create public LaunchFlow GitHub Release assets and SHA256.txt.

The official editor packager still writes dist/LaunchFlow.exe and
dist/LaunchFlow-Basic.exe. This helper copies those executables to the
versioned public names used on GitHub Releases and writes a SHA256.txt in
the same format as v0.1.0-beta.2: uppercase digest, a blank line, then the
filename, with CRLF line endings. When both editions are packaged together,
SHA256.txt lists both files using that same per-file block.

The Basic-only entry point remains available. It does not tag, publish, or
modify an existing GitHub Release.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.app_info import APP_VERSION


PUBLIC_BASIC_ASSET_TEMPLATE = "LaunchFlow-Basic-v{version}-win-x64.exe"
PUBLIC_PROFESSIONAL_ASSET_TEMPLATE = "LaunchFlow-Professional-v{version}-win-x64.exe"
DEFAULT_BASIC_EXE_NAME = "LaunchFlow-Basic.exe"
DEFAULT_PROFESSIONAL_EXE_NAME = "LaunchFlow.exe"
SHA256_FILENAME = "SHA256.txt"
PUBLIC_EDITIONS = ("basic", "professional", "both")


def _version_value(version: str | None = None) -> str:
    value = str(version or APP_VERSION).strip()
    if not value:
        raise ValueError("a non-empty version is required for the public asset name")
    return value


def public_basic_asset_name(version: str | None = None) -> str:
    """Return the public Basic asset filename for a version string."""

    return PUBLIC_BASIC_ASSET_TEMPLATE.format(version=_version_value(version))


def public_professional_asset_name(version: str | None = None) -> str:
    """Return the public Professional asset filename for a version string."""

    return PUBLIC_PROFESSIONAL_ASSET_TEMPLATE.format(version=_version_value(version))


def sha256_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest().upper()


def _artifact_list(artifacts: Path | Sequence[Path]) -> list[Path]:
    if isinstance(artifacts, (str, Path)):
        paths = [Path(artifacts)]
    else:
        paths = [Path(item) for item in artifacts]
    if not paths:
        raise ValueError("at least one artifact is required for SHA256.txt")
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(f"release artifact not found: {path}")
        if path.name in {"", ".", ".."} or "/" in path.name or "\\" in path.name:
            raise ValueError(f"invalid release artifact filename: {path.name!r}")
    return paths


def sha256_file_text(artifacts: Path | Sequence[Path]) -> str:
    """Return SHA256.txt text for one or more artifacts.

    Each entry is uppercase digest, a blank line, then the filename.
    Multiple entries are separated by a blank line. The last filename is
    not followed by an extra trailing newline, matching the historical
    single-file format.
    """

    blocks = [f"{sha256_digest(path)}\r\n\r\n{path.name}" for path in _artifact_list(artifacts)]
    return "\r\n\r\n".join(blocks)


def parse_sha256_file(path: Path) -> list[tuple[str, str]]:
    """Parse SHA256.txt into (digest, filename) entries."""

    raw = Path(path).read_bytes()
    text = raw.decode("ascii")
    parts = text.split("\r\n\r\n")
    if len(parts) < 2 or len(parts) % 2 != 0:
        raise ValueError(f"SHA256.txt is not in the expected digest/filename format: {path}")
    entries: list[tuple[str, str]] = []
    for index in range(0, len(parts), 2):
        digest = parts[index]
        name = parts[index + 1]
        if len(digest) != 64 or any(char not in "0123456789ABCDEF" for char in digest):
            raise ValueError(f"SHA256.txt has an invalid digest for entry {index // 2}: {path}")
        if not name or "\r" in name or "\n" in name or "/" in name or "\\" in name:
            raise ValueError(f"SHA256.txt has an invalid filename for entry {index // 2}: {path}")
        entries.append((digest, name))
    return entries


def write_sha256_file(artifacts: Path | Sequence[Path], output: Path | None = None) -> Path:
    """Write SHA256.txt as uppercase digest, a blank line, then the filename."""

    paths = _artifact_list(artifacts)
    target = Path(output) if output is not None else paths[0].parent / SHA256_FILENAME
    target.write_bytes(sha256_file_text(paths).encode("ascii"))
    return target


def _copy_public_asset(source_exe: Path, public_name: str, dist_dir: Path | None) -> Path:
    source = Path(source_exe)
    if not source.is_file():
        raise FileNotFoundError(f"editor executable not found: {source}")
    destination_dir = Path(dist_dir) if dist_dir is not None else source.parent
    destination_dir.mkdir(parents=True, exist_ok=True)
    public_exe = destination_dir / public_name
    shutil.copy2(source, public_exe)
    return public_exe


def package_basic_public_release(
    source_exe: Path,
    dist_dir: Path | None = None,
    *,
    version: str | None = None,
) -> tuple[Path, Path, str]:
    """Copy LaunchFlow-Basic.exe to the public asset name and write SHA256.txt."""

    public_exe = _copy_public_asset(source_exe, public_basic_asset_name(version), dist_dir)
    sha_path = write_sha256_file(public_exe, public_exe.parent / SHA256_FILENAME)
    return public_exe, sha_path, sha256_digest(public_exe)


def package_professional_public_release(
    source_exe: Path,
    dist_dir: Path | None = None,
    *,
    version: str | None = None,
) -> tuple[Path, Path, str]:
    """Copy LaunchFlow.exe to the public Professional asset name and write SHA256.txt."""

    public_exe = _copy_public_asset(source_exe, public_professional_asset_name(version), dist_dir)
    sha_path = write_sha256_file(public_exe, public_exe.parent / SHA256_FILENAME)
    return public_exe, sha_path, sha256_digest(public_exe)


def package_dual_public_release(
    basic_exe: Path,
    professional_exe: Path,
    dist_dir: Path,
    *,
    version: str | None = None,
) -> tuple[Path, Path, Path]:
    """Copy both edition executables and write a combined SHA256.txt.

    The combined file lists Basic first, then Professional, using the same
    per-file SHA256.txt block as a single-edition package.
    """

    destination_dir = Path(dist_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    public_basic = _copy_public_asset(basic_exe, public_basic_asset_name(version), destination_dir)
    public_professional = _copy_public_asset(
        professional_exe,
        public_professional_asset_name(version),
        destination_dir,
    )
    sha_path = write_sha256_file(
        (public_basic, public_professional),
        destination_dir / SHA256_FILENAME,
    )
    return public_basic, public_professional, sha_path


def _build_edition_exe(project_root: Path, edition: str) -> Path:
    from tools.build_editor_release import (
        basic_editor_entry_script,
        build_editor_release,
        clean_old_build,
        ensure_pyinstaller,
        ensure_runtime_data,
    )

    ensure_pyinstaller()
    if edition == "basic":
        exe_name = "LaunchFlow-Basic"
        entry_script = basic_editor_entry_script(project_root)
    elif edition == "professional":
        exe_name = "LaunchFlow"
        entry_script = project_root / "editor" / "main.py"
    else:
        raise ValueError(f"unsupported edition for a single build: {edition}")
    clean_old_build(project_root, exe_name)
    ensure_runtime_data(project_root, entry_script=entry_script)
    return build_editor_release(project_root, exe_name, entry_script=entry_script)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edition",
        choices=PUBLIC_EDITIONS,
        default="basic",
        help="Which public asset to package. Default remains Basic for compatibility.",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Build the selected editor executable(s) with tools/build_editor_release.py first",
    )
    parser.add_argument(
        "--exe",
        type=Path,
        default=None,
        help="Path to an already-built exe (Basic when --edition basic, Professional when --edition professional)",
    )
    parser.add_argument(
        "--basic-exe",
        type=Path,
        default=None,
        help="Path to an already-built LaunchFlow-Basic.exe (used by --edition both)",
    )
    parser.add_argument(
        "--professional-exe",
        type=Path,
        default=None,
        help="Path to an already-built LaunchFlow.exe (used by --edition both or professional)",
    )
    parser.add_argument(
        "--dist",
        type=Path,
        default=None,
        help="Directory for the public asset(s) and SHA256.txt (defaults to the exe directory)",
    )
    args = parser.parse_args(argv)

    if args.edition == "both":
        basic_exe = args.basic_exe or args.exe
        professional_exe = args.professional_exe
        if args.build:
            # clean_old_build wipes dist/, so copy each built exe to a
            # directory outside dist/ and build/ before the next edition.
            hold_root = Path(tempfile.mkdtemp(prefix="launchflow-public-staging-"))
            try:
                built_professional = _build_edition_exe(PROJECT_ROOT, "professional")
                professional_exe = hold_root / DEFAULT_PROFESSIONAL_EXE_NAME
                shutil.copy2(built_professional, professional_exe)
                built_basic = _build_edition_exe(PROJECT_ROOT, "basic")
                basic_exe = hold_root / DEFAULT_BASIC_EXE_NAME
                shutil.copy2(built_basic, basic_exe)
                dist_dir = Path(args.dist) if args.dist is not None else built_basic.parent
                public_basic, public_professional, sha_path = package_dual_public_release(
                    basic_exe,
                    professional_exe,
                    dist_dir,
                )
            finally:
                shutil.rmtree(hold_root, ignore_errors=True)
        else:
            if basic_exe is None:
                basic_exe = PROJECT_ROOT / "dist" / DEFAULT_BASIC_EXE_NAME
            if professional_exe is None:
                professional_exe = PROJECT_ROOT / "dist" / DEFAULT_PROFESSIONAL_EXE_NAME
            if args.dist is None:
                raise SystemExit("--dist is required when packaging both already-built executables")
            public_basic, public_professional, sha_path = package_dual_public_release(
                basic_exe,
                professional_exe,
                args.dist,
            )
        print("dual public release package ok")
        print(f"basic_source_exe={basic_exe}")
        print(f"professional_source_exe={professional_exe}")
        print(f"basic_public_exe={public_basic}")
        print(f"basic_public_exe_size_bytes={public_basic.stat().st_size}")
        print(f"professional_public_exe={public_professional}")
        print(f"professional_public_exe_size_bytes={public_professional.stat().st_size}")
        print(f"sha256_file={sha_path}")
        for digest, name in parse_sha256_file(sha_path):
            print(f"sha256={digest}  {name}")
        return 0

    if args.edition == "professional":
        source_exe = args.professional_exe or args.exe
        if args.build:
            source_exe = _build_edition_exe(PROJECT_ROOT, "professional")
        elif source_exe is None:
            source_exe = PROJECT_ROOT / "dist" / DEFAULT_PROFESSIONAL_EXE_NAME
        public_exe, sha_path, digest = package_professional_public_release(source_exe, args.dist)
        label = "professional"
    else:
        source_exe = args.basic_exe or args.exe
        if args.build:
            source_exe = _build_edition_exe(PROJECT_ROOT, "basic")
        elif source_exe is None:
            source_exe = PROJECT_ROOT / "dist" / DEFAULT_BASIC_EXE_NAME
        public_exe, sha_path, digest = package_basic_public_release(source_exe, args.dist)
        label = "basic"

    print(f"{label} public release package ok")
    print(f"source_exe={source_exe}")
    print(f"public_exe={public_exe}")
    print(f"public_exe_size_bytes={public_exe.stat().st_size}")
    print(f"sha256={digest}")
    print(f"sha256_file={sha_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
