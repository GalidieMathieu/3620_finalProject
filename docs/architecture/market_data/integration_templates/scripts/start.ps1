$ErrorActionPreference = 'Stop'
# Run from repository root after Codex adapts/installs templates.
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { throw "Docker Compose core startup failed ($LASTEXITCODE)" }
Write-Host 'Northstar core services started. Checking all supplied prepared datasets...'
docker compose run --rm --no-deps market-sync
if ($LASTEXITCODE -ne 0) {
    Write-Warning 'Prepared-data sync failed or is not implemented yet. Core services remain running.'
    Write-Host 'Check: docker compose logs api; or docker compose run --rm market-sync'
} else {
    Write-Host 'Prepared-data sync finished; inspect status for per-dataset results.'
}
