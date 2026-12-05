; Cupcake installer (Inno Setup 6). Built by build_installer.bat or the GitHub workflow:
;   ISCC.exe /DAppVersion=1.0.0 installer\cupcake.iss
; Installs per user (no admin prompt) into %LOCALAPPDATA%\Programs\Cupcake.

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppName "Cupcake"
#define AppExe "Cupcake.exe"
#define AppPublisher "9i-f"
#define AppURL "https://github.com/9i-f/cupcake"

[Setup]
AppId={{09372612-F73F-4AB8-BAA3-407B38C7A446}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Cupcake-setup
SetupIconFile=..\cupcake.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName} (desktop cat)
LicenseFile=..\LICENSE
WizardStyle=modern
; branded art drawn from Cupcake's own sprites (several sizes so it stays sharp at 125-200% display scaling)
WizardImageFile=art\wizard_100.bmp,art\wizard_125.bmp,art\wizard_150.bmp,art\wizard_200.bmp
WizardSmallImageFile=art\small_100.bmp,art\small_125.bmp,art\small_150.bmp,art\small_200.bmp
WizardImageStretch=no
WizardImageBackColor=$E4D6FF
Compression=lzma2/ultra
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; ask to close a running Cupcake before installing / uninstalling
AppMutex=CupcakeSingleInstance
CloseApplications=yes

[Messages]
WelcomeLabel1=Welcome to Cupcake!
WelcomeLabel2=Cupcake is a little pixel cat who lives on your desktop.%n%nShe roams across your screens, naps, chases butterflies, plays with yarn, and tidies your messy desktop files into folders, carrying them in her mouth.%n%nClick Next to bring her home.
FinishedHeadingLabel=Cupcake is home!
FinishedLabel=Setup has installed Cupcake on your computer.%n%nRight-click her for her menu, or find her in the hidden icons (^) next to the clock.
FinishedLabelNoIcons=Setup has installed Cupcake on your computer.
ClickFinish=Click Finish to close Setup.

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked
Name: "startup"; Description: "Start Cupcake when Windows starts"; GroupDescription: "Startup:"

[Files]
Source: "..\dist\Cupcake\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: startup

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch Cupcake now"; Flags: nowait postinstall skipifsilent
; after an update from inside the app (a silent install), start her again
Filename: "{app}\{#AppExe}"; Flags: nowait skipifnotsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im {#AppExe}"; Flags: runhidden; RunOnceId: "StopCupcake"
