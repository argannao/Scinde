; Installeur Windows de Scinde (Inno Setup 6).
; iscc /DMyAppVersion=0.1.0 installer\scinde.iss
;
; Installation par utilisateur (pas besoin d'être administrateur), ce qui permet
; aux mises à jour de s'installer en silence depuis l'appli.
; /NOLAUNCH : ne pas relancer Scinde après une mise à jour silencieuse (installation à la fermeture).

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif

[Setup]
AppId={{7E4C2A51-5C1B-4E8F-9A55-3D2B9C1E6F01}
AppName=Scinde
AppVersion={#MyAppVersion}
AppVerName=Scinde {#MyAppVersion}
AppPublisher=Argan
AppPublisherURL=https://github.com/argannao/Scinde
AppSupportURL=https://github.com/argannao/Scinde/issues
AppUpdatesURL=https://github.com/argannao/Scinde/releases
DefaultDirName={localappdata}\Programs\Scinde
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Scinde-Setup-{#MyAppVersion}
SetupIconFile=..\assets\scinde.ico
UninstallDisplayIcon={app}\Scinde.exe
UninstallDisplayName=Scinde
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Repart d'un dossier propre à chaque mise à jour (pas de vieux fichiers qui traînent).
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Scinde\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Scinde"; Filename: "{app}\Scinde.exe"
Name: "{autodesktop}\Scinde"; Filename: "{app}\Scinde.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Scinde.exe"; Description: "{cm:LaunchProgram,Scinde}"; Flags: nowait postinstall skipifsilent
; Mise à jour silencieuse lancée par « Redémarrer maintenant » : on relance Scinde.
Filename: "{app}\Scinde.exe"; Flags: nowait; Check: ShouldRelaunch

[Code]
function ShouldRelaunch: Boolean;
var
  I: Integer;
begin
  Result := WizardSilent;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/NOLAUNCH') = 0 then
      Result := False;
end;
