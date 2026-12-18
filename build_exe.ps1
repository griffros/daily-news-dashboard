$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Icon = Join-Path $Root "daily_intelligence_app_icon.ico"
$IconArgs = @()
if (Test-Path $Icon) {
    $IconArgs = @("--icon", $Icon)
}

python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "Daily News Dashboard" `
    --add-data "sources.json;." `
    --add-data "daily_news_dashboard\web;daily_news_dashboard\web" `
    --collect-all "webview" `
    @IconArgs `
    "run_dashboard.py"
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed."
}

Copy-Item -Path "sources.json" -Destination "dist\sources.json" -Force
Copy-Item -Path "dist\Daily News Dashboard.exe" -Destination "Daily News Dashboard.exe" -Force

Write-Host ""
Write-Host "Built executable:"
Write-Host (Join-Path $Root "dist\Daily News Dashboard.exe")
