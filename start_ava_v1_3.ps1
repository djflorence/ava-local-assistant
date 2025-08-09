# AVA Launcher v1.3.1 (Python 3.11; runs v3.2 app)
$ErrorActionPreference = "Stop"
Write-Host "=== AVA Launcher (Python 3.11) — v3.2 ==="

# Known 3.11 locations (your machine first)
$candidates = @(
  "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
  "C:\Program Files\Python311\python.exe",
  "C:\Program Files (x86)\Python311\python.exe"
)

$PythonExe = $null
foreach ($c in $candidates) {
  if (Test-Path $c) { $PythonExe = (Resolve-Path $c).Path; break }
}

# Fallback: py launcher probe
if (-not $PythonExe) {
  try {
    $probe = & py -3.11 -c "import sys;print(sys.executable)" 2>$null
    if ($probe -and (Test-Path $probe)) { $PythonExe = $probe.Trim() }
  } catch { }
}

if (-not $PythonExe -or -not (Test-Path $PythonExe)) {
  Write-Error "Could not locate Python 3.11 automatically. Edit this file and set `$PythonExe manually."
  exit 1
}

Write-Host ("Using interpreter: {0}" -f $PythonExe)
& $PythonExe -V

# Venv
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv = Join-Path $Root ".venv311"
if (-not (Test-Path $Venv)) {
  Write-Host "Creating virtual environment (.venv311)..."
  & $PythonExe -m venv $Venv
}
$PyExe = Join-Path $Venv "Scripts\python.exe"
Write-Host ("Venv interpreter: {0}" -f $PyExe)
& $PyExe -V

# Deps
Write-Host "Upgrading pip and installing requirements..."
& $PyExe -m pip install --upgrade pip
& $PyExe -m pip install -r (Join-Path $Root "requirements.txt")

# Clean caches
Get-ChildItem -Path $Root -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
  Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# Run Streamlit (use single quotes inside Join-Path to avoid quote confusion)
Write-Host "Starting AVA (Streamlit)..."
& $PyExe -m streamlit run (Join-Path $Root 'app_v3_2_streamlit_memory_debug.py') --logger.level=debug
