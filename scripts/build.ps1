# Construit Scinde.exe (dossier dist\Scinde\) sous Windows.
# Usage, depuis la racine du dépôt :  powershell -ExecutionPolicy Bypass -File scripts\build.ps1
#   -Cpu : version sans CUDA, beaucoup plus légère mais sans accélération GPU.
param([switch]$Cpu)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path .venv)) { py -3.12 -m venv .venv }
$py = ".venv\Scripts\python.exe"
& $py -m pip install --upgrade pip

# PyTorch d'abord, depuis le bon index (cu128 = RTX 50xx / Blackwell).
$index = if ($Cpu) { "https://download.pytorch.org/whl/cpu" } else { "https://download.pytorch.org/whl/cu128" }
& $py -m pip install torch torchaudio --index-url $index
& $py -m pip install -e ".[dev]"

& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Les tests ont échoué, build annulé." }

# --onedir : avec CUDA, torch pèse plusieurs Go ; un .exe unique mettrait
# des dizaines de secondes à se décompresser à chaque lancement.
& $py -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name Scinde `
    --icon assets\scinde.ico `
    --paths . `
    --add-data "scinde\ui\qml;scinde\ui\qml" `
    --hidden-import PySide6.QtQuick3D `
    --hidden-import PySide6.QtSvg `
    --collect-data demucs `
    --collect-submodules demucs `
    --collect-submodules scinde `
    --collect-all lameenc `
    --collect-all soundfile `
    --collect-all sounddevice `
    --collect-all imageio_ffmpeg `
    --collect-submodules yt_dlp `
    scripts\launcher.py

Write-Host "`nOK : dist\Scinde\Scinde.exe  (journal en cas de souci : %APPDATA%\Scinde\scinde.log)"
