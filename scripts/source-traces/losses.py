"""After scoring, separate absent citations from a failure of word matching."""

import itertools
import sys
from collections import Counter, defaultdict
from pathlib import Path

from identity_slots_dates import verify
from measure import save
from reader import load
from repeat import unpack
from role_match_score import records
from sequence_score import chronology


def audit(s, notes, out):
    verify(notes, out, "seal.csv", "source-traces/focused")
    buckets = defaultdict(Counter)
    pages = {}
    statuses = Counter()
    for name, cat, width, status, refs, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if width != 192:
            continue
        statuses[status] += 1
        if cat != "event_ordering":
            continue
        scope = name.rsplit("-", 1)[0]
        if name not in pages:
            pages = load(out / "pack" / (scope + ".json"))
        _, _, view = unpack(bank, pages[name]["Pair"])
        subset = (
            "unmapped"
            if status != "valid"
            else "complete"
            if refs <= view.keys()
            else "missing"
        )
        # Only a diagnostic. These larger views never influence real retrieval.
        expanded = {k: bank[k] for k in view}
        points = [chronology(groups, ref, v) for v in (view, expanded, bank)]
        for a, b in itertools.pairwise(points):
            assert a[0] <= b[0] and a[1] <= b[1]
        for bucket in ("all", subset):
            for tag, (ordered, possible) in zip(
                ("packed", "wholeTurns", "allCited"), points, strict=True
            ):
                buckets[bucket, tag].update(
                    questions=1,
                    targets=len(ref),
                    matches=possible,
                    ordered=ordered,
                    allMatched=int(possible == len(ref)),
                    allOrdered=int(ordered == len(ref)),
                )
    assert sum(statuses.values()) == 2000
    assert buckets["all", "packed"]["questions"] == 200
    assert buckets["all", "packed"]["ordered"] == 769
    save(
        out / "losses.csv",
        [{"mapped": b, "view": tag, **r} for (b, tag), r in sorted(buckets.items())],
    )
    save(
        out / "mapping.csv",
        [{"status": k, "questions": v} for k, v in sorted(statuses.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
