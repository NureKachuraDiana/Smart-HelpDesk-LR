# LR3: reproducible baseline of LR2 T0 on Windows PowerShell.
# Run from repository root:  powershell -ExecutionPolicy Bypass -File .\LR3\scripts\01_baseline.ps1
param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$lr2 = Join-Path $repo 'LR2'
$out = Join-Path $repo 'LR3\reports\lr3'
New-Item -ItemType Directory -Path $out -Force | Out-Null
if (-not (Test-Path (Join-Path $lr2 'app'))) { throw "Не знайдено LR2/app у $lr2. Перевірте репозиторій." }
if (-not (Test-Path (Join-Path $lr2 'tests'))) { throw "Не знайдено LR2/tests у $lr2. Перевірте репозиторій." }
Push-Location $repo
try {
  & git rev-parse --is-inside-work-tree *> $null
  if ($LASTEXITCODE -ne 0) { throw "Немає Git-репозиторію у $repo" }
  $tag = (& git rev-parse 'lab02-implemented^{commit}' 2>$null)
  if ($LASTEXITCODE -ne 0 -or -not $tag) { throw "Тег lab02-implemented не знайдено. Спочатку перевірте та зафіксуйте завершену ЛР2; не створюйте тег без перевірки." }
  $head = (& git rev-parse HEAD).Trim()
  $changes = @(& git status --porcelain -- LR2)
  if ($changes.Count -gt 0) { throw "Є локальні незакомічені зміни в LR2. Збережіть або відкладіть їх до експерименту T0." }
  & git diff --quiet lab02-implemented HEAD -- LR2
  if ($LASTEXITCODE -ne 0) { throw "Поточна LR2 відрізняється від тегу lab02-implemented. Запустіть базові вимірювання на відповідному коміті/окремій робочій копії." }
  $pythonVersion = (& $Python --version 2>&1 | Out-String).Trim()
  $pipVersion = (& $Python -m pip --version 2>&1 | Out-String).Trim()
  $meta = @(
    "Date=$(Get-Date -Format o)",
    "Tag=lab02-implemented", "TagCommit=$($tag.Trim())", "HEAD=$head",
    "Python=$pythonVersion", "Pip=$pipVersion", "ProjectPath=LR2", "Suite=T0"
  )
  Set-Content -Path (Join-Path $out 'baseline-meta.txt') -Value $meta -Encoding UTF8
  $freeze = & $Python -m pip freeze 2>&1
  $freeze | Out-File (Join-Path $out 'pip-freeze-t0.txt') -Encoding utf8
  Write-Host "R0/T0 candidate from lab02-implemented: $($tag.Trim())" -ForegroundColor Cyan
} finally { Pop-Location }

Push-Location $lr2
try {
  Write-Host '[1/3] pytest T0' -ForegroundColor Cyan
  & $Python -m pytest -q 2>&1 | Tee-Object -FilePath (Join-Path $out 'pytest-t0.txt')
  if ($LASTEXITCODE -ne 0) { throw 'Початкові тести T0 не пройшли. Перегляньте pytest-t0.txt; не створюйте мутації до зняття причин.' }
  Write-Host '[2/3] Coverage T0' -ForegroundColor Cyan
  $cov = (Join-Path $out 'coverage-t0.json').Replace('\\','/')
  & $Python -m pytest --cov=app --cov-branch --cov-report=term-missing "--cov-report=json:$cov" 2>&1 | Tee-Object -FilePath (Join-Path $out 'coverage-t0.txt')
  if ($LASTEXITCODE -ne 0) { throw 'Coverage run failed. Install pytest-cov in your virtual environment or inspect coverage-t0.txt.' }
  Write-Host '[3/3] Bandit baseline (findings may produce nonzero exit)' -ForegroundColor Cyan
  & $Python -m bandit -r app -f json -o (Join-Path $out 'bandit-r0.json') 2>&1 | Tee-Object -FilePath (Join-Path $out 'bandit-r0-console.txt')
  $banditExit = $LASTEXITCODE
  "BanditExitCode=$banditExit" | Add-Content (Join-Path $out 'baseline-meta.txt')
  Write-Host "Baseline collected in $out" -ForegroundColor Green
} finally { Pop-Location }
