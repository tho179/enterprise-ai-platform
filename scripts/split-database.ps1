<#
.SYNOPSIS
  Move the monolith's PostgreSQL data into one database per service (ADR 0015).

.DESCRIPTION
  Run once, on a machine that ran the monolith, before the first
  `docker compose up` of the services:

    1. adds the new secrets to .env when missing (one database password per
       service, RabbitMQ's password), as random values;
    2. stops the monolith's backend container if it still runs;
    3. backs up the monolith's database to backups\monolith-<time>.dump;
    4. creates a login and a database per service;
    5. copies each service's tables, with their rows, from the monolith's
       database; workplace-service also gets a copy of the accounts, which
       its migration V3 turns into the password-free user_directory;
    6. checks that every table has as many rows as in the monolith;
    7. copies the ticket attachments into workplace-service's own volume.

  The monolith's database is left as it was, so going back is checking out the
  monolith and starting it. A service database that already has tables is left
  alone unless -Force is given, which drops and copies it again.

.EXAMPLE
  .\scripts\split-database.ps1
  docker compose up -d --build --remove-orphans
#>
param(
    [switch]$Force
)

# Not 'Stop': docker writes progress to stderr, which Windows PowerShell 5.1 would
# turn into a terminating error. Native commands are checked with Invoke-Docker.
$ErrorActionPreference = 'Continue'

function Invoke-Docker {
    $output = & docker @args 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) {
        $output | ForEach-Object { Write-Host $_ }
        throw "docker $($args[0..2] -join ' ') ... failed (exit $LASTEXITCODE)"
    }
    return $output
}

function New-Secret {
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ($bytes | ForEach-Object { $_.ToString('x2') }) -join ''
}

$root = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $root '.env'
$backupDir = Join-Path $root 'backups'
$project = if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { (Split-Path -Leaf $root).ToLower() }
$postgres = "${project}-postgres-1"

# Tables per service, as split in backend/*/src/main/resources/db/migration/V1__tables_from_the_monolith.sql.
$services = [ordered]@{
    identity  = @('users')
    document  = @('documents', 'document_versions', 'document_chunks', 'ingestion_tasks')
    assistant = @('ai_audit_logs', 'chat_sessions', 'chat_messages', 'chat_citations', 'qa_suggestions')
    workplace = @('users', 'approvals', 'it_tickets', 'leave_requests', 'notifications')
}

if (-not (Test-Path $envFile)) { throw ".env not found in $root" }

# ------------------------------------------------------------------ 1. secrets
$envText = Get-Content $envFile -Raw
$added = @()
foreach ($name in @('IDENTITY_DB_PASSWORD', 'DOCUMENT_DB_PASSWORD', 'ASSISTANT_DB_PASSWORD',
                    'WORKPLACE_DB_PASSWORD', 'RABBITMQ_PASSWORD')) {
    if ($envText -notmatch "(?m)^$name=\S") {
        Add-Content -Path $envFile -Value "$name=$(New-Secret)" -Encoding ascii
        $added += $name
    }
}
if ($added) { Write-Host "Added to .env: $($added -join ', ')" }
$secrets = @{}
foreach ($line in Get-Content $envFile) {
    if ($line -match '^([A-Z_]+)=(.*)$') { $secrets[$Matches[1]] = $Matches[2].Trim() }
}
$adminUser = if ($secrets['POSTGRES_USER']) { $secrets['POSTGRES_USER'] } else { 'admin' }
$oldDb = if ($secrets['POSTGRES_DB']) { $secrets['POSTGRES_DB'] } else { 'enterprise_ai_db' }

Push-Location $root
try {
    # -------------------------------------------------------- 2. stop the monolith
    $monolith = & docker ps -q --filter "name=^${project}-backend-1$" 2>$null
    if ($monolith) {
        Write-Host 'Stopping the monolith backend ...'
        Invoke-Docker stop "${project}-backend-1" | Out-Null
    }
    Invoke-Docker compose up -d postgres | Out-Null
    for ($i = 0; $i -lt 30; $i++) {
        & docker exec $postgres pg_isready -U $adminUser -q 2>$null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 1
    }

    function Invoke-Sql([string]$database, [string]$sql) {
        return Invoke-Docker exec $postgres psql -U $adminUser -d $database -v ON_ERROR_STOP=1 -Atc $sql
    }

    # ---------------------------------------------------------------- 3. backup
    New-Item -ItemType Directory -Force $backupDir | Out-Null
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $dump = "monolith-$stamp.dump"
    Write-Host "Backing up $oldDb to backups\$dump ..."
    Invoke-Docker exec $postgres pg_dump -U $adminUser -d $oldDb -Fc -f "/tmp/$dump" | Out-Null
    Invoke-Docker cp "${postgres}:/tmp/$dump" (Join-Path $backupDir $dump) | Out-Null
    Invoke-Docker exec $postgres rm -f "/tmp/$dump" | Out-Null

    $report = @()
    foreach ($service in $services.Keys) {
        $role = $service
        $db = "${service}_db"
        $tables = $services[$service]
        $password = $secrets["$($service.ToUpper())_DB_PASSWORD"]

        # ------------------------------------------------- 4. login and database
        $roleExists = Invoke-Sql 'postgres' "SELECT 1 FROM pg_roles WHERE rolname = '$role'"
        if ($roleExists) {
            Invoke-Sql 'postgres' "ALTER ROLE $role LOGIN PASSWORD '$password'" | Out-Null
        } else {
            Invoke-Sql 'postgres' "CREATE ROLE $role LOGIN PASSWORD '$password'" | Out-Null
        }
        $dbExists = Invoke-Sql 'postgres' "SELECT 1 FROM pg_database WHERE datname = '$db'"
        if ($dbExists) {
            $tableCount = Invoke-Sql $db "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
            if ([int]$tableCount -gt 0 -and -not $Force) {
                Write-Host "$db already has tables: left alone (-Force copies it again)."
                continue
            }
            Invoke-Sql 'postgres' "DROP DATABASE $db WITH (FORCE)" | Out-Null
        }
        Invoke-Sql 'postgres' "CREATE DATABASE $db OWNER $role" | Out-Null
        Invoke-Sql 'postgres' "REVOKE ALL ON DATABASE $db FROM PUBLIC" | Out-Null

        # ------------------------------------------------------- 5. copy tables
        Write-Host "Copying $($tables -join ', ') into $db ..."
        $tableArgs = ($tables | ForEach-Object { "-t public.$_" }) -join ' '
        # Restored as the service's login (local socket, trusted inside the container), so it owns its tables.
        Invoke-Docker exec $postgres sh -c `
            "pg_dump -U $adminUser -d $oldDb --no-owner --no-privileges $tableArgs | psql -q -U $role -d $db -v ON_ERROR_STOP=1" | Out-Null

        # ---------------------------------------------------------- 6. row counts
        foreach ($table in $tables) {
            $before = Invoke-Sql $oldDb "SELECT count(*) FROM $table"
            $after = Invoke-Sql $db "SELECT count(*) FROM $table"
            $report += [pscustomobject]@{ Database = $db; Table = $table; Monolith = [int]$before; Copied = [int]$after }
            if ([int]$before -ne [int]$after) { throw "$db.$table has $after rows, the monolith $before" }
        }
    }
    if ($report) { $report | Format-Table -AutoSize | Out-String | Write-Host }

    # ------------------------------------------------------ 7. ticket attachments
    $from = "${project}_backend_uploads"
    $to = "${project}_workplace_uploads"
    $haveFrom = & docker volume ls -q --filter "name=^$from$" 2>$null
    if ($haveFrom) {
        Invoke-Docker volume create $to | Out-Null
        Write-Host "Copying ticket attachments from $from to $to ..."
        Invoke-Docker run --rm -v "${from}:/from:ro" -v "${to}:/to" alpine `
            sh -c 'if [ -d /from/tickets ]; then mkdir -p /to/tickets && cp -a /from/tickets/. /to/tickets/; fi; chown -R 100:101 /to 2>/dev/null; ls /to/tickets 2>/dev/null | wc -l' | ForEach-Object { Write-Host "  ticket folders: $_" }
    }

    Write-Host ''
    Write-Host "Done. The monolith's database $oldDb is unchanged; backup: backups\$dump"
    Write-Host 'Next: docker compose up -d --build --remove-orphans'
} finally {
    Pop-Location
}
