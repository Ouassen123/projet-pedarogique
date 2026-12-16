# Sauvegarde de la base Odoo (fsjest) vers D:\odoo backup
# Double-cliquez ou lancez : powershell -File backup_odoo.ps1

$ErrorActionPreference = "Stop"
$BackupDir = "D:\odoo backup"
$DbContainer = "projetpedarogique-db-1"
$DbName = "fsjest"
$DbUser = "odoo"
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$OutFile = Join-Path $BackupDir "fsjest_backup_$Stamp.dump"

if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}

$running = docker ps --format "{{.Names}}" | Select-String -SimpleMatch $DbContainer
if (-not $running) {
    Write-Host "ERREUR : le conteneur $DbContainer ne tourne pas. Lancez 'docker compose up -d' d'abord." -ForegroundColor Red
    exit 1
}

Write-Host "Dump de la base $DbName..." -ForegroundColor Cyan
docker exec $DbContainer pg_dump -U $DbUser -Fc $DbName -f /tmp/fsjest_backup.dump
if ($LASTEXITCODE -ne 0) { Write-Host "ERREUR pendant pg_dump." -ForegroundColor Red; exit 1 }

docker cp "${DbContainer}:/tmp/fsjest_backup.dump" $OutFile
if ($LASTEXITCODE -ne 0) { Write-Host "ERREUR pendant la copie." -ForegroundColor Red; exit 1 }

$size = (Get-Item $OutFile).Length / 1MB
Write-Host ("OK : {0} ({1:N1} Mo)" -f $OutFile, $size) -ForegroundColor Green

# Garde les 20 derniers dumps, supprime les plus anciens
$dumps = Get-ChildItem $BackupDir -Filter "fsjest_backup_*.dump" | Sort-Object LastWriteTime -Descending
$dumps | Select-Object -Skip 20 | ForEach-Object {
    Remove-Item $_.FullName
    Write-Host "Ancien dump supprime : $($_.Name)" -ForegroundColor DarkYellow
}
Write-Host "Termine. $($dumps.Count) sauvegarde(s) dans $BackupDir" -ForegroundColor Green
