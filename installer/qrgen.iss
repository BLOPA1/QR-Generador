; Inno Setup Script (plantilla)
; Requiere haber generado el build con: build.ps1 -Mode onedir

#define MyAppName "QR-Generador"
#define MyAppVersion "1.0.0"
#define MyAppPublisher ""
#define MyAppExeName "QR-Generador.exe"

[Setup]
AppId={{7B4E8B6E-5C9E-4B1E-9E3C-7D9A8C3E3C3A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputBaseFilename={#MyAppName}-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:desktopicon}"; GroupDescription: "{cm:shortcutsGroup}"; Flags: unchecked

[CustomMessages]
english.shortcutsGroup=Shortcuts:
english.desktopicon=Create a desktop icon
english.runApp=Open {#MyAppName}

spanish.shortcutsGroup=Accesos directos:
spanish.desktopicon=Crear ícono en el escritorio
spanish.runApp=Abrir {#MyAppName}

[Files]
Source: "..\\dist\\QR-Generador\\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[INI]
Filename: "{app}\\qrgen.ini"; Section: "app"; Key: "language"; String: "{language}"

[Icons]
Name: "{group}\\{#MyAppName}"; Filename: "{app}\\{#MyAppExeName}"
Name: "{autodesktop}\\{#MyAppName}"; Filename: "{app}\\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\\{#MyAppExeName}"; Description: "{cm:runApp}"; Flags: nowait postinstall skipifsilent
