param([string]$Python = 'python', [switch]$Installed)
$ErrorActionPreference = 'Stop'
function Assert-BuildSuccess {
    if ($LASTEXITCODE -ne 0) { throw "Build failed with status $LASTEXITCODE" }
}
Push-Location $PSScriptRoot
try {
    if (!$Installed) {
        & $Python -m venv .venv
        Assert-BuildSuccess
        $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
        & $Python -m pip install -r v2-requirements.txt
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
        node node_modules/vite/bin/vite.js build --config reader.vite.ts
        Assert-BuildSuccess
    } finally { Pop-Location }
    & $Python -m PyInstaller --noconfirm --onedir --windowed --name 'Daily News Dashboard V2' `
        --distpath dist --workpath build/v2 --specpath . --icon daily_intelligence_app_icon.ico `
        --add-data 'edition/registry.json;edition' --add-data 'build/edition-web;build/edition-web' `
        --collect-all webview --exclude-module PySide6 --exclude-module PyQt6 --exclude-module PyQt5 `
        --exclude-module tkinter --exclude-module numpy --exclude-module pandas launch_v2.py
    Assert-BuildSuccess
} finally { Pop-Location }
