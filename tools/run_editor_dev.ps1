[CmdletBinding()]
param(
    [string]$PythonCommand = "python"
)

$ErrorActionPreference = "Stop"
$sourceRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$localAppData = $env:LOCALAPPDATA
if ([string]::IsNullOrWhiteSpace($localAppData)) {
    $localAppData = [Environment]::GetFolderPath("LocalApplicationData")
}
if ([string]::IsNullOrWhiteSpace($localAppData)) {
    throw "无法定位 LOCALAPPDATA，LaunchFlow 开发模式未启动。"
}

$devDataRoot = Join-Path $localAppData "LaunchFlow-Dev"
$devLicensePath = Join-Path $devDataRoot "licenses\license.lic"
$previousDataRoot = $env:LAUNCHFLOW_DATA_DIR
$previousPluginPath = $env:QT_PLUGIN_PATH
$previousPlatform = $env:QT_QPA_PLATFORM

function Restore-ProcessEnvironment {
    if ($null -eq $previousDataRoot) {
        Remove-Item Env:LAUNCHFLOW_DATA_DIR -ErrorAction SilentlyContinue
    }
    else {
        $env:LAUNCHFLOW_DATA_DIR = $previousDataRoot
    }

    if ($null -eq $previousPluginPath) {
        Remove-Item Env:QT_PLUGIN_PATH -ErrorAction SilentlyContinue
    }
    else {
        $env:QT_PLUGIN_PATH = $previousPluginPath
    }

    if ($null -eq $previousPlatform) {
        Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    }
    else {
        $env:QT_QPA_PLATFORM = $previousPlatform
    }
}

function Set-DevQtPluginPath {
    # Conda installs qt6.conf next to python.exe, which can point platform
    # plugins at a different Qt than the PySide6 this interpreter imports
    # (for example a user-site wheel). QT_PLUGIN_PATH must follow that
    # PySide6 package so the windows plugin can initialize.
    $pluginPathOutput = & $PythonCommand -c "from pathlib import Path; import PySide6; print(Path(PySide6.__file__).resolve().parent / 'plugins')"
    if ($LASTEXITCODE -ne 0) {
        throw "无法定位当前解释器的 PySide6 plugins 目录。"
    }
    if ($pluginPathOutput -is [array]) {
        $pluginPath = ([string]($pluginPathOutput | Select-Object -Last 1)).Trim()
    }
    else {
        $pluginPath = ([string]$pluginPathOutput).Trim()
    }
    if ([string]::IsNullOrWhiteSpace($pluginPath) -or -not (Test-Path -LiteralPath $pluginPath)) {
        throw "当前解释器的 PySide6 plugins 目录不存在：$pluginPath"
    }
    $env:QT_PLUGIN_PATH = $pluginPath
    if ($env:QT_QPA_PLATFORM -in @("offscreen", "minimal")) {
        Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
    }
}

try {
    $env:LAUNCHFLOW_DATA_DIR = $devDataRoot
    Write-Host "LaunchFlow developer data: $devDataRoot"

    if (Test-Path -LiteralPath $devLicensePath -PathType Leaf) {
        Write-Host "Developer license found: $devLicensePath"
    }
    else {
        Write-Warning "尚未找到 developer license。程序将进入正常激活页面，不会跳过签名验证。"
        Write-Host "请将已签名且绑定本机的 lflic-1 license 放置到："
        Write-Host $devLicensePath
    }
    Set-DevQtPluginPath

    Push-Location -LiteralPath $sourceRoot
    try {
        & $PythonCommand -m editor.main
        $editorExitCode = $LASTEXITCODE
        if ($null -eq $editorExitCode) {
            $editorExitCode = 0
        }
    }
    finally {
        Pop-Location
    }

    if ($editorExitCode -ne 0) {
        throw "LaunchFlow 开发模式退出码：$editorExitCode"
    }
}
catch {
    Write-Error "LaunchFlow 开发模式启动失败：$($_.Exception.Message)" -ErrorAction Continue
    throw
}
finally {
    Restore-ProcessEnvironment
}