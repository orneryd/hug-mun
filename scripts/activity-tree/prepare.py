"""Export unlabelled questions and fixed query plans. Keep the grading files separate."""
import datetime
import json
import runpy
import sys
from pathlib import Path

from freeze import roles, study

baseline = runpy.run_path(str(Path(__file__).resolve().parents[1] / "blind-stories/questions.py"))


def prepare(writer, grade, out, plans):
    sources = [(("01", "02"), study / "dual-paths")]
    fresh = ("08","13")
    if (writer/"07.questions").exists() or (writer/"06.questions").exists():
        fresh = ("07","17")
        sources.append((("08","13"), study/"activity-tree"))
    if (writer/"06.questions").exists():
        sources.append((fresh, study/"multi-parent"))
        fresh = ("06","09")
    sources.append((fresh,writer))
    fixed = {n: src for pair, src in sources for n in pair if pair != fresh}
    for pair, src in sources:
        baseline["prepare"](src, grade, out, pair)
    for n in (*fresh, "fiction", *fixed):
        base = out / (n if n == "fiction" else "100K-"+n)
        if n == "fiction":
            texts = json.loads((writer/"fiction.questions").read_text())
            labels = json.loads((writer/"fiction.gold").read_text())
            assert len(texts) == len(labels) == 8
            for r in labels:
                assert r["why"] and r["final"]
                for phase, top in [("early", 13), ("final", 20)]:
                    ids = r[phase]
                    assert len(set(ids)) == len(ids) and set(ids) <= {f"r{i:02}" for i in range(1, top+1)}
        else:
            texts = json.loads(base.with_suffix(".questions").read_text())
        if plans is None:
            if n not in fixed:
                (out / (n+".txt")).write_text("".join(f"{i+1} {q}\n" for i,q in enumerate(texts)))
            continue
        routes = json.loads((fixed.get(n, plans)/(n+".json")).read_text())
        queries = []
        for i,(text, row) in enumerate(zip(texts, routes, strict=True)):
            assert row["id"] == i+1 and set(row) == {"id","parts","intents","days"}
            assert 1 <= len(row["parts"]) <= 3 and all(k.strip() for k in row["parts"])
            assert set(row["intents"]) <= set(roles)
            for day in row["days"]:
                assert datetime.date.fromisoformat("2000-"+day).isoformat()[5:] == day
            queries.append(dict(question=text, **row))
        base.with_suffix(".dials").write_text(json.dumps(queries)+"\n")
        vectors = list(dict.fromkeys(texts + [p for q in queries for p in q["parts"]]))
        base.with_suffix(".questions").write_text(json.dumps(vectors)+"\n")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:4]), Path(sys.argv[4]) if len(sys.argv) == 5 else None)
