# Copy the generated Starblock world into the Minecraft saves folder.
#
# Usage (from the repository root):
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\import_world.ps1
#
# Defaults: source build\starblock -> %APPDATA%\.minecraft\saves\Starblock 01-01
# An existing target is backed up into backups\ as a .zip before replacement,
# and only when -Force is supplied.
#
# Import under a different name (recommended for a new build):
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\import_world.ps1 -Name "Starblock 01-01.2"

param(
    [string]$Source = (Join-Path $PSScriptRoot "..\build\starblock"),
    [string]$Name = "Starblock 01-01",
    [string]$SavesDir = (Join-Path $env:APPDATA ".minecraft\saves"),
    [switch]$Force
)

$ErrorActionPreference = "Stop"

$Source = [System.IO.Path]::GetFullPath($Source)
$SavesDir = [System.IO.Path]::GetFullPath($SavesDir)
$RepoRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$Target = Join-Path $SavesDir $Name

if (-not (Test-Path -LiteralPath (Join-Path $Source "level.dat"))) {
    throw "Source world not found (missing level.dat): $Source"
}
if ([System.IO.Path]::GetFullPath($Target).StartsWith($Source + [System.IO.Path]::DirectorySeparatorChar)) {
    throw "Target cannot be inside the source folder: $Target"
}

New-Item -ItemType Directory -Force -Path $SavesDir | Out-Null

if (Test-Path -LiteralPath $Target) {
    if (-not $Force) {
        throw "A save named '$Name' already exists at $Target. Re-run with -Force to back it up and replace it."
    }
    $BackupDir = Join-Path $RepoRoot "backups"
    New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null
    $Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $BackupZip = Join-Path $BackupDir ("{0}-{1}.zip" -f $Name, $Stamp)
    Write-Host "Backing up existing world to $BackupZip"
    Compress-Archive -Path (Join-Path $Target "*") -DestinationPath $BackupZip
    Remove-Item -LiteralPath $Target -Recurse -Force
}

Write-Host "Copying $Source -> $Target"
New-Item -ItemType Directory -Force -Path $Target | Out-Null
Copy-Item -Path (Join-Path $Source "*") -Destination $Target -Recurse -Force

if (-not (Test-Path -LiteralPath (Join-Path $Target "level.dat"))) {
    throw "Copy completed but level.dat is missing in $Target"
}

Write-Host "Imported world '$Name' successfully."
Write-Host "Target: $Target"
