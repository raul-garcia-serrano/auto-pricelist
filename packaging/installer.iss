; Inno Setup 7 script â€“ build with packaging\build.ps1
; Per-user install (no administrator rights needed).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\Auto-Pricelist"
#endif
#define AppName "Auto-Pricelist"
#define AppExe "Auto-Pricelist.exe"

[Setup]
AppId={{6B1E4A57-3C2D-4E8F-9A61-B5D0C7E2F413}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=B&R Industrial Automation
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=Auto-Pricelist-Setup-{#AppVersion}
SetupIconFile=..\auto_pricelist\assets\app-icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; remove files of a previous version before copying the new one
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
; AppUserModelID = the one set by the app, so the taskbar groups the window with this shortcut and its icon
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "BR.AutoPricelist"
Name: "{autoprograms}\{#AppName} (depuraciÃ³n)"; Filename: "{app}\{#AppExe}"; Parameters: "--dev"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "BR.AutoPricelist"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
