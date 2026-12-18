; Satsuma YouTube Downloader — Windows kurulum programı (Inno Setup 7 / 6)
; Derleme: installer\build.ps1  (önce PyInstaller ile dist\Satsuma\ klasörünü üretir)

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName     "Satsuma YouTube Downloader"
#define AppShort    "Satsuma"
#define AppExe      "Satsuma.exe"
#define AppUserId   "Satsuma.YouTubeDownloader"
#define RepoUrl     "https://github.com/berkay-yuksel/satsuma-yt-downloader"

[Setup]
AppId={{8E0B6C2A-5F4D-4C7B-9C1E-5A7D2B3C4E61}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Satsuma
AppPublisherURL={#RepoUrl}
AppSupportURL={#RepoUrl}/issues
AppUpdatesURL={#RepoUrl}/releases
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}
DefaultDirName={localappdata}\Programs\Satsuma
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=Satsuma-{#AppVersion}-Windows-x64-Setup
SetupIconFile=..\assets\satsuma.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
en.DeleteSettings=Also delete Satsuma's settings?%n%n%1%n%nYour downloaded videos are not affected.
tr.DeleteSettings=Satsuma ayarları da silinsin mi?%n%n%1%n%nİndirdiğiniz videolar silinmez.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; önceki sürümün dosyaları (güncellemede eski kütüphaneler kalmasın)
Type: filesandordirs; Name: "{app}\_internal"
; .bat ile kurulan eski sürümden kalanlar
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\satsuma"
Type: filesandordirs; Name: "{app}\installer"
Type: files; Name: "{app}\Satsuma.pyw"
Type: files; Name: "{app}\Kurulum.bat"
Type: files; Name: "{app}\Kaldir.bat"
Type: files; Name: "{app}\build_exe.bat"
Type: files; Name: "{app}\install.sh"
Type: files; Name: "{app}\requirements.txt"
Type: files; Name: "{app}\lang.txt"

[Registry]
; .bat ile kurulan eski sürümün "Uygulamalar" kaydı
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Satsuma"; ValueType: none; Flags: deletekey

[Files]
Source: "..\dist\Satsuma\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; AppUserModelID: görev çubuğuna sabitlenince Python değil Satsuma simgesi çıkar
Name: "{userprograms}\{#AppShort}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "{#AppName}"; AppUserModelID: "{#AppUserId}"
Name: "{userdesktop}\{#AppShort}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "{#AppName}"; AppUserModelID: "{#AppUserId}"; Tasks: desktopicon

[Run]
; kurulumda seçilen dil uygulamanın dili olur ({language} = en | tr)
Filename: "{app}\{#AppExe}"; Parameters: "--set-language {language}"; Flags: runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppShort}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#AppExe}"; Flags: runhidden; RunOnceId: "KillSatsuma"

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Dir := ExpandConstant('{%USERPROFILE}\.satsuma');
    if DirExists(Dir) and not UninstallSilent then
      if MsgBox(FmtMessage(CustomMessage('DeleteSettings'), [Dir]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Dir, True, True, True);
  end;
end;
