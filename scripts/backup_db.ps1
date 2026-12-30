# Manual on-demand backup script for Novus ProjectBill PostgreSQL container
$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force -Path ".\backups" | Out-Null
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupFile = ".\backups\projectbill_manual_$timestamp.sql"

Write-Host "Creating PostgreSQL backup -> $backupFile ..."
docker exec projectbill-postgres pg_dump -U projectbill -d projectbill --clean --if-exists > $backupFile
Write-Host "Backup saved: $backupFile"
