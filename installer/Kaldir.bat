@echo off
setlocal EnableExtensions
title Satsuma YouTube Downloader - Kaldir
set "APPDIR=%LOCALAPPDATA%\Programs\Satsuma"

rem Kendi klasorunu silebilmek icin gecici klasorden calis
if /i not "%~1"=="--temp" (
    copy /y "%~f0" "%TEMP%\Satsuma_Kaldir.bat" >nul
    start "" cmd /c ""%TEMP%\Satsuma_Kaldir.bat" --temp"
    exit /b 0
)

echo.
echo   Satsuma YouTube Downloader kaldirilacak.
echo   (Indirdiginiz videolar silinmez.)
echo.
choice /c EH /m "  Devam edilsin mi? E=Evet H=Hayir"
if errorlevel 2 exit /b 0

powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%%'\" | Where-Object { $_.CommandLine -like '*Satsuma.pyw*' } | Invoke-CimMethod -MethodName Terminate" >nul 2>nul

if exist "%APPDIR%\.venv\Scripts\python.exe" (
    pushd "%APPDIR%"
    "%APPDIR%\.venv\Scripts\python.exe" -m satsuma --remove-shortcuts >nul 2>nul
    popd
)
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Satsuma" /f >nul 2>nul
timeout /t 1 >nul
rmdir /s /q "%APPDIR%"

choice /c EH /m "  Ayarlar da silinsin mi? E=Evet H=Hayir"
if errorlevel 2 goto done
rmdir /s /q "%USERPROFILE%\.satsuma"

:done
echo.
echo   Satsuma kaldirildi.
timeout /t 3 >nul
(goto) 2>nul & del "%~f0"
