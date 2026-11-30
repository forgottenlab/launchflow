"""Edition-aware editor presentation helpers.

Professional / the current product entry keeps the full existing workbench:
Command, application arguments, and custom delay_after. Wait steps still
load and run, but are no longer offered as an add-step button. Basic hides or
withholds those Professional-only capabilities so the in-app UI matches the
already-enforced plan contract.
"""

from __future__ import annotations

from typing import Any

from shared.edition_policy import is_basic_edition_active
from shared.platform.application_lookup import (
    BASIC_LOOKUP_SUFFIXES,
    PROFESSIONAL_LOOKUP_SUFFIXES,
)


ALL_EDITOR_STEP_TYPES = frozenset({"app", "url", "command", "wait"})
BASIC_EDITOR_STEP_TYPES = frozenset({"app", "url"})

PROFESSIONAL_APP_DIALOG_FILTER = "Applications (*.exe *.bat *.cmd *.ps1 *.lnk)"
BASIC_APP_DIALOG_FILTER = "Applications (*.exe *.lnk)"

PROFESSIONAL_WORKBENCH_TITLE = "Launch Flow 工作台"
BASIC_WORKBENCH_TITLE = "LaunchFlow Basic 工作台"
PROFESSIONAL_BRAND_TITLE = "Launch Flow"
BASIC_BRAND_TITLE = "LaunchFlow Basic"

PROFESSIONAL_EMPTY_STEPS_HINT = "请先在左侧点击“+ 应用 / + 网页 / + 命令”来添加步骤。步骤之间的间隔请使用“后续延迟”。"
BASIC_EMPTY_STEPS_HINT = "请先在左侧点击“+ 应用 / + 网页”来添加步骤。"

PROFESSIONAL_APP_PATH_PLACEHOLDER = "输入程序名后点击查找，例如 steam"
BASIC_APP_PATH_PLACEHOLDER = "输入程序名后点击查找，例如 steam"
PROFESSIONAL_APP_PATH_HINT = (
    "输入程序名后点击「查找」，例如 steam。查找只会检索本机常用位置，不会扫描整个磁盘。"
    "也可以「浏览」或直接填写绝对路径（.exe / .bat / .cmd / .ps1 / .lnk）。"
)
BASIC_APP_PATH_HINT = (
    "输入程序名后点击「查找」，例如 steam。查找只会检索本机常用位置，不会扫描整个磁盘。"
    "也可以「浏览」或直接填写本地 .exe / .lnk 路径。"
)

PROFESSIONAL_COMMAND_PLACEHOLDER = "输入命令前缀查看建议，例如 py"
PROFESSIONAL_COMMAND_HINT = (
    "输入前缀即可看到建议，例如 p 或 py 会提示 python。输入 - 后会提示该命令的常用参数。"
    "选中建议后才会写入，输入过程中不会自动改写命令。"
)

PROFESSIONAL_LOG_HINT = "后台 Command 的标准输出、错误和退出码集中显示在这里。"
BASIC_LOG_HINT = "应用和网页步骤的运行结果会显示在这里。"

PROFESSIONAL_TRIAL_RUN_MESSAGE = "试运行会真实打开应用、网址和命令窗口。\n确定继续吗？"
BASIC_TRIAL_RUN_MESSAGE = "试运行会真实打开应用和网页。\n确定继续吗？"


def visible_editor_step_types() -> frozenset[str]:
    """Return the step types the current editor entry should offer."""

    if is_basic_edition_active():
        return BASIC_EDITOR_STEP_TYPES
    return ALL_EDITOR_STEP_TYPES


def shows_professional_editor_controls() -> bool:
    """True when Command, Wait, app args, and custom delays stay visible."""

    return not is_basic_edition_active()


def application_file_dialog_filter() -> str:
    """Return the file-dialog filter for adding an application step."""

    if is_basic_edition_active():
        return BASIC_APP_DIALOG_FILTER
    return PROFESSIONAL_APP_DIALOG_FILTER


def workbench_title() -> str:
    return BASIC_WORKBENCH_TITLE if is_basic_edition_active() else PROFESSIONAL_WORKBENCH_TITLE


def brand_title() -> str:
    return BASIC_BRAND_TITLE if is_basic_edition_active() else PROFESSIONAL_BRAND_TITLE


def empty_steps_hint() -> str:
    return BASIC_EMPTY_STEPS_HINT if is_basic_edition_active() else PROFESSIONAL_EMPTY_STEPS_HINT


def application_path_placeholder() -> str:
    return BASIC_APP_PATH_PLACEHOLDER if is_basic_edition_active() else PROFESSIONAL_APP_PATH_PLACEHOLDER


def application_path_hint() -> str:
    return BASIC_APP_PATH_HINT if is_basic_edition_active() else PROFESSIONAL_APP_PATH_HINT


def application_lookup_suffixes() -> tuple[str, ...]:
    """Return the path suffixes keyword lookup may store for this edition."""

    if is_basic_edition_active():
        return BASIC_LOOKUP_SUFFIXES
    return PROFESSIONAL_LOOKUP_SUFFIXES


def log_hint_text() -> str:
    return BASIC_LOG_HINT if is_basic_edition_active() else PROFESSIONAL_LOG_HINT


def trial_run_confirm_message() -> str:
    return BASIC_TRIAL_RUN_MESSAGE if is_basic_edition_active() else PROFESSIONAL_TRIAL_RUN_MESSAGE


def filter_templates_for_current_edition(templates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return templates the current edition may offer or persist as defaults."""

    allowed = visible_editor_step_types()
    return [template for template in templates if template.get("type") in allowed]
