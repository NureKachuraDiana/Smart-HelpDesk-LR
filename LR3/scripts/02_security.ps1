# Run from repository root after installing LR3/requirements-test.txt
param([string]$Python = "python")
$ErrorActionPreference="Stop"
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
try {
  New-Item -ItemType Directory -Path "reports/lr3" -Force | Out-Null
  & $Python -m bandit -r app -f json -o reports/lr3/bandit-r0.json
  Write-Host "R0 Bandit exit code: $LASTEXITCODE"
  & $Python -m bandit -r experiments/M3/app -f json -o reports/lr3/bandit-m3.json
  Write-Host "M3 Bandit exit code: $LASTEXITCODE"
  & $Python -m bandit -r experiments/M3-fixed/app -f json -o reports/lr3/bandit-m3-fixed.json
  Write-Host "M3-fixed Bandit exit code: $LASTEXITCODE"
  & $Python -m ruff check app tests --select E4,E7,E9,F,I
  if ($LASTEXITCODE -ne 0) {throw "Ruff returned exit code $LASTEXITCODE"}
} finally { Pop-Location }
