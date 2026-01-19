Param(
    [ValidateSet('onedir','onefile')]
    [string]$Mode = 'onedir'
)

$ErrorActionPreference = 'Stop'

$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    throw "No encuentro el Python del venv en: $python. Ejecutá primero la configuración del entorno (venv)."
}

& $python -m pip install --upgrade pip
& $python -m pip install -r (Join-Path $root 'requirements-build.txt')

$dist = Join-Path $root 'dist'
$build = Join-Path $root 'build'

$logoFile = Join-Path $root 'Logo pausa.jpeg'

function Remove-DirSafe([string]$path) {
    if (-not (Test-Path $path)) { return }

    try {
        Remove-Item -Recurse -Force $path -ErrorAction Stop
        return
    } catch {
        # Intentar cerrar el proceso si quedó abierto
        try {
            Get-Process -Name 'QR-Generador' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        } catch {}

        Start-Sleep -Milliseconds 400

        try {
            Remove-Item -Recurse -Force $path -ErrorAction Stop
            return
        } catch {
            $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
            $renamed = "$path.old_$stamp"
            try {
                Rename-Item -Path $path -NewName (Split-Path -Leaf $renamed) -ErrorAction Stop
                Write-Warning "No pude borrar '$path' (bloqueado). Lo renombré a '$renamed'. Si querés, podés borrarlo luego."
            } catch {
                throw "No pude borrar ni renombrar '$path'. Cerrá la app/antivirus y reintentá. Detalle: $($_.Exception.Message)"
            }
        }
    }
}

Remove-DirSafe $dist
Remove-DirSafe $build

$commonArgs = @(
    '--noconfirm',
    '--clean',
    '--windowed',
    '--name', 'QR-Generador'
)

if (Test-Path $logoFile) {
    $commonArgs += @('--add-data', "$logoFile;.")
}

$commonArgs += (Join-Path $root 'qrgen.py')

if ($Mode -eq 'onefile') {
    & $python -m PyInstaller --onefile @commonArgs
} else {
    & $python -m PyInstaller --onedir @commonArgs
}

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller falló con código $LASTEXITCODE. Revisá el log de arriba."
}

Write-Host "Build listo. Revisá: $dist" -ForegroundColor Green
