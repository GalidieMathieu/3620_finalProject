param([switch]$NoBuild, [switch]$Build, [switch]$SyncPrepared, [int]$WaitTimeoutSeconds = 7200)
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
if (!(Test-Path -LiteralPath .env -PathType Leaf)) {
    throw 'Missing .env. Rename .env.example to .env, or run Copy-Item .env.example .env, then run this script again.'
}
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
if (Select-String -LiteralPath .env -Pattern '^\s*NORTHSTAR_DATA_INSTALL_OPERATOR\s*=\s*[^#\s]' -Quiet) {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        $installerState = New-Item -ItemType Directory -Path '.cache/data-install' -Force
        $workerLog = Join-Path $installerState.FullName ('worker-' + [Guid]::NewGuid().ToString('N'))
        Start-Process -FilePath $python.Source -ArgumentList @('scripts/install_market_data.py', '--serve') `
            -WindowStyle Hidden -RedirectStandardOutput "$workerLog.out.log" -RedirectStandardError "$workerLog.err.log"
    } else {
        Write-Warning 'Python 3.11 or newer is needed for the optional local installer.'
    }
}
Write-Host 'The example is available at http://localhost:5173/example without installing research data.'
if ($SyncPrepared) {
    Write-Host 'Core services ready; synchronizing local prepared datasets'
    docker compose --profile ops run --rm --no-deps market-sync python manage.py market_sync_prepared --root /imports --trigger manual
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Prepared-data sync failed; core services remain running and prior publications are preserved' }
}
exit 0
