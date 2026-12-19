# Stops the unified RadioHub local development infrastructure
$ComposeFile = Join-Path $PSScriptRoot "..\compose\docker-compose.dev.yml"
$ResolvedPath = (Resolve-Path $ComposeFile).Path

Write-Host "🛑 Stopping RadioHub Development Infrastructure..." -ForegroundColor Yellow
docker compose -f "$ResolvedPath" down
Write-Host "✅ Dev infrastructure stopped." -ForegroundColor Green
