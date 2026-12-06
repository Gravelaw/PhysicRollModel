; Inno Setup script of the band app (SPEC28 package 1): a per-user installer, no administrator
; rights. Compiled after the PyInstaller folder build:
;
;   iscc /DAppVersion=0.3.0.dev1 /DFileVersion=0.3.0.0 packaging\windows\band-app.iss
;
; /DDistDir= names another folder build than dist\BandScreening, /DOutDir= another output
; folder than build\installer. The AppId below is fixed for good: an installer with the same
; AppId updates the installed program in place; never change it.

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
AppName=Band Screening
AppVersion={#AppVersion}
AppVerName=Band Screening {#AppVersion}
VersionInfoVersion={#FileVersion}
VersionInfoProductName=Band Screening
VersionInfoDescription=Band Screening installer
; per user: {autopf} is %LOCALAPPDATA%\Programs with the lowest privileges
PrivilegesRequired=lowest
DefaultDirName={autopf}\Band Screening
DefaultGroupName=Band Screening
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\..\LICENSE
InfoAfterFile=..\THIRD-PARTY-NOTICES.md
OutputDir={#OutDir}
OutputBaseFilename=band-screening-setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\BandScreening.exe
UninstallDisplayName=Band Screening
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
; the folder build as it is; the runs, logs and settings live in %LOCALAPPDATA%\Band Screening
; and are never touched by this installer or its uninstaller
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Band Screening"; Filename: "{app}\BandScreening.exe"

[Run]
Filename: "{app}\BandScreening.exe"; Description: "Start Band Screening"; Flags: nowait postinstall skipifsilent
