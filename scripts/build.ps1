# Construit Scinde en local sous Windows (même recette que la CI GitHub).
# Usage, depuis la racine du dépôt :  powershell -ExecutionPolicy Bypass -File scripts\build.ps1 [-Installer]
#   -Installer : crée aussi Scinde-Setup-x.y.z.exe (Inno Setup 6 doit être installé)
#
# Le .exe n'embarque pas PyTorch : il le télécharge au premier lancement (voir scinde/runtime.py).
param([switch]$Installer)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path .venv)) { py -3.12 -m venv .venv }
$py = ".venv\Scripts\python.exe"
& $py -m pip install --upgrade pip
& $py -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -e ".[dev]"

$env:QT_QPA_PLATFORM = "offscreen"
& $py -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Les tests ont échoué, build annulé." }
Remove-Item Env:QT_QPA_PLATFORM

& $py scripts\write_build_info.py
& $py -m PyInstaller --noconfirm --clean scinde.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller a échoué." }

if ($Installer) {
    $version = & $py -c "import scinde; print(scinde.__version__)"
    & "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" "/DMyAppVersion=$version" installer\scinde.iss
}
Write-Host "`nOK : dist\Scinde\Scinde.exe  (journal : %APPDATA%\Scinde\scinde.log)"
