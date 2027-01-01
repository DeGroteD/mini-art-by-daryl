#define MyAppName "Mini-Art by Daryl"
#define MyAppVersion "2.0"
#define MyAppPublisher "Mini-Art by Daryl"
#define MyAppExeName "Mini-Art by Daryl.exe"

[Setup]
AppId={{A8F5A2D1-43A1-4A4E-9D91-7C2C5D0A2B20}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Mini-Art by Daryl
DefaultGroupName=Mini-Art by Daryl
OutputDir=Output
OutputBaseFilename=Mini-Art-by-Daryl-Setup-2.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\Mini-Art by Daryl.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Mini-Art by Daryl"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Mini-Art by Daryl"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Snelkoppeling op het bureaublad maken"; GroupDescription: "Extra opties:"; Flags: checkedonce

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Mini-Art by Daryl starten"; Flags: postinstall nowait skipifsilent
