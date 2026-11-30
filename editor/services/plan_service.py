"""
plan_service.py

方案数据服务模块。

该模块负责：
- 初始化编辑器运行所需的数据目录与默认配置；
- 维护模板、设置项与方案文件的读写；
- 提供步骤创建、方案加载、方案保存与缓存目录访问能力。

位置：
- editor/services/plan_service.py

相关模块：
- shared.models
- shared.utils
- editor.ui.main_window

说明：
- project_root 仅用于只读程序资源；
- 方案、配置、缓存与日志统一由 shared.app_paths 管理。
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Any

from shared.models import (
    Plan,
    AppStep,
    UrlStep,
    CommandStep,
    WaitStep,
    plan_from_dict,
)
from editor.edition_ui import filter_templates_for_current_edition
from shared.url_normalization import normalize_plan_url_schemes
from shared.edition_policy import enforce_basic_policy_on_ingress, is_basic_edition_active
from shared.utils import (
    read_json,
    write_json,
    ensure_dir,
    list_json_files,
    load_or_default_json,
)
from shared.app_paths import (
    ensure_app_directories,
    get_cache_dir,
    get_config_dir,
    get_data_dir,
    get_logs_dir,
    get_plans_dir,
)


DEFAULT_TEMPLATES: list[dict[str, Any]] = [
    {
        "type": "url",
        "name": "打开 GitHub",
        "default_url": "https://github.com/",
        "delay_after": 1.0,
    },
    {
        "type": "command",
        "name": "查看 Python 版本",
        "default_command": "python --version",
        "default_shell": "cmd",
        "delay_after": 1.0,
    },
    {
        "type": "wait",
        "name": "等待",
        "default_seconds": 1.0,
    },
]


class PlanService:
    """
    方案服务对象。

    该类负责统一管理：
    - 本地数据目录；
    - 模板配置与用户设置；
    - 方案文件的保存、读取与删除；
    - 构建缓存目录与日志目录。

    使用场景：
    - 主编辑器启动初始化；
    - 新建步骤、保存方案、加载方案；
    - 获取构建缓存路径与日志路径。
    """

    def __init__(self, project_root: Path) -> None:
        """
        初始化方案服务。

        参数：
        - project_root: 当前项目根目录或发布版 exe 所在目录。

        说明：
        - 源码和 frozen 模式使用同一用户数据根目录；
        - LAUNCHFLOW_DATA_DIR 仅用于开发和自动测试隔离。
        """
        self.project_root = project_root
        ensure_app_directories()

        # project_root 仅用于定位程序资源。所有可变数据必须由 app_paths
        # 解析到用户目录，避免 frozen EXE、源码目录或当前工作目录被污染。
        self.data_dir = get_data_dir()
        self.templates_path = self.data_dir / "app_templates.json"
        self.settings_path = get_config_dir() / "settings.json"
        self.user_plans_dir = get_plans_dir()
        self.build_cache_dir = get_cache_dir()
        self.logs_dir = get_logs_dir()

        ensure_dir(self.data_dir)
        ensure_dir(self.user_plans_dir)
        ensure_dir(self.build_cache_dir)
        ensure_dir(self.logs_dir)

        self._ensure_default_templates()
        self._ensure_default_settings()

    def _ensure_default_templates(self) -> None:
        """
        确保模板文件存在。

        若模板文件不存在，则写入当前版本可用的默认模板。
        Professional 仍包含网页、命令和等待模板；Basic 只写入兼容模板，
        避免把 Command / Wait 写入 LaunchFlow-Basic 数据目录。
        """
        if not self.templates_path.exists():
            write_json(self.templates_path, filter_templates_for_current_edition(DEFAULT_TEMPLATES))

    def _ensure_default_settings(self) -> None:
        """
        确保设置文件存在且关键字段有效。

        当前主要保证：
        - settings.json 存在；
        - plans_dir 字段不为空；
        - 目标方案目录已创建。
        """
        settings = load_or_default_json(
            self.settings_path,
            {
                "plans_dir": str(self.user_plans_dir),
            },
        )

        settings["plans_dir"] = str(self.user_plans_dir)

        write_json(self.settings_path, settings)
        ensure_dir(Path(settings["plans_dir"]))

    def load_templates(self) -> List[Dict[str, Any]]:
        """
        加载步骤模板列表。

        返回值：
        - 模板字典列表。

        边界行为：
        - 若模板文件不存在，则直接返回当前版本可用的内置默认模板。
        - Basic 会过滤掉 Command / Wait 模板，即使数据文件里仍有这些条目。
        """
        if not self.templates_path.exists():
            templates = DEFAULT_TEMPLATES
        else:
            templates = read_json(self.templates_path)
        return filter_templates_for_current_edition(templates)

    def load_settings(self) -> Dict[str, Any]:
        """
        加载编辑器设置。

        返回值：
        - 设置字典。

        说明：
        - 如果 settings.json 缺失或 plans_dir 为空，
          会自动回退到默认方案目录。
        """
        settings = load_or_default_json(
            self.settings_path,
            {"plans_dir": str(self.user_plans_dir)},
        )

        settings["plans_dir"] = str(self.user_plans_dir)

        return settings

    def save_settings(self, settings: Dict[str, Any]) -> None:
        """
        保存编辑器设置。

        参数：
        - settings: 要写入的设置字典。

        说明：
        - 为避免写入空方案目录，这里会再次兜底校正 plans_dir。
        """
        settings["plans_dir"] = str(self.user_plans_dir)
        write_json(self.settings_path, settings)

    def get_plans_dir(self) -> Path:
        """
        获取当前方案目录。

        返回值：
        - 用户方案目录路径。

        说明：
        - 若 settings 中的 plans_dir 为空，则回退为默认 user_plans 目录。
        """
        ensure_dir(self.user_plans_dir)
        return self.user_plans_dir

    def set_plans_dir(self, plans_dir: Path) -> None:
        """
        更新用户方案目录。

        参数：
        - plans_dir: 新的方案目录路径。
        """
        ensure_dir(plans_dir)
        settings = self.load_settings()
        settings["plans_dir"] = str(plans_dir)
        self.save_settings(settings)

    def list_plan_files(self) -> List[Path]:
        """
        列出当前方案目录下的所有方案文件。

        返回值：
        - 按 JSON 文件形式存在的方案路径列表。
        """
        plans_dir = self.get_plans_dir()
        ensure_dir(plans_dir)
        return list_json_files(plans_dir)

    def create_step_from_template(self, template: Dict[str, Any]):
        """
        根据模板创建步骤实例。

        参数：
        - template: 模板字典，至少需要包含 type 字段。

        返回值：
        - AppStep / UrlStep / CommandStep / WaitStep 之外的三种模板步骤实例。

        异常：
        - ValueError: 当模板类型不受支持时抛出。
        """
        step_type = template.get("type")

        if step_type == "url":
            step = UrlStep(
                name=template.get("name", "打开网址"),
                url=template.get("default_url", ""),
                delay_after=template.get("delay_after", 1.0),
            )
        elif step_type == "command":
            step = CommandStep(
                name=template.get("name", "执行命令"),
                command=template.get("default_command", ""),
                shell=template.get("default_shell", "cmd"),
                delay_after=template.get("delay_after", 1.0),
            )
        elif step_type == "wait":
            step = WaitStep(
                name=template.get("name", "等待"),
                seconds=template.get("default_seconds", 1.0),
                delay_after=0.0,
            )
        else:
            raise ValueError(f"不支持的模板类型: {step_type}")

        # A blank URL is a legitimate in-editor draft. Completeness is still
        # enforced when the plan is loaded, trial-run, or exported.
        if (
            is_basic_edition_active()
            and isinstance(step, UrlStep)
            and not str(step.url or "").strip()
        ):
            step.delay_after = 1.0
            return step
        enforce_basic_policy_on_ingress(Plan(plan_name="template-step", steps=[step]))
        return step

    def create_app_step(self, app_name: str, app_path: str) -> AppStep:
        """
        创建应用步骤。

        参数：
        - app_name: 应用显示名称；
        - app_path: 应用程序或快捷方式路径。

        返回值：
        - AppStep 实例。
        """
        step = AppStep(
            name=app_name or "新应用",
            path=app_path,
            args=[],
            working_dir="",
            delay_after=1.0,
        )
        # A blank path is a legitimate in-editor draft. Completeness is still
        # enforced when the plan is saved, trial-run, or exported.
        if not str(app_path or "").strip():
            return step
        enforce_basic_policy_on_ingress(Plan(plan_name="app-step", steps=[step]))
        return step

    def save_plan(self, plan: Plan, file_path: Path) -> None:
        """
        保存方案到指定文件。

        参数：
        - plan: 当前方案对象；
        - file_path: 目标文件路径。
        """
        normalize_plan_url_schemes(plan.steps)
        write_json(file_path, plan.to_dict())

    def load_plan(self, file_path: Path) -> Plan:
        """
        从指定文件加载方案对象。

        参数：
        - file_path: 方案文件路径。

        返回值：
        - Plan 实例。
        """
        data = read_json(file_path)
        if isinstance(data, dict) and isinstance(data.get("steps"), list):
            normalize_plan_url_schemes(data["steps"])
        enforce_basic_policy_on_ingress(data)
        return plan_from_dict(data)

    def delete_plan(self, file_path: Path) -> None:
        """
        删除指定方案文件。

        参数：
        - file_path: 方案文件路径。
        """
        if file_path.exists():
            file_path.unlink()

    def get_build_cache_dir(self) -> Path:
        """
        获取构建缓存目录。

        返回值：
        - 构建缓存目录路径。
        """
        ensure_dir(self.build_cache_dir)
        return self.build_cache_dir

    def get_cached_exe_path(self, plan_name: str) -> Path:
        """
        获取方案对应的缓存 exe 路径。

        参数：
        - plan_name: 方案名称。

        返回值：
        - 该方案缓存产物的目标路径。
        """
        ensure_dir(self.build_cache_dir)
        return self.build_cache_dir / f"{plan_name}.exe"

    def clear_cached_exe(self, plan_name: str) -> None:
        """
        删除指定方案的缓存 exe。

        参数：
        - plan_name: 方案名称。

        说明：
        - 缓存文件删除失败时保持静默，
          以避免清理阶段影响主流程。
        """
        path = self.get_cached_exe_path(plan_name)
        if path.exists():
            try:
                path.unlink()
            except Exception:
                pass

    def get_logs_dir(self) -> Path:
        """
        获取日志目录。

        返回值：
        - 日志目录路径。
        """
        ensure_dir(self.logs_dir)
        return self.logs_dir
