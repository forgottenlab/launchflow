"""Quiet Professional export license re-check smoke.

Valid Professional licenses continue the existing workbench export flow with
no extra confirmation. Missing, invalid, expired, or mismatched licenses show
the existing license-error wording and do not start packing. Basic export does
not probe licenses or hardware identity. The low-level packer stays license-free.

This smoke uses isolated temporary data directories and temporary test keys.
It never reads, copies, or writes real user licenses, and it never collects
the host hardware ID. Qt is started offscreen; the MainWindow is not shown.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from PySide6.QtWidgets import QApplication, QFileDialog

import editor.ui.main_window as main_window_module
import licensing.crypto as crypto_module
import licensing.hwid as hwid_module
import licensing.license_manager as license_manager_module
from editor.ui.main_window import MainWindow
from licensing.export_authorization import recheck_professional_export_license
from licensing.license_manager import LicenseCheckResult, LicenseManager
from licensing.license_schema import utc_now
from licensing.request_token import build_request_payload
from shared.app_logging import reset_app_logger_for_tests
from shared.app_paths import APP_DATA_ENV, ensure_app_directories
from shared.edition_policy import edition_scope
from shared.models import CommandStep, Plan, UrlStep
from shared.utils import write_json
from tools.license_admin_core import issue_license


EXPECTED_MACHINE_ID = "0123456789ABCDEF0123456789ABCDEF"
FOREIGN_MACHINE_ID = "FEDCBA9876543210FEDCBA9876543210"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _create_test_keys(private_path: Path, public_path: Path) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_path.write_bytes(
        private_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    public_path.write_bytes(
        private_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )


def _issue_test_license(
    *,
    private_path: Path,
    license_path: Path,
    history_path: Path,
    machine_id: str,
    days: int,
    now=None,
    force: bool = False,
) -> dict:
    result = issue_license(
        build_request_payload(machine_id),
        customer="LaunchFlow Export Recheck Smoke",
        edition="developer",
        days=days,
        private_key_path=private_path,
        output_dir=license_path.parent,
        output_path=license_path,
        history_file=history_path,
        features=["export"],
        force=force,
        audit_action="issue-export-recheck-smoke",
        now=now,
    )
    return result.license_data


def _professional_plan() -> Plan:
    return Plan(
        plan_name="export-license-recheck",
        steps=[CommandStep(name="Echo", command="echo hello", delay_after=0)],
    )


def _basic_plan() -> Plan:
    return Plan(
        plan_name="basic-export-license-recheck",
        steps=[UrlStep(name="Example", url="https://example.com", delay_after=1.0)],
    )


def _install(window: MainWindow, plan: Plan) -> None:
    window.current_plan = plan
    window.current_editor_index = None
    window.current_step_dirty = False
    window.plan_dirty = False
    window._loading_plan = True
    window.plan_name_edit.setText(plan.plan_name)
    window._loading_plan = False
    window._refresh_flow_list()
    if plan.steps:
        window.flow_list.setCurrentRow(0)
    QApplication.processEvents()


class FakeSignal:
    def connect(self, _slot) -> None:
        return None


class FakeBuildWorker:
    def __init__(self, plan, output_path, capture: dict[str, object]) -> None:
        capture["plan"] = plan
        capture["path"] = output_path
        self.progress = FakeSignal()
        self.success = FakeSignal()
        self.failed = FakeSignal()
        self._capture = capture

    def start(self) -> None:
        self._capture["started"] = True


def _check_source_contracts() -> None:
    helper = (PROJECT_ROOT / "licensing" / "export_authorization.py").read_text(encoding="utf-8")
    window_source = (PROJECT_ROOT / "editor" / "ui" / "main_window.py").read_text(encoding="utf-8")
    packer_source = (PROJECT_ROOT / "tools" / "build_single_exe.py").read_text(encoding="utf-8")
    main_source = (PROJECT_ROOT / "editor" / "main.py").read_text(encoding="utf-8")
    basic_source = (PROJECT_ROOT / "editor" / "main_basic.py").read_text(encoding="utf-8")

    require("def recheck_professional_export_license(" in helper, "export helper is missing")
    require("validate_current_license" in helper, "export helper does not reuse validate_current_license")
    require("is_basic_edition_active" in helper, "export helper does not skip Basic")
    require("recheck_professional_export_license" in window_source, "MainWindow does not call the export helper")
    require("当前授权无效" in window_source, "license-failure wording is missing from the export path")
    require("LicenseManager" not in window_source, "MainWindow should not import LicenseManager directly")
    require("validate_current_license" not in window_source, "MainWindow should not call validation directly")
    require("LicenseManager" not in packer_source, "packer unexpectedly depends on LicenseManager")
    require("validate_current_license" not in packer_source, "packer unexpectedly re-validates licenses")
    require("get_machine_id" not in packer_source, "packer unexpectedly depends on HWID")
    require("LicenseManager" in main_source and "validate_current_license" in main_source, "startup license path changed")
    require("LicenseManager" not in basic_source, "Basic entry imported LicenseManager")
    require("validate_current_license" not in basic_source, "Basic entry probes licenses")
    require("recheck_professional_export_license" not in basic_source, "Basic entry calls the export license helper")

    export_fn = window_source[window_source.index("def _on_export_exe") : window_source.index("def _on_full_export_success")]
    require("recheck_professional_export_license" in export_fn, "re-check is not inside _on_export_exe")
    require(
        export_fn.index("recheck_professional_export_license") < export_fn.index("QFileDialog.getSaveFileName"),
        "license re-check no longer happens before the save dialog",
    )
    require(
        export_fn.index("recheck_professional_export_license") < export_fn.index("BuildWorker"),
        "license re-check no longer happens before BuildWorker starts",
    )


def _check_helper_behavior(temp_root: Path, private_path: Path) -> None:
    data_root = temp_root / "helper-data"
    os.environ[APP_DATA_ENV] = str(data_root)
    ensure_app_directories()
    license_path = data_root / "licenses" / "license.lic"
    history_path = temp_root / "audit" / "helper-history.jsonl"
    constructed: list[str] = []
    original_manager = license_manager_module.LicenseManager

    class TrackingManager(original_manager):  # type: ignore[valid-type,misc]
        def __init__(self, project_root: Path) -> None:
            constructed.append("manager")
            super().__init__(project_root)

    license_manager_module.LicenseManager = TrackingManager
    try:
        with edition_scope("basic"):
            basic_result = recheck_professional_export_license(PROJECT_ROOT)
        require(basic_result is None, f"Basic helper result should be None, got {basic_result}")
        require(constructed == [], "Basic helper constructed LicenseManager")
        require(not license_path.exists(), "Basic helper created a license file")

        missing = recheck_professional_export_license(PROJECT_ROOT)
        require(not missing.is_valid and missing.code == "missing_license", f"missing license not detected: {missing}")
        require(missing.message == "当前尚未激活", f"missing-license message changed: {missing.message}")
        require(constructed == ["manager"], "Professional helper did not use LicenseManager")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=EXPECTED_MACHINE_ID,
            days=1095,
        )
        valid = recheck_professional_export_license(PROJECT_ROOT)
        require(valid is not None and valid.is_valid and valid.code == "ok", f"valid license was rejected: {valid}")

        valid_data = valid.license_data or {}
        write_json(license_path, {**valid_data, "signature": "AA=="})
        invalid = recheck_professional_export_license(PROJECT_ROOT)
        require(invalid.code == "invalid_signature", f"invalid signature bypassed validation: {invalid}")
        require(invalid.message == "授权签名校验失败", f"invalid-signature message changed: {invalid.message}")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=EXPECTED_MACHINE_ID,
            days=1,
            now=utc_now() - timedelta(days=10),
            force=True,
        )
        expired = recheck_professional_export_license(PROJECT_ROOT)
        require(expired.code == "license_expired", f"expired license was not rejected: {expired}")
        require(expired.message == "授权已过期", f"expired-license message changed: {expired.message}")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=FOREIGN_MACHINE_ID,
            days=1095,
            force=True,
        )
        mismatched = recheck_professional_export_license(PROJECT_ROOT)
        require(mismatched.code == "machine_not_match", f"foreign license was not rejected: {mismatched}")
        require(mismatched.message == "当前授权不属于这台电脑", f"mismatch message changed: {mismatched.message}")
    finally:
        license_manager_module.LicenseManager = original_manager
        if license_path.exists():
            license_path.unlink()


def _run_export(
    window: MainWindow,
    *,
    output_path: Path,
    choose_path: bool = True,
) -> dict[str, object]:
    capture: dict[str, object] = {"errors": [], "infos": [], "confirms": [], "dialogs": []}
    window._error = lambda title, text: capture["errors"].append((title, text))  # type: ignore[method-assign]
    window._info = lambda title, text: capture["infos"].append((title, text))  # type: ignore[method-assign]
    window._confirm = lambda *args, **kwargs: capture["confirms"].append((args, kwargs)) or True  # type: ignore[method-assign]

    class RecordingWorker(FakeBuildWorker):
        def __init__(self, plan, output_exe_path) -> None:
            super().__init__(plan, output_exe_path, capture)

    old_worker = main_window_module.BuildWorker
    old_dialog = QFileDialog.getSaveFileName

    def fake_dialog(*args, **kwargs):
        capture["dialogs"].append((args, kwargs))
        if choose_path:
            return (str(output_path), "")
        return ("", "")

    main_window_module.BuildWorker = RecordingWorker  # type: ignore[assignment]
    QFileDialog.getSaveFileName = staticmethod(fake_dialog)  # type: ignore[method-assign]
    try:
        window._on_export_exe()
    finally:
        main_window_module.BuildWorker = old_worker
        QFileDialog.getSaveFileName = old_dialog
        if window.progress_dialog is not None:
            window.progress_dialog.close()
            window.progress_dialog = None
    return capture


def _check_gui_behavior(temp_root: Path, private_path: Path) -> None:
    app = QApplication.instance() or QApplication([])
    history_path = temp_root / "audit" / "gui-history.jsonl"

    professional_data = temp_root / "professional-data"
    os.environ[APP_DATA_ENV] = str(professional_data)
    ensure_app_directories()
    license_path = professional_data / "licenses" / "license.lic"
    window = MainWindow(PROJECT_ROOT)
    try:
        _install(window, _professional_plan())
        output_path = temp_root / "outputs" / "should-not-exist.exe"
        missing_capture = _run_export(window, output_path=output_path)
        require(missing_capture.get("started") is not True, "export started without a license")
        require(missing_capture["dialogs"] == [], "save dialog opened despite a missing license")
        require(not output_path.exists(), "export output was created despite a missing license")
        require(len(missing_capture["errors"]) == 1, f"missing license errors: {missing_capture['errors']}")
        require(missing_capture["infos"] == [], "missing license unexpectedly showed an info dialog")
        title, text = missing_capture["errors"][0]
        require(title == "无法导出", f"missing-license title changed: {title}")
        require(text == "当前授权无效：\n当前尚未激活", f"missing-license wording changed: {text!r}")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=EXPECTED_MACHINE_ID,
            days=1095,
            force=True,
        )
        valid_output = temp_root / "outputs" / "valid-export.exe"
        valid_capture = _run_export(window, output_path=valid_output)
        require(valid_capture.get("started") is True, "valid license did not start the export worker")
        require(valid_capture.get("path") == valid_output, "valid export used a different destination")
        require(len(valid_capture["dialogs"]) == 1, "valid license skipped or repeated the save dialog")
        require(valid_capture["errors"] == [], f"valid license showed an error: {valid_capture['errors']}")
        require(valid_capture["infos"] == [], f"valid license showed an extra info dialog: {valid_capture['infos']}")
        require(valid_capture["confirms"] == [], f"valid license showed an extra confirm: {valid_capture['confirms']}")
        require(not valid_output.exists(), "fake export worker unexpectedly wrote an output file")

        write_json(license_path, {**(LicenseManager(PROJECT_ROOT).load_license()), "signature": "AA=="})
        invalid_output = temp_root / "outputs" / "invalid-export.exe"
        invalid_capture = _run_export(window, output_path=invalid_output)
        require(invalid_capture.get("started") is not True, "invalid license started the export worker")
        require(invalid_capture["dialogs"] == [], "save dialog opened despite an invalid license")
        require(not invalid_output.exists(), "export output was created despite an invalid license")
        require(len(invalid_capture["errors"]) == 1, f"invalid license errors: {invalid_capture['errors']}")
        require(invalid_capture["infos"] == [], "invalid license unexpectedly showed an info dialog")
        title, text = invalid_capture["errors"][0]
        require(title == "无法导出" and text == "当前授权无效：\n授权签名校验失败", f"invalid wording changed: {text!r}")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=EXPECTED_MACHINE_ID,
            days=1,
            now=utc_now() - timedelta(days=10),
            force=True,
        )
        expired_capture = _run_export(window, output_path=temp_root / "outputs" / "expired-export.exe")
        require(expired_capture.get("started") is not True, "expired license started the export worker")
        require(expired_capture["dialogs"] == [], "save dialog opened despite an expired license")
        title, text = expired_capture["errors"][0]
        require(title == "无法导出" and text == "当前授权无效：\n授权已过期", f"expired wording changed: {text!r}")

        _issue_test_license(
            private_path=private_path,
            license_path=license_path,
            history_path=history_path,
            machine_id=FOREIGN_MACHINE_ID,
            days=1095,
            force=True,
        )
        mismatch_capture = _run_export(window, output_path=temp_root / "outputs" / "mismatch-export.exe")
        require(mismatch_capture.get("started") is not True, "mismatched license started the export worker")
        require(mismatch_capture["dialogs"] == [], "save dialog opened despite a mismatched license")
        title, text = mismatch_capture["errors"][0]
        require(title == "无法导出" and text == "当前授权无效：\n当前授权不属于这台电脑", f"mismatch wording changed: {text!r}")
    finally:
        window.close()
        app.processEvents()

    basic_data = temp_root / "basic-data"
    os.environ[APP_DATA_ENV] = str(basic_data)
    hwid_calls: list[str] = []
    manager_calls: list[str] = []
    original_hwid = hwid_module.get_machine_id
    original_manager = license_manager_module.LicenseManager
    original_validate = LicenseManager.validate_current_license

    def boom_hwid() -> str:
        hwid_calls.append("hwid")
        raise AssertionError("Basic export collected a machine ID")

    class BoomManager(LicenseManager):
        def __init__(self, project_root: Path) -> None:
            manager_calls.append("manager")
            raise AssertionError("Basic export constructed LicenseManager")

    def boom_validate(self, *args, **kwargs):
        manager_calls.append("validate")
        raise AssertionError("Basic export validated a license")

    hwid_module.get_machine_id = boom_hwid  # type: ignore[assignment]
    license_manager_module.get_machine_id = boom_hwid  # type: ignore[assignment]
    license_manager_module.LicenseManager = BoomManager  # type: ignore[assignment]
    LicenseManager.validate_current_license = boom_validate  # type: ignore[method-assign]
    try:
        with edition_scope("basic"):
            ensure_app_directories()
            basic_window = MainWindow(PROJECT_ROOT)
            try:
                _install(basic_window, _basic_plan())
                basic_output = temp_root / "outputs" / "basic-export.exe"
                basic_capture = _run_export(basic_window, output_path=basic_output)
                require(basic_capture.get("started") is True, f"Basic export did not start the worker: {basic_capture}")
                require(basic_capture.get("path") == basic_output, "Basic export destination changed")
                require(basic_capture["errors"] == [], f"Basic export showed an error: {basic_capture['errors']}")
                require(basic_capture["infos"] == [], f"Basic export showed an extra info dialog: {basic_capture['infos']}")
                require(hwid_calls == [], "Basic export probed hardware identity")
                require(manager_calls == [], "Basic export probed LicenseManager")
                require(not (basic_data / "licenses" / "license.lic").exists(), "Basic export created a license file")
            finally:
                basic_window.close()
                app.processEvents()
    finally:
        hwid_module.get_machine_id = original_hwid
        license_manager_module.get_machine_id = original_hwid
        license_manager_module.LicenseManager = original_manager
        LicenseManager.validate_current_license = original_validate


def main() -> int:
    _check_source_contracts()
    temp_root = Path(tempfile.gettempdir()) / f"launchflow-export-license-recheck-{os.getpid()}-{uuid.uuid4().hex}"
    temp_root.mkdir(parents=True)
    private_path = temp_root / "temporary-test-private.pem"
    public_path = temp_root / "temporary-test-public.pem"
    old_data_root = os.environ.get(APP_DATA_ENV)
    original_embedded_key = crypto_module.EMBEDDED_PUBLIC_KEY_PEM
    original_hwid = hwid_module.get_machine_id
    original_manager_hwid = license_manager_module.get_machine_id
    try:
        _create_test_keys(private_path, public_path)
        crypto_module.EMBEDDED_PUBLIC_KEY_PEM = public_path.read_bytes()
        hwid_module.get_machine_id = lambda: EXPECTED_MACHINE_ID
        license_manager_module.get_machine_id = lambda: EXPECTED_MACHINE_ID
        _check_helper_behavior(temp_root, private_path)
        _check_gui_behavior(temp_root, private_path)
    finally:
        reset_app_logger_for_tests()
        crypto_module.EMBEDDED_PUBLIC_KEY_PEM = original_embedded_key
        hwid_module.get_machine_id = original_hwid
        license_manager_module.get_machine_id = original_manager_hwid
        if old_data_root is None:
            os.environ.pop(APP_DATA_ENV, None)
        else:
            os.environ[APP_DATA_ENV] = old_data_root
        shutil.rmtree(temp_root, ignore_errors=True)

    if private_path.exists() or public_path.exists() or temp_root.exists():
        raise AssertionError("export license re-check smoke temporary keys/data were not deleted")

    print("export license re-check smoke ok")
    print("source_contract=helper,mainwindow,packer-license-free,startup-unchanged,basic-entry-clean")
    print("helper=basic-noop,missing,valid,invalid_signature,expired,machine_not_match")
    print("professional_gui=no-extra-ui-on-valid,warning-and-no-export-on-invalid")
    print("basic_gui=no-license-probe")
    print("temporary_test_keys_and_data=deleted")
    print("qt=offscreen-no-shown-window")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
