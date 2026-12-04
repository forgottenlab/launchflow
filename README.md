<h1 align="center">🚀 LaunchFlow</h1>

<p align="center">面向 Windows 的可视化流程编排工具。</p>

<p align="center">🌐 <a href="README_EN.md">English</a> · <strong>简体中文</strong></p>

<p align="center">
  <a href="docs/platform-support-matrix.md"><img src="https://img.shields.io/badge/Windows-x86__64-0067b8?style=flat-square&amp;labelColor=555555" alt="支持平台 Windows x86_64"></a>
  <a href="https://github.com/forgottenlab/launchflow/releases"><img src="https://img.shields.io/github/v/release/forgottenlab/launchflow?include_prereleases&amp;style=flat-square&amp;label=Release" alt="包含 Beta 预发布的最新发布版本"></a>
</p>

Professional 提供“打开应用、访问网页、执行命令、等待”四种步骤和离线许可，并可保存、运行与导出工作流；Basic 免费、无需激活，只用于编排本地应用和 HTTP(S) 网页流程。

[查看更新日志](./CHANGELOG.md)

---

LaunchFlow 为每天都要重复执行的一组启动操作提供一个直观的桌面工作台。你不必先写批处理脚本，也不需要为某种编程语言安装专用插件；只要按顺序添加步骤、填写参数并点击运行，就能建立自己的工作环境、演示流程或交付启动器。

项目当前处于 **Beta** 阶段。当前公开发布检查点是 **`v0.2.0-beta.1`**，应用内部版本同为 **`0.2.0-beta.1`**。该 GitHub Release 同时提供 Windows x86_64 的 LaunchFlow Basic 与 LaunchFlow Professional 安装包。Basic 免费且无需激活；Professional 使用离线许可。二者都不是稳定版，也不提供跨平台生产支持。先前的 **`v0.1.0-beta`** 与 **`v0.1.0-beta.2`** 仍作为历史预发布保留，对应双版本架构之前的单一编辑器路径，本阶段不会修改它们。LaunchFlow 已通过真实 Windows 桌面交互、Release onefile、数据隔离和导出 onefile 验证，但尚未达到稳定版承诺。

![LaunchFlow Professional 深色工作台](docs/images/launchflow-workbench-dark.png)

> 上图为 Professional 工作台，可用「+ 应用 / + 网页 / + 命令」添加步骤。等待步骤仍可加载和运行，步骤间隔请使用“后续延迟”。下图是同样布局的 Basic 工作台：只保留应用和网页步骤，启动时不出现激活页。

![LaunchFlow Basic 深色工作台](docs/images/launchflow-basic-workbench-dark.png)

## ✨ 为什么做 LaunchFlow

很多工作并不复杂，只是重复：先打开编辑器，再启动辅助工具，然后打开项目网页，执行一条准备命令，最后等待服务就绪。脚本可以解决这类问题，却往往把路径、Shell 和错误处理隐藏在文本里；临时用户很难确认执行顺序，也不容易安全地修改其中一个环节。

LaunchFlow 把这些操作呈现为有顺序的步骤卡片。列表负责表达流程，右侧属性区负责编辑当前步骤，底部日志负责解释发生了什么。方案以可读的 JSON 保存；需要交给其他 Windows 用户时，还可以导出专用启动器 EXE。

它的定位是通用流程编排，而不是 Python、Java、Node 或任何特定运行环境的前端。运行某个外部工具时，目标电脑仍需具备该工具及其依赖；LaunchFlow 负责组织与调用，不伪装成依赖管理器。

## 🌟 核心能力

- 使用桌面图形界面创建、编辑、排序和删除步骤。
- 新增步骤后立即自动选中，并直接打开可编辑属性区。
- 保存当前方案、另存为新方案、加载方案和查看最近方案。
- 在导出前试运行完整方案，实时查看每一步的结果。
- 在 Professional 中捕获 Command 的 `command`、`returncode`、`stdout` 和 `stderr`，同时给出普通用户可理解的错误说明。
- 在深色与浅色主题之间切换，常用编辑控件保持一致的边框和可读性。
- 将方案导出为 Windows 单文件 EXE；符合条件的本地应用文件可随启动器携带。
- Professional 使用离线请求码和签名许可完成 Beta 授权，不依赖在线账户系统。Basic 启动时不要求激活。
- 把可变数据集中写入用户本地应用数据目录，避免污染 EXE 所在目录。

## 🧩 四种步骤类型

LaunchFlow 有意保持小而通用的步骤模型。Professional / 当前默认产品路径（`python -m editor.main` 或 `LaunchFlow.exe`）提供以下四种类型；Basic 只提供其中的应用和网页步骤。

| 界面名称 | 模型类型 | 用途 | 主要参数 |
| --- | --- | --- | --- |
| 应用 | `application` / `app` | 启动本地应用或可执行文件 | 路径、启动参数、后续延迟 |
| 网页 | `url` | 使用系统默认浏览器打开地址 | URL、后续延迟 |
| 命令 | `command` | 通过选定 Shell 执行通用命令 | 命令内容、Shell 类型、后续延迟 |
| 等待 | `wait` | 在流程中明确暂停一段时间 | 等待秒数 |

项目不会为 Python、Java、Node 等语言增加专用步骤。在 Professional 中，需要时可以把对应工具作为普通 Command 使用。这样可以保持方案格式稳定，也让编辑器适用于开发、办公、设计和教学等不同环境。

## 🖥️ 工作台

工作台由方案标题区、步骤列表、属性编辑区和运行日志组成。选中卡片后，右侧会显示当前步骤的名称与参数；新增步骤会立即进入同样的编辑状态，不需要再点一次列表。浅色主题保留相同的信息架构和操作位置。下图是 Professional 浅色工作台；再下一张是 Basic 浅色工作台，属性区不提供启动参数和自定义间隔。

![LaunchFlow Professional 浅色工作台](docs/images/launchflow-workbench-light.png)

![LaunchFlow Basic 浅色工作台](docs/images/launchflow-basic-workbench-light.png)

常用键盘操作与菜单、按钮共享同一处理函数，因此不会出现“按钮能保存、快捷键却走另一套逻辑”的差异：

| 操作 | 快捷键 |
| --- | --- |
| 保存当前方案 | `Ctrl+S` |
| 另存为 | `Ctrl+Shift+S` |
| 运行当前方案 | `Ctrl+R` |
| 导出 EXE | `Ctrl+E` |
| 删除当前步骤 | `Delete` |

## 🔀 调整步骤顺序

拖动步骤卡片即可改变执行顺序。拖动过程中，工作台会显示源位置占位、单一卡片预览和明确的插入线，并提示松开后将放到第几位。首位与末位也有可投放区域。排序只改变现有步骤的顺序，不会转换步骤类型，也不会修改方案 schema。

![Professional 步骤拖拽排序](docs/images/launchflow-step-reorder.png)

## 📜 运行与日志

点击“试运行”或按 `Ctrl+R` 后，LaunchFlow 按列表顺序执行方案。日志抽屉集中显示启动、执行、输出、等待、成功和失败状态；它可以折叠、恢复和清空，并在窗口高度有限时自动收纳右侧工具。

![Professional 运行与输出日志](docs/images/launchflow-log-console.png)

Professional 的命令输入框会在输入前缀（例如 py）或参数短划线（-）时给出建议，选中后才写入，不会在输入过程中自动改写命令。Command 在后台以无控制台窗口方式运行，界面仍会保留原始诊断信息。若 Windows 返回 `9009`，日志会在保留退出码和 stderr 的同时提示“未找到可执行命令，请检查程序是否安装或是否加入 PATH。”；找不到目标文件或权限不足时也会显示对应的友好说明。原始 `command`、`returncode`、`stdout`、`stderr` 不会被隐藏。

Application 步骤用于启动外部程序，本身不等待外部程序退出；后续延迟用于给应用留出启动时间。添加应用步骤后，可以输入程序名（例如 steam）再点击「查找」或在路径框按 Enter，不必先在磁盘里逐层选择；也可以浏览或直接填写绝对路径。查找只会检索本机常用位置，不会扫描整个磁盘。URL 使用系统默认浏览器。Wait 是流程中的显式暂停。若一个步骤失败，日志会明确标识失败位置，方便在编辑器中返回该步骤修正参数。

## 🗂️ 方案、最近记录与备份

方案以 JSON 文件保存，用户可以自由选择保存位置。菜单中的“最近方案”会列出最近打开或保存过的方案；单击条目即可打开，清理失效记录不会删除原始方案文件。

![Professional 最近方案记录](docs/images/launchflow-plan-history.png)

当前产品路径（`python -m editor.main` 或 `LaunchFlow.exe`）会把应用自身的设置、日志、许可和最近记录放在 `%LOCALAPPDATA%\LaunchFlow`。Basic 入口（`python -m editor.main_basic`）使用相互隔离的 `%LOCALAPPDATA%\LaunchFlow-Basic`，不会读取或迁移 Professional 数据。测试和自动化可以通过 `LAUNCHFLOW_DATA_DIR` 指向隔离目录，但该覆盖不能用来让 Basic 写入 Professional 目录。程序不会默认在源码目录、当前工作目录、桌面或 EXE 旁边创建可变数据文件夹。

升级前建议备份自己保存的方案 JSON 和 `%LOCALAPPDATA%\LaunchFlow` 中需要保留的数据。LaunchFlow 的迁移策略以保守复制为主，不应覆盖更新的数据；显式选择的方案保存位置和导出位置始终由用户决定。


## 🧱 两个版本

当前公开下载同时提供 LaunchFlow Basic 与 LaunchFlow Professional，二者共享检查点 `v0.2.0-beta.1`。请用同页的 `SHA256.txt` 校验对应安装包；不要把历史预发布 `v0.1.0-beta.2` 的资产当成这一检查点的新安装包。

- Professional：从 [GitHub Release v0.2.0-beta.1](https://github.com/forgottenlab/launchflow/releases/tag/v0.2.0-beta.1) 下载 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`，并用同页的 `SHA256.txt` 校验。也可以从源码启动 `python -m editor.main`，或打包 `LaunchFlow.exe`。它保留 Command、Wait、高级 Application 配置、现有快捷方式打开方式，以及离线许可。用户数据位于 `%LOCALAPPDATA%\LaunchFlow`。
- Basic：从同一 Release 下载 `LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe`，并用同页的 `SHA256.txt` 校验。也可以从源码启动 `python -m editor.main_basic`，或打包 `LaunchFlow-Basic.exe`。它只接受 Application 与 http/https URL，启动时不要求许可证，数据位于 `%LOCALAPPDATA%\LaunchFlow-Basic`。工作台不会提供 Command、Wait、应用启动参数或自定义间隔，导出的独立启动器也使用不含这些能力的受限运行器。

开发模式分别使用 `tools/run_editor_dev.ps1`（`LaunchFlow-Dev`）和 `tools/run_editor_basic_dev.ps1`（`LaunchFlow-Basic-Dev`）。默认的 `python tools/build_editor_release.py` 仍然只打包 Professional；Basic 需要显式加上 `--edition basic --non-interactive`。公开双版本资产可用 `python tools/package_public_release.py` 从已构建的 `LaunchFlow.exe` 与 `LaunchFlow-Basic.exe` 生成版本化文件名和组合 `SHA256.txt`。只需要 Basic 公开资产时，仍可使用 `python tools/package_basic_public_release.py`。

![LaunchFlow Basic 深色工作台](docs/images/launchflow-basic-workbench-dark.png)

> Basic 工作台与 Professional 共用同一界面结构，但标题为 “LaunchFlow Basic 工作台”，步骤按钮只剩「+ 应用」和「+ 网页」，也没有许可证或激活界面。上文的深色和浅色对照图分别展示了两个版本。

## 📦 导出 Windows 启动器

完成试运行后，可点击“导出 EXE”或按 `Ctrl+E`。导出对话框会展示输出目录、文件名、方案步骤摘要、携带文件检查以及构建状态。真正开始构建前，用户仍有机会返回编辑器修正方案。

![Professional 导出工作流](docs/images/launchflow-export-workflow.png)

导出的启动器是针对当前方案生成的 Windows onefile 程序。它包含运行该方案所需的启动器代码和方案数据，但不会自动捆绑所有第三方运行环境。Professional 入口导出的运行器仍包含 Command 与 Wait；从 Basic 入口导出时，会改用一份不含这些能力的受限运行器：

- URL 仍依赖目标电脑的默认浏览器和网络条件。
- Command 仍依赖目标电脑已安装的命令、Shell、PATH 和相关文件。
- Application 只有在导出检查确认可携带时才会复制相应本地文件；复杂应用的 DLL、运行库、配置、驱动和注册表依赖不会被自动推断。
- 导出成功只证明构建完成，不等于目标电脑的所有外部依赖都已满足。

因此，导出前应先在编辑器内试运行；导出后应在干净的 Windows 测试目录中再次运行生成的 EXE，并确认它没有在自身目录旁产生意外数据。向他人分发前，还应检查第三方软件的许可条款。

Professional 工作台在选择输出路径并开始打包前，会再次校验本地离线许可。许可有效时不会因为这次复核再弹出确认或提示，流程与原来的成功导出相同；许可缺失、无效、过期或不匹配时会提示并中止导出。Basic 导出不检查许可。 Professional 导出的独立启动器在执行命令步骤时会弹出可交互的控制台窗口（`CREATE_NEW_CONSOLE` 并继承标准输入输出），便于查看输出和交互；编辑器内试运行仍将输出捕获到日志面板，不弹出控制台。这不是完整的交互式终端功能。Basic 导出不包含命令步骤。

## ⚡ 快速开始

### 使用发布包

请从 [GitHub Release v0.2.0-beta.1](https://github.com/forgottenlab/launchflow/releases/tag/v0.2.0-beta.1) 下载对应的 `LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe` 或 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`，并用同页的 `SHA256.txt` 核对校验和。当前项目仍处于 Beta；这些公开包仅支持 Windows x86_64，不是稳定版或跨平台生产发布。不要从非官方位置获取可执行文件。若你之前下载过同名的 Basic 安装包，校验和已经变化，请重新下载后再核对。

Basic 发布包的基本流程：

1. 把 `LaunchFlow-Basic-v0.2.0-beta.1-win-x64.exe` 放入普通用户可写目录并启动。
2. 这是 LaunchFlow Basic：免费、无需激活，启动时不会出现授权页。
3. 新建方案，添加应用或网页步骤并填写参数。添加应用时，可按名称查找、浏览或填写路径。
4. 先试运行，确认日志无未解决错误。
5. 保存方案；需要交付时再执行导出。

Professional 发布包请下载 `LaunchFlow-Professional-v0.2.0-beta.1-win-x64.exe`。它使用离线许可，启动时若许可缺失或无效会进入激活流程；工作台在导出前还会再次无感复核许可。不要把 Basic 包当成 Professional，也不要把历史预发布 `v0.1.0-beta.2` 的资产当成这一检查点的新安装包。

### 从源码运行

已验证的开发环境使用 Python 3.13.9、PySide6 6.9.3 和 PyInstaller 6.20.0。项目目前没有依赖清单文件，建议在独立虚拟环境中显式安装所需包：

```powershell
git clone https://github.com/forgottenlab/launchflow.git
cd launchflow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "PySide6==6.9.3" "PyInstaller==6.20.0" cryptography
python -m editor.main
```

当前这条命令启动的是 Professional / 现有产品路径。若要在源码模式下启动 Basic（不要求许可证，数据写入 `LaunchFlow-Basic`），使用 `python -m editor.main_basic`。

若 PowerShell 的执行策略阻止激活脚本，可以直接调用虚拟环境中的 Python，而不修改系统策略：

```powershell
.\.venv\Scripts\python.exe -m pip install "PySide6==6.9.3" "PyInstaller==6.20.0" cryptography
.\.venv\Scripts\python.exe -m editor.main
```

依赖版本记录的是当前验证基线，并不代表其他兼容版本一定不可用。构建导出功能需要 PyInstaller；只运行编辑器仍需要 PySide6 和用于许可验签的 cryptography。

## 🔐 离线许可

Beta 版使用机器绑定的离线许可流程。客户端生成以 `LFREQ1.` 开头的请求码；管理员根据请求签发 `.lic` 文件；客户端使用随程序发布的 RSA 公钥验证签名、机器绑定、产品、用途和有效期。

请求码不是许可证，不能直接激活应用。签名私钥只属于管理员环境，不进入 Git、客户端、发布包或用户数据目录。客户端只需要公钥，冻结后的应用也必须能从打包资源中读取它。LaunchFlow 不提供跳过签名、机器码或有效期验证的开发后门；开发数据隔离只改变数据目录，不改变验证算法。

请不要在 issue、截图或日志中公开完整请求码、许可签名或其他授权材料。需要反馈许可问题时，说明错误类型、应用版本和操作步骤即可，并对请求标识做脱敏处理。

## 🛡️ 隐私与网络行为

LaunchFlow 的核心编辑、保存、运行和离线授权流程在本地完成。它不会把方案内容自动上传到项目服务器，也不会因为缺少外部数据而伪造成功结果。URL 和用户主动配置的 Command 可能访问网络，实际行为由目标地址或命令决定。

日志可能包含用户输入的命令、文件路径和外部程序输出。提交问题前请先检查并删除账号标识、令牌、内部地址等敏感内容。导出的方案也应在分享前审查，尤其是命令参数和本地文件路径。

## 🏗️ 项目结构

```text
editor/        桌面编辑器与交互控件
runtime/       方案执行与日志结果
licensing/     客户端许可请求、离线激活与验签
shared/        模型、路径与通用服务
tools/         构建、导出、smoke 和文档验证脚本
docs/          架构、测试说明与截图资源
assets/        应用图标等只读发布资源
data/          源码模式使用的只读默认资源
```

仓库没有独立的 `exporter/` 包；Windows 启动器的导出入口位于 `tools/build_single_exe.py`，相关运行逻辑复用 `runtime/`。授权代码统一位于 `licensing/`。

方案模型和发布格式属于兼容性边界。贡献代码时，不要在没有迁移设计和测试的情况下改变四种步骤、机器码算法、`LFREQ1` 格式、`lflic-1` schema 或 RSA 签名流程。

## 🧪 验证

仓库提供独立 smoke 脚本，适合在 Windows 本机逐项运行。文档与截图合同可以这样检查：

```powershell
python tools/check_readme_docs_smoke.py
python tools/check_dual_edition_phase2_smoke.py
python tools/check_export_license_recheck_smoke.py
python tools/check_public_release_packaging_smoke.py
python tools/validate_basic_release_smoke.py
python tools/validate_professional_release_smoke.py
python tools/check_editor_gui_smoke.py
python tools/check_step_reorder_smoke.py
python tools/check_log_presentation_smoke.py
python tools/check_plan_history_single_click_smoke.py
python tools/validate_release_data_isolation.py
python tools/validate_export_smoke.py
```

真实截图可通过 `python tools/generate_readme_screenshots.py` 重新生成。该脚本实例化正式窗口和控件，使用隔离数据目录，不读取或创建许可证，并分别生成 Professional 与 Basic 工作台截图。截图生成不能替代物理桌面的键盘、鼠标和缩放检查；发布检查仍应包含实际 Windows GUI 交互和打包 EXE 验证。

## ⚠️ 当前限制

- 仅面向 Windows 桌面；其他系统尚未作为发布目标验证。
- 项目仍处于 Beta，界面细节和非兼容性较低的行为可能继续调整。
- Professional / 当前默认路径支持 Application、URL、Command、Wait 四种通用步骤；Basic 只提供 Application 与 URL。两套路径都没有条件分支、循环或远程执行。
- Application 采用启动后继续的模型，不负责监控外部程序生命周期。
- 在 Professional 中，Command 能捕获标准输出、错误输出与退出码，但无法替代外部工具自己的安装和配置诊断。
- 导出器不能自动识别复杂应用的全部依赖，跨机器交付需要人工验证。
- Professional 当前授权为离线签名许可，不提供在线账户、自动续期或云端方案同步。Basic 启动时不要求激活。
- 源码当前采用保留所有权利的许可，尚未授予开源使用许可。

## 🗺️ 路线图

Beta 后续工作会优先围绕可靠性和可理解性推进：

1. 扩大真实 Windows 桌面、不同缩放比例和干净用户环境的回归覆盖。
2. 继续改善导出前依赖检查、失败定位和面向普通用户的提示。
3. 继续完善升级说明和可重复构建记录；公开检查点已随发布提供同页 `SHA256.txt`。
4. 在不改变通用步骤定位的前提下优化方案组织、历史记录和可访问性。
5. 评估未来在线授权设计，但不会削弱现有离线签名验证边界。

路线图不是稳定版承诺；具体内容会以验证结果和发布说明为准。

## 💬 反馈与贡献

欢迎通过 [GitHub Issues](https://github.com/forgottenlab/launchflow/issues) 提交可复现的问题。请包含 Windows 版本、LaunchFlow 版本、步骤类型、预期行为、实际行为和脱敏后的相关日志。若问题涉及导出，请同时说明是在编辑器试运行、构建阶段还是生成的 EXE 中发生。

提交变更前请运行与修改范围对应的 smoke；涉及共享模型、许可、安全边界、数据目录或导出流程时，应运行更完整的验证集。不要提交真实许可证、请求码、密钥、用户方案、构建产物或包含个人路径的截图。

## 📄 许可

Copyright © forgottenlab. All rights reserved.

当前仓库可供查看和协作评估，但尚未授予开源软件许可。除非权利人另行书面授权，不得把源码或构建产物视为可自由复制、修改或再分发的软件。详情见 [LICENSE](./LICENSE)。
