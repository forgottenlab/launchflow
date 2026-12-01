# LaunchFlow Platform Support Matrix

## Target boundary and status vocabulary

- Current support: Windows x86_64 Beta.
- Experimental target: Linux x86_64.
- Priority experimental target: macOS arm64 on Apple Silicon, with M3 included in physical validation.
- Future consideration: Linux arm64, macOS x86_64, and macOS universal2.

The only permitted matrix statuses are `Supported`, `Partially portable`, `Windows-only`, `Planned`, `Requires real-device validation`, and `Not planned yet`. A reusable code path does not imply user support.

## Capability matrix

| Capability | Windows | Linux target | macOS target | Portability | Notes |
|---|---|---|---|---|---|
| Editor startup | Supported | Planned | Planned | Partially portable | No known P0 import-only blocker; the Windows identity API is delayed in `shared/platform/desktop.py`, but neither target has native-host evidence. |
| macOS arm64 CI bootstrap | Not planned yet | Not planned yet | Planned | Partially portable | Phase 2a1/2a2 recorded GitHub-hosted Apple Silicon Run #4 (`31788202143`) as the first successful experimental baseline: source/import, Qt offscreen MainWindow, synthetic plan/runtime, coupling and docs gates, plus a static check of an unsigned non-production `LaunchFlow.app`. The bundle launch probe remains `BLOCKED` before identity/request generation. This is experimental CI evidence, not a supported public release platform. |
| Plan save/load | Supported | Partially portable | Partially portable | Partially portable | JSON conversion/save is neutral (`shared/models.py:117-187`, `editor/services/plan_service.py:295-316`); platform parameters remain. |
| Recent plans | Supported | Partially portable | Partially portable | Partially portable | Plan history service is reusable after `PlatformPaths`; physical single-click/focus behavior still needs validation. |
| Four step schema | Supported | Partially portable | Partially portable | Partially portable | `app`, `url`, `command`, `wait` remain unchanged (`shared/models.py:31,145-187`). |
| Application step | Supported | Planned | Planned | Windows-only | Phase 1c centralizes the unchanged Windows target classification and launch spec in `shared/platform/applications.py`; trial run and exported launchers consume that contract. Runtime still owns fire-and-forget `Popen`/`os.startfile`. The legacy non-Windows fallback declares no supported target kinds; `.desktop`, AppImage, shell scripts, Unix executables, `.app`, `.command`, and native open semantics need separate policies and real-host validation. |
| URL step | Supported | Planned | Planned | Windows-only | Phase 1d centralizes Windows default/explicit mode selection in `shared/platform/urls.py`. Runtime still owns one `os.startfile(url)` or fire-and-forget `Popen([browser_path, url])`; export consumes the same internal spec without bundling the browser. The non-Windows backend rejects default opening, and no `xdg-open`, `gio open`, macOS `open`, `webbrowser`, or Qt opener is implemented. |
| Command step | Supported | Planned | Planned | Windows-only | Phase 1b centralizes the unchanged cmd/PowerShell LaunchSpec in `shared/platform/process.py`; trial run and exported launchers consume that contract. Non-Windows keeps the previous `/bin/sh -c` behavior only as an unsupported legacy fallback with no declared shells. Linux needs sh/bash and macOS needs zsh/bash policy plus real-host validation. |
| Wait step | Supported | Partially portable | Partially portable | Partially portable | Delay/stop logic is neutral (`runtime/launcher_runtime.py:227-240`); native runtime execution remains unverified. |
| Logging | Supported | Partially portable | Partially portable | Partially portable | Structured/raw process logging is reusable; launcher log root is Windows-only (`runtime/command_runner.py:20-31,102-157`, `tools/build_single_exe.py:88-102`). |
| Open logs directory | Supported | Planned | Planned | Windows-only | Phase 1e keeps `open_logs_directory() -> Path`, AppPaths resolution, mkdir timing, raw errors, and single Windows `os.startfile(str(path))` behavior through `shared/platform/desktop.py`. Non-Windows remains a silent no-op; no native opener is implemented. |
| Application process identity | Supported | Planned | Planned | Windows-only | Phase 1f keeps `forgottenlab.launchflow.editor`, the Boolean/error contract, and the single pre-QApplication facade call while routing the delayed shell32 setter through `DesktopIntegration`. Non-Windows remains a `False` no-op; no native identity is implemented. |
| Diagnostics | Supported | Planned | Planned | Partially portable | Phase 1g routes the unchanged `Windows` field label and ordered `%LOCALAPPDATA%`/`%USERPROFILE%` aliases through `shared/platform/diagnostics.py`. A full-text fixture freezes Windows output. Non-Windows selects a legacy provider that intentionally preserves the old Windows-centric text; native Linux/macOS labels and aliases remain unimplemented. Folder opening stays independent. |
| Offline activation | Supported | Planned | Planned | Partially portable | RSA and request parsing are reusable. Phase 1i freezes direct legacy machine-ID binding; Phase 1j selects permanent legacy-v1 interpretation and Option B migration; Phase 1k adds only the behavior-equivalent provider boundary. Phase 1l freezes `LFREQ2`/`LFLIC2` canonical and signed contracts only; no production parser/schema/migration or v2 exists. |
| HWID | Supported | Planned | Planned | Windows-only | Phase 1i freezes Windows registry value + complete volume stdout + always-included generic fallback, exact serialization/hash, and failure behavior using synthetic fixtures. Phase 1k now extracts those unchanged inputs and pure transforms into `shared/platform/identity.py`. Linux/macOS/unknown still use only the unstable legacy fallback; no native identity or support claim is implemented. |
| Platform/architecture in signed payload | Not planned yet | Not planned yet | Not planned yet | Not planned yet | Neither exists today (`licensing/request_token.py:45-55,74-91`, `licensing/license_schema.py:10-24`). Phase 1j requires any future identity version/value to use a new signed schema and rejects mutation of `LFREQ1`/`lflic-1` or unversioned fallback. |
| User data/config/cache paths | Supported | Planned | Planned | Partially portable | Phase 1a routes the unchanged Windows and override behavior through `shared/platform/paths.py`; non-Windows still uses a legacy compatibility fallback, not XDG or macOS-native locations. No Linux/macOS support claim follows from this abstraction. |
| Editor packaging | Supported | Planned | Planned | Windows-only | Windows ICO/EXE onefile only (`tools/build_editor_release.py:85-148`). Each OS must build itself. |
| Launcher export | Supported | Planned | Planned | Windows-only | Windows suffix collection and EXE output (`tools/build_single_exe.py:38,421-461,498-577`). |
| Bundled local applications | Supported | Planned | Planned | Windows-only | Current packable set is `.exe/.bat/.cmd/.com/.ps1`; complex AppImage, desktop, bundle, dylib/framework and licensing rules are undefined. |
| Icons | Supported | Planned | Planned | Windows-only | ICO/source/frozen/Qt/PyInstaller behavior remains in `shared/app_icon.py`; only the AppUserModelID setter delegates to `DesktopIntegration`. Linux needs PNG/SVG/desktop integration, macOS needs icns/Info.plist/Dock integration. |
| Native shortcuts/menu conventions | Supported | Requires real-device validation | Requires real-device validation | Partially portable | Phase 1h centralizes the exact seven-item Windows profile in `shared/platform/shortcuts.py` and freezes QAction/menu/tooltip/focus behavior. Linux/macOS use legacy Ctrl/Alt strings only; Command/native menu support is not implemented. StandardKey was audited on Windows but not adopted because Run/Export lack equivalents and partial conversion would split the contract. |
| Dark/light themes | Supported | Requires real-device validation | Requires real-device validation | Partially portable | QSS/font/control metrics need real host checks (`editor/ui/main_window.py:602-800`). |
| Physical GUI validation | Supported | Requires real-device validation | Requires real-device validation | Requires real-device validation | Offscreen evidence cannot prove fonts, window manager, Dock/taskbar, focus, pointer, keyboard, or DPI (`docs/beta-testing.md:249-269`). |
| Developer launch helper | Supported | Planned | Planned | Windows-only | Current helper is PowerShell plus `%LOCALAPPDATA%` (`tools/run_editor_dev.ps1:1-20`). |
| Clean-host packaged runtime | Supported | Planned | Planned | Windows-only | Current release checks target `LaunchFlow.exe` (`tools/validate_release_smoke.py:5,54-109`, `tools/validate_release_data_isolation.py:42-74`). |

## Current smoke classification

“Reusable” means the same behavioral contract can run on each platform with stdlib/Qt dependencies. “Parameterize” means split neutral assertions from backend-specific fixtures and add explicit skip reasons. “Native-specific” means keep a dedicated platform job and physical/release evidence.

| Check | Current platform requirement | Windows assumption | Parameterizable | Suggested labels | Recommendation |
|---|---|---|---|---|---|
| `tools/check_hwid_contract_smoke.py` | Any source host; standard library only | Windows behavior is fully injected; no registry, process, host, user, AppData, network, token, key, or signing access | Already synthetic | `platform-neutral`, `privacy-safe`, `contract-freeze` | Run on every host to protect legacy-v1 behavior; add separately versioned fixtures before any future algorithm. |
| `tools/check_hwid_provider_smoke.py` | Any source host; standard library only | Windows/legacy providers, readers, executor and facade are fully injected; source/fake-frozen import probes perform no identity collection | Already synthetic | `platform-neutral`, `privacy-safe`, `windows-equivalent` | Run on every host to protect provider selection, frozen parts, source order/counts, errors, pure transforms, facade seams, and no-cache/import behavior. |
| `tools/check_hwid_provider_readiness_smoke.py` | Any source host; standard library only | Static production boundaries plus the synthetic Phase 1i fixture | Already synthetic/static | `platform-neutral`, `privacy-safe`, `schema-freeze` | Keep Provider status at legacy-v1-extracted while rejecting v2, identity-version fields, match-any fallback, admin/provider coupling, and schema migration. |
| `tools/check_versioned_container_design_smoke.py` | Any source host; standard library only | Static legacy request/license/admin/HWID contracts plus local synthetic canonical vectors; no production imports, key resource, signature, identity, AppData, or network | Already synthetic/static | `platform-neutral`, `privacy-safe`, `schema-freeze`, `security-design` | Freeze `LFREQ2` unauthenticated/admin-state boundaries, `LFLIC2` exact trusted-key and policy-before-one-identity order, exact bytes, old-tool fail-closed behavior, compatibility/reissue policy, and unchanged v1 order; this is not implementation or platform support evidence. |
| `tools/check_license_request_smoke.py` | Any source host with crypto dependency | Activation-service case obtains current HWID (`:68-72`) | Yes | `platform-neutral`, `signing-authorization` | Keep token/corruption neutral; inject identity for provider cases. |
| `tools/check_license_admin_cli_smoke.py` | Any source host with crypto dependency | None; machine ID is supplied/mocked (`:71-81,181`) | Already mocked | `platform-neutral`, `signing-authorization` | Run on every host; continue using only temporary test keys. |
| `tools/check_readme_docs_smoke.py` | Any source host | Current public docs intentionally describe Windows | Yes | `platform-neutral` | Keep link/screenshot/sensitive-content checks; add support-wording contract. |
| `tools/check_app_paths_smoke.py` | Any host, currently Windows fixture | `LaunchFlow.exe` fixture (`:60-62`) | Yes | `platform-neutral` | Supply backend path fixtures; retain override/cwd isolation. |
| `tools/check_data_migration_smoke.py` | Any source host | Legacy locations currently originate from Windows product history | Yes | `platform-neutral` | Reuse copy/no-overwrite/secret exclusions with backend legacy roots. |
| `tools/check_command_capture_smoke.py` | Windows for full check | tasklist/cmd/CREATE_NO_WINDOW (`:37-64,196`) | Split neutral/backend cases | `windows-only`, `packaged-runtime` | Keep pipe/decode/returncode neutral; add Linux/mac native process tests. |
| `tools/check_url_backend_smoke.py` | Any source host for injected specs; Windows for runtime-equivalence assertions | `os.startfile`, explicit browser `Popen`, Windows default-browser contract | Yes | `platform-neutral`, `windows-only` | Keep construction/immutability/error fixtures neutral; retain Windows execution mocks and add native Linux/mac backends only in later supported phases. |
| `tools/check_desktop_integration_smoke.py` | Any source host with injected platform/opener/identity fixtures | Windows `os.startfile(str(path))`, shell32 AppUserModelID setter; non-Windows historical no-op/`False` | Yes | `platform-neutral`, `windows-only` | Keep API/order/error/no-side-effect fixtures neutral; add native desktop backends only in later supported phases. |
| `tools/check_diagnostics_presentation_smoke.py` | Any source host with injected platform/environment/home fixtures | Exact `Windows` label, `%LOCALAPPDATA%` then `%USERPROFILE%`, and historical non-Windows fallback | Yes | `platform-neutral` | Full-string fixture and path privacy cases freeze Windows output; native labels require later host-specific work. |
| `tools/check_diagnostics_smoke.py` | Any host, current Windows expectations | `Windows:` and `%USERPROFILE%` (`:50,67`) | Yes | `platform-neutral` | Retain bounded-log, redaction, clipboard, UI, and logs-directory assertions independently of presentation-provider coverage. |
| `tools/check_dev_mode_smoke.py` | Windows | PowerShell, `.cmd`, `%LOCALAPPDATA%` (`:173-198,248-254`) | No; add peers | `windows-only` | Keep unchanged; create separate Linux/mac source-entry checks. |
| `tools/check_app_icon_smoke.py` | Windows/offscreen | Stable AppUserModelID facade/order plus ICO/Qt/PyInstaller | No; add peers | `windows-only`, `packaged-runtime` | Keep facade and Windows icon evidence; add independent Linux/mac resource tests. |
| `tools/validate_release_smoke.py` | Real Windows build host | EXE/ICO/taskkill (`:54-109`) | No; add peers | `windows-only`, `packaged-runtime` | Retain; add native packaging checks on target hosts. |
| `tools/validate_release_data_isolation.py` | Real Windows packaged build | `LaunchFlow.exe` (`:42-74`) | No; add peers | `windows-only`, `packaged-runtime` | Add native clean-profile isolation gates per artifact. |
| `tools/validate_export_smoke.py` | Real Windows build host | `.cmd`, `.ps1`, PowerShell, EXE, `_MEI` (`:70-203`) | No; add peers | `windows-only`, `packaged-runtime` | Preserve Windows launcher evidence; create separate native exporters. |
| `tools/check_editor_gui_smoke.py` | Qt offscreen; real desktop still required | cmd defaults (`:218-222`) and Windows visual baseline | Yes | `platform-neutral`, `physical-gui` | Parameterize shells; run offscreen plus real Linux/mac GUI. |
| `tools/check_ui_spinbox_contract.py` | Qt widget host; real desktop still required | Current theme metrics were validated on Windows | Yes | `platform-neutral`, `physical-gui` | Run each Qt platform plugin plus native pointer/DPI check. |
| `tools/check_control_border_theme_smoke.py` | Qt offscreen; real desktop still required | Windows font/control visual baseline | Yes | `platform-neutral`, `physical-gui` | Reuse scale matrix (`:18-21`); add native render evidence. |
| `tools/check_topbar_alignment_smoke.py` | Qt offscreen; real desktop still required | Windows titlebar/font baseline | Yes | `platform-neutral`, `physical-gui` | Reuse scale assertions (`:18-21`); validate native menu/chrome. |
| `tools/check_tooltip_shortcut_smoke.py` | Qt offscreen | Literal Ctrl shortcut labels | Yes | `platform-neutral`, `physical-gui` | Make expected labels key-standard aware and validate native menus. |
| `tools/check_shortcut_policy_smoke.py` | Qt offscreen plus stdlib import probe; real keyboard still required | Exact Windows profile, `QKeySequence`, QAction/menu/button/context/tooltip and focus contract | Yes | `platform-neutral`, `windows-equivalent`, `physical-gui` | Keep provider/frozen/import checks neutral; retain Windows-equivalence fixtures and require real-host native menu/keyboard evidence before non-Windows claims. |
| `tools/check_step_editor_sync_smoke.py` | Qt offscreen | Command fixtures use current shell model | Yes | `platform-neutral` | Use backend capability fixtures; preserve dirty/snapshot contract. |
| `tools/check_step_reorder_smoke.py` | Qt offscreen; real drag still required | Output `.exe` fixture (`:194`) | Yes | `platform-neutral`, `physical-gui` | Parameterize artifact name; retain native drag/keyboard checklist. |
| `tools/check_drag_lifecycle_smoke.py` | Qt offscreen; real drag still required | None material | Yes | `platform-neutral`, `physical-gui` | Run item-lifetime contract everywhere (`:17`) plus native drag. |
| `tools/check_plan_history_single_click_smoke.py` | Qt offscreen; real pointer still required | None material | Yes | `platform-neutral`, `physical-gui` | Run history/dirty logic everywhere plus native focus/pointer. |
| `tools/check_log_toolbar_responsive_smoke.py` | Qt offscreen; real visual still required | Windows font/DPI baseline | Yes | `platform-neutral`, `physical-gui` | Run offscreen (`:17`) plus native font/DPI. |
| `tools/check_log_presentation_smoke.py` | Qt offscreen; real visual still required | Windows font/render baseline | Yes | `platform-neutral`, `physical-gui` | Reuse categorization; add native visual inspection. |

## Physical validation still required per claimed platform

- real mouse drag/drop, keyboard/menu shortcuts, focus, clipboard, dialogs, and accessibility;
- system light/dark theme, native fonts, 100%/125%/150% or equivalent scaling, multi-monitor behavior;
- taskbar/dock icon, app identity, window grouping, default browser, application opening, and reveal-folder behavior;
- shell invisibility/terminal behavior, locale/encoding, permission errors, signals, child-process cleanup;
- release artifact on a clean user profile, data-directory isolation, public-key resource lookup, quarantine/signing/notarization where applicable;
- exported launcher execution and packaged Application assets on the same native OS/architecture.

## Phase 1m administrator issuance readiness

Phase 1m is platform-neutral design evidence only. The readiness contract in
`docs/admin-issuance-security-readiness.md` selects a future inspect-only
default, explicit issuance modes, administrator-authoritative records, and
stdlib SQLite transactions. Its smoke uses only synthetic records and a shared
in-memory SQLite database; it does not load keys, sign, inspect host identity,
access AppData, or create artifacts.

This does not change the matrix: Windows x86_64 Beta remains the only supported
product target, and no admin infrastructure, replay protection, trusted
registry, LFLIC2 issuance, migration, HWID v2, or native-platform activation is
implemented.

## Phase 2a1 macOS arm64 CI bootstrap

The `macos-15` workflow, static smoke, experimental builder, bundle probe, and
launch-boundary report are on `main`. The job is read-only, uses pinned
dependencies and isolated `$RUNNER_TEMP` paths, and uploads only an explicit
seven-day evidence allowlist. GitHub-hosted Apple Silicon Run #4 (`31788202143`)
is the documented first successful experimental baseline; see
`docs/architecture.md` section 28 and `CHANGELOG.md`.

Offscreen MainWindow and injected plan/backend checks cannot establish native
GUI or backend support. Bundle execution remains `BLOCKED` because current
missing-license startup reads identity and creates a request before any safe
ready marker. No signing, notarization, stable macOS identity, physical-device,
clean-host, Gatekeeper, or Release evidence exists. Windows x86_64 remains the
only supported public Beta platform. This experimental CI evidence must not be
upgraded to a stable or cross-platform production-support claim. Every macOS
support status in the capability matrix therefore remains unchanged.
