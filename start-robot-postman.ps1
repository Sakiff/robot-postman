param(
    [ValidateRange(1, 65535)][int]$Port = 8000,
    [ValidateRange(1, 65535)][int]$DatabasePort = 55488
)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$local = Join-Path $project '.robot-local'
$settingsFile = Join-Path $local 'settings.json'
$webUrl = "http://127.0.0.1:$Port/"

function Find-PostgresBin {
    if ($env:POSTMAN_PG_BIN) {
        if (Test-Path -LiteralPath (Join-Path $env:POSTMAN_PG_BIN 'pg_ctl.exe')) {
            return $env:POSTMAN_PG_BIN
        }
        throw 'POSTMAN_PG_BIN must point to the PostgreSQL bin directory.'
    }
    $installed = Join-Path $env:ProgramFiles 'PostgreSQL\18\bin'
    if (Test-Path -LiteralPath (Join-Path $installed 'pg_ctl.exe')) { return $installed }

    $tool = Get-Command pg_ctl.exe -ErrorAction SilentlyContinue
    if ($tool) { return Split-Path -Parent $tool.Source }
    throw 'Install PostgreSQL 18, then run .\robot.cmd again. For a custom install, set POSTMAN_PG_BIN.'
}

function Initialize-Python($venv, $requirements) {
    $runner = Join-Path $venv 'Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {
        $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($launcher) {
            $hasPython = $false
            try {
                & $launcher.Source -3.12 --version 2>$null | Out-Null
                $hasPython = $LASTEXITCODE -eq 0
            } catch {
                # The uv fallback can supply Python when 3.12 is missing.
            }
            if ($hasPython) {
                & $launcher.Source -3.12 -m venv $venv
                if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment.' }
            }
        }
        if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {
            $uv = Get-Command uv.exe -ErrorAction SilentlyContinue
            if (-not $uv) { throw 'Install Python 3.12 with the Windows launcher, or install uv.' }
            $env:UV_PYTHON_INSTALL_DIR = Join-Path $local 'python'
            $env:UV_CACHE_DIR = Join-Path $local 'uv-cache'
            & $uv.Source venv --python 3.12 --seed $venv
            if ($LASTEXITCODE -ne 0) { throw 'Could not prepare Python 3.12 with uv.' }
        }
    }

    $stamp = Join-Path $venv 'requirements.sha256'
    $digest = [System.Security.Cryptography.SHA256]::Create()
    try {
        $hash = [BitConverter]::ToString($digest.ComputeHash([IO.File]::ReadAllBytes($requirements)))
    } finally {
        $digest.Dispose()
    }
    $installedHash = if (Test-Path -LiteralPath $stamp) { (Get-Content -LiteralPath $stamp -Raw).Trim() }
    if ($installedHash -ne $hash) {
        & $runner -m pip install -r $requirements
        if ($LASTEXITCODE -ne 0) { throw 'Could not install the Python packages.' }
        Set-Content -LiteralPath $stamp -Encoding ascii -Value $hash
    }
}

$existing = $null
try {
    $existing = Invoke-WebRequest -Uri $webUrl -UseBasicParsing -TimeoutSec 2
} catch {
    # The app may not be running yet.
}
if ($existing -and $existing.Content.Contains('id="order-form"')) {
    Write-Host "Robot Postman is already running. Open $webUrl"
    return
}

$pgBin = Find-PostgresBin
$pgCtl = Join-Path $pgBin 'pg_ctl.exe'
$pgData = Join-Path $local 'postgres-data'
$pgLog = Join-Path $local 'postgres.log'
$passwordFile = Join-Path $local 'postgres-password'
$venv = Join-Path $local 'venv'
$python = Join-Path $venv 'Scripts\python.exe'
$dbName = 'postgres'

New-Item -ItemType Directory -Path $local -Force | Out-Null
if (Test-Path -LiteralPath $settingsFile -PathType Leaf) {
    $saved = Get-Content -LiteralPath $settingsFile -Raw | ConvertFrom-Json
    $python = $saved.python
    $pgData = $saved.pgData
    $passwordFile = $saved.passwordFile
    $dbName = $saved.database
    $DatabasePort = [int]$saved.databasePort
    foreach ($file in @($python, $passwordFile, (Join-Path $pgData 'PG_VERSION'))) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
            throw "Configured local file is missing: $file"
        }
    }
} else {
    Initialize-Python $venv (Join-Path $project 'requirements.txt')
    if (-not (Test-Path -LiteralPath $passwordFile -PathType Leaf)) {
        if (Test-Path -LiteralPath (Join-Path $pgData 'PG_VERSION')) {
            throw 'The local database exists but its password file is missing.'
        }
        Set-Content -LiteralPath $passwordFile -Encoding ascii -Value ([guid]::NewGuid().ToString('N'))
    }
    if (-not (Test-Path -LiteralPath (Join-Path $pgData 'PG_VERSION'))) {
        $init = Join-Path $pgBin 'initdb.exe'
        & $init -D $pgData -U robot --auth=scram-sha-256 "--pwfile=$passwordFile" --encoding=UTF8 --no-locale
        if ($LASTEXITCODE -ne 0) { throw 'Could not initialize the local PostgreSQL database.' }
    }
}

$startedDatabase = $false
$changedDirectory = $false
$previousDatabaseUrl = $env:DATABASE_URL
try {
    & $pgCtl -D $pgData status | Out-Null
    if ($LASTEXITCODE -ne 0) {
        & $pgCtl -D $pgData -l $pgLog -o "-h 127.0.0.1 -p $DatabasePort -c shared_buffers=32MB" -w start
        if ($LASTEXITCODE -ne 0) { throw "PostgreSQL could not start. See $pgLog" }
        $startedDatabase = $true
    }

    $dbPassword = [Uri]::EscapeDataString((Get-Content -LiteralPath $passwordFile -Raw).Trim())
    $env:DATABASE_URL = "postgresql+psycopg://robot:$dbPassword@127.0.0.1:$DatabasePort/$dbName"
    Push-Location -LiteralPath $project
    $changedDirectory = $true
    & $python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }

    Write-Host "Open $webUrl once Uvicorn is running. Press Ctrl+C to stop."
    & $python -m uvicorn app.main:api --host 127.0.0.1 --port $Port --no-access-log
    if ($LASTEXITCODE -ne 0) { throw "The API exited with code $LASTEXITCODE." }
} finally {
    if ($changedDirectory) { Pop-Location }
    $env:DATABASE_URL = $previousDatabaseUrl
    if ($startedDatabase) {
        & $pgCtl -D $pgData -w stop
        if ($LASTEXITCODE -ne 0) { Write-Warning "PostgreSQL could not be stopped automatically. See $pgLog" }
    }
}
