<#
.SYNOPSIS
  Give an existing installation the database of work-service (ADR 0018).

.DESCRIPTION
  Run once, on a machine whose postgres volume was made before work-service
  existed, before `docker compose up` of the new version:

    1. adds WORK_DB_PASSWORD to .env when missing, as a random value;
    2. starts postgres and creates the login "work" and the database work_db.

  A new installation does not need it: deploy/postgres/init does the same on an
  empty volume. Running it again changes nothing but the login's password, which
  is set to the one in .env.

.EXAMPLE
  .\scripts\add-work-database.ps1
  docker compose up -d --build
#>

# Not 'Stop': docker writes progress to stderr, which Windows PowerShell 5.1 would
# turn into a terminating error.
$ErrorActionPreference = 'Continue'

$root = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $root '.env'
if (-not (Test-Path $envFile)) { throw ".env not found in $root" }

if ((Get-Content $envFile -Raw) -notmatch '(?m)^WORK_DB_PASSWORD=\S') {
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $secret = ($bytes | ForEach-Object { $_.ToString('x2') }) -join ''
    # On its own line even when the file does not end with one; an empty "WORK_DB_PASSWORD=" is overridden.
    Add-Content -Path $envFile -Value "`r`nWORK_DB_PASSWORD=$secret" -Encoding ascii
    Write-Host 'Added to .env: WORK_DB_PASSWORD'
}

# The init script of an empty volume, run for "work" only, inside the container that has the password.
$sql = @'
SELECT 'CREATE ROLE work LOGIN' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'work') \gexec
ALTER ROLE work LOGIN PASSWORD :'password';
SELECT 'CREATE DATABASE work_db OWNER work' WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'work_db') \gexec
REVOKE ALL ON DATABASE work_db FROM PUBLIC;
'@

Push-Location $root
try {
    & docker compose up -d --wait postgres
    if ($LASTEXITCODE -ne 0) { throw 'postgres did not start' }
    $sql | & docker compose exec -T postgres sh -c 'psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d postgres -v password="$WORK_DB_PASSWORD"'
    if ($LASTEXITCODE -ne 0) { throw 'work_db was not created' }
    Write-Host 'work_db is ready. Next: docker compose up -d --build'
} finally {
    Pop-Location
}
