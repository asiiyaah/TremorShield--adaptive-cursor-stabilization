#define AppName "TREMORSHIELD"
#define AppVersion "0.1.0"
#define AppPublisher "TREMORSHIELD"
#define AppExeName "TREMORSHIELD.exe"

[Setup]
AppId={{DC3A2EE6-13F3-46DF-8A56-A38D597B3FA1}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={code:GetDefaultDir}
DefaultGroupName=TREMORSHIELD
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
OutputDir=output
OutputBaseFilename=TREMORSHIELD-Setup
SetupIconFile=..\assets\tremorshield.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
Name: "startup"; Description: "Launch TREMORSHIELD when I sign in (stabilization remains off)"; GroupDescription: "Optional startup:"; Flags: unchecked

[Files]
Source: "..\dist\standalone\TREMORSHIELD\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\TREMORSHIELD"; Filename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall TREMORSHIELD"; Filename: "{uninstallexe}"; IconFilename: "{app}\{#AppExeName}"
Name: "{autodesktop}\TREMORSHIELD"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TREMORSHIELD"; ValueData: """{app}\{#AppExeName}"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch TREMORSHIELD"; Flags: postinstall nowait skipifsilent unchecked

[Code]
function GetDefaultDir(Param: String): String;
var
  BaseDir: String;
begin
  BaseDir := GetEnv('LOCALAPPDATA');
  if BaseDir = '' then
  begin
    BaseDir := GetEnv('USERPROFILE');
    if BaseDir <> '' then
      BaseDir := AddBackslash(BaseDir) + 'AppData\Local';
  end;
  if BaseDir = '' then
    RaiseException('Could not determine a per-user local application data directory.');
  Result := AddBackslash(BaseDir) + 'Programs\TREMORSHIELD';
end;
