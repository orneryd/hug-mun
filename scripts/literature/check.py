"""Diagnostic prompts selected after reading. This does not measure semantic accuracy."""

import csv
import sys
from pathlib import Path

from library import Library, by_work, embed, load, local

questions = [
    "Why should the truth of factual knowledge remain independent of time based memory decay?",
    "Can two coreferential mentions of one event have different realis labels?",
    "Does keeping an event log and projecting memory at decision time support deterministic replay?",
    "Hierarchical time summaries and timestamped relationships for retrieval over evolving knowledge",
    "How should an agent remember unchanged properties after a correction?",
    "Which agent database derives materialized current state and evidence from events, then hydrates projections?",
    "When does history labeling help Qwen3.5-9B recover the correct historical value?",
    "How do we find evidence from every part of a conversation for event ordering?",
    "What controls retrieval visibility, suppression and reveal in NornicDB?",
    "How can a source disagree about whether an event happened?",
]


def check(root, profile):
    db = Library(profile)
    expected = {r["uid"]: r for r in load(root)}
    actual = db.query(
        "MATCH (n:LiteraturePassage) RETURN n.uid AS uid, n.body AS body, n.page AS page, n.sha256 AS sha, size(n.embedding) AS dim"
    )
    assert len(actual) == len(expected) == len({r["uid"] for r in actual})
    for rec in actual:
        ref = expected[rec["uid"]]
        assert (rec["body"], rec["page"], rec["sha"], rec["dim"]) == (
            ref["body"],
            ref["page"],
            ref["sha256"],
            1024,
        )
    vectors = [embed([q])[0] for q in questions]
    exact = local(root, vectors, 100)
    remote = db.search(vectors, 5)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["query", "first", "page", "matched_ids_at_5", "matched_scores_at_5"]
    )
    for q, a, b in zip(questions, exact, remote, strict=True):
        assert len(b) == len({r["uid"] for r in b}) == 5
        scores = {r["uid"]: r["score"] for r in a}
        for r in b:
            assert r["body"] == expected[r["uid"]]["body"]
            assert abs(scores[r["uid"]] - (2 * r["score"] - 1)) < 1e-5
        matched = len({r["uid"] for r in a[:5]} & {r["uid"] for r in b})
        close = sum(
            abs(x["score"] - (2 * y["score"] - 1)) < 1e-5
            for x, y in zip(a[:5], b, strict=True)
        )
        writer.writerow([q, b[0]["version"], b[0]["page"], matched, close])
        assert close == 5
        assert len(by_work(b)) == len({x["title"] for x in b})


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
