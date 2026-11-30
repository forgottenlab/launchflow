"""Smoke for Professional Command-step suggestions and explicit insertion."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from editor.command_suggestions import (  # noqa: E402
    KIND_COMMAND,
    KIND_FLAG,
    apply_suggestion,
    canonical_command_name,
    list_path_command_names,
    reset_path_command_name_cache_for_tests,
    suggestions_for,
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def check_prefix_suggestions() -> None:
    py_names = [item.text for item in suggestions_for("py", 2)]
    require("python" in py_names, "typing py should suggest python")
    require("py" in py_names, "the py launcher should remain available")
    p_names = [item.text for item in suggestions_for("p", 1)]
    require("python" in p_names, "typing p should suggest python")
    require(p_names[0] in {"p", "ping", "pip", "pnpm", "powershell", "py", "python"} or p_names, "p should yield command matches")
    require(suggestions_for("", 0) == (), "an empty field must not dump the full catalog")
    require(suggestions_for("python", 6)[0].text.lower().startswith("python"), "python stays a prefix of itself")
    upper = [item.text for item in suggestions_for("PY", 2)]
    require("python" in upper, "command prefix matching should be case-insensitive")
    later = suggestions_for("python script.py", 16)
    require(later == (), "non-flag tokens after the command should not open command suggestions")


def check_flag_suggestions() -> None:
    matches = suggestions_for("python -", 8)
    flags = [item.text for item in matches]
    require(matches and matches[0].kind == KIND_FLAG, "python - should enter flag mode")
    require("-m" in flags and "-c" in flags, "python - should list common flags")
    require(all(flag.startswith("-") for flag in flags), "dash prefix should only list dash flags")
    narrowed = [item.text for item in suggestions_for("python -m", 9)]
    require(narrowed == ["-m"], "python -m should narrow to the -m flag")
    slash = [item.text for item in suggestions_for("dir /", 5)]
    require("/w" in slash or "/b" in slash, "cmd-style slash flags should appear after /")
    require(suggestions_for("-m", 2) == (), "a leading flag token is not a command lookup")
    require(suggestions_for("unknowncmd -", 12) == (), "unknown commands should not invent flags")
    require(suggestions_for("python ", 7) == (), "a trailing space without - should not show flags")


def check_explicit_apply() -> None:
    matches = suggestions_for("py", 2)
    python = next(item for item in matches if item.text == "python")
    require(python.kind == KIND_COMMAND, "python suggestion should be a command")
    require(apply_suggestion("py", python) == "python ", "choosing python should replace only the current token")
    flag_matches = suggestions_for("python -", 8)
    dash_m = next(item for item in flag_matches if item.text == "-m")
    require(apply_suggestion("python -", dash_m) == "python -m ", "choosing a flag should keep the command")
    require(
        apply_suggestion("python - script.py", dash_m) == "python -m script.py",
        "a trailing space after the token should not gain a second space",
    )


def check_path_and_extras() -> None:
    reset_path_command_name_cache_for_tests()
    listed = {"python.exe", "demo-tool.bat", "notes.txt", "ignore.dir"}

    def fake_listdir(_directory: str) -> list[str]:
        return list(listed)

    def fake_is_file(path: str) -> bool:
        return Path(path).name in {"python.exe", "demo-tool.bat", "notes.txt"}

    names = list_path_command_names(
        r"C:\curated-path",
        pathsep=";",
        listdir=fake_listdir,
        is_file=fake_is_file,
        use_cache=False,
    )
    require("python" in names and "demo-tool" in names, "PATH listing should use executable basenames")
    require("notes" not in names, "non-executable PATH files must be ignored")
    extras = [item.text for item in suggestions_for("demo", 4, extra_commands=names)]
    require("demo-tool" in extras, "PATH names should supplement the curated catalog")
    require(canonical_command_name(r"C:\Tools\python.exe") == "python", "flag lookup should ignore .exe and directories")


def check_ui_behaviour() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _temp_base = PROJECT_ROOT.parent / "test"
    _temp_base.mkdir(parents=True, exist_ok=True)
    _temp_data = _temp_base / f"launchflow-command-suggestions-{os.getpid()}-{uuid.uuid4().hex}"
    _temp_data.mkdir(parents=True)
    os.environ["LAUNCHFLOW_DATA_DIR"] = str(_temp_data / "data")

    from PySide6.QtWidgets import QApplication, QFrame

    from editor.edition_ui import PROFESSIONAL_COMMAND_HINT, PROFESSIONAL_COMMAND_PLACEHOLDER
    from editor.launch import apply_basic_launch_edition, apply_current_product_launch_edition
    from editor.ui.main_window import MainWindow
    from shared.app_logging import reset_app_logger_for_tests
    from shared.app_paths import APP_DATA_ENV
    from shared.edition_policy import EditionContext, set_process_edition_context
    from shared.models import CommandStep, Plan, UrlStep

    app = QApplication.instance() or QApplication([])
    previous = set_process_edition_context(EditionContext())
    old_override = os.environ.get(APP_DATA_ENV)
    windows: list[MainWindow] = []

    def select_command(window: MainWindow, command: str = "") -> CommandStep:
        step = CommandStep(name="新命令", command=command, shell="cmd", delay_after=1.0)
        window.current_plan = Plan(plan_name="command-suggestions", steps=[step])
        window.current_plan_path = None
        window.current_editor_index = None
        window.current_step_dirty = False
        window.plan_dirty = False
        window._loading_plan = True
        window.plan_name_edit.setText(window.current_plan.plan_name)
        window._loading_plan = False
        window._refresh_flow_list()
        window.flow_list.setCurrentRow(0)
        app.processEvents()
        return step

    try:
        os.environ[APP_DATA_ENV] = str(_temp_data / "professional")
        apply_current_product_launch_edition()
        professional = MainWindow(PROJECT_ROOT)
        windows.append(professional)
        professional.show()
        app.processEvents()
        require(professional.btn_add_cmd.isVisible(), "Professional lost the Command add button")
        require(hasattr(professional, "command_completer"), "Professional command completer was not attached")
        require(
            professional.cmd_in.frameShape() == QFrame.Shape.NoFrame,
            "command field lost the NoFrame contract",
        )
        require(
            professional.cmd_in.placeholderText() == PROFESSIONAL_COMMAND_PLACEHOLDER,
            "command placeholder drifted",
        )
        require(professional.cmd_hint.text() == PROFESSIONAL_COMMAND_HINT, "command hint drifted")

        select_command(professional)
        professional.cmd_in.setFocus()
        professional.command_completer.hide_popup()
        professional.cmd_in.setPlainText("py")
        cursor = professional.cmd_in.textCursor()
        cursor.setPosition(2)
        professional.cmd_in.setTextCursor(cursor)
        professional.command_completer.refresh()
        app.processEvents()
        require(professional.cmd_in.toPlainText() == "py", "typing a prefix must not auto-rewrite the command")
        names = [item.text for item in professional.command_completer.suggestions]
        require("python" in names, "focused command field should offer python for py")
        require(professional.command_completer.popup.isVisible(), "suggestion popup should appear for a command prefix")
        python = next(item for item in professional.command_completer.suggestions if item.text == "python")
        professional.command_completer._apply(python)
        app.processEvents()
        require(professional.cmd_in.toPlainText() == "python ", "choosing python should insert the command")

        professional.cmd_in.setFocus()
        professional.cmd_in.setPlainText("python -")
        cursor = professional.cmd_in.textCursor()
        cursor.setPosition(len("python -"))
        professional.cmd_in.setTextCursor(cursor)
        professional.command_completer.refresh()
        app.processEvents()
        require(professional.cmd_in.toPlainText() == "python -", "flag prefix must stay until a suggestion is chosen")
        flags = [item.text for item in professional.command_completer.suggestions]
        require("-m" in flags, "python - should list the -m flag in the popup")
        dash_m = next(item for item in professional.command_completer.suggestions if item.text == "-m")
        professional.command_completer._apply(dash_m)
        app.processEvents()
        require(professional.cmd_in.toPlainText() == "python -m ", "choosing -m should keep the command and insert the flag")

        os.environ[APP_DATA_ENV] = str(_temp_data / "basic")
        apply_basic_launch_edition()
        basic = MainWindow(PROJECT_ROOT)
        windows.append(basic)
        basic.show()
        app.processEvents()
        require(not basic.btn_add_cmd.isVisible(), "Basic should still hide Command")
        require(getattr(basic, "command_completer", None) is None, "Basic must not attach command suggestions")
        basic.current_plan = Plan(plan_name="basic-no-command", steps=[UrlStep(name="网页", url="https://example.com")])
        require(
            not any(isinstance(step, CommandStep) for step in basic.current_plan.steps),
            "Basic fixture unexpectedly included a Command step",
        )
        print("command suggestions smoke ok")
        print("editions=professional,basic")
        print("cases=prefix,flags,explicit-apply,path-extras,no-auto-rewrite,basic-hidden")
        return 0
    finally:
        for window in windows:
            if getattr(window, "command_completer", None) is not None:
                window.command_completer.hide_popup()
            window.close()
        reset_app_logger_for_tests()
        set_process_edition_context(previous)
        if old_override is None:
            os.environ.pop(APP_DATA_ENV, None)
        else:
            os.environ[APP_DATA_ENV] = old_override
        app.quit()


def main() -> int:
    check_prefix_suggestions()
    check_flag_suggestions()
    check_explicit_apply()
    check_path_and_extras()
    return check_ui_behaviour()


if __name__ == "__main__":
    raise SystemExit(main())
