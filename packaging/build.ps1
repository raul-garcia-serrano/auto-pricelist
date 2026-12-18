# Builds the app (PyInstaller) and the installer (Inno Setup).
# Usage (from the project folder):  powershell -ExecutionPolicy Bypass -File packaging\build.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
# Build outside OneDrive/synced folders: reading/writing thousands of files there (the .venv libraries and
# PyInstaller temporaries) makes the build extremely slow. A dedicated build venv is created once and reused.
$base = Join-Path $env:LOCALAPPDATA "Auto-Pricelist-build"
$work = Join-Path $base "work"
$venv = Join-Path $base "venv"
$python = Join-Path $venv "Scripts\python.exe"
Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $work | Out-Null
if (-not (Test-Path $python)) {
    Write-Host "Creating build environment in $venv (only the first time)..."
    & py -3 -m venv $venv 2>$null; if (-not (Test-Path $python)) { & python -m venv $venv }
}
& $python -m pip install --quiet --disable-pip-version-check -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

$version = (Select-String auto_pricelist\__init__.py -Pattern 'APP_VERSION = "(.+)"').Matches[0].Groups[1].Value
Write-Host "Auto-Pricelist $version"

# Windows version resource of the .exe (company, product, version)
$v = ($version.Split(".") + @("0", "0", "0"))[0..3] -join ", "
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($v), prodvers=($v), mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'B&R Industrial Automation'),
      StringStruct('FileDescription', 'Auto-Pricelist - Generador de tarifas de cliente'),
      StringStruct('FileVersion', '$version'),
      StringStruct('InternalName', 'Auto-Pricelist'),
      StringStruct('OriginalFilename', 'Auto-Pricelist.exe'),
      StringStruct('ProductName', 'Auto-Pricelist'),
      StringStruct('ProductVersion', '$version')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Set-Content (Join-Path $work "version_info.txt") -Encoding utf8
$env:AP_VERSION_FILE = Join-Path $work "version_info.txt"

& $python -m PyInstaller packaging\auto_pricelist.spec --noconfirm --clean --distpath "$work\dist" --workpath "$work\pyinstaller"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

# Smoke test of the packaged exe (imports + both price list types) before building the installer
$exe = Join-Path $work "dist\Auto-Pricelist\Auto-Pricelist.exe"
$test = Start-Process $exe -ArgumentList "--selftest" -Wait -PassThru
if ($test.ExitCode -ne 0) {
    Get-Content (Join-Path $env:TEMP "autopricelist_selftest.log")
    throw "Self-test of the packaged app failed"
}
Write-Host "Self-test OK"

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
          "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup (ISCC.exe) not found" }
& $iscc "/DAppVersion=$version" "/DSourceDir=$work\dist\Auto-Pricelist" "/O$root\dist\installer" packaging\installer.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Get-ChildItem dist\installer\*.exe | Select-Object Name, @{n = "MB"; e = { [math]::Round($_.Length / 1MB, 1) } }
