<#
.SYNOPSIS
  Back up or restore the Docker volumes that hold the platform's data, to move it
  to another machine.

.DESCRIPTION
  Git holds the code, not the data. The uploaded PDFs, the PostgreSQL rows, the
  Qdrant vectors and the Neo4j knowledge graph live in Docker volumes. This script
  packs each volume into backups\<volume>.tgz, and unpacks them on the other machine.

  The stack is stopped during the copy so the databases are consistent, then
  started again.

.EXAMPLE
  # Old machine
  .\scripts\data-volumes.ps1 backup
  # Copy the backups\ folder and the .env file to the new machine, then there:
  .\scripts\data-volumes.ps1 restore

.EXAMPLE
  # Also carry the embedding/reranker model cache (2-3 GB) so the new machine
  # does not download it again.
  .\scripts\data-volumes.ps1 backup -WithModels
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('backup', 'restore')]
    [string]$Action,

    [switch]$WithModels
)

# Not 'Stop': docker compose writes progress to stderr, which Windows PowerShell 5.1
# would turn into a terminating error. Native commands are checked with Invoke-Docker.
$ErrorActionPreference = 'Continue'

function Invoke-Docker {
    & docker @args 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { throw "docker $($args -join ' ') failed (exit $LASTEXITCODE)" }
}
$root = Split-Path -Parent $PSScriptRoot
$backupDir = Join-Path $root 'backups'
# Compose names volumes <project>_<volume>; the project is the folder name unless COMPOSE_PROJECT_NAME is set.
$project = if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { (Split-Path -Leaf $root).ToLower() }

# backend_uploads holds document-service's files (ADR 0015 kept the name); workplace_uploads the ticket
# attachments; rabbitmq_data the events not yet consumed.
$volumes = @('postgres_data', 'qdrant_data', 'neo4j_data', 'backend_uploads', 'workplace_uploads', 'rabbitmq_data')
if ($WithModels) { $volumes += 'huggingface_cache' }

Push-Location $root
try {
    New-Item -ItemType Directory -Force $backupDir | Out-Null

    if ($Action -eq 'restore') {
        $missing = $volumes | Where-Object { -not (Test-Path (Join-Path $backupDir "$_.tgz")) }
        # The model cache is optional on restore: restore it only when it was carried over.
        $missing = $missing | Where-Object { $_ -ne 'huggingface_cache' }
        if ($missing) { throw "Missing in backups\: $($missing -join ', ').tgz" }
        if (Test-Path (Join-Path $backupDir 'huggingface_cache.tgz')) { $volumes += 'huggingface_cache' }
        $volumes = $volumes | Select-Object -Unique
        # Creates the volumes (and containers) without starting anything.
        Invoke-Docker compose create
    } else {
        Invoke-Docker compose stop
    }

    foreach ($volume in $volumes) {
        $name = "${project}_$volume"
        if ($Action -eq 'backup') {
            Write-Host "Backing up $name ..."
            Invoke-Docker run --rm -v "${name}:/volume:ro" -v "${backupDir}:/backup" alpine `
                tar czf "/backup/$volume.tgz" -C /volume .
        } else {
            Write-Host "Restoring $name ..."
            Invoke-Docker run --rm -v "${name}:/volume" -v "${backupDir}:/backup:ro" alpine `
                sh -c "rm -rf /volume/* /volume/..?* /volume/.[!.]* 2>/dev/null; tar xzf /backup/$volume.tgz -C /volume"
        }
    }

    Write-Host ""
    Write-Host "Done: $Action of $($volumes -join ', ') in $backupDir"
} finally {
    # Start the stack again even when a step failed, so it is never left stopped.
    Invoke-Docker compose up -d
    Pop-Location
}
