; Inno Setup 6 Installer Script for AURA Windows 11 Desktop Assistant
; Target: Per-user installation in %LOCALAPPDATA%\Programs\AURA

#define MyAppName "AURA"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "AURA Engineering"
#define MyAppExeName "AURA.exe"

[Setup]
; Unique application GUID for per-user installation tracking
AppId={{E68A9F32-840B-4D3C-9B64-219AFCA5C730}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=AURA-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
; Desktop icon optional, unchecked by default
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
; Launch-at-login optional, unchecked by default (launches in INACTIVE state)
Name: "startupicon"; Description: "Start AURA when I sign in to Windows"; GroupDescription: "Windows Startup:"; Flags: unchecked

[Files]
; Complete packaged PyInstaller one-directory distribution
Source: "..\dist\AURA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start Menu primary shortcut
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
; Start Menu uninstall shortcut
Name: "{autoprograms}\{#MyAppName}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
; Optional Desktop shortcut
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
; Optional per-user Run key for launch-at-login
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#MyAppName}"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
; Option to launch AURA immediately after installation (starts strictly in INACTIVE state)
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
