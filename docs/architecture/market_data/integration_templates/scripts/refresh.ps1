$ErrorActionPreference = 'Stop'
docker compose run --rm market-sync
if ($LASTEXITCODE -ne 0) { throw "Prepared-data refresh failed ($LASTEXITCODE)" }
