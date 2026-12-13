# SubForge FA — Windows PowerShell Installer
# Usage:
#   irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
# Custom edition / agent:
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1))) -Edition virast -Agent antigravity

param(
    [ValidateSet("sade", "virast", "parde")]
    [string]$Edition = "virast",

    [ValidateSet("antigravity", "claude", "cursor")]
    [string]$Agent = "antigravity",

    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"

$editionMap = @{
    sade   = @{ Title = "Sade";   Folder = "subforge-sade" }
    virast = @{ Title = "Virast"; Folder = "subforge-virast" }
    parde  = @{ Title = "Parde";  Folder = "subforge-parde" }
}

$agentRoots = @{
    antigravity = Join-Path $env:USERPROFILE ".gemini\config\skills"
    claude      = Join-Path $env:USERPROFILE ".claude\skills"
    cursor      = Join-Path (Get-Location) ".cursor\skills"
}

$meta = $editionMap[$Edition]
$zipName = "SubForge-FA-v$Version-$($meta.Title).zip"
$url = "https://github.com/POuRIos/subforge-fa/releases/download/v$Version/$zipName"

$destRoot = $agentRoots[$Agent]
New-Item -ItemType Directory -Force -Path $destRoot | Out-Null

$tmpZip = Join-Path $env:TEMP $zipName
Write-Host "Downloading SubForge FA ($($meta.Title) v$Version)..." -ForegroundColor Cyan
Invoke-WebRequest -Uri $url -OutFile $tmpZip -UseBasicParsing

$targetDir = Join-Path $destRoot $meta.Folder
if (Test-Path $targetDir) {
    Remove-Item -Recurse -Force $targetDir
}
Expand-Archive -Path $tmpZip -DestinationPath $destRoot -Force
Remove-Item -Force $tmpZip -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Installed $($meta.Title) to: $targetDir" -ForegroundColor Green
if ($Edition -eq "sade") {
    Write-Host "Next step: Zero dependencies required. Ready to run." -ForegroundColor Yellow
} elseif ($Edition -eq "virast") {
    Write-Host "Next step: python -m pip install -r `"$targetDir\requirements.txt`"" -ForegroundColor Yellow
} else {
    Write-Host "Next step: python -m pip install -r `"$targetDir\requirements.txt`"  (plus ffmpeg on PATH)" -ForegroundColor Yellow
}
