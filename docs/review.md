# Daily Intelligence 2.1 review guide

I wanted a morning briefing that I could finish in five to ten minutes, with enough context to decide which original articles to read. The main challenge has been deciding when two articles describe the same event.

## A five-minute review

1. Look at [Today](today.png) and the [reader](reader.png). These screenshots use fictional examples. Try following a topic, saving a story and returning with Escape.
2. Trace one item from [RSS extraction](../edition/sources.py) through [event grouping](../edition/ranking.py) to [SQLite](../edition/store.py). The [architecture diagram](architecture.md) shows both refresh paths.
3. Compare the [stress test](../tests/evaluate.py) with the [results and scoring weights](methodology.md). Common publisher text previously overwhelmed differences between headlines. An independent sample is the next check.
4. Look at [the first merged PR](https://github.com/griffros/daily-news-dashboard/pull/1) and the changes on this branch. The project evolved from an earlier JSON dashboard. The test suite keeps examples separate from private reading data.

## Questions worth asking

- How would you sample real examples of paraphrases, conflicting reports and updates without biasing the evaluation toward the current algorithm?
- Which article fields would you retain for reproducibility while respecting publisher permissions?
- Which commits, tests or documentation would make this project easier to review or maintain?

## AI-assisted development

I defined the product goals, reviewed the app and directed iterations on branding, content and version control. OpenAI Codex helped implement the code, write tests, run checks, organize commits and draft documentation. The generated examples were also used during tuning, so the reported scores need independent validation. The runtime uses local ranking and publisher excerpts by default. No bundled source has permission enabled for external AI processing.

## Practical limits

No unattended cloud builds or paid integrations are required. Run the local checks from [Windows setup](windows.md). The 2.1 review build has its own cache. No license for redistribution has been chosen. The project remains private.

## Follow-up after a week of reading

Use **Useful** on stories worth keeping and **Show less** or **Report duplicate** for clear misses. Under **Source health**, compare useful and read counts for the current edition. Record one missed event and one weak selection each day. Counts are personal feedback, not an independent quality measure. Review the examples before changing weights again.
