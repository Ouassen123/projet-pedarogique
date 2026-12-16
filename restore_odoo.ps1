# Restauration de la base Odoo (fsjest) depuis un dump de D:\odoo backup
# Usage : powershell -File restore_odoo.ps1 [-DumpFile "D:\odoo backup\fsjest_backup_YYYYMMDD_HHMMSS.dump"]
# Sans argument : le dump le plus recent est utilise.
# ATTENTION : remplace TOUTE la base fsjest actuelle.

param(
    [string]$DumpFile = ""
)

$ErrorActionPreference = "Stop"
$BackupDir = "D:\odoo backup"
$DbContainer = "projetpedarogique-db-1"
$OdooContainer = "projetpedarogique-odoo-1"
$DbName = "fsjest"
$DbUser = "odoo"

if ($DumpFile -eq "") {
    $latest = Get-ChildItem $BackupDir -Filter "fsjest_backup_*.dump" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $latest) { Write-Host "ERREUR : aucun dump trouve dans $BackupDir" -ForegroundColor Red; exit 1 }
    $DumpFile = $latest.FullName
}
if (-not (Test-Path $DumpFile)) { Write-Host "ERREUR : fichier introuvable : $DumpFile" -ForegroundColor Red; exit 1 }

Write-Host "Dump choisi : $DumpFile" -ForegroundColor Cyan
$confirm = Read-Host "Cette operation REMPLACE toute la base fsjest. Continuer ? (oui/non)"
if ($confirm -ne "oui") { Write-Host "Annule."; exit 0 }

docker cp $DumpFile "${DbContainer}:/tmp/fsjest_restore.dump"
if ($LASTEXITCODE -ne 0) { Write-Host "ERREUR copie vers conteneur." -ForegroundColor Red; exit 1 }

Write-Host "Arret d'Odoo (libere les connexions)..." -ForegroundColor Cyan
docker stop $OdooContainer | Out-Null

Write-Host "Recreation de la base $DbName..." -ForegroundColor Cyan
docker exec $DbContainer dropdb -U $DbUser --if-exists $DbName
docker exec $DbContainer createdb -U $DbUser $DbName

Write-Host "Restauration..." -ForegroundColor Cyan
docker exec $DbContainer pg_restore -U $DbUser -d $DbName --no-owner /tmp/fsjest_restore.dump
if ($LASTEXITCODE -ne 0) { Write-Host "ATTENTION : pg_restore a signale des erreurs (verifiez les messages ci-dessus)." -ForegroundColor Yellow }

docker start $OdooContainer | Out-Null
Write-Host "Restauration terminee. Odoo redemarre sur http://localhost:8070" -ForegroundColor Green
