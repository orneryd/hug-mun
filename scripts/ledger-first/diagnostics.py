"""Synthetic token path tests over the actual parser and embedded search."""

import json
import sys
from pathlib import Path

import query_trial as qt
from client import DB, query
from observations import extract
from run_store import observed

SAMPLES = [
    ("identifier", "I repaired RX99 yesterday.", "What happened to RX99?", "rx99"),
    ("year", "My renewal occurred in 2024.", "What was due in 2024?", "2024"),
    ("quantity", "My order was 7812 units.", "Where is 7812?", "7812"),
    ("name", "I moved to Phoenix.", "Where is Phoenix?", "phoenix"),
    ("calendar", "I arrived on March 17.", "What happened on March 17?", "17"),
    ("abbreviation", "I contacted A7.", "What happened with A7?", "a7"),
    ("compound", "I leased ZX-205.", "Where is ZX-205?", "205"),
    ("synonym", "I purchased an automobile.", "Where is my car?", "automobile"),
    ("question_word", "The Who played live.", "Where did The Who perform?", "who"),
    ("price", "I paid $59.75.", "What cost $59.75?", "59"),
]


def test(root):
    qt.init(root / "wordnet.zip")
    report = []
    with DB(root / "probe", root / "path.log") as db:
        db.schema()
        for i, (kind, text, question, target) in enumerate(SAMPLES, 1):
            doc = qt.nlp(text)
            rows = [observed("test", raw, text) for raw in extract(i, doc)]
            db.run(query("observe"), {"scope": "test", "rows": rows})
            variants = qt.variants(qt.nlp(question), qt.syn)
            report.append(
                {
                    "kind": kind,
                    "target": target,
                    "terms": [r["terms"] for r in rows],
                    "queries": variants,
                }
            )
        for i, r in enumerate(report, 1):

            def search(term, idx=i):
                return (
                    any(
                        row[0] == idx
                        for row in db.run(
                            query("timeline"),
                            {"scope": "test", "terms": term, "limit": 96},
                        )
                    )
                    if term
                    else False
                )

            r["direct"] = search(r["target"])
            r["hits"] = {k: search(q) for k, q in r["queries"].items()}
            assert r["direct"] or r["target"] not in " ".join(r["terms"]).split()
    return report


if __name__ == "__main__":
    results = test(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(results, indent=2) + "\n")
