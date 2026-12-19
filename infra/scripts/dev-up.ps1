# Starts the unified RadioHub local development infrastructure
param (
    [switch]$Detach = $true
)

$ComposeFile = Join-Path $PSScriptRoot "..\compose\docker-compose.dev.yml"
$ResolvedPath = (Resolve-Path $ComposeFile).Path

Write-Host "🎙️ Starting RadioHub Development Infrastructure..." -ForegroundColor Cyan
Write-Host "   Using compose file: $ResolvedPath" -ForegroundColor DarkGray

if ($Detach) {
    docker compose -f "$ResolvedPath" up -d
} else {
    docker compose -f "$ResolvedPath" up
}

Write-Host "`n📡 Services endpoints:" -ForegroundColor Green
Write-Host "   - PostgreSQL:  localhost:5432 (db: radiohub, user: radiohub)"
Write-Host "   - Redis:       localhost:6379"
Write-Host "   - NATS:        localhost:4222 (monitor: http://localhost:8222)"
Write-Host "   - MinIO S3:    http://localhost:9000 (Console: http://localhost:9001)"
Write-Host "   - Icecast:     http://localhost:8000"
Write-Host "   - Mailpit:     http://localhost:8025 (SMTP: localhost:1025)"
