# Daily News Dashboard V2

## Baseline · bf2958a
The August 30 local edition contains two headlines on the same incident. V1 uses exact URL and sorted title matching, category quotas, RSS excerpts and canned explanations. Its webview launches a built React bundle and its scheduled command writes JSON. There is no API requirement. Keep these paths intact.

## Plan and checks
Use the existing dedicated feature branch with isolated edition/ backend, frontend/reader entry and build outputs. Retain shadcn, pywebview and the frontend lock. Confirmed clean upstream, one worktree and no tracked workflow. The signed-in Desktop client handles authenticated sync.

- Render the typed contract with synthetic data only in a development preview. Test keyboard, scrolling, small screens and theme.
- Verify live evidence through collection, SQLite and the reader. Simulate outages, concurrent writers and repeat imports.
- Check ranking and provider limits on labeled examples. Review real attribution and record limitations.
- Build and launch on Windows. Verify a clean remote checkout and request owner review.

Next command from frontend: pnpm exec tsc --noEmit -p tsconfig.reader.json

## Reader
Strict types, Biome error checks and both Vite builds passed. Edge exercised the labeled demo at three widths, keyboard search, save, follow, feedback and theme after reload. Next run py -m unittest discover -s tests and verify a real feed in WebView2.

## First live edition
Ars returned 20 items, 8 selected and 12 in Explore. The WebView2 smoke test matched the rendered headline to SQLite and opened its evidence in 4.17 seconds including startup, above target. Provider tests use mocks only. Next expand the registry and test failure recovery with py -m unittest discover -s tests.
