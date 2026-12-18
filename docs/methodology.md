# How the edition is selected

Run `py -m unittest discover -s tests -p test_ranking.py` from the project root.

## Local evaluation

The labeled grouping test has nine synthetic articles covering seven expected events. Three paraphrases of one rate cut belong together. The other six include a forecast, a hike, and two companies launching similar products. All three duplicate pairs and all 33 distinct pairs were classified correctly. There were zero false merges and zero missed pairs on this small development fixture. All seven events had source text. The synthetic text tests attribution and grouping only. It does not establish factual support.

Separate cases keep different acquisition targets and reporting months apart, count ten wire copies as one origin, and suppress a repeat the following day. A 25 to 50 basis point correction is displayed once with both source wordings. Of six mixed-quality inputs, one acquisition deal qualified, two went to Explore (undated and headline-only), and three were excluded (shopping, stale and duplicate URL).

### Read-only historical replay

The August 30, 2026 local JSON brief contained ten selected articles. Replaying only those ten using their RSS descriptions, a common quality of 80, no history and the original creation timestamp yielded seven selected events with excerpts, no overflow and three age exclusions. Both stories mentioning the OpenAI and Hugging Face incident fell outside the freshness window. That result reflects age filtering. It does not demonstrate improved duplicate recognition. The full original candidate pool was unavailable. No private brief is included in the repository.

## Scoring and limits

| Input | Maximum | Proxy |
| --- | ---: | --- |
| Significance | 25 | Event verb, scale and potential public impact |
| Relevance | 20 | Topic weight and explicit follow |
| Credibility | 15 | Registry quality |
| Novelty | 15 | New event or 12 for a revision |
| Evidence | 10 | Excerpt availability, detail and primary-source label |
| Recency | 10 | Linear decay over 72 hours, 96 for Economy and 168 for Money |
| Corroboration | 5 | Additional estimated reporting origins |

At least 45 points, a publication timestamp and source text are needed for Today. Selection discounts repeated topics and publishers by four and five points respectively per earlier selection. Scores are ordering heuristics, never confidence levels. Show less deducts 30 points. Reporting a duplicate suppresses the matching identifier on subsequent ranking runs.

The local detector uses binary token cosine similarity, action synonyms, shared numbers, named words and forecast checks. Briefs use publisher excerpts verbatim. Every grouped source remains visible. Overlap and wire bylines approximate independence. Two outlets rewriting a press release can still inflate that estimate. Short headlines, ambiguous dates, disagreement and changing lead URLs remain difficult. A revised figure triggers an update only with a newer timestamp, matching publisher or URL and otherwise unchanged wording. This intentionally misses many prose revisions. There is no broad real-world accuracy estimate.
