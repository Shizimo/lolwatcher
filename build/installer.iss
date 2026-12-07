; League Watcher installer (Inno Setup 6.7+). Built by build.ps1.
#define AppName "League Watcher"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppExe "League Watcher.exe"
; Before version 1.2.0 the app was called "ARAM Watcher"
#define OldAppId "{6C1F7A2E-3B5D-4E8A-9F21-7D4C0B9E5A13}"
#define OldAppName "ARAM Watcher"

[Setup]
; New id since the rename; the old "ARAM Watcher" ({#OldAppId}) is removed during install, see [Code]
AppId={{A4E2C9B1-7F35-4D18-B6E0-2C9F81D5A7E4}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Twitchi
VersionInfoVersion={#AppVersion}
VersionInfoCompany=Twitchi
VersionInfoDescription={#AppName} Setup

; Per-user install, no admin rights needed: %LOCALAPPDATA%\Programs\League Watcher
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableDirPage=no
UsePreviousAppDir=yes
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

; App must be closed before installing or uninstalling (same mutex as app.pyw; second one = old ARAM Watcher)
AppMutex=TFR_League_Watcher,TFR_ARAM_Watcher
CloseApplications=yes
ShowLanguageDialog=no

OutputDir=..\dist
OutputBaseFilename=League-Watcher-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes

; Look: dark, neon palette, background with claw marks
WizardStyle=modern dark windows11 hidebevels
WizardBackColor=#150c1e
WizardBackImageFile=installer\back.png
WizardImageFile=
WizardSmallImageFile=installer\small.png
WizardSizePercent=100

; German on a German Windows, otherwise English (the first language is the fallback). No language dialog.
[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Messages]
de.WelcomeLabel2=Der League Watcher nimmt Matches automatisch an. Auf Wunsch zeigt er die Championauswahl live auf dem Handy, dort kannst du auch wählen, bannen und Beschwörerzauber ändern.%n%nIm Ladebildschirm und im Spiel hat er keine Verbindung zum League-Client.%n%nKein offizielles Riot-Tool. Nutzung auf eigene Verantwortung.
en.WelcomeLabel2=League Watcher accepts matches automatically. If you like, it shows champ select live on your phone, where you can also pick, ban and change summoner spells.%n%nOn the loading screen and in game it has no connection to the League client.%n%nNot an official Riot tool. Use at your own risk.

[CustomMessages]
de.FolderNotWritable=In diesen Ordner kann ohne Administratorrechte nicht installiert werden:
en.FolderNotWritable=Setup cannot install into this folder without administrator rights:
de.FolderHint=Bitte wähle einen Ordner in deinem Benutzerbereich, z. B. den vorgeschlagenen.
en.FolderHint=Please choose a folder in your user area, for example the suggested one.
de.WebViewMissing=Für die Anzeige braucht der League Watcher die "Microsoft Edge WebView2 Runtime". Sie fehlt auf diesem PC.
en.WebViewMissing=League Watcher needs the "Microsoft Edge WebView2 Runtime" for its window. It is missing on this PC.
de.WebViewOpen=Jetzt die offizielle Download-Seite von Microsoft öffnen?
en.WebViewOpen=Open Microsoft's official download page now?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\League Watcher\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Remove files from older versions before copying the new build
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "TFRCommunity.LeagueWatcher"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "TFRCommunity.LeagueWatcher"; Tasks: desktopicon

[UninstallDelete]
; Champion data cache
Type: filesandordirs; Name: "{localappdata}\League Watcher"

[Code]
const
  WebView2Key = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function WebView2Installed(): Boolean;
var
  Version: String;
begin
  Result :=
    (RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\' + WebView2Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
    (RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\' + WebView2Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
    (RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\' + WebView2Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0'));
end;

{ Setup runs without admin rights, so the chosen folder must be writable for this user }
function FolderWritable(const Dir: String): Boolean;
var
  Probe: String;
begin
  Result := False;
  if not DirExists(Dir) and not ForceDirectories(Dir) then
    Exit;
  Probe := AddBackslash(Dir) + '.league-watcher-write-test';
  if SaveStringToFile(Probe, 'ok', False) then
  begin
    DeleteFile(Probe);
    Result := True;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpSelectDir) and not FolderWritable(WizardDirValue) then
  begin
    MsgBox(CustomMessage('FolderNotWritable') + #13#10 +
           WizardDirValue + #13#10#13#10 +
           CustomMessage('FolderHint'),
           mbError, MB_OK);
    Result := False;
  end;
end;

{ Rename: remove an installed "ARAM Watcher" first, so nobody ends up with both apps }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Uninstaller, OldDir: String;
  ResultCode: Integer;
begin
  Result := '';
  if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#OldAppId}_is1',
                         'UninstallString', Uninstaller) then
  begin
    Uninstaller := RemoveQuotes(Uninstaller);
    if FileExists(Uninstaller) then
      Exec(Uninstaller, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
  { Leftovers of the old app in its default places (only if they really are the old app) }
  OldDir := ExpandConstant('{localappdata}\Programs\{#OldAppName}');
  if FileExists(AddBackslash(OldDir) + '{#OldAppName}.exe') and
     (CompareText(OldDir, RemoveBackslash(WizardDirValue)) <> 0) then
    DelTree(OldDir, True, True, True);
  DelTree(ExpandConstant('{localappdata}\{#OldAppName}'), True, True, True);
  DeleteFile(ExpandConstant('{userprograms}\{#OldAppName}.lnk'));
  DeleteFile(ExpandConstant('{userdesktop}\{#OldAppName}.lnk'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ErrorCode: Integer;
begin
  if (CurStep = ssPostInstall) and not WebView2Installed() then
  begin
    if MsgBox(CustomMessage('WebViewMissing') + #13#10#13#10 +
              CustomMessage('WebViewOpen'),
              mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://developer.microsoft.com/microsoft-edge/webview2/#download',
                '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  end;
end;
