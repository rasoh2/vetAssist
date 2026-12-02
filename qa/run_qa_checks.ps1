$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

Write-Host "=== 1. Backend Tests + Coverage (>= 80% dominio/core) ==="
Set-Location "$root\backend"
.\.venv\Scripts\pytest.exe --cov=app/domain --cov=app/core --cov-report=term-missing -v

Write-Host "=== 2. SAST Python (ruff, mypy, bandit) ==="
.\.venv\Scripts\ruff.exe check app tests alembic
.\.venv\Scripts\mypy.exe app
.\.venv\Scripts\bandit.exe -r app -q

Write-Host "=== 3. SCA Python (pip-audit) ==="
if (Test-Path ".\.venv\Scripts\pip-audit.exe") {
  .\.venv\Scripts\pip-audit.exe
} else {
  Write-Warning "pip-audit no instalado en .venv"
}

Write-Host "=== 4. Frontend Tests, Lint, Build y Audit ==="
Set-Location "$root\frontend"
npm test
npm run lint
npm run build
npm audit --omit=dev

Write-Host "=== 5. Herramientas externas opcionales (k6 / gitleaks) ==="
if (Get-Command gitleaks -ErrorAction SilentlyContinue) {
  Set-Location $root
  gitleaks detect --no-git
} else {
  Write-Warning "gitleaks no instalado en el sistema"
}
if (Get-Command k6 -ErrorAction SilentlyContinue) {
  k6 run "$root\qa\k6_load.js"
} else {
  Write-Warning "k6 no instalado en el sistema"
}
