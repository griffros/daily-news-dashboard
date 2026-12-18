# Running Daily Intelligence on Windows

## Open the reader

Double-click **dist → Daily News Dashboard V2 → Daily News Dashboard V2.exe**. Keep the adjacent `_internal` folder with it. The build is local and excluded from Git. Windows needs the [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/).

The first launch needs a network connection for news. Subsequent launches load SQLite immediately and check for updates if the last successful refresh is over four hours old or predates 8 AM today. Use **Refresh** to check manually. Feeds are cached for at least 15 minutes. If nothing qualifies or collection fails, the last edition stays available. Check **Source health** for retrieval status and selection scores.

- **Today** opens a focused story with an attributed excerpt and original links. Escape returns to your place. Opening a story marks it read.
- **Explore** starts with overflow stories. Ctrl+K searches the current pool. **Archive** searches across dates. **Saved** keeps a snapshot even when the original edition changes.
- **Settings** controls topic preferences, publishers, theme and the six to ten story target. Feedback affects the next refresh and can be reset. A quiet day can produce fewer stories.
- **Following** shows the chosen topics from the current pool. Publisher links leave the app and may require a subscription.

## Build from a clone

Use 64-bit Windows, Python 3.14, Node 24 and pnpm. From the repository root in PowerShell run the following.

```powershell
.\scripts\build.ps1
```

The script creates a local environment, installs [pinned Python tools](../requirements.txt), tests the backend, installs the locked frontend, checks TypeScript, builds local assets and packages the Windows folder. Use `-Python 'path-to-python.exe'` to select an interpreter. Use `-Installed` only with dependencies already installed. Close V2 before rebuilding.

For source runs after building, use `.\.venv\Scripts\python.exe launch_v2.py`. The original source is preserved in Git at `bf2958a`. Historical data stays on the original computer.

## Automation and import

These commands are optional. The first refreshes without a window, the second inspects the V2 task. The last two install and remove it. Add `-Afternoon` to Install for a second run at 2 PM. The task runs at 8 AM local time and catches up after a missed run when Windows allows.

```powershell
$app = '.\dist\Daily News Dashboard V2\Daily News Dashboard V2.exe'
Start-Process -FilePath $app -ArgumentList '--refresh' -WindowStyle Hidden -Wait
.\scripts\schedule.ps1 Status
.\scripts\schedule.ps1 Install
.\scripts\schedule.ps1 Remove
```

For a read-only preview of historical JSON files, run the command below. Review `import-report.json` in the V2 data directory. Repeat without `--dry-run` to add missing dates to Archive. The importer never edits V1 files or replaces an imported date.

```powershell
Start-Process -FilePath $app -ArgumentList '--import-v1 "data\briefs" --dry-run' -WorkingDirectory $PWD -WindowStyle Hidden -Wait
```

## How it works

- [Coverage and access](sources.md) documents the RSS registry, attribution and failed probes. All network input is untrusted. The reader renders text, and the bridge opens validated stored links by ID.
- [Ranking evaluation](methodology.md) explains lexical event grouping, initial weights, freshness, source diversity and limitations. Publisher descriptions may be short. V2 omits unsupported analysis and keeps headline-only links out of Today.
- [Optional AI and costs](optional-ai.md) describes the off-by-default selector and $1 monthly app allowance. No bundled feed is authorized for external AI. The default is free.
- `edition/store.py` handles SQLite transactions, history, library, search, settings and a cross-process refresh lock. A successful refresh updates the day's edition. Previous days remain available. `frontend/reader` uses React, shadcn/ui, Tailwind and Motion. The desktop shell uses pywebview with Edge Chromium.

## Verification

Run `python -m unittest discover -s tests` with the build interpreter. These tests use synthetic data and mocked provider responses. To reproduce the isolated reader checks on Windows with Edge installed, run the following from the repo root. No live news appears in this preview.

```powershell
npm install --prefix build/checks playwright@1.58.2 @biomejs/biome@2.4.6
Push-Location frontend
node node_modules/vite/bin/vite.js build --mode fixture
Pop-Location
$env:NODE_PATH="$PWD/build/checks/node_modules"
node tests/reader.cjs
build/checks/node_modules/.bin/biome.cmd lint frontend/reader/main.tsx frontend/reader/schema.ts frontend/reader/preview.ts --diagnostic-level=error
```

[Dark reader preview](reader.png) · [Development notes](development.md) · [Changes](../CHANGELOG.md)

## GitHub Desktop and recovery

Select this repository in GitHub Desktop, choose **Fetch origin**, select **main** and use **Pull origin** if offered. Review each milestone in **History**. Preserve local edits before changing branches. To recover code, right-click a known-good commit and choose **Create branch from commit**, give it a new name and rebuild there. Develop on a topic branch and merge after owner approval.

Code rollback does not restore SQLite. Before upgrading, close V2 and wait for any scheduled refresh to finish. Copy the entire `%LOCALAPPDATA%\DailyNewsDashboardV2` folder to private backup storage, including SQLite sidecars and the spending ledger. To recover, stop the app, retain the current folder separately and restore the matching backup with its compatible code version. Keep paid processing off after a rollback until spending is reconciled. A newer schema cannot be opened by this build. Never commit this folder or real briefs.

## 2.1 side-by-side review

Use `.\scripts\build.ps1 -Review` to create **dist → Daily Intelligence 2.1 Review → Daily Intelligence 2.1 Review.exe**. Keep that name because it selects the isolated profile at `%LOCALAPPDATA%\DailyIntelligenceReview21`. Your current shortcut and scheduled tasks keep their existing targets.

After installing the browser tools above and building once, run `.\scripts\check.ps1 -Python .\.venv\Scripts\python.exe` for local verification. It runs backend tests, frontend lint and strict type checks, fixture and production builds and the browser interaction suite. No hosted runners are required.
