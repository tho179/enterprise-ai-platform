# Export a root certificate from the Windows store to certs/extra-ca.pem (PEM).
#   powershell -ExecutionPolicy Bypass -File certs/export_windows_ca.ps1 [-Subject "*Norton*Root*"]
param([string]$Subject = "*Norton Web/Mail Shield Root*")
$ErrorActionPreference = "Stop"
$cert = Get-ChildItem Cert:\LocalMachine\Root, Cert:\CurrentUser\Root |
    Where-Object { $_.Subject -like $Subject } | Select-Object -First 1
if ($null -eq $cert) { throw "No root certificate matching '$Subject' in the Windows store." }
if ($cert.HasPrivateKey) { throw "Refusing to export a certificate that has a private key." }
$b64 = [Convert]::ToBase64String($cert.RawData, 'InsertLineBreaks')
$pem = "-----BEGIN CERTIFICATE-----`n$($b64 -replace "`r`n", "`n")`n-----END CERTIFICATE-----`n"
$out = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "extra-ca.pem"
[IO.File]::WriteAllText($out, $pem, (New-Object Text.UTF8Encoding $false))
"exported {0} (expires {1}) -> {2}" -f $cert.Subject, $cert.NotAfter.ToString("yyyy-MM-dd"), $out
