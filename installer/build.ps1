# Satsuma - Windows build: PyInstaller (dist\Satsuma\) + Deno + Inno Setup (dist\Satsuma-<ver>-Windows-x64-Setup.exe)
# Requirements: 64-bit Python 3.10+, Inno Setup 7 or 6 (https://jrsoftware.org/isdl.php)
# Usage (from the project folder):  powershell -ExecutionPolicy Bypass -File installer\build.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Run($exe, [string[]]$argv) {
    & $exe @argv
    if ($LASTEXITCODE -ne 0) { throw "$exe failed (exit $LASTEXITCODE)" }
}

$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }
Run $py @("-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip")
Run $py @("-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", "requirements.txt", "pyinstaller")
Run $py @("-c", "from satsuma.logo import save_assets; save_assets('assets')")
$ver = (& $py -c "from satsuma.version import __version__; print(__version__)").Trim()
Write-Host "Satsuma $ver"

# Tag (v1.0.0) and version.py must match
if ($env:GITHUB_REF_TYPE -eq "tag" -and $env:GITHUB_REF_NAME -ne "v$ver") {
    throw "Tag $($env:GITHUB_REF_NAME) does not match satsuma/version.py ($ver)"
}

Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue

# 1) Application -> dist\Satsuma\Satsuma.exe
Run $py @("-m", "PyInstaller", "--noconfirm", "--clean", "--noconsole", "--onedir",
          "--name", "Satsuma", "--icon", "assets\satsuma.ico",
          "--add-data", "CHANGELOG.md;.",
          "--collect-all", "customtkinter", "--collect-all", "yt_dlp", "--collect-all", "yt_dlp_ejs",
          "--collect-all", "imageio_ffmpeg", "--hidden-import", "pystray._win32",
          "--hidden-import", "PIL._tkinter_finder", "--hidden-import", "PIL.ImageTk",
          "Satsuma.pyw")

# 2) Deno (JavaScript engine YouTube needs) next to Satsuma.exe
New-Item -ItemType Directory -Force build | Out-Null
$zip = "build\deno.zip"
Invoke-WebRequest "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip" -OutFile $zip
Expand-Archive $zip -DestinationPath "dist\Satsuma" -Force
if (-not (Test-Path "dist\Satsuma\deno.exe")) { throw "deno.exe missing" }

# 3) Smoke tests: the installer's command, then build the real window (catches missing modules)
$p = Start-Process "dist\Satsuma\Satsuma.exe" -ArgumentList "--set-language", "en" -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Satsuma.exe --set-language failed (exit $($p.ExitCode))" }
$report = Join-Path (Resolve-Path build) "self-test.txt"
$p = Start-Process "dist\Satsuma\Satsuma.exe" -ArgumentList "--self-test", "`"$report`"" -Wait -PassThru
if (Test-Path $report) { Get-Content $report | Write-Host }
if ($p.ExitCode -ne 0) { throw "Satsuma.exe self-test failed (exit $($p.ExitCode))" }

# 4) Installer
$iscc = (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $dirs = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs")
    $names = @("Inno Setup 7", "Inno Setup 7 (32-bit)", "Inno Setup 6")
    :search foreach ($n in $names) {
        foreach ($d in $dirs) {
            $p = Join-Path $d "$n\ISCC.exe"
            if (Test-Path $p) { $iscc = $p; break search }
        }
    }
}
if (-not $iscc) { throw "Inno Setup (ISCC.exe) not found - install Inno Setup 7 or 6" }
Write-Host "Inno Setup: $iscc"
Run $iscc @("/DAppVersion=$ver", "installer\Satsuma.iss")

Get-ChildItem dist\*-Setup.exe | ForEach-Object { Write-Host "Done: $($_.FullName)  ($([math]::Round($_.Length / 1MB, 1)) MB)" }
