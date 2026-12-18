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

At least 45 points, a publication timestamp and source text are needed for Today. Selection discounts repeated topics and publishers by four and five points respectively per earlier selection. Each earlier topic repeat beyond the first costs another six points. Scores are ordering heuristics, never confidence levels. Show less deducts 30 points. Reporting a duplicate suppresses the matching identifier on subsequent ranking runs.

The local detector uses binary token cosine similarity, action synonyms, shared numbers, named words and forecast checks. Briefs use publisher excerpts verbatim. Every grouped source remains visible. Overlap and wire bylines approximate independence. Two outlets rewriting a press release can still inflate that estimate. Short headlines, ambiguous dates, disagreement and changing lead URLs remain difficult. A revised figure triggers an update only with a newer timestamp, matching publisher or URL and otherwise unchanged wording. This intentionally misses many prose revisions. There is no broad real-world accuracy estimate.

## 2.1 stress test

Run `python -m unittest discover -s tests` at the repository root. For the scorecard alone run `python -c "import runpy; runpy.run_path('tests/evaluate.py', run_name='__main__')"`.

The generator pairs two phrasings of three events for each of 20 fictional organizations. All 120 items carry the same footer. Each pair within a predicted cluster counts as a duplicate prediction. There are 60 true duplicate pairs and 7,080 unrelated pairs.

| Version | Groups | False pairs | Missed pairs | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Main at 4937985 | 3 | 2,280 | 0 | 2.6% | 100% | 5.0% |
| Review build | 60 | 0 | 0 | 100% | 100% | 100% |

Moving subject checks ahead of the excerpt shortcut fixed this constructed failure. The original build also grouped all 60 events correctly without the footer. This is a regression fixture used during tuning. It cannot estimate real-world precision. Independent human labels on a later sample are still needed.

A separate December 18 live collection returned 170 items from seven feeds. Replaying those items through the new rules produced eight attributed selections across five outlets, 57 Explore entries and 105 exclusions or consolidations. There were no qualifying Money selections. One incorrect Money assignment in the original sample was triggered by the word “savings” in an AI lawsuit headline. The classifier now uses more specific phrases.
