# AVA Launcher v1.2 (locks to Python 3.11 by absolute path; no reliance on 'py')
$ErrorActionPreference = "Stop"
Write-Host "=== AVA Launcher (Python 3.11) ==="

# 0) Known Python 3.11 locations (your machine first)
$candidates = @(
  "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe", # per your py -0p
  "C:\Program Files\Python311\python.exe",
  "C:\Program Files (x86)\Python311\python.exe"
)

$PythonExe = $null
foreach ($c in $candidates) {
  if (Test-Path $c) { $PythonExe = (Resolve-Path $c).Path; break }
}

# 1) As a last resort, try 'py' to ask for 3.11 explicitly
if (-not $PythonExe) {
  try {
    $probe = & py -3.11 -c "import sys;print(sys.executable)" 2>$null
    if ($probe -and (Test-Path $probe)) { $PythonExe = $probe.Trim() }
  } catch { }
}

if (-not $PythonExe -or -not (Test-Path $PythonExe)) {
  Write-Error "Could not locate Python 3.11 automatically. Edit start_ava.ps1 and set `$PythonExe manually."
  exit 1
}

Write-Host "Using interpreter: $PythonExe"
& $PythonExe -V

# 2) Create/use venv
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv = Join-Path $Root ".venv311"
if (-not (Test-Path $Venv)) {
  Write-Host "Creating virtual environment (.venv311)…"
  & $PythonExe -m venv $Venv
}
$PyExe = Join-Path $Venv "Scripts\python.exe"
Write-Host "Venv interpreter: $PyExe"
& $PyExe -V

# 3) Install exact requirements
Write-Host "Upgrading pip and installing requirements…"
& $PyExe -m pip install --upgrade pip
& $PyExe -m pip install -r (Join-Path $Root "requirements.txt")

# 4) Clean stale __pycache__
Get-ChildItem -Path $Root -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 5) Start Streamlit (hardened app)
Write-Host "Starting AVA (Streamlit)…"
& $PyExe -m streamlit run (Join-Path $Root "app_v3_1_streamlit_memory.py") --logger.level=debug
