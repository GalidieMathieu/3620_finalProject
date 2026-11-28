$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '../..'))
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
Write-Host 'Northstar core services requested; inspect docker compose ps for readiness.'
docker compose exec -T api python manage.py help market_sync_prepared *> $null
if ($LASTEXITCODE -eq 0) {
    docker compose run --rm market-sync
    if ($LASTEXITCODE -ne 0) { Write-Warning 'market-sync failed; core remains running.' }
} else {
    Write-Warning 'SYNC_NOT_IMPLEMENTED: no prepared-data import attempted.'
}
