# How Daily Intelligence works

The desktop app has two entry points into the same Python refresh function. A scheduled run can finish with the window closed. Opening the window reads the local edition before asking for new content.

```mermaid
flowchart TB
    subgraph Windows
        task[Optional scheduled task] --> refresh
        view[React and shadcn reader] <-->|Typed bridge| api[Python desktop API]
        api --> refresh[Refresh coordinator]
        refresh --> lock{Refresh lock available?}
        lock -->|No| keep[Keep the cached edition]
        lock -->|Yes| feeds[RSS collector]
        feeds --> rank[Normalize, cluster and rank]
        rank -->|No valid selection| keep
        rank -->|Qualified stories| write[Single transaction]
        write --> db[(SQLite editions and evidence)]
        db --> api
        api <-->|Settings and bookmarks| library[(Local library)]
        api -->|Validated original link| browser[Default browser]
    end
    feeds <-->|HTTPS| sources[Publisher feeds]
```

## Design decisions

**The desktop window has one job.** It renders bundled files. It never displays a remote article inside the privileged window. A request to open an original uses an article identifier. Python resolves it against stored evidence and checks the destination before handing it to the system browser.

**The database keeps evidence with each edition.** The library, preferences, runs, articles and dated selections share one SQLite file. A saved item includes the excerpt as it appeared when bookmarked. A separate lock prevents manual and scheduled refreshes from overlapping. The spending ledger is independent of the content database.

**The ranker uses observable signals.** Topic preferences, age, source quality and estimated independent coverage contribute to the score. A publisher excerpt is the default reading text. The app never adds generic explanations to compensate for missing evidence. See [methodology](methodology.md) for the weights and labeled replay.

**The reader stays usable without a network.** Local search uses SQLite FTS5 for the archive when available. The current edition is filtered in memory. Only the optional reader transition loads the Motion chunk. The logo tilt listens on the brand button and honors reduced motion. No motion loop runs while reading.

## What to inspect

- [Desktop entry](../launch_v2.py) and [bridge types](../frontend/reader/schema.ts)
- [Refresh transaction, import and search](../edition/store.py)
- [Feed safeguards](../edition/sources.py) and [source policies](sources.md)
- [Event scoring](../edition/ranking.py) and [provider limits](optional-ai.md)
- [Failure and recovery tests](../tests/test_store.py) and [browser checks](../tests/reader.cjs)
