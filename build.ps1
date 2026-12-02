# Builds ONE file: SnapTranslate.exe (engine + languages inside).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Start-Transcript -Path "$PSScriptRoot\build_log.txt" -Force | Out-Null
$ProgressPreference = "SilentlyContinue"

function Find-Python {
    foreach ($p in @("C:\Python314\python.exe", "C:\Python313\python.exe",
                     "C:\Python312\python.exe",
                     "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
                     "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe")) {
        if (Test-Path $p) { return $p }
    }
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { return (& py -3 -c "import sys;print(sys.executable)").Trim() }
    return $null
}

try {
    Write-Host "== 1/5 Python" -ForegroundColor Cyan
    $python = Find-Python
    if (-not $python) {
        winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
        $python = Find-Python
    }
    if (-not $python) { throw "Python not found" }
    Write-Host "Using $python"

    Write-Host "== 2/5 Tesseract (build machine only)" -ForegroundColor Cyan
    $tess = "$env:ProgramFiles\Tesseract-OCR"
    if (-not (Test-Path "$tess\tesseract.exe")) {
        winget install -e --id UB-Mannheim.TesseractOCR --silent --accept-package-agreements --accept-source-agreements
    }
    if (-not (Test-Path "$tess\tesseract.exe")) { throw "Tesseract install failed" }

    Write-Host "== 3/5 Packages" -ForegroundColor Cyan
    & $python -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller pefile
    if ($LASTEXITCODE) { throw "pip failed" }

    Write-Host "== 4/5 Engine, icon" -ForegroundColor Cyan
    & $python pack_engine.py $tess
    if ($LASTEXITCODE) { throw "engine packing failed" }
    & $python make_icon.py
    if ($LASTEXITCODE) { throw "icon failed" }

    Write-Host "== 5/5 Building SnapTranslate.exe" -ForegroundColor Cyan
    Get-Process SnapTranslate -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 500
    foreach ($d in "build", "dist") { if (Test-Path $d) { Remove-Item $d -Recurse -Force } }
    & $python -m PyInstaller --noconfirm --clean SnapTranslate.spec
    if ($LASTEXITCODE) { throw "PyInstaller failed" }
    Copy-Item "dist\SnapTranslate.exe" "$PSScriptRoot\SnapTranslate.exe" -Force
    $mb = [math]::Round((Get-Item "$PSScriptRoot\SnapTranslate.exe").Length / 1MB, 1)
    Write-Host ""
    Write-Host "BUILD OK: $PSScriptRoot\SnapTranslate.exe ($mb MB)" -ForegroundColor Green
}
catch {
    Write-Host "BUILD FAILED: $_" -ForegroundColor Red
}
Stop-Transcript | Out-Null
if (-not $env:SNAP_NOPAUSE) { Read-Host "Press Enter to close" }
