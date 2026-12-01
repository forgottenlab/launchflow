"""Create the dual-edition public LaunchFlow GitHub Release assets.

This is a thin wrapper around tools/package_basic_public_release.py that
defaults to packaging both Basic and Professional public Windows assets
and a combined SHA256.txt. It does not tag, publish, or modify an
existing GitHub Release.
"""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.package_basic_public_release import main as package_main


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--edition" not in args:
        args = ["--edition", "both", *args]
    return package_main(args)


if __name__ == "__main__":
    raise SystemExit(main())
