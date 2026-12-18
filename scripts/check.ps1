param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
function Assert-CheckPassed {
    if ($LASTEXITCODE -ne 0) { throw "Check failed with status $LASTEXITCODE" }
}
Push-Location (Split-Path $PSScriptRoot)
$previous = $env:NODE_PATH
try {
    & $Python -m unittest discover -s tests
    Assert-CheckPassed
    $env:NODE_PATH = Join-Path $PWD 'build/checks/node_modules'
    if (!(Test-Path 'build/checks/node_modules/.bin/biome.cmd')) {
        throw 'Install the local browser tools as documented in docs/windows.md.'
    }
    & ./build/checks/node_modules/.bin/biome.cmd lint frontend/reader/main.tsx frontend/reader/schema.ts frontend/reader/preview.ts frontend/reader/Identity.tsx frontend/reader/ReaderFrame.tsx --diagnostic-level=error
    Assert-CheckPassed
    Push-Location frontend
    try {
        node node_modules/typescript/bin/tsc -p tsconfig.reader.json
        Assert-CheckPassed
        node node_modules/vite/bin/vite.js build --mode fixture
        Assert-CheckPassed
        node node_modules/vite/bin/vite.js build
        Assert-CheckPassed
    } finally { Pop-Location }
    node tests/reader.cjs
    Assert-CheckPassed
} finally {
    $env:NODE_PATH = $previous
    Pop-Location
}
