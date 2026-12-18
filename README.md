# Daily Intelligence

**A morning news reader for Windows that keeps the stories you save on your computer.**

![Python](https://img.shields.io/badge/Python-3.14-326999) ![React](https://img.shields.io/badge/React-19-116143) ![TypeScript](https://img.shields.io/badge/TypeScript-strict-235b9d) ![SQLite](https://img.shields.io/badge/SQLite-FTS5-384d5b) ![Windows](https://img.shields.io/badge/Windows-WebView2-36598c)

![Daily Intelligence morning edition with six fictional stories, color-coded topics and the lead story](docs/today.png)

[Windows setup](docs/windows.md) · [Dark reader](docs/reader.png) · [Architecture](docs/architecture.md) · [Ranking and evaluation](docs/methodology.md) · [Changelog](CHANGELOG.md)

## 2.1 review build

[Review guide and AI disclosure](docs/review.md) · [Findings and remaining work](docs/review-checklist.md)

Use `.\scripts\build.ps1 -Review` for a separate executable and local database. The reader now compares available publisher excerpts, records optional usefulness feedback and protects a complete morning edition during partial outages.

## Why I built it

I wanted to spend five to ten minutes catching up on the news before starting my day. My first dashboard could put the same event in front of me twice when a second publisher used a different headline. It also filled category quotas even on quiet days.

Daily Intelligence groups related articles into events before ranking them. The morning edition aims for eight distinct stories. When fewer qualify, it stops early. Each story links back to the publisher so I can check the wording and decide whether to read further.

## The reading experience

| View | What you can do |
| --- | --- |
| Today | Scan the lead story and the rest of the edition. Open a story and press Escape to return to the same spot. |
| Explore | Browse overflow coverage or use Ctrl+K to search the current selection. Choose a color-coded topic to see all its stories. |
| Following | Choose topics and adjust their importance in Settings. |
| Saved | Revisit bookmarked excerpts offline, even after a later refresh. |
| Archive | Browse older editions and search their titles and text. |

Screenshots use clearly labeled fictional data. Live news, account details and reading history stay out of this repository.

## From a feed to a story

```mermaid
flowchart LR
  A[Publisher RSS] --> B[Validate and normalize]
  B --> C[Group related coverage]
  C --> D[Rank events]
  D --> E[Morning edition]
  D --> F[Explore]
  E --> G[(Local SQLite)]
  F --> G
  G --> H[Windows reader]
```

Seven configured feeds cover technology, AI, security, business, economics and personal finance. Source permissions determine whether an item can include a publisher description or just a link. A failed collection leaves the last successful edition in place. [Source registry and access notes](docs/sources.md)

The default app needs no login or paid API. All bundled sources have external AI processing disabled. [Optional provider and spending controls](docs/optional-ai.md)

## Run on Windows

With Python 3.14, Node 24, pnpm and Edge WebView2 installed, run the following in PowerShell from a clone.

```powershell
.\scripts\build.ps1
```

Open **dist → Daily News Dashboard V2 → Daily News Dashboard V2.exe**. Keep its adjacent `_internal` folder. The first edition needs internet access. [Scheduling, source runs, import and recovery](docs/windows.md)

## Evidence and limitations

- **Live collection** · A December 18 check returned 170 feed items, eight selected stories and 57 Explore entries. The other 105 were filtered or consolidated. Counts vary with publication times.
- **Grouping** · Nine labeled examples produced seven events, with all three duplicate pairs grouped and all 33 distinct pairs separated. This small test set cannot establish accuracy on arbitrary news.
- **Reliability** · The Python suite covers offline restart, simultaneous refreshes, rollback, malformed feeds, attribution and mocked API failures. Browser checks cover keyboard navigation, themes, topic filters and saved state.

Next priorities are broader evaluation of disputed and evolving stories, better recognition of non-numeric revisions and faster cached startup. [Read the scoring model and known failure modes](docs/methodology.md)

## Code map

| Location | Responsibility |
| --- | --- |
| [edition/](edition/) | RSS collection, scoring, storage and optional sentence selection |
| [frontend/reader/](frontend/reader/) | React reader, typed bridge and isolated demo |
| [frontend/src/components/ui/](frontend/src/components/ui/) | Shared shadcn/ui primitives |
| [launch_v2.py](launch_v2.py) | WebView2 window, headless refresh and historical import |
| [scripts/](scripts/) | Windows packaging and optional scheduling |
| [tests/](tests/) | Python tests and Edge interaction checks |
| [docs/](docs/) | Design, evaluation, operating instructions and screenshots |
