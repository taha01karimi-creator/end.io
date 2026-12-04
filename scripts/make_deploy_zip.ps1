$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$src = Join-Path $projectRoot "deploy\tmp"
$out = Join-Path $projectRoot "deploy\codeline-bot-fadehost.zip"

if (-not (Test-Path $src)) { throw "missing staged sources: $src" }
Get-ChildItem -Path $src -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
if (Test-Path $out) { Remove-Item $out -Force }

Compress-Archive -Path (Join-Path $src "*") -DestinationPath $out -CompressionLevel Optimal
Write-Host ("Created: " + $out + " (" + [math]::Round((Get-Item $out).Length / 1KB, 1) + " KB)")
