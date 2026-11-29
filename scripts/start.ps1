param([switch]$NoBuild, [switch]$Build, [switch]$SyncPrepared, [int]$WaitTimeoutSeconds = 7200)
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
if ($SyncPrepared) {
    python scripts/docker_resources.py --preflight --output .cache/docker-resource-audit/preflight.json
    if ($LASTEXITCODE -ne 0) { throw 'Resource preflight failed; no services were started. See .cache/docker-resource-audit/preflight.json' }
}

$composeArguments = @('compose', 'up', '-d', '--wait', '--wait-timeout', $WaitTimeoutSeconds.ToString())
if ($Build -and $NoBuild) { throw 'Choose either -Build or -NoBuild.' }
if ($NoBuild) { $composeArguments += @('--no-build', '--pull', 'never') }
elseif ($Build) { $composeArguments += '--build' }
# Otherwise Compose reuses existing images and builds only missing images.
& docker @composeArguments
if ($LASTEXITCODE -ne 0) { throw 'Compose startup failed' }
if ($SyncPrepared) {
    Write-Host 'Core services ready; synchronizing local prepared datasets'
    docker compose --profile ops run --rm --no-deps market-sync python manage.py market_sync_prepared --root /imports --publish --trigger manual
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Prepared-data sync failed; core services remain running and prior publications are preserved' }
}
exit 0
