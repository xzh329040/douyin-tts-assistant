; Inno Setup script for VoiceAssistant
; Produces VoiceAssistant_Setup.exe — single-file installer

#define MyAppName "直播自动语音助手"
#define MyAppNameEn "VoiceAssistant"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "VoiceAssistant"
#define MyAppURL "https://github.com"
#define MyAppExeName "VoiceAssistant.exe"

[Setup]
AppId={{8F3D9B2E-7C41-4A6D-A5E2-1B0F9C3D8A7E}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppNameEn}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=VoiceAssistant_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=lowest
UsePreviousAppDir=yes

[Tasks]
Name: "desktopicon"; Description: "Create desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce

[Files]
Source: "dist\VoiceAssistant\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch VoiceAssistant"; Flags: nowait postinstall skipifsilent

[Code]
// Check if app is already running during install
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  // Kill existing instance before install
  Exec('taskkill', '/F /IM VoiceAssistant.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := True;
end;
