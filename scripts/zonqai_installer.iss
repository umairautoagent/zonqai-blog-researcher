; Inno Setup 6 Script for ZonqAI Blog Researcher (Windows 10 / 11 x64)
; Build PyInstaller dist first: scripts\build_windows.ps1
; Then compile with Inno Setup Compiler (ISCC.exe scripts\zonqai_installer.iss)

#define MyAppName "ZonqAI Blog Researcher"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "ZonqAI"
#define MyAppExeName "ZonqAI_Blog_Researcher.exe"

[Setup]
AppId={{8E2D7A41-9A56-4E93-B940-4A319F2C6D88}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\ZonqAI\BlogResearcher
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist\installer
OutputBaseFilename=ZonqAI_Blog_Researcher_Setup_v{#MyAppVersion}
SetupIconFile=..\assets\zonqai_icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\ZonqAI_Blog_Researcher\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
