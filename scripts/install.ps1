# SubForge FA — Windows PowerShell 1-Line Installer
# Usage:
#   irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1 | iex
# Or with custom options:
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/POuRIos/subforge-fa/main/scripts/install.ps1))) -Edition studio -Agent antigravity

param(
    [ValidateSet("classic", "studio", "cinema")]
    [string]$Edition = "studio",

    [ValidateSet("antigravity", "claude", "cursor")]
    [string]$Agent = "antigravity",

    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"

$editionMap = @{
    classic = @{ Title = "Classic"; Folder = "subforge-fa-classic" }
    studio  = @{ Title = "Studio";  Folder = "subforge-fa-studio" }
    cinema  = @{ Title = "Cinema";  Folder = "subforge-fa-cinema" }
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
Write-Host "Installed $($meta.Title) edition to: $targetDir" -ForegroundColor Green
if ($Edition -eq "classic") {
    Write-Host "Next step: Zero dependencies required! Start translating right away." -ForegroundColor Yellow
} elseif ($Edition -eq "studio") {
    Write-Host "Next step: python -m pip install -r `"$targetDir\requirements.txt`"" -ForegroundColor Yellow
} else {
    Write-Host "Next step: python -m pip install -r `"$targetDir\requirements.txt`"  (plus ffmpeg on PATH)" -ForegroundColor Yellow
}
