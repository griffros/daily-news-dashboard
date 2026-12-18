# Coverage and access

The reader is for private, noncommercial use. It downloads public RSS, keeps the original title, outlet, link and plain text description when available, and discards article bodies, enclosures and markup. Keep the local database and feed cache private. Do not republish stories or include live news in portfolio assets.

## Windows probes on 18 December 2026

These were separate network probes with the application reader agent and normal TLS checks. Counts are before ranking. They can change on each request.

| Feed and publisher policy | Items | Descriptions | Latest UTC date | Use |
| --- | ---: | ---: | --- | --- |
| [Ars Technica](https://arstechnica.com/uncategorized/2009/01/rss-feeds/) | 20 | 20 | Dec 18 | Technology reporting |
| [MIT News](https://news.mit.edu/terms-of-use) | 50 | 50 | Dec 17 | Institutional research announcements |
| [BIS](https://www.bis.org/rss) | 20 | 18 | Dec 18 | Economic research, including working papers |
| [Federal Reserve](https://www.federalreserve.gov/feeds/feeds.htm) | 20 | 0 | Dec 17 | Titles and links only |
| [CFPB](https://www.consumerfinance.gov/about-us/newsroom/) | 25 | 21 | Dec 10 | Consumer announcements, quiet during the test week |
| [BleepingComputer](https://www.bleepingcomputer.com/terms-of-use/) | 15 | 15 | Dec 18 | Security reporting for personal use |
| [TechCrunch](https://techcrunch.com/rss-terms-of-use/) | 20 | 20 | Dec 18 | Feed descriptions with attribution and original links |

TechCrunch requires attribution and a link to the original, with no ads or rewrites. MIT News is the university newsroom, separate from MIT Technology Review. Research announcements describe institutional claims. Evidence links may lead to publisher access restrictions. The reader does not try to bypass them.

[Optional GDELT discovery](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/) failed its network probe and remains disabled. Its sample query limits results to Reuters inflation coverage. Unknown domains are rejected. BLS, SEC and CISA returned HTTP 403 for robots checks. NIST's security feed was empty. ECB certificate validation failed. FTC and World Bank feeds returned 404. Guardian terms require further review. No other V1 feed or paid news access is assumed verified.

## Changing coverage

Edit `edition/registry.json` before rebuilding. Use one feed per host and a unique short alphanumeric ID. Set the expected article domain, default topic, topic strengths, credibility weight from 0 to 100, attribution name, evidence kind, endpoint, policy URL and enabled state. See `registry()` for defaults. Every enabled feed uses RSS with public access and a 900-second minimum polling interval. The only supported uses are `excerpt` and `metadata`. Set `enabled` to false for unreviewed sources. None permits external AI processing in this configuration. No full-page extraction or article scraping is enabled.

Review publisher policies before adding a source. Validate feed responses locally and require both a working endpoint and appropriate permissions. The collector checks robots directives, pins HTTPS feed connections to validated public addresses, rejects redirects to other hosts, caps response size and uses conditional requests when supported. A cache hit keeps the original retrieval time. See source health for the most recent successful check. External article links open in the system browser, which controls subsequent navigation.
