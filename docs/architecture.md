# Architecture Overview

本文档用于说明 LaunchFlow 当前版本的模块划分、核心流程与目录职责。

---

## 1. 项目目标

LaunchFlow 的核心目标是：

- 让用户通过图形界面编排启动流程
- 将启动方案保存为结构化数据
- 在本地直接试运行当前方案
- 在需要时导出为独立启动程序
- 通过离线激活机制控制测试版分发

产品现为同一代码库上的两个独立分发版本：Basic 与 Professional，二者都可以导出独立 exe。上面的离线激活适用于 Professional / 当前默认产品入口；Basic 启动时不要求激活。默认未设置的 edition context 仍然走 Professional / 单一产品路径。细节见第 29 节。

---

## 2. 总体架构

项目当前可以理解为由四层组成：

1. **界面层**
2. **方案与模型层**
3. **运行时执行层**
4. **授权与工具层**

---

## 3. 模块划分

### 3.1 editor/

图形界面与工作台逻辑所在目录。

主要职责：

- 主窗口构建
- 步骤编辑
- 主题切换
- 历史方案管理
- 试运行与导出入口

核心文件示例：

- `editor/main.py`
- `editor/ui/main_window.py`
- `editor/ui/activation_window.py`
- `editor/services/plan_service.py`
- `editor/main_basic.py`
- `editor/launch.py`
- `editor/edition_ui.py`

Professional 与 Basic 共用 `MainWindow`；Basic 只按版本隐藏或拒绝 Professional-only 能力，见第 29 节。

---

### 3.2 shared/

通用模型、结构校验、工具函数与统一元信息所在目录。

主要职责：

- 定义方案与步骤对象
- 提供 JSON 读写与目录工具
- 校验方案结构是否合法
- 统一维护应用元信息

核心文件示例：

- `shared/models.py`
- `shared/plan_schema.py`
- `shared/utils.py`
- `shared/app_info.py`
- `shared/edition_policy.py`
- `shared/basic_policy.py`

---

### 3.3 runtime/

运行时执行相关模块。

主要职责：

- 顺序执行方案步骤
- 处理应用、网址、命令、等待等具体运行逻辑
- 为调试运行与试运行提供底层执行器

核心文件示例：

- `runtime/launcher_runtime.py`
- `runtime/launcher.py`（调试入口）

说明：

- 当前正式导出以单文件 EXE 为主
- `runtime/launcher.py` 更多用于开发调试
- `runtime/launcher_runtime.py` 目前仍被主工作台试运行逻辑复用

---

### 3.4 licensing/

离线授权相关模块。

主要职责：

- 生成申请码
- 管理本地授权文件
- 验证签名
- 绑定机器码
- 校验授权是否过期

核心文件示例：

- `licensing/hwid.py`
- `licensing/crypto.py`
- `licensing/license_manager.py`
- `licensing/activation_service.py`

---

### 3.5 tools/

开发者工具脚本目录。

主要职责：

- 打包编辑器发布版
- 生成单文件导出 exe
- 生成 RSA 密钥对
- 根据申请码签发 license 文件

核心文件示例：

- `tools/build_editor_release.py`
- `tools/build_single_exe.py`
- `tools/generate_keys.py`
- `tools/license_generator.py`
- `tools/basic_embedded_runner.py`
- `tools/run_editor_basic_dev.ps1`

默认编辑器打包入口仍是 `LaunchFlow.exe` / `editor/main.py`；Basic 需要显式 `--edition basic`。

---

## 4. 核心数据结构

### 4.1 Plan

方案对象，表示一个完整的启动流程。

主要字段：

- `plan_name`
- `version`
- `steps`

---

### 4.2 Step

当前支持四类步骤：

- `AppStep`
- `UrlStep`
- `CommandStep`
- `WaitStep`

这四类步骤都属于 Professional / 当前默认入口的能力集。Basic 工作台只提供 Application 与 http/https URL，见第 29 节。

公共字段：

- `id`
- `type`
- `name`
- `enabled`
- `delay_after`

---

## 5. 主工作流

### 5.1 编辑流程

1. 用户启动主程序
2. 进入工作台
3. 新建或载入方案
4. 添加不同类型步骤
5. 编辑步骤参数
6. 保存方案到本地 JSON

---

### 5.2 试运行流程

1. 用户点击 **试运行**
2. 主窗口创建后台线程
3. 后台线程调用 `RuntimeExecutor`
4. 执行步骤并回传日志
5. 日志展示在底部控制台区域

---

### 5.3 导出流程

1. 用户点击 **导出 EXE**
2. 当前方案被转换为字典数据
3. 工具脚本生成嵌入式启动脚本
4. 收集可随包携带的本地应用启动文件
5. 使用 PyInstaller 打包
6. 输出独立可执行文件

当前导出方式特点：

- 方案数据直接嵌入 EXE
- 不依赖外部 `plan.json`
- `.exe`、`.bat`、`.cmd`、`.com`、`.ps1` 应用步骤会自动随包携带
- 运行时优先从 PyInstaller 解包目录启动随包文件
- `.lnk` 快捷方式不作为推荐随包资产，因为其目标通常是机器相关绝对路径
- 只携带启动文件本身，不自动携带外部 DLL、配置目录或数据目录
- 发布版编辑器内导出依赖目标机器存在可用的 PyInstaller 构建器
- 便于分发与使用

Professional 与 Basic 都可以导出独立 exe。上面关于 `.bat` / `.cmd` / `.ps1` 随包携带以及既有 `.lnk` 处理的说明，描述的是 Professional 不变的 `EMBEDDED_TEMPLATE`。Basic 使用受限运行器：只打包本地 `.exe`，并把经过校验的 `.lnk` 解析为本地 exe 进程启动，不会嵌入 Command、Wait、脚本应用或未校验的快捷方式 shell-open 行为。Professional 工作台在选择输出路径并开始打包前，会再次调用现有的 `LicenseManager.validate_current_license()`：许可有效时不增加额外提示，流程与原来的成功导出相同；许可缺失、无效、过期或不匹配时显示警告并中止导出。Basic 导出不检查许可。底层 `build_single_file_exe()` 仍不读取许可证，以免测试与 Basic 打包路径需要跳过许可的后门。导出 exe 不是 Professional 独有能力。

---

### 5.4 激活流程

1. 程序启动时先检查本地授权
2. 若未授权，则进入激活窗口
3. 用户复制申请码发送给作者
4. 作者本地生成 `.lic` 文件
5. 用户导入授权文件
6. 程序验证签名、机器码和到期时间
7. 校验通过后进入工作台

上述激活流程适用于 `python -m editor.main` / `LaunchFlow.exe`。`python -m editor.main_basic` / `LaunchFlow-Basic.exe` 启动时不检查许可证，也不运行面向 Professional 数据的旧版迁移。

---

## 6. 路径策略

当前项目采用“只读资源与用户可变数据分离”的路径策略。

- `shared/app_paths.py` 是可变路径的单一来源。
- Windows 默认根目录为 `%LOCALAPPDATA%\LaunchFlow`。
- 该默认根属于 Professional / 当前产品入口；开发模式为 `%LOCALAPPDATA%\LaunchFlow-Dev`。Basic 使用 `%LOCALAPPDATA%\LaunchFlow-Basic`（开发模式为 `LaunchFlow-Basic-Dev`），不得探测、迁移或回退到 Professional 数据。若 Basic 的覆盖目录解析到 Professional 默认根，必须失败关闭。
- `config/` 保存现有主题与偏好；`data/` 保存可写模板副本；`licenses/` 保存固定的 `license.lic`；`plans/` 保存方案；`logs/` 保存有界滚动日志；`cache/` 与 `temp/` 保存构建缓存和临时数据。
- 源码与 PyInstaller onefile 使用相同的可变数据根；cwd、`sys.executable` 所在位置和 `_MEIPASS` 都不能成为可变数据根。
- `LAUNCHFLOW_DATA_DIR` 仅用于开发与自动测试隔离，必须是绝对路径。
- 图标、运行时代码、默认模板与内置公钥属于只读资源，可来自源码树或 `_MEIPASS`。私钥永远不属于运行资源。

旧版便携数据迁移由 `shared/data_migration.py` 处理：只检查项目根、EXE 目录或可识别 cwd 等明确位置；只复制新目录中不存在的目标；不覆盖、不删除、不扫描整盘；拒绝 `private/`、`private_key.pem` 和 `generated_licenses/`。迁移 marker 与结果写入 `config/` 和 `logs/migration.log`，失败不会阻止应用继续启动。

导出启动器是自包含代码，无法导入编辑器的 `shared` 包，但遵循同一根目录契约；其日志位于 `%LOCALAPPDATA%\LaunchFlow\logs\launchers/<launcher-name>/`，目标 EXE 位置仍由用户选择。
Basic 导出启动器的日志写在 `%LOCALAPPDATA%\LaunchFlow-Basic` 下。

---

## 7. 设计取舍

### 当前保留的设计

- 自绘标题栏与按钮
- 深浅主题切换
- 离线激活机制
- 单文件 EXE 导出
- 本地 JSON 方案存储

### 当前暂未做复杂化的部分

- 云端账户系统
- 在线授权服务器
- 远程同步
- 插件系统
- 多平台兼容

---

## 8. 技术选择审查

当前建议继续保持 **Python + PySide6 + PyInstaller** 路线。

原因：

- LaunchFlow 的核心是 Windows 本地流程编排、文件路径选择、脚本启动和离线授权；Python 对这些本地自动化场景实现成本低。
- PySide6 已经支撑当前自定义标题栏、主题、表单和工作台布局，继续修补比迁移更低风险。
- PyInstaller 已经能完成编辑器发布和用户启动包导出，真实 smoke 已验证随包资产可以从 `_MEI.../launchflow_assets/` 执行。
- 当前项目规模仍适合轻量桌面架构，不需要引入前后端分离或复杂 IPC。

可选方案对比：

- Electron / Tauri：适合 Web 技术团队和跨平台 UI，但会引入前端构建、IPC、权限和安装体积/运行时复杂度。当前收益不足以抵消迁移成本。
- C# WPF / WinUI：Windows 原生体验强，长期商业化可考虑；但会重写现有 Python 授权、导出和运行时逻辑。
- Python + Qt：继续适合当前阶段，短期重点应放在导出可靠性、路径安全、UI 细节和测试脚本。
- Python + Tkinter：更轻，但 UI 能力和复杂工作台维护性弱于 Qt，不建议迁回。

短期优化优先级：

1. GUI smoke 与手动点击验证。
2. 发布包闭环验证。
3. 导出复杂依赖提示。
4. 方案文件 schema/versioning。
5. 错误日志和用户可读报错。
6. 再考虑自动更新/插件化。

---

## 9. 后续演进方向

后续可继续考虑：

- 关于页 / 版本页
- 更完整的设置面板
- 方案导入导出
- 更丰富的步骤类型
- 更完善的日志查看器
- 更强的导出异常诊断
- 更清晰的开源仓库结构

---

## 10. Beta 命令执行与 Windows 身份

- 源码试运行调用链为 `MainWindow` → `TrialRunWorker(QThread)` → `RuntimeExecutor` → `runtime.command_runner`。Qt 主线程只接收 Signal 日志，不直接等待子进程。
- Command、Application 与 URL 保持独立语义：Command 等待完成并捕获 stdout/stderr/return code；Application 与 URL 分别由 `shared/platform/applications.py` 和 `shared/platform/urls.py` 构造不可变启动规格，runtime 仍拥有 fire-and-forget `Popen` 或 `os.startfile` 的实际执行。
- 编辑器试运行中的 Windows Command 使用 `CREATE_NO_WINDOW`、`STARTF_USESHOWWINDOW`、`SW_HIDE`。cmd 前缀为 `cmd.exe /d /s /c`，PowerShell 为无 Profile、NonInteractive 调用。Professional 导出启动器中的 Command 步骤改用 `CREATE_NEW_CONSOLE` 并继承标准输入输出，会弹出可交互控制台；这不是完整的交互式终端功能。Basic 导出启动器不包含 Command。
- 导出启动器是独立嵌入式执行器，不直接导入源码 RuntimeExecutor；构建器把 Command、Application 与 URL 的共享启动规格写入深拷贝后的内部方案，随包应用资产仍从 `_MEIPASS/launchflow_assets` 解析，用户方案 JSON 不包含这些内部字段。
- `editor/main.py` 在创建 QApplication 前设置 `forgottenlab.launchflow.editor`，并从源码 `assets/` 或 frozen `_MEIPASS/assets/` 加载 ICO。
- PyInstaller 构建必须在完整 Conda 激活环境中执行，尤其需让 `Library/bin` 进入 PATH，以便正确收集运行时 DLL。

## 11. Command pipe and license administration boundaries

- UI 试运行链路为 `MainWindow` → `TrialRunWorker(QThread)` → `RuntimeExecutor` → `runtime.command_runner.execute_command`。
- 编辑器试运行链路中，Command 使用参数列表、`shell=False`、`stdin=DEVNULL`、stdout/stderr PIPE 和 `communicate()`；Windows 保留 `CREATE_NO_WINDOW`。含双引号的 cmd 文本使用一次性环境变量恢复引号，避免 Python C-runtime quoting 向 cmd 注入反斜杠。
- `success/failed` 只表示业务结果；按钮重新启用和 worker 引用释放必须等待 `QThread.finished`。
- 非零 return code 是已成功启动并完成的进程结果，保留两路输出后记录失败，但不伪装成启动异常。
- 客户端申请码由 `licensing/request_token.py` 管理；`LFREQ1` 包含非秘密请求元数据和复制损坏校验和，旧申请码保持兼容。
- `licensing/license_schema.py` 同时服务客户端验签和作者工具的 schema/版本边界；旧 license 字段仍由 `LicenseManager` 兼容。
- 作者签发逻辑位于 `tools/license_admin_core.py`，CLI 只是 argparse 薄层。公开编辑器不导入 admin core，未来独立管理员 UI 可直接复用它。
- 邮件服务未来只能创建待审核队列和回复草稿；私钥和本地签名操作不得进入邮件服务，第一阶段禁止无人审核自动签发。

## 12. Beta 编辑器交互约定

- 步骤类型仍固定为 `app`、`url`、`command`、`wait`，新增步骤交互不改变模型或 JSON 保存格式。
- 新步骤追加后由 `MainWindow` 统一刷新列表、选中新行、切换属性页并聚焦名称输入框。
- 工具栏按钮与菜单快捷键连接同一组保存、另存为、试运行、导出和删除槽函数，避免维护重复业务逻辑。
- Command 结果的原始 command、stdout、stderr、returncode 继续保留；`runtime.command_runner.friendly_command_error` 只负责附加用户提示。导出启动器的自包含执行器保持相同日志语义。
- 客户端信任链以 `licensing/crypto.py` 的既有内置公钥为准；若 `data/public_key.pem` 存在，发布构建才将该只读资源加入 `_MEIPASS/data/`，且资源必须与内置公钥匹配。私钥不属于客户端资源。

## 13. 授权运行模式隔离

- 正式模式默认数据根为 `%LOCALAPPDATA%\LaunchFlow`，使用正式用户 license。
- 开发者人工测试由 `tools/run_editor_dev.ps1` 把当前进程的 `LAUNCHFLOW_DATA_DIR` 指向 `%LOCALAPPDATA%\LaunchFlow-Dev`；脚本不修改 User/Machine 环境变量。
- developer license 仍是标准 `lflic-1`，必须通过内置公钥验签、当前机器绑定、有效期和版本范围检查。`edition=developer` 本身不授予旁路能力。
- 自动化测试使用独立临时数据根、临时测试密钥和临时测试 license；GUI component smoke 可直接实例化 `MainWindow` 作为明确的 mock-authorized 路径，但不会创建 license。
- 正式 EXE、源码入口和 `LicenseManager` 都不存在 `--skip-license`，普通环境变量只能改变可写数据目录，不能改变授权结论。
- 未来在线登录的客户端/服务端边界见 `docs/online-auth-design.md`；当前 Beta 不实现服务器。
- Basic 正式数据根为 `%LOCALAPPDATA%\LaunchFlow-Basic`；`tools/run_editor_basic_dev.ps1` 把开发模式指向 `%LOCALAPPDATA%\LaunchFlow-Basic-Dev`，同样不修改 User/Machine 环境变量。
- Basic 启动入口不经过 `LicenseManager`，也不存在把 Basic 指到 Professional 数据根的回退。许可证字段里的 `edition=developer` 与产品版本 Basic / Professional 不是同一概念。

## 14. 编辑器草稿提交与执行快照

- 右侧属性区维护 `current_step_dirty`，方案维护 `plan_dirty`，`loading_editor` 防止模型回填触发伪 dirty；输入过程中不刷新步骤列表、不写 JSON。
- `MainWindow.commit_current_step_editor()` 是唯一草稿写回入口，“保存此步骤修改”、保存、另存为、步骤切换、新增步骤、试运行和导出复用同一逻辑。
- Command 文本写回时不裁剪内容；空值判断只在执行预检中使用 `strip()`，因此引号、换行、百分号和中文保持原样。
- 保存执行结构校验并允许不完整草稿；试运行/导出在任何步骤开始前执行全方案字段预检，定位第一个错误步骤并聚焦字段。
- 通过预检后对 `Plan` 做 `deepcopy`，`TrialRunWorker` 与 `BuildWorker` 只持有稳定快照。
- Application 与 Command 语义继续分离：`ApplicationLaunchSpec` 只描述目标类型、argv、cwd、窗口和标准流策略；runtime 的 `Popen` 立即返回并使用 `DEVNULL` 隔离三路标准流，Command 仍使用双 PIPE、`communicate()`、return code 和日志捕获。

## 15. 步骤排序与诊断反馈

- `ReorderableStepList` 保留现有 `QListWidget`，使用 Qt `InternalMove`、原生拖动阈值、插入标记和自动滚动；仅允许单项拖动，多选仍用于批量删除。
- 拖动开始先调用 `commit_current_step_editor()`；模型移动集中于 `MainWindow.reorder_steps(source_index, target_index)`，移动原步骤对象，不改变 ID/类型/参数。
- 排序完成只刷新一次列表，并按 `step_id` 恢复选择和右侧编辑器。保存、运行快照与导出快照自然继承 `current_plan.steps` 新顺序。
- `Alt+Up` / `Alt+Down` 在步骤列表聚焦时调用相同入口；输入控件聚焦时不触发移动。
- `shared/diagnostics.py` 只读取当前 UI 日志或 LaunchFlow 日志文件，不读取 license；输出限制为最近 200 行以内并进行路径与标识符掩码。
- `shared/platform/diagnostics.py` 只提供 frozen 平台标签和有序路径别名；Windows 保持精确 `Windows`、`%LOCALAPPDATA%`、`%USERPROFILE%`，完整报告的字段顺序、标点、换行和脱敏算法仍由 `shared/diagnostics.py` 负责。
- 反馈对话框是本地预览/复制入口，不包含网络上传、邮件或 GitHub 调用。日志目录始终由 `shared.app_paths.get_logs_dir()` 解析。
- 打开日志目录仍由 `shared.diagnostics.open_logs_directory()` 作为公开入口；目录解析和 `mkdir(parents=True, exist_ok=True)` 保持在 diagnostics，实际桌面打开动作委托给 `shared/platform/desktop.py`。

## 16. 应用身份、历史载入与日志呈现

- `shared/app_icon.py` 是唯一应用图标入口：source 使用项目 `assets/launchflow.ico`，frozen 使用 `sys._MEIPASS/assets/launchflow.ico`；`forgottenlab.launchflow.editor` 在 QApplication 前设置。
- MainWindow 与 ActivationWindow 优先继承 QApplication 全局图标，并通过同一资源解析回退。资源缺失只写 warning，不阻断启动；PyInstaller 继续同时使用 `--icon` 和 `--add-data`。
- 历史列表只把 `itemClicked` 与 Enter 视为载入意图。方向键只改变选择；同路径载入被拒绝，dirty 切换先经过 save/discard/cancel 决策。
- 历史目标先安全解析到临时对象，再决定是否替换 `current_plan`，因此文件缺失或 JSON 损坏不会破坏当前编辑状态，也不改变方案 schema。
- `calculate_drop_target()` 集中处理首项上/下半区与 20px 首尾扩展区；自定义 drag layer 只负责视觉和插入索引，最终仍调用 `reorder_steps()`。
- `LogConsole` 以 `LogKind` 和 `QTextCharFormat` 增量写入 QTextDocument，最多保留 4000 blocks；磁盘 logger 始终保存原始纯文本。
- 日志仅在用户位于底部时自动跟随；用户向上查看时保留位置并显示“有新输出”。collapsed/normal/expanded 只改变 splitter 预设，不改变运行日志或编辑器试运行中 Command 的隐藏终端语义。

## 17. 拖拽生命周期、响应式日志工具栏与分段输入控件

- `ReorderableStepList` 不再跨越 `QDrag.exec()` 保存 `QListWidgetItem` 包装对象。拖拽身份写入自定义 MIME 并由 `step_id` 重新定位当前 item；`clear_drag_visual_state()` 只清理 ID、目标索引、cursor 和 viewport，不访问可能失效的 Qt 对象。
- drop 仍只调用 `MainWindow.reorder_steps()`，因此步骤对象、ID、JSON、试运行与导出顺序契约不变。源位置使用 paint overlay 的强调色虚线，ghost 只渲染一张缩放半透明卡片，不叠加第二层主题描边，也不修改 item foreground/background。
- 日志状态和显示/隐藏/恢复入口集中在 `LogHeader`。右侧工具栏只包含五项操作且自身透明无边框，并根据 layout margins、spacing、button size hint 和实际 drawer height 选择 `full`、`expand` 或 `hidden`；`resizeEvent`、`splitterMoved`、三态切换和主题切换共用同一更新入口。
- `collapsed` 隐藏日志正文、说明与右侧工具栏；`normal` 目标高度约 240px；`expanded` 目标约为 splitter 的 50%，同时保留上方编辑区至少 320px。
- `FieldThemeTokens` 是 LineEdit、TextEdit/PlainTextEdit、ComboBox、DoubleSpinBox/SpinBox 边框、focus 和背景的共享来源，也是分段控件 subcontrol、separator 与箭头颜色来源。多行日志控件不继承字段最小高度，避免压低显式日志高度。
- SpinBox 不固定单个 up/down subcontrol 高度，而给整体控件提供偶数可分内容区，由 Qt 生成相同尺寸命中区；主题绘制只在真实 `SC_SpinBoxUp/Down` 矩形内居中箭头。
- `TopBar` 使用 60px 固定高度、8px 上下 margin 和 `AlignVCenter`；标签显式透明，避免浅色主题出现继承背景块。

## 18. URL 打开平台合同

- 编辑器试运行仍沿用 `MainWindow` → `TrialRunWorker` → `RuntimeExecutor.run_plan()` → `run_url_step()`，没有新增 editor 平台分支或改变 `UrlStep`/方案 JSON。
- `shared/platform/urls.py` 只构造 frozen `UrlOpenSpec`。Windows 的空 `browser_path` 产生 `shell_open`，由 runtime 继续执行一次 `os.startfile(url)`；显式路径产生 `process`，argv 仍精确为 `[browser_path, url]`。
- 显式浏览器仍不设置 cwd、标准流、creation flags 或 startup info，且不 wait、communicate、读取 return code 或保留 Process handle。后续步骤仍由 `run_plan()`/嵌入主循环中的 `delay_after` 驱动。
- 源码 runtime 只用 `strip()` 判断空 URL，随后传递并记录原字符串；独立导出 runtime 保留历史上的 `str(...).strip()` 边界。两者都不解析 URL、不补协议、不使用 shell 字符串。
- 导出器只在深拷贝上写入 `_url_open`，嵌入 runtime 直接消费 spec，不重新推断默认/显式模式，也不把浏览器当作 bundled Application asset。
- 成功日志继续包含完整 URL，这是既有诊断行为与隐私边界；本阶段不新增 URL 日志。含敏感查询参数的方案仍应谨慎分享日志。
- 非 Windows 只保留显式浏览器的旧 `Popen` 兼容路径；默认浏览器明确未支持。本阶段没有加入 `webbrowser`、Qt `QDesktopServices`、Linux `xdg-open`/`gio open` 或 macOS `open`，也不构成 Linux/macOS 支持声明。

## 19. 日志目录桌面集成合同

- `shared.diagnostics.open_logs_directory() -> Path` 保持公开签名、返回值和两个 editor 调用点不变；source 与 frozen editor 继续使用同一入口。
- 日志目录仍由 `shared.app_paths.get_logs_dir()` 提供，并在选择平台 backend 前执行 `mkdir(parents=True, exist_ok=True)`。路径、Dev override、AppData 和 source/frozen 隔离均未改变。
- `shared/platform/desktop.py` 提供最小 `DesktopIntegration.open_directory(path)`。Windows backend 在方法调用时执行一次 `os.startfile(str(path))`，不启动 explorer/cmd、不等待、不读取 return code、不创建线程，也不修改 cwd 或环境。
- 非 Windows backend 保留原先的 silent no-op，同时仍返回由 diagnostics 创建的原 `Path`。本阶段没有实现 `xdg-open`、`gio open`、macOS `open`、Finder 或 Qt `QDesktopServices`，Linux/macOS 继续为 Planned。
- `FileNotFoundError`、`PermissionError`、一般 `OSError` 及 opener 不可用错误不被替换或吞掉；现有 UI 调用者继续按原方式捕获 `OSError` 并展示状态/错误。
- Phase 1e 只隔离目录打开。`shared/app_icon.py`、AppUserModelID、ICO/Qt 图标、诊断文本 `Windows:` 标签与 `%USERPROFILE%` 脱敏均保持原状。

## 20. Windows 应用进程身份合同

- `shared/app_icon.configure_windows_app_id(app_id: str = APP_USER_MODEL_ID) -> bool` 继续作为稳定公开入口，`APP_USER_MODEL_ID` 仍为 `forgottenlab.launchflow.editor`。
- `editor/main.py` 继续且仅调用该入口一次，并严格位于 `QApplication(sys.argv)` 之前。MainWindow、ActivationWindow 与其他 editor 代码不直接访问平台 backend。
- Windows 的实际 setter 由 `DesktopIntegration.configure_application_identity(app_id)` 承担：延迟访问 `ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID`，精确转发字符串一次，成功返回 `True`。
- `AttributeError` 与 `OSError` 继续转换为 `False`，其他异常继续原样传播。Linux、macOS 与 unknown backend 继续返回 `False` 且不访问 Windows API；这只是兼容行为，不是原生桌面支持声明。
- AppUserModelID 的平台调用虽与打开目录共用最小 `DesktopIntegration` 边界，但 ICO 路径、frozen `_MEIPASS/assets/launchflow.ico`、`QIcon` 加载、QApplication/顶层窗口图标及 PyInstaller `--icon`/`--add-data` 仍完全由原有图标与包装代码负责。

## 21. Diagnostics Presentation 合同

- `DiagnosticsPresentationProvider` 只构造 `platform_label` 与 `path_aliases`，不读取日志、不格式化完整报告、不访问 clipboard、不创建或打开目录，也不依赖 Qt、editor 或 licensing。
- Windows alias 顺序固定为非空 `LOCALAPPDATA` 后 `Path.home()`；替换继续使用 escaped literal 与 `re.IGNORECASE`，不执行 resolve、expand 或分隔符归一化。相同、嵌套、Unicode、空路径行为均由独立 smoke 冻结。
- `collect_diagnostics()`、`normalize_user_paths()`、`redact_diagnostic_text()` 与 `open_logs_directory()` 的公开签名保持不变；UI 私有 `_build_diagnostic_text(self) -> str`、完整文本、clipboard 及隐私说明保持不变。
- Linux、macOS 与 unknown 不选择 Windows provider，但 `LegacyPosixDiagnosticsPresentationProvider` 刻意保留旧 `Windows` 标签和 Windows 风格别名。这只是兼容 fallback；原生标签和别名仍为 Planned。

## 22. Shortcut Policy 合同

- `shared/platform/shortcuts.py` 提供 stdlib-only `ShortcutPolicy` 与 frozen `ShortcutProfile`，集中保存、另存为、试运行、导出、删除、上移和下移的字符串，不导入 Qt、editor、models 或 licensing，也不创建 UI、文件或平台输入 hook。
- Windows profile 精确保留 `Ctrl+S`、`Ctrl+Shift+S`、`Ctrl+R`、`Ctrl+E`、`Delete`、`Alt+Up` 和 `Alt+Down`。`editor/ui/main_window.py` 的公开 `SHORTCUTS` 仍是原 key 集合的普通 `dict`，QAction 创建位置、属性名、文本、菜单顺序和 signal/slot 均未改变。
- 保存、另存为、运行、导出和删除 QAction 仍为 `WindowShortcut`；上移/下移仍为 `WidgetWithChildrenShortcut` 并只添加到步骤列表。顶部操作区继续使用独立 QPushButton，但与菜单 action 复用相同 handler。
- Windows PySide6 6.9.3 探针确认 `StandardKey.Save`、`SaveAs`、`Delete` 分别呈现 `Ctrl+S`、`Ctrl+Shift+S`、`Del` 且各只有一个 binding；运行和导出没有对应 StandardKey。为保持七项同源字符串、现有 tooltip 的 `Delete` 文本和完整跨 action 一致性，本阶段不采用 StandardKey。
- `LegacyShortcutPolicy` 在 Linux、macOS 和 unknown 上保留历史 Ctrl/Alt 字符串，仅用于兼容，不表示 Command 键、原生菜单或真实键盘支持。原生映射必须在目标主机验证菜单、焦点、文本输入和物理键盘后另行设计。

## 23. Hardware Identity legacy-v1 合同

- Phase 1i 仅审计并冻结 `licensing/hwid.py` 的现有行为，没有实现 `HardwareIdentityProvider`，也没有修改 licensing、请求/许可证 schema 或 RSA 流程。完整证据与风险矩阵见 `docs/hardware-identity-audit.md`。
- Windows 依次读取 stripped `MachineGuid`、完整 stripped `vol C:` stdout，并始终加入 `platform.system/release/version`、hostname、username 的 `|` 连接 fallback；字典中的 Python 版本和 `platform.platform()` 不参与最终 Hash。
- legacy-v1 只按 `machine_guid + "||" + volume_serial + "||" + fallback` 序列化，UTF-8 后计算 SHA-256 uppercase hex。注册表/volume 异常变为空字符串，fallback 源异常继续传播；Linux、macOS 和 unknown 仅保留既有 fallback，仍不构成支持声明。
- `LFREQ1` 和 `lflic-1` 都直接绑定规范化后的 64 字符 machine ID，但 schema 中没有 identity algorithm version。现有许可证必须继续走完全相同的 legacy-v1 验证；任何新算法都需要独立版本、签名覆盖、迁移/补发策略，不能原地替换。
- machine ID 是稳定可关联的设备标识而非匿名数据。原始 parts、完整 digest、请求码和许可证内容不得进入日志、诊断、文档 fixture 或支持材料；自动测试只允许明显 synthetic 输入与固定 synthetic Hash。

## 24. HardwareIdentityProvider implementation-readiness 决策

- Phase 1j 仅完成实施准备审查，没有新增 provider 或修改 production licensing。完整决策见 `docs/hardware-identity-provider-readiness.md`，静态门禁为 `tools/check_hwid_provider_readiness_smoke.py`。
- 后续 provider 应位于 stdlib-only `shared/platform/identity.py`，只负责按既有顺序采集 `machine_guid`、完整 volume stdout、fallback 源以及现有可观察 metadata；`HardwareIdentityParts` 应为 frozen 内部值对象，绝不进入请求、许可证、日志或 diagnostics。
- fallback 过滤/连接、三字段 `||` 序列化、UTF-8 和 uppercase SHA-256 必须保留为可独立测试的 legacy-v1 纯函数。`licensing/hwid.py` 继续拥有不变的 `get_machine_id() -> str` facade，不在 import 时采集、不使用可变全局 singleton，也不缓存临时失败生成的 ID。
- `ActivationService` 与 `LicenseManager` 后续优先注入可选 keyword-only machine-ID callable，而不是暴露 provider。`LicenseManager` 必须先验签再调用 resolver；provider 异常不得报告为签名失败，旧许可证只允许 legacy-v1 精确比较。
- 版本迁移选择 Option B：`LFREQ1`、legacy request、`lfreq-1`、`lflic-1` 与无版本旧许可证永久解释为 legacy-v1；只有新 request/license schema 才可显式选择 v2，identity version 与值必须一起受签名覆盖。拒绝无版本的多 ID 任意匹配。
- 实施拆为 Phase 1k behavior-equivalent legacy-v1 extraction、Phase 1l versioned request/license container、Phase 1m 新算法实验和真实主机验证；不得合并为一个大改动。Phase 1j 不构成 Linux/macOS HWID 支持声明。

## 25. Phase 1k behavior-equivalent legacy-v1 Provider extraction

- `shared/platform/identity.py` 现在提供 frozen `HardwareIdentityParts`、`HardwareIdentityProvider` Protocol、Windows/Legacy Provider、单一 factory，以及命名明确的 legacy-v1 fallback、序列化和 Hash 纯函数。五个字段和 legacy dict 顺序仍精确为 `machine_guid`、`volume_serial`、`fallback`、`python`、`platform`。
- `licensing/hwid.py` 继续保留六个既有入口和签名。三个私有 helper 是兼容 wrapper，`get_machine_fingerprint_parts()` 每次新建 Provider 并注入这些 helper 与两个 metadata reader；`get_machine_id()` 仍恰好通过该 facade 采集一次，不缓存、也不执行第二次 volume 读取。
- Windows volume 读取仍精确调用当前 `execute_command("vol C:", "cmd")`，但执行器在 licensing facade 构造 Provider 时注入；stdlib-only 平台模块不导入 runtime，且只读取返回对象的 `stdout`。
- MachineGuid、完整 volume stdout、fallback 五源顺序、异常传播/转空边界、`||`、UTF-8、uppercase SHA-256 与固定 synthetic digest `92FD6B08959D22BC7EB9FEC57E6471C701CB7BDE158D48128D6BC403666DAC4D` 均保持不变。
- `ActivationService`、`LicenseManager`、管理员工具、请求/许可证 schema、RSA、plans、runtime、editor 与 build/export 均未修改。Linux、macOS 和 unknown 仍只使用旧 fallback，不能据此声明原生支持。
- HWID v2、identity version、versioned request/license container 与许可证迁移均未实现；Phase 1l 只有在单独授权后才可处理新容器。

## 26. Phase 1l versioned container design freeze

- Phase 1l 只冻结设计，没有修改 production licensing、admin、UI、HWID、RSA、canonical v1 bytes 或 build/export。完整合同见 `docs/versioned-request-license-container-design.md`，静态与 synthetic 门禁为 `tools/check_versioned_container_design_smoke.py`。
- Container Version、Payload Schema Version 与 Identity Algorithm Version 是三个独立维度。推荐 request 唯一为 `LFREQ2.<payload_b64url>.<checksum_hex>` / `lfreq-2`，推荐 license 唯一为 `LFLIC2.<payload_b64url>.<signature_b64url>` / `lflic-2`。
- 新 request checksum 精确覆盖 `b"LFREQ2." + payload_segment`，但只检测损坏、不提供认证。新 license 的签名输入精确为 `b"LFLIC2." + payload_segment`；container type/version/schema、固定签名算法、key ID、唯一 identity algorithm/value、product、edition、entitlements、有效期与标识均在签名 payload 内。
- `LFREQ2` 全 payload 都是未经认证的客户输入：request ID 只做 correlation、timestamp 不是可信时间、identity value 不证明请求来自该设备。customer、edition、entitlements、validity 与 product policy 只能来自管理员授权记录或显式输入；admin 默认 inspect-only，必须显式选择 issuance mode，request prefix 不自动签发或降级。replay 防护需要后续管理员侧持久状态，Phase 1l 未实施。
- `LFLIC2` 只允许内置/等价受信任配置中的精确 `(signing_algorithm, key_id)` registry entry；key ID 是完整 DER SPKI SHA-256，不得解释为路径、URL 或动态 crypto selector。验签成功后先检查 signed time/product/app-version/edition/entitlement/identity-algorithm policy，全部通过后才选择唯一 resolver、读取一次 identity，匹配成功后才暴露 entitlement。现有 `lflic-1` 顺序不变。
- 新格式要求 strict unpadded Base64URL、UTF-8 NFC canonical JSON、exact-field allowlist、duplicate-key 拒绝、整数 epoch、无 float/bool、显式尺寸上限与 raw-canonical round trip。未知 prefix、prefix/schema mismatch、无版本 match-any、候选 ID、silent legacy fallback 均 fail closed。
- `LFREQ1`、legacy request、`lfreq-1`、`lflic-1` 与无版本旧 license 永远走原 `legacy-v1` 路径，不改写旧 license。reissue 只能使用新 request、人工审批和新 license；回滚旧客户端需要原兼容 license，不能转换或降级匹配。
- `LFREQ2`/`LFLIC2` 尚无 production parser/encoder/signer，HWID v2 尚未定义或实施。下一步只能是独立 implementation review，不是发布或 issuance 授权。

## 27. Phase 1m admin issuance security readiness

- Phase 1m 只完成管理员签发安全 readiness，不修改现有 admin、licensing、identity、runtime、editor、schema、RSA、build/export 或 Release。完整设计见 `docs/admin-issuance-security-readiness.md`，静态与 synthetic 门禁为 `tools/check_admin_issuance_readiness_smoke.py`。
- 现有 `tools/license_admin.py`/`license_admin_core.py` 仍是固定 `lflic-1` 的 legacy 工具：部分 masked inspect、JSONL request-ID 检查、签名、直接输出和随后 append history 不是原子事务，也没有 AuthorizationRecord、显式 issuance mode、trusted key registry 或 policy registry。
- 后续管理员默认必须为 `inspect-only`；只有显式 `legacy-lflic-1` 或 `versioned-lflic-2`、approved AuthorizationRecord、精确 request digest、版本化 policy 和 exact trusted signing metadata 全部匹配后，才允许进入 reservation。request prefix、schema、identity 长度或 interactive confirmation 均不能选择模式或授权。
- 唯一推荐权威状态是 stdlib `sqlite3`：request claim、authorization reservation、operation 创建与 audit event 在同一 `BEGIN IMMEDIATE` transaction；JSONL 只可作为脱敏非权威导出。SQLite 与 filesystem 不能伪装成一个事务，未来 artifact 使用 operation-scoped temp、digest、atomic replace 和显式 recovery/quarantine 状态。
- Phase 1n/1o/1p/1q 必须分别实施 value/schema、inspect/replay transaction、synthetic signer seam/artifact recovery、显式 LFLIC2 mode。Phase 1m 本身没有实施 admin infrastructure、replay protection、signing、trusted registry、LFLIC2 issuance、migration 或 HWID v2。

## 28. Phase 2a1/2a2 macOS arm64 automated evidence boundary

- Phase 2a1 系列已经建立首个成功的自动化 macOS arm64 实验基线。GitHub-hosted Run #4（ID `31788202143`，commit `c96ff2cfbd56b9a2c09ccc7746cc355540af813a`）在 macOS 15.7.7 / Darwin arm64、Apple M1 (Virtual) runner 上完成；这不是实体 Mac 证据。
- Full smoke 证明受保护的 10 个 source import、Qt bootstrap 归因、Qt offscreen `MainWindow`、截图安全扫描、线程清理、synthetic Plan 往返和 injected runtime fixtures 通过。Qt 首次导入只新增 key `PYSIDE6_OPTION_PYTHON_ENUM`；不记录 value。bootstrap 后 `shared.app_icon` 的 added/changed/removed key 均为零。
- 目标 runner 上的 PyInstaller 6.20.0 成功生成 `$RUNNER_TEMP/launchflow-dist/LaunchFlow.app`。该 onedir bundle 为 arm64 Mach-O，包含 Qt Cocoa plugin，97 个 Mach-O dependencies 已被静态检查，bundle identifier 为 `io.github.forgottenlab.launchflow`，敏感文件名为零，且没有 Windows EXE 主产物。
- 该 bundle 是 unsigned for distribution / no Developer ID、not notarized、non-production。PyInstaller 可能产生的 ad-hoc 状态不等于 Developer ID signing，也不构成 Release。
- launch-boundary step 的 PASS 只表示安全策略正确执行。真实结果仍为 `bundle_launch_probe=BLOCKED`、`process_started=false`、`identity_read=false`、`request_generated=false`，原因是尚无获批的 identity-free ready marker；不得描述为 bundle launch 成功。
- Run #4 上传了经过 allowlist 与敏感扫描的实验 evidence artifact；它只属于 CI 证据，不进入 Git、`dist/`、`build/` 或 `releases/`。

跨平台证据必须按以下层次解释，不能用较低层的 PASS 推导较高层已经完成：

| Layer | Evidence | Current status |
|---|---|---|
| 1 | Windows current production support | **PASS — Windows x86_64 Beta** |
| 2 | macOS source-level automated compatibility | **PASS — Run #4** |
| 3 | macOS Qt offscreen GUI automated compatibility | **PASS — Run #4** |
| 4 | macOS frozen bundle build and static inspection | **PASS — unsigned experimental bundle** |
| 5 | frozen process startup | **NOT YET PROVEN / intentionally BLOCKED** |
| 6 | physical Mac UX | **NOT YET PROVEN** |
| 7 | signed/notarized distribution | **NOT YET PROVEN** |

因此 Windows x86_64 仍是唯一受支持的 Beta release platform；macOS arm64 只能表述为 **Experimental CI evidence passed / not a supported public release platform**。下一阶段只能是 Phase 2b identity-free frozen startup probe readiness/design review，不得在本阶段实现 startup seam、许可绕过或 Release。


---

## 29. 双版本架构（Phase 0–2）

LaunchFlow 现在是同一产品的两个独立分发版本：Basic 与 Professional。两套入口都可以导出独立 exe。这是已经落入 `main` 的仓库内实现。当前公开发布检查点是 `v0.2.0-beta.1`，同一 GitHub Release 同时提供 Windows x86_64 的 `LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe` 与 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`；它是 Beta，不是稳定版或跨平台生产发布。先前的 `v0.1.0-beta` 与 `v0.1.0-beta.2` 历史预发布保持不变。默认未设置的 edition context 仍然走 Professional / 单一产品路径，没有把默认入口改成 Basic。Windows x86_64 仍是唯一受支持的 Beta 发布平台。

更完整的合同与实现说明见 `docs/dual-edition-phase0-contract.md`、`docs/dual-edition-phase1a-basic-policy.md`、`docs/dual-edition-phase1b-windows-adapters.md` 和 `docs/dual-edition-phase2-launch-isolation.md`。面向用户的入口说明以 `README.md`、`README_EN.md`、`docs/beta-testing.md` 和 `docs/gui-smoke-checklist.md` 为准。

### Professional / 当前默认产品入口

- 启动 `python -m editor.main`，打包 `LaunchFlow.exe`，或从同一 `v0.2.0-beta.1` Release 下载 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`。
- 保留 Command、Wait（已保存步骤仍可加载和运行）、应用启动参数、自定义延迟以及现有快捷方式打开方式。工作台不再提供“+ 等待”按钮；步骤间隔请使用“后续延迟”。
- 启动时检查离线许可；数据目录为 `%LOCALAPPDATA%\LaunchFlow`，开发模式为 `LaunchFlow-Dev`（`tools/run_editor_dev.ps1`）。
- Professional 导出继续使用既有 `EMBEDDED_TEMPLATE`，其内容保持不变。
- 工作台导出前会再做一次无感许可复核：许可有效时不额外提示，许可缺失、无效、过期或不匹配时警告并中止导出。底层 `build_single_file_exe()` 仍不读取许可证。导出 exe 不是 Professional 独有能力。

### Basic

- 启动 `python -m editor.main_basic`，或打包 `LaunchFlow-Basic.exe`。默认的 `python tools/build_editor_release.py` 仍然只打包 Professional；Basic 需要显式加上 `--edition basic`。
- 免费，启动时不要求激活；不运行面向 Professional 数据的旧版迁移，也不探测或回退到 Professional 数据目录。
- 只接受本地 EXE、经过严格校验的指向本地 EXE 的 `.lnk`，以及 http/https URL。间隔固定为 1 秒。不提供 Command、Wait，也不提供自定义启动参数、工作目录或浏览器路径。
- 数据目录为 `%LOCALAPPDATA%\LaunchFlow-Basic`，开发模式为 `LaunchFlow-Basic-Dev`（`tools/run_editor_basic_dev.ps1`）。
- 工作台复用同一套 `MainWindow`，但会隐藏 Professional-only 的模板与高级应用配置；导出使用受限 Basic 运行器，不会嵌入 Command、Wait、脚本应用或未校验的快捷方式 shell-open 行为，也不检查许可，日志写在 LaunchFlow-Basic 下。
- 公开双版本安装包由 `python tools/build_editor_release.py --edition professional` 与 `--edition basic` 分别生成 `LaunchFlow.exe` 与 `LaunchFlow-Basic.exe`，再用 `python tools/package_public_release.py` 写出 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`、`LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe` 以及列出这两个文件的 `SHA256.txt`。

### 上下文与隔离

- `shared/edition_policy.py` 只在显式 Basic 上下文中强制 Basic 校验；未设置或 Professional 时保持现有单一产品行为。
- Basic 若将数据目录解析到 Professional 的默认根（`LaunchFlow` / `LaunchFlow-Dev`）必须失败关闭。
- 许可证里的 `edition=developer` 是授权字段，与产品版本 Basic / Professional 不是同一概念。
