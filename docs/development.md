# Daily News Dashboard V2

## Baseline · bf2958a
The August 30 local edition contains two headlines on the same incident. V1 uses exact URL and sorted title matching, category quotas, RSS excerpts and canned explanations. Its webview launches a built React bundle and its scheduled command writes JSON. There is no API requirement. Keep these paths intact.

## Plan and checks
Use the existing dedicated feature branch with isolated edition/ backend, frontend/reader entry and build outputs. Retain shadcn, pywebview and the frontend lock. Confirmed clean upstream, one worktree and no tracked workflow. The signed-in Desktop client handles authenticated sync.

- Render the typed contract with synthetic data only in a development preview. Test keyboard, scrolling, small screens and theme.
- Verify live evidence through collection, SQLite and the reader. Simulate outages, concurrent writers and repeat imports.
- Check ranking and provider limits on labeled examples. Review real attribution and record limitations.
- Build and launch on Windows. Verify a clean remote checkout and request owner review.



## Reader
Strict types, Biome error checks and both Vite builds passed. Edge exercised the labeled demo at three widths, keyboard search, save, follow, feedback and theme after reload.

## First live edition
Ars returned 20 items, 8 selected and 12 in Explore. The WebView2 smoke test matched the rendered headline to SQLite and opened its evidence in 4.17 seconds including startup, above target. Provider tests use mocks only.

## Coverage and recovery
Seven feeds supplied 170 items. Eight selected, 56 overflow, 106 filtered or consolidated. Reviewed headline and excerpt attribution on the selected set. All 22 backend tests passed, including lock contention, rollback, offline restart and repeat import.

## Archive search and accessibility
FTS5 with fallback and imported-date lookup passed in the 22-test suite. Verified scroll and keyboard restoration, filtered search and dark mode with Edge. The initial packaged smoke test passed at 2.70 seconds.

## Windows release candidate
Final build passed 22 tests and strict types. Packaged WebView2 opened cached live data and evidence in 3.78 s in a path with spaces. Headless refresh exited 0. Scheduling was syntax-checked only. No V1 changes, task installation, paid calls or public publishing.

## Daily Intelligence design
Restored the orbit and original topic colors, added keyboard-accessible topic controls, and deferred Motion until the reader opens. Production and fixture builds, strict types, Biome and Edge interaction checks passed at 1440, 1280 and 480 pixels.

## Repository consolidation
The active project uses one frontend, one Python package and the build and scheduling scripts under scripts/. The original baseline is available in Git. All 22 backend tests, strict types, five-file Biome check, Edge reader tests and Windows packaging passed. The packaged reader opened cached evidence in 2.95 seconds. Next run .\scripts\build.ps1 from a fresh checkout. Remaining priorities include startup speed and wider evaluation of changes to developing stories.

## 2.1 selection and recovery
28 tests passed. Fixed false merges caused by template text, repeated-title evidence, date parsing and losing a fuller edition during a partial outage. See methodology.md for the live replay and controlled comparison. Next check the reader and staged Windows build.

## 2.1 reader
Local check script passed backend, lint, types, both builds and Edge. Concurrent frontend rebuilding during packaging changed asset hashes. Replaced the review bundle with the verified production assets and added a hash check. Windows smoke passed in 3.59 s, still over target. Next use scripts/check.ps1 before packaging with scripts/build.ps1 -Review.

## Review handoff
Local documentation links checked. Review questions, AI disclosure, issues and a manual week-long reading checklist are in docs/review.md and docs/review-checklist.md. Next open the 2.1 review build and record feedback before owner approval.
