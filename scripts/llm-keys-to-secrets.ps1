<#
.SYNOPSIS
  Move the LLM API keys from .env into ./secrets for docker-compose.secrets.yml.

.DESCRIPTION
  Writes one file per key in ./secrets (git-ignored; an empty file for a key
  that is not set), then blanks those keys in .env. The previous .env is kept
  as .env.bak-<timestamp>; delete it once the stack runs with the secrets.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/llm-keys-to-secrets.ps1
  docker compose -f docker-compose.yml -f docker-compose.secrets.yml up -d
#>
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $root '.env'
$secretsDir = Join-Path $root 'secrets'
$keys = @('GEMINI_API_KEY', 'GROQ_API_KEY', 'OPENROUTER_API_KEY', 'DEEPSEEK_API_KEY', 'ANTHROPIC_API_KEY', 'OPENAI_API_KEY')

if (-not (Test-Path $envFile)) { throw ".env not found at $envFile" }
New-Item -ItemType Directory -Force $secretsDir | Out-Null
$lines = Get-Content $envFile -Encoding UTF8
Copy-Item $envFile "$envFile.bak-$(Get-Date -Format yyyyMMdd-HHmmss)"

$utf8 = New-Object System.Text.UTF8Encoding $false
$out = foreach ($line in $lines) {
    $match = [regex]::Match($line, '^\s*([A-Z_]+)\s*=\s*(.*)$')
    if ($match.Success -and $keys -contains $match.Groups[1].Value) {
        $name = $match.Groups[1].Value
        [IO.File]::WriteAllText((Join-Path $secretsDir $name), $match.Groups[2].Value.Trim(), $utf8)
        "$name="
    } else { $line }
}
foreach ($name in $keys) {   # keys absent from .env still need a (empty) file
    $path = Join-Path $secretsDir $name
    if (-not (Test-Path $path)) { [IO.File]::WriteAllText($path, '', $utf8) }
}
[IO.File]::WriteAllLines($envFile, $out, $utf8)
Write-Host "Keys written to $secretsDir and blanked in .env."
Write-Host "Start with: docker compose -f docker-compose.yml -f docker-compose.secrets.yml up -d"
