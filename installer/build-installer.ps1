$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$iss = Join-Path $PSScriptRoot 'qrgen.iss'
$distExe = Join-Path $root 'dist\QR-Generador\QR-Generador.exe'

if (-not (Test-Path $iss)) {
    throw "No encuentro el script Inno Setup: $iss"
}

if (-not (Test-Path $distExe)) {
    throw "No encuentro el build en: $distExe. Corré primero: build.ps1 -Mode onedir"
}

function Resolve-IsccPath {
    $candidates = New-Object System.Collections.Generic.List[string]

    # 1) PATH (si el usuario lo agregó manualmente)
    try {
        $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Path) { $candidates.Add($cmd.Path) }
    } catch {}

    # 2) Ubicaciones típicas (instalación por máquina)
    $candidates.Add("$env:ProgramFiles(x86)\Inno Setup 6\ISCC.exe")
    $candidates.Add("$env:ProgramFiles\Inno Setup 6\ISCC.exe")

    # 3) Instalación por usuario (muy común)
    if ($env:LOCALAPPDATA) {
        $candidates.Add("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe")
    }

    # 4) Registro (Uninstall) para obtener InstallLocation
    $uninstallKeys = @(
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )

    foreach ($k in $uninstallKeys) {
        try {
            $apps = Get-ItemProperty $k -ErrorAction SilentlyContinue |
                Where-Object { $_.DisplayName -match 'Inno Setup' -or $_.Publisher -match 'JRSoftware' }

            foreach ($app in $apps) {
                if ($app.InstallLocation) {
                    $candidates.Add((Join-Path $app.InstallLocation 'ISCC.exe'))
                }

                if ($app.UninstallString) {
                    $unins = $app.UninstallString.Trim('"')
                    $maybeDir = Split-Path -Parent $unins
                    if ($maybeDir) { $candidates.Add((Join-Path $maybeDir 'ISCC.exe')) }
                }
            }
        } catch {}
    }

    $candidates |
        Where-Object { $_ -and (Test-Path $_) } |
        Select-Object -Unique |
        Select-Object -First 1
}

$iscc = Resolve-IsccPath

if (-not $iscc) {
    throw "No encuentro ISCC.exe. Verificá que Inno Setup 6 esté instalado (incluyendo el compilador)."
}

Write-Host "Compilando instalador con: $iscc" -ForegroundColor Cyan

& $iscc $iss | Out-Host

if ($LASTEXITCODE -ne 0) {
    throw "ISCC (Inno Setup) falló con código $LASTEXITCODE. Revisá el log de arriba."
}

$outDir = Join-Path $PSScriptRoot 'Output'
Write-Host "Listo. Revisá: $outDir" -ForegroundColor Green
