# 构建 Windows 安装包
# 用法：powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
# 可选：-SkipTests 跳过测试，-SkipInstaller 只打包 exe

[CmdletBinding()]
param(
    [switch]$SkipTests,
    [switch]$SkipInstaller
)

$ErrorActionPreference = 'Stop'
# 英文版 Windows 的默认控制台编码为 cp1252，Python 输出中文会抛
# UnicodeEncodeError；统一强制 UTF-8，保证本地与 CI 行为一致。
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$packaging = $PSScriptRoot
$root = Split-Path -Parent $packaging
Set-Location $root

Write-Host "==> 读取版本号" -ForegroundColor Cyan
$version = (python -c "import sys; sys.path.insert(0, '.'); from nekoclick.version import __version__; print(__version__)").Trim()
if (-not $version) { throw "无法读取版本号" }
Write-Host "    NekoClick $version"

if (-not $SkipTests) {
    Write-Host "==> 运行测试" -ForegroundColor Cyan
    python -m pytest tests -q
    if ($LASTEXITCODE -ne 0) { throw "测试失败，已中止打包" }
}

Write-Host "==> 清理旧产物" -ForegroundColor Cyan
foreach ($dir in @('build', 'dist')) {
    if (Test-Path $dir) { Remove-Item $dir -Recurse -Force }
}

Write-Host "==> 生成版本资源" -ForegroundColor Cyan
python packaging\make_version_info.py
if ($LASTEXITCODE -ne 0) { throw "生成版本资源失败" }

# 仅保留 Python 与系统目录，避免 PyInstaller 从 PATH（如 JDK、其他 SDK）
# 误收集同名 DLL，导致包体膨胀或运行时不兼容。
Write-Host "==> 规整打包环境" -ForegroundColor Cyan
$pythonExe = (python -c "import sys; print(sys.executable)").Trim()
$pythonDir = Split-Path -Parent $pythonExe
$env:PATH = @(
    $pythonDir,
    (Join-Path $pythonDir 'Scripts'),
    (Join-Path $pythonDir 'DLLs'),
    (Join-Path $env:SystemRoot 'system32'),
    $env:SystemRoot
) -join ';'

Write-Host "==> PyInstaller 打包" -ForegroundColor Cyan
python -m PyInstaller packaging\NekoClick.spec --noconfirm --clean
if ($LASTEXITCODE -ne 0) { throw "PyInstaller 打包失败" }

$exe = Join-Path $root 'dist\NekoClick.exe'
if (-not (Test-Path $exe)) { throw "未生成 $exe" }
$exeSize = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host "    dist\NekoClick.exe ($exeSize MB)"

if ($SkipInstaller) {
    Write-Host "==> 已跳过安装程序" -ForegroundColor Yellow
    exit 0
}

$isccCandidates = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
    'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
    'C:\Program Files\Inno Setup 6\ISCC.exe'
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
    throw "未找到 Inno Setup 6（ISCC.exe）。请先安装：winget install JRSoftware.InnoSetup"
}

New-Item -ItemType Directory -Force -Path (Join-Path $root 'release-out') | Out-Null
Write-Host "==> 编译安装程序" -ForegroundColor Cyan
& $iscc "/DAppVersion=$version" (Join-Path $packaging 'installer.iss')
if ($LASTEXITCODE -ne 0) { throw "Inno Setup 编译失败" }

$installer = Join-Path $root "release-out\NekoClick-Setup-$version.exe"
if (-not (Test-Path $installer)) { throw "未生成安装程序" }
$hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLower()
$size = [math]::Round((Get-Item $installer).Length / 1MB, 1)
Write-Host ""
Write-Host "完成：" -ForegroundColor Green
Write-Host "  $installer ($size MB)"
Write-Host "  SHA-256: $hash"
Write-Host ""
exit 0
