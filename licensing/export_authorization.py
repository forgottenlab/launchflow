"""Quiet Professional export license re-check.

Professional workbench export reuses LicenseManager.validate_current_license()
immediately before the save dialog and packaging. A valid license is a no-op
from the user's point of view: the existing successful export flow continues
with no extra confirmation or toast. An invalid, expired, missing, or
mismatched license is reported with the existing LicenseCheckResult message
and must not complete a successful export.

Basic export does not consult this module and must not probe license files or
hardware identity. The low-level packer, tools.build_single_exe.build_single_file_exe,
also stays license-free so Basic packaging and isolated packer smokes are not
forced through a license gate or a forbidden skip switch.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from shared.edition_policy import is_basic_edition_active

if TYPE_CHECKING:
    from licensing.license_manager import LicenseCheckResult


def recheck_professional_export_license(project_root: Path) -> LicenseCheckResult | None:
    """Re-validate the current Professional license for workbench export.

    Returns None when a Basic edition context is active, without constructing
    LicenseManager or collecting a machine ID. Otherwise returns the result of
    the existing LicenseManager.validate_current_license() path.
    """

    if is_basic_edition_active():
        return None

    from licensing.license_manager import LicenseManager

    return LicenseManager(project_root).validate_current_license()
