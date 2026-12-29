; Inno Setup script of the band app (SPEC28 package 1): a per-user installer, no administrator
; rights. Compiled after the PyInstaller folder build:
;
;   iscc /DAppVersion=0.4.0rc1 /DFileVersion=0.4.0.0 packaging\windows\band-app.iss
;
; /DDistDir= names another folder build than dist\BandScreening, /DOutDir= another output
; folder than build\installer. The AppId below is fixed for good: an installer with the same
; AppId updates the installed program in place; never change it.
;
; The app was called "Band Screening" up to 0.3.0rc1 (issue 99). Kept over the new name: the
; AppId and the AppMutex (an update replaces the old program and sees it running) and the program
; file BandScreening.exe. An update stays in the folder the old one was installed in
; (UsePreviousAppDir); a fresh install goes to a folder of the new name.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef FileVersion
  #define FileVersion "0.0.0.0"
#endif
#ifndef DistDir
  #define DistDir "..\..\dist\BandScreening"
#endif
#ifndef OutDir
  #define OutDir "..\..\build\installer"
#endif

[Setup]
AppId={{2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA}
AppName=PhysicRoll
AppVersion={#AppVersion}
AppVerName=PhysicRoll {#AppVersion}
VersionInfoVersion={#FileVersion}
VersionInfoProductName=PhysicRoll
VersionInfoDescription=PhysicRoll installer
; per user: {autopf} is %LOCALAPPDATA%\Programs with the lowest privileges
PrivilegesRequired=lowest
DefaultDirName={autopf}\PhysicRoll
DefaultGroupName=PhysicRoll
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\..\LICENSE
InfoAfterFile=..\THIRD-PARTY-NOTICES.md
OutputDir={#OutDir}
OutputBaseFilename=physicroll-setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\BandScreening.exe
UninstallDisplayName=PhysicRoll
CloseApplications=yes
; The program holds this mutex while it runs (physicroll.band_desktop.APP_MUTEX). Setup and the
; uninstaller check it before they change anything: interactively they ask to close the program
; first; silently (/SUPPRESSMSGBOXES) they stop with an exit code other than 0 and leave the
; installed program as it is.
AppMutex=BandScreening-2A96F7EC-F5DD-41F2-96A9-5B99410DE9DA
; Signing (SPEC28 7.11, switched off for the pilot): not wired yet. packaging/README.md,
; "Signing (not switched on)", says what is to be added: a sign tool named "signtool" given to
; ISCC (/S"signtool=...") by the workflow step behind vars.SIGN_WINDOWS == 'true', and then
; these two lines without their ";"
; SignTool=signtool $f
; SignedUninstaller=yes

[Files]
; the folder build as it is; the runs, logs and settings live in %LOCALAPPDATA%\PhysicRoll (in
; %LOCALAPPDATA%\Band Screening for a person who used 0.3.0rc1: physicroll.band_desktop) and are
; never touched by this installer or its uninstaller
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; the licence, the author notice and the third-party notices, where a person looks for them: the
; top of the installed folder (LICENSE and NOTICE also travel inside the package data)
Source: "..\..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\..\NOTICE"; DestDir: "{app}"; DestName: "NOTICE.txt"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}"; DestName: "THIRD-PARTY-NOTICES.txt"; Flags: ignoreversion

[InstallDelete]
; the Start menu entry of 0.3.0rc1 (the installer never made one on the desktop)
Type: files; Name: "{autoprograms}\Band Screening.lnk"

[Icons]
Name: "{autoprograms}\PhysicRoll"; Filename: "{app}\BandScreening.exe"

[Run]
Filename: "{app}\BandScreening.exe"; Description: "Start PhysicRoll"; Flags: nowait postinstall skipifsilent
