param([string]$Python = 'python', [switch]$Installed, [switch]$Review)
$ErrorActionPreference = 'Stop'
function Assert-BuildSuccess {
    if ($LASTEXITCODE -ne 0) { throw "Build failed with status $LASTEXITCODE" }
}
Push-Location (Split-Path $PSScriptRoot)
try {
    if (!$Installed) {
        & $Python -m venv .venv
        Assert-BuildSuccess
        $Python = Join-Path $PWD '.venv\Scripts\python.exe'
        & $Python -m pip install -r requirements.txt
        Assert-BuildSuccess
    }
    & $Python -m unittest discover -s tests
    Assert-BuildSuccess
    Push-Location frontend
    try {
        if (!$Installed) {
            pnpm.cmd install --frozen-lockfile
            Assert-BuildSuccess
        }
        node node_modules/typescript/bin/tsc -p tsconfig.reader.json
        Assert-BuildSuccess
        node node_modules/vite/bin/vite.js build
        Assert-BuildSuccess
    } finally { Pop-Location }
    $icon = Join-Path $PWD "edition/daily_intelligence_app_icon.ico"
    $name = if ($Review) { 'Daily Intelligence 2.1 Review' } else { 'Daily News Dashboard V2' }
    & $Python -m PyInstaller --noconfirm --onedir --windowed --name $name `
        --distpath dist --workpath build/v2 --specpath build --icon $icon `
        --add-data "$PWD/edition/registry.json;edition" --add-data "$PWD/build/edition-web;build/edition-web" `
        --collect-all webview --exclude-module PySide6 --exclude-module PyQt6 --exclude-module PyQt5 `
        --exclude-module tkinter --exclude-module numpy --exclude-module pandas launch_v2.py
    Assert-BuildSuccess
    # A parallel frontend build can change content hashes while PyInstaller collects files.
    $web = Join-Path $PWD 'build/edition-web'
    $bundle = Join-Path $PWD "dist/$name/_internal/build/edition-web"
    foreach ($asset in Get-ChildItem -LiteralPath $web -File -Recurse) {
        $relative = $asset.FullName.Substring($web.Length + 1)
        $target = Join-Path $bundle $relative
        if (!(Test-Path -LiteralPath $target) -or (Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $asset.FullName).Hash) {
            Copy-Item -LiteralPath $asset.FullName -Destination $target -Force
        }
        if ((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $asset.FullName).Hash) {
            throw "Bundled asset mismatch: $relative"
        }
    }
} finally { Pop-Location }
