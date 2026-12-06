# Backup builder: makes the same SnapTranslate .msix with Microsoft's own MakeAppx tool.
# Needs the Windows SDK (https://developer.microsoft.com/windows/downloads/windows-sdk/).
# Usage (PowerShell, in this folder):
#   .\build_msix_official.ps1 -Name "<Name>" -Publisher "CN=..." -PublisherDisplayName "David Wu, M.D."
param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Publisher,
    [Parameter(Mandatory = $true)][string]$PublisherDisplayName,
    [string]$Version = "2.3.0.0",
    [string]$Exe = "$PSScriptRoot\..\SnapTranslate.exe"
)
$ErrorActionPreference = "Stop"

$makeappx = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe" -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $makeappx) { throw "MakeAppx.exe not found. Install the Windows SDK first." }
if (-not (Test-Path $Exe)) { throw "SnapTranslate.exe not found at $Exe" }

function Esc([string]$s) { [System.Security.SecurityElement]::Escape($s) }
$langs = "en-us", "zh-cn", "zh-tw", "es-es", "ko-kr", "ja-jp" |
    ForEach-Object { "    <Resource Language=`"$_`" />" }
$manifest = Get-Content "$PSScriptRoot\AppxManifest.template.xml" -Raw -Encoding UTF8
$manifest = $manifest.Replace("{{IDENTITY_NAME}}", (Esc $Name)).Replace("{{PUBLISHER}}", (Esc $Publisher)).
    Replace("{{PUBLISHER_DISPLAY_NAME}}", (Esc $PublisherDisplayName)).Replace("{{VERSION}}", $Version).
    Replace("{{LANGUAGES}}", ($langs -join "`r`n"))

$stage = Join-Path $env:TEMP "SnapTranslate_msix"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item "$stage\Assets" -ItemType Directory | Out-Null
Copy-Item $Exe "$stage\SnapTranslate.exe"
Copy-Item "$PSScriptRoot\Assets\*.png" "$stage\Assets\"
[IO.File]::WriteAllText("$stage\AppxManifest.xml", $manifest, (New-Object Text.UTF8Encoding $false))

New-Item "$PSScriptRoot\out" -ItemType Directory -Force | Out-Null
$out = "$PSScriptRoot\out\SnapTranslate_${Version}_x64.msix"
& $makeappx.FullName pack /d $stage /p $out /o
if ($LASTEXITCODE -ne 0) { throw "MakeAppx failed." }
Write-Host "Built $out"
