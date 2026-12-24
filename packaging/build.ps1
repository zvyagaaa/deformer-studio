$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
# Never let PyInstaller pick up old MSVC/UCRT DLLs from a JDK that happens to be on PATH.
$env:PATH = (($env:PATH -split ';') | Where-Object { $_ -and $_ -notmatch 'Adoptium|jdk-' }) -join ';'
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { throw 'No .venv found. See README -> Quick start.' }
$ErrorActionPreference = 'Continue'
& $py -c "import PyInstaller, PIL" 2>&1 | Out-Null
$haveBuildDeps = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = 'Stop'
if (-not $haveBuildDeps) {
  if (Get-Command uv -ErrorAction SilentlyContinue) {
    uv pip install --python $py -r (Join-Path $root 'requirements-build.txt')
  } else {
    & $py -m pip install -r (Join-Path $root 'requirements-build.txt')
  }
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
& $py -m PyInstaller --noconfirm --clean --distpath dist --workpath build (Join-Path $PSScriptRoot 'DeFormerStudio.spec')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$exe = Join-Path $root 'dist\DeFormer Studio\DeFormer Studio.exe'
if (Test-Path $exe) {
  & $py -c "import os; p=r'$exe'; print('Built:', p, round(os.path.getsize(p)/1024/1024,1), 'MB')"
}
