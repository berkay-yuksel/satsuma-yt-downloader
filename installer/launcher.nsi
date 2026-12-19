; Satsuma.exe — gömülü Python ile uygulamayı konsolsuz başlatan küçük başlatıcı.
Unicode true
!include FileFunc.nsh
!ifndef VERSION
  !define VERSION "0.0.0"
!endif
!ifndef OUTDIR
  !define OUTDIR "."
!endif

Name "Satsuma"
OutFile "${OUTDIR}\Satsuma.exe"
Icon "${OUTDIR}\satsuma.ico"
RequestExecutionLevel user
SilentInstall silent
SetCompressor /SOLID lzma

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "Satsuma YouTube Downloader"
VIAddVersionKey "FileDescription" "Satsuma YouTube Downloader"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
!ifndef PUBLISHER
  !define PUBLISHER "Satsuma"
!endif
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "LegalCopyright" "© ${PUBLISHER} — MIT License"

Section
  ${GetParameters} $0
  IfFileExists "$EXEDIR\runtime\pythonw.exe" +3
    MessageBox MB_ICONSTOP "Satsuma bozulmuş görünüyor: runtime\pythonw.exe bulunamadı. Lütfen kurulumu yeniden çalıştırın.$\r$\n$\r$\nSatsuma looks damaged: runtime\pythonw.exe is missing. Please run the setup again."
    Quit
  SetOutPath "$EXEDIR\app"
  Exec '"$EXEDIR\runtime\pythonw.exe" "$EXEDIR\app\Satsuma.pyw" $0'
SectionEnd
