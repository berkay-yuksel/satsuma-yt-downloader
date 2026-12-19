; Satsuma YouTube Downloader — Windows kurulum sihirbazı (NSIS / Modern UI 2)
; Derlemek için: python installer/build_setup.py
Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 64

!ifndef VERSION
  !define VERSION "0.0.0"
!endif
!ifndef STAGE
  !define STAGE "build\stage"
!endif
!ifndef OUTDIR
  !define OUTDIR "dist"
!endif
!define APPNAME "Satsuma YouTube Downloader"
!ifndef PUBLISHER
  !define PUBLISHER "Satsuma"
!endif
!ifndef REPO_URL
  !define REPO_URL "https://github.com"
!endif
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\Satsuma"

Name "${APPNAME}"
BrandingText "Satsuma ${VERSION} · github.com/berkay-yuksel"
OutFile "${OUTDIR}\Satsuma-${VERSION}-Windows-x64-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Satsuma"
InstallDirRegKey HKCU "Software\Satsuma" "InstallDir"
RequestExecutionLevel user
ShowInstDetails nevershow
ShowUninstDetails nevershow

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "FileDescription" "${APPNAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "© ${PUBLISHER} — MIT License"

!include MUI2.nsh
!include FileFunc.nsh
!include LogicLib.nsh

; ------------------------------------------------------------------ görünüm
!define MUI_ICON "${STAGE}\..\setup.ico"
!define MUI_UNICON "${STAGE}\..\setup.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${STAGE}\..\wizard.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "${STAGE}\..\wizard.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "${STAGE}\..\header.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "${STAGE}\..\header.bmp"
!define MUI_ABORTWARNING
!define MUI_ABORTWARNING_TEXT "$(T_ABORT)"

; dil seçimi: açılışta sorulur (bilgisayarın dili önceden seçili gelir), seçim hatırlanır
!define MUI_LANGDLL_ALWAYSSHOW
!define MUI_LANGDLL_ALLLANGUAGES
!define MUI_LANGDLL_REGISTRY_ROOT "HKCU"
!define MUI_LANGDLL_REGISTRY_KEY "Software\Satsuma"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"
!define MUI_LANGDLL_WINDOWTITLE "Satsuma"
!define MUI_LANGDLL_INFO "Lütfen kurulum dilini seçin / Please select a language:"

; ------------------------------------------------------------------ sayfalar
!define MUI_WELCOMEPAGE_TITLE "$(T_WELCOME_TITLE)"
!define MUI_WELCOMEPAGE_TEXT "$(T_WELCOME_TEXT)"
!insertmacro MUI_PAGE_WELCOME

!define MUI_DIRECTORYPAGE_TEXT_TOP "$(T_DIR_TOP)"
!insertmacro MUI_PAGE_DIRECTORY

!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "$(T_FINISH_TITLE)"
!define MUI_FINISHPAGE_TEXT "$(T_FINISH_TEXT)"
!define MUI_FINISHPAGE_RUN "$INSTDIR\Satsuma.exe"
!define MUI_FINISHPAGE_RUN_TEXT "$(T_RUN)"
!define MUI_FINISHPAGE_SHOWREADME ""
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(T_DESKTOP)"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION DesktopShortcut
!define MUI_FINISHPAGE_LINK "$(T_LINK)"
!define MUI_FINISHPAGE_LINK_LOCATION "${REPO_URL}"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; ilk dil varsayılandır
!insertmacro MUI_LANGUAGE "Turkish"
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_RESERVEFILE_LANGDLL

; ------------------------------------------------------------------ metinler (TR / EN)
LangString T_CAPTION   ${LANG_TURKISH} "${APPNAME} ${VERSION} — Kurulum"
LangString T_CAPTION   ${LANG_ENGLISH} "${APPNAME} ${VERSION} — Setup"
LangString T_UNCAPTION ${LANG_TURKISH} "${APPNAME} — Kaldır"
LangString T_UNCAPTION ${LANG_ENGLISH} "${APPNAME} — Uninstall"
LangString T_ABORT ${LANG_TURKISH} "Kurulumdan çıkmak istediğinize emin misiniz?"
LangString T_ABORT ${LANG_ENGLISH} "Are you sure you want to quit the setup?"
LangString T_WELCOME_TITLE ${LANG_TURKISH} "Satsuma'ya hoş geldiniz"
LangString T_WELCOME_TITLE ${LANG_ENGLISH} "Welcome to Satsuma"
LangString T_WELCOME_TEXT ${LANG_TURKISH} "Bu sihirbaz ${APPNAME} ${VERSION} sürümünü bilgisayarınıza kuracak.$\r$\n$\r$\n• Video, playlist ve altyazı indirme$\r$\n• Kalite ve dosya boyutunu indirmeden önce görme$\r$\n• Parçalı (hızlı) indirme, duraklat / devam$\r$\n$\r$\nPython ya da başka bir program kurmanıza gerek yok; gereken her şey kurulumla gelir. Yönetici izni gerekmez.$\r$\n$\r$\nDevam etmek için İleri'ye tıklayın."
LangString T_WELCOME_TEXT ${LANG_ENGLISH} "This wizard will install ${APPNAME} ${VERSION} on your computer.$\r$\n$\r$\n• Download videos, playlists and subtitles$\r$\n• See the quality and file size before downloading$\r$\n• Segmented (fast) downloads, pause / resume$\r$\n$\r$\nNo need to install Python or anything else; everything comes with the setup. No administrator rights required.$\r$\n$\r$\nClick Next to continue."
LangString T_DIR_TOP ${LANG_TURKISH} "Satsuma aşağıdaki klasöre kurulacak. Varsayılan konum önerilir."
LangString T_DIR_TOP ${LANG_ENGLISH} "Satsuma will be installed in the folder below. The default location is recommended."
LangString T_FINISH_TITLE ${LANG_TURKISH} "Kurulum tamamlandı"
LangString T_FINISH_TITLE ${LANG_ENGLISH} "Setup complete"
LangString T_FINISH_TEXT ${LANG_TURKISH} "Satsuma ${VERSION} kuruldu ve Başlat menüsüne eklendi.$\r$\n$\r$\nKaldırmak için: Ayarlar › Uygulamalar › ${APPNAME}"
LangString T_FINISH_TEXT ${LANG_ENGLISH} "Satsuma ${VERSION} is installed and added to the Start menu.$\r$\n$\r$\nTo uninstall: Settings › Apps › ${APPNAME}"
LangString T_RUN ${LANG_TURKISH} "Satsuma'yı şimdi başlat"
LangString T_RUN ${LANG_ENGLISH} "Start Satsuma now"
LangString T_DESKTOP ${LANG_TURKISH} "Masaüstüne kısayol oluştur"
LangString T_DESKTOP ${LANG_ENGLISH} "Create a desktop shortcut"
LangString T_LINK ${LANG_TURKISH} "Satsuma GitHub sayfası"
LangString T_LINK ${LANG_ENGLISH} "Satsuma on GitHub"
LangString T_CLOSING ${LANG_TURKISH} "Çalışan Satsuma kapatılıyor…"
LangString T_CLOSING ${LANG_ENGLISH} "Closing Satsuma if it's running…"
LangString T_COPYING ${LANG_TURKISH} "Dosyalar kopyalanıyor…"
LangString T_COPYING ${LANG_ENGLISH} "Copying files…"
LangString T_SHORTCUTS ${LANG_TURKISH} "Kısayollar oluşturuluyor…"
LangString T_SHORTCUTS ${LANG_ENGLISH} "Creating shortcuts…"
LangString T_DEL_SETTINGS ${LANG_TURKISH} "Ayarlarınız da silinsin mi?$\r$\n(İndirdiğiniz videolar silinmez.)"
LangString T_DEL_SETTINGS ${LANG_ENGLISH} "Delete your settings as well?$\r$\n(Your downloaded videos are not deleted.)"
; uygulamaya iletilen dil kodu (Satsuma ilk açılışta bu dille başlar)
LangString T_APPLANG ${LANG_TURKISH} "tr"
LangString T_APPLANG ${LANG_ENGLISH} "en"

Caption "$(T_CAPTION)"
UninstallCaption "$(T_UNCAPTION)"

Function .onInit
  !insertmacro MUI_LANGDLL_DISPLAY
FunctionEnd

Function un.onInit
  !insertmacro MUI_UNGETLANGUAGE
FunctionEnd

; ------------------------------------------------------------------ yardımcılar
!macro CloseSatsuma
  ; açık Satsuma'yı kapat (komut satırında Satsuma.pyw geçen python süreçleri)
  nsExec::Exec `powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $$_.CommandLine -like '*Satsuma.pyw*' } | Invoke-CimMethod -MethodName Terminate | Out-Null"`
  Pop $0
  Sleep 500
!macroend

Function DesktopShortcut
  CreateShortcut "$DESKTOP\Satsuma.lnk" "$INSTDIR\Satsuma.exe" "" "$INSTDIR\Satsuma.exe" 0 SW_SHOWNORMAL "" "${APPNAME}"
FunctionEnd

; ------------------------------------------------------------------ kurulum
Section "Satsuma" SecMain
  SectionIn RO
  DetailPrint "$(T_CLOSING)"
  !insertmacro CloseSatsuma

  ; eski sürümün dosyalarını temizle (ayarlar ~/.satsuma'da, korunur)
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\bin"

  DetailPrint "$(T_COPYING)"
  SetOutPath "$INSTDIR"
  File "${STAGE}\Satsuma.exe"
  File /r "${STAGE}\runtime"
  File /r "${STAGE}\app"
  File /r "${STAGE}\bin"

  WriteUninstaller "$INSTDIR\Kaldir.exe"

  DetailPrint "$(T_SHORTCUTS)"
  CreateShortcut "$SMPROGRAMS\Satsuma.lnk" "$INSTDIR\Satsuma.exe" "" "$INSTDIR\Satsuma.exe" 0 SW_SHOWNORMAL "" "${APPNAME}"
  IfFileExists "$DESKTOP\Satsuma.lnk" 0 +2
    CreateShortcut "$DESKTOP\Satsuma.lnk" "$INSTDIR\Satsuma.exe" "" "$INSTDIR\Satsuma.exe" 0 SW_SHOWNORMAL "" "${APPNAME}"

  WriteRegStr HKCU "Software\Satsuma" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Satsuma" "Language" "$(T_APPLANG)"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKCU "${UNKEY}" "URLInfoAbout" "${REPO_URL}"
  WriteRegStr HKCU "${UNKEY}" "HelpLink" "${REPO_URL}/issues"
  WriteRegStr HKCU "${UNKEY}" "URLUpdateInfo" "${REPO_URL}/releases"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\Satsuma.exe,0"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Kaldir.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\Kaldir.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKCU "${UNKEY}" "EstimatedSize" $0
SectionEnd

; ------------------------------------------------------------------ kaldırma
Section "Uninstall"
  !insertmacro CloseSatsuma
  Delete "$SMPROGRAMS\Satsuma.lnk"
  Delete "$DESKTOP\Satsuma.lnk"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\bin"
  Delete "$INSTDIR\Satsuma.exe"
  Delete "$INSTDIR\Kaldir.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${UNKEY}"
  DeleteRegKey HKCU "Software\Satsuma"
  IfSilent done
  MessageBox MB_YESNO|MB_ICONQUESTION "$(T_DEL_SETTINGS)" IDNO done
    RMDir /r "$PROFILE\.satsuma"
  done:
SectionEnd
