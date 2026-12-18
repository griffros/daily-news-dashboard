"""Deterministic stress test. Labels follow the event templates, never the ranker."""
from datetime import datetime, timezone
from itertools import combinations
from edition.ranking import rank

NOW = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
NAMES = "Aster Birch Cedar Dune Ember Flint Grove Hazel Iris Jade Kite Laurel Maple Nova Oak Pine Quartz Reed Sage Tide".split()


def sample():
    items = []
    for name in NAMES:
        for first, second in [
            ("launches mobile banking app", "unveils mobile banking app"),
            ("patches mobile banking app", "fixes mobile banking app"),
            ("raises annual savings rates", "increases annual savings rates"),
        ]:
            for verb in (first, second):
                i = len(items)
                items.append(dict(id=str(i), title=f"{name} {verb}", source=f"Outlet {i%2}",
                    url=f"https://example.org/{i}", text=f"{name} published a statement on the change. Read our full report for complete coverage and detailed analysis of recent developments across the financial services industry.",
                    published=NOW.isoformat(), topic="Money", kind="Reporting", quality=85,
                    updated="", fetched="", ai=False))
    return items


def evaluate():
    items = sample()
    selected, overflow = rank(items, [], {}, NOW)
    groups = selected + overflow
    predicted = {tuple(sorted(pair)) for group in groups for pair in
                 combinations([int(a["id"]) for a in group["evidence"]], 2)}
    truth = {(i, i+1) for i in range(0, len(items), 2)}
    hits = len(predicted & truth)
    p, r = hits / max(1,len(predicted)), hits / len(truth)
    return dict(articles=len(items), events=len(groups), false_merges=len(predicted-truth),
                missed=len(truth-predicted), precision=round(p,3), recall=round(r,3),
                f1=round(2*p*r/(p+r),3) if hits else 0)


if __name__ == "__main__":
    print(evaluate())
