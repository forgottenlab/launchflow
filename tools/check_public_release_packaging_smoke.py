"""Validate public dual-edition packaging helpers without invoking PyInstaller.

This smoke does not build installers, does not read licenses or hardware
identity, and does not write into the real user LaunchFlow data directories.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from shared.app_info import APP_VERSION
from tools.package_basic_public_release import (
    SHA256_FILENAME,
    package_basic_public_release,
    package_dual_public_release,
    package_professional_public_release,
    parse_sha256_file,
    public_basic_asset_name,
    public_professional_asset_name,
    sha256_digest,
    sha256_file_text,
    write_sha256_file,
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    require(APP_VERSION == "0.2.0-beta.1", f"APP_VERSION must stay 0.2.0-beta.1: {APP_VERSION}")
    require(
        public_basic_asset_name() == "LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe",
        "public Basic asset name drifted",
    )
    require(
        public_professional_asset_name() == "LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe",
        "public Professional asset name drifted",
    )
    require(
        public_professional_asset_name("0.2.0-beta.1")
        == "LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe",
        "versioned public Professional asset name drifted",
    )

    with tempfile.TemporaryDirectory(prefix="launchflow-public-packaging-smoke-") as raw_tmp:
        tmp = Path(raw_tmp)
        basic_src = tmp / "LaunchFlow-Basic.exe"
        professional_src = tmp / "LaunchFlow.exe"
        basic_src.write_bytes(b"basic-public-fixture")
        professional_src.write_bytes(b"professional-public-fixture")

        single_dir = tmp / "basic-only"
        public_basic, sha_path, digest = package_basic_public_release(basic_src, single_dir)
        expected_single = f"{digest}\r\n\r\n{public_basic.name}".encode("ascii")
        require(sha_path.name == SHA256_FILENAME, "Basic SHA256 filename drifted")
        require(sha_path.read_bytes() == expected_single, "single-file SHA256.txt format drifted")
        require(sha256_file_text(public_basic).encode("ascii") == expected_single, "sha256_file_text drifted")
        require(parse_sha256_file(sha_path) == [(digest, public_basic.name)], "single-file SHA256 parse failed")

        professional_only = tmp / "professional-only"
        public_professional, prof_sha, prof_digest = package_professional_public_release(
            professional_src,
            professional_only,
        )
        require(
            public_professional.name == "LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe",
            "Professional public filename drifted",
        )
        require(
            prof_sha.read_bytes() == f"{prof_digest}\r\n\r\n{public_professional.name}".encode("ascii"),
            "Professional single-file SHA256.txt format drifted",
        )

        dual_dir = tmp / "dual"
        public_basic, public_professional, combined = package_dual_public_release(
            basic_src,
            professional_src,
            dual_dir,
        )
        expected_combined = (
            f"{sha256_digest(public_basic)}\r\n\r\n{public_basic.name}"
            f"\r\n\r\n{sha256_digest(public_professional)}\r\n\r\n{public_professional.name}"
        ).encode("ascii")
        require(combined.read_bytes() == expected_combined, "combined SHA256.txt format drifted")
        require(
            parse_sha256_file(combined)
            == [
                (sha256_digest(public_basic), public_basic.name),
                (sha256_digest(public_professional), public_professional.name),
            ],
            "combined SHA256 parse failed",
        )
        rewritten = write_sha256_file((public_basic, public_professional), tmp / "rewritten.txt")
        require(rewritten.read_bytes() == expected_combined, "write_sha256_file multi-file output drifted")

    print("public release packaging smoke ok")
    print(f"app_version={APP_VERSION}")
    print(f"basic_asset={public_basic_asset_name()}")
    print(f"professional_asset={public_professional_asset_name()}")
    print("sha256_format=uppercase-digest,blank-line,filename,CRLF,basic-then-professional")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
