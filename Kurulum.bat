@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Satsuma YouTube Downloader - Kurulum
cd /d "%~dp0"

set "APPDIR=%LOCALAPPDATA%\Programs\Satsuma"
set "REGKEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Satsuma"

echo.
echo   ==============================================
echo      Satsuma YouTube Downloader - Kurulum
echo   ==============================================
echo.

rem ---------------------------------------------------------------- 1) Python
set "PY="
for %%C in ("py -3" "python") do (
    if not defined PY (
        %%~C -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul && set "PY=%%~C"
    )
)
if not defined PY (
    echo [1/5] Python bulunamadi, winget ile kuruluyor...
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not defined PY (
    echo.
    echo  HATA: Python 3.9 veya ustu bulunamadi.
    echo  https://www.python.org/downloads/ adresinden kurun
    echo  ^(kurarken "Add Python to PATH" kutusunu isaretleyin^) ve bu dosyayi tekrar calistirin.
    echo.
    pause
    exit /b 1
)
echo [1/5] Python bulundu: %PY%

rem ---------------------------------------------------------------- 2) Dosyalar
echo [2/5] Dosyalar kopyalaniyor: %APPDIR%
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%%'\" | Where-Object { $_.CommandLine -like '*Satsuma.pyw*' } | Invoke-CimMethod -MethodName Terminate" >nul 2>nul
if /i not "%~dp0"=="%APPDIR%\" (
    robocopy "%~dp0." "%APPDIR%" /E /XD .venv __pycache__ .git dist build /XF *.pyc /NFL /NDL /NJH /NJS /NP >nul
    if errorlevel 8 (
        echo  HATA: Dosyalar kopyalanamadi.
        pause
        exit /b 1
    )
)

rem ---------------------------------------------------------------- 3) Paketler
echo [3/5] Gerekli paketler kuruluyor (birkac dakika surebilir)...
if not exist "%APPDIR%\.venv\Scripts\python.exe" (
    %PY% -m venv "%APPDIR%\.venv"
    if errorlevel 1 (
        echo  HATA: Sanal ortam olusturulamadi.
        pause
        exit /b 1
    )
)
set "VPY=%APPDIR%\.venv\Scripts\python.exe"
"%VPY%" -m pip install --disable-pip-version-check -q --upgrade pip
"%VPY%" -m pip install --disable-pip-version-check -q --upgrade -r "%APPDIR%\requirements.txt"
if errorlevel 1 (
    echo  HATA: Paketler kurulamadi. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)

rem ---------------------------------------------------------------- 4) Deno
echo [4/5] Deno (YouTube icin JavaScript motoru) kontrol ediliyor...
set "HAVE_DENO="
where deno >nul 2>nul && set "HAVE_DENO=1"
if exist "%USERPROFILE%\.deno\bin\deno.exe" set "HAVE_DENO=1"
if not defined HAVE_DENO (
    winget install -e --id DenoLand.Deno --silent --accept-package-agreements --accept-source-agreements >nul 2>nul
    where deno >nul 2>nul && set "HAVE_DENO=1"
    if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\deno.exe" set "HAVE_DENO=1"
)
if not defined HAVE_DENO (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://deno.land/install.ps1 | iex" >nul 2>nul
)

rem ---------------------------------------------------------------- 5) Kisayol + kayit
echo [5/5] Kisayollar olusturuluyor...
pushd "%APPDIR%"
"%VPY%" -m satsuma --install-shortcuts >nul
"%VPY%" -c "from satsuma.version import __version__; print(__version__)" > "%TEMP%\satsuma_ver.txt"
set /p VER=<"%TEMP%\satsuma_ver.txt"
del "%TEMP%\satsuma_ver.txt" >nul 2>nul
popd

copy /y "%APPDIR%\installer\Kaldir.bat" "%APPDIR%\Kaldir.bat" >nul
reg add "%REGKEY%" /v DisplayName /d "Satsuma YouTube Downloader" /f >nul
reg add "%REGKEY%" /v DisplayVersion /d "%VER%" /f >nul
reg add "%REGKEY%" /v Publisher /d "Berkay Yuksel" /f >nul
reg add "%REGKEY%" /v URLInfoAbout /d "https://github.com/berkay-yuksel/satsuma-yt-downloader" /f >nul
reg add "%REGKEY%" /v DisplayIcon /d "%USERPROFILE%\.satsuma\assets\satsuma.ico" /f >nul
reg add "%REGKEY%" /v InstallLocation /d "%APPDIR%" /f >nul
reg add "%REGKEY%" /v UninstallString /d "\"%APPDIR%\Kaldir.bat\"" /f >nul
reg add "%REGKEY%" /v NoModify /t REG_DWORD /d 1 /f >nul
reg add "%REGKEY%" /v NoRepair /t REG_DWORD /d 1 /f >nul

echo.
echo   Kurulum tamamlandi  (surum %VER%)
echo   Masaustu ve Baslat menusunde "Satsuma" kisayolu olusturuldu.
echo   Kaldirmak icin: Ayarlar ^> Uygulamalar ^> Satsuma YouTube Downloader
echo.
start "" "%APPDIR%\.venv\Scripts\pythonw.exe" "%APPDIR%\Satsuma.pyw"
timeout /t 4 >nul
exit /b 0
