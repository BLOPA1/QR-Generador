Param(
    [ValidateSet('onedir','onefile')]
    [string]$Mode = 'onedir',

    [switch]$AppOnly,
    [switch]$InstallerOnly
)

$ErrorActionPreference = 'Stop'

if ($AppOnly -and $InstallerOnly) {
    throw "No podés usar -AppOnly y -InstallerOnly al mismo tiempo."
}

$root = $PSScriptRoot
Set-Location $root

$buildScript = Join-Path $root 'build.ps1'
$installerScript = Join-Path $root 'installer\build-installer.ps1'

if (-not (Test-Path $buildScript)) {
    throw "No encuentro: $buildScript"
}

if (-not (Test-Path $installerScript)) {
    throw "No encuentro: $installerScript"
}

if (-not $InstallerOnly) {
    Write-Host "(1/2) Compilando app (PyInstaller) en modo: $Mode" -ForegroundColor Cyan
    & $buildScript -Mode $Mode
}

if (-not $AppOnly) {
    if ($Mode -ne 'onedir' -and -not $InstallerOnly) {
        throw "El instalador requiere el build en modo 'onedir'. Usá: .\build-all.ps1 -Mode onedir (o ejecutá solo el EXE con -AppOnly)."
    }

    $expectedExe = Join-Path $root 'dist\QR-Generador\QR-Generador.exe'
    if (-not (Test-Path $expectedExe)) {
        throw "No encuentro el EXE esperado en: $expectedExe. Corré el build en modo 'onedir' y revisá errores de PyInstaller."
    }

    Write-Host "(2/2) Compilando instalador (Inno Setup)" -ForegroundColor Cyan
    & $installerScript

    $outDir = Join-Path $root 'installer\Output'
    $setupExe = Join-Path $outDir 'QR-Generador-Setup.exe'
    if (Test-Path $setupExe) {
        $outDirResolved = (Resolve-Path $outDir).Path
        Write-Host "Su instalador quedo en: $outDirResolved" -ForegroundColor Green
    }
}

Write-Host "Listo." -ForegroundColor Green
