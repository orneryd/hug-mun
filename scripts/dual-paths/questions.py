"""Verify frozen question-only interpretations, then export retrieval inputs."""
import datetime
import json
import runpy
import sys
from pathlib import Path

from freeze import roles, study

baseline = runpy.run_path(str(Path(__file__).resolve().parents[1] / "blind-stories/questions.py"))


def prepare(writer, replay, data, plans):
    baseline["prepare"](writer, replay, data, ("01", "02"))
    for n in ("01", "02", "05"):
        base = data / ("100K-" + n)
        if n == "05":
            texts = [json.loads((study / "blind-stories/05.questions").read_text())[5]]
        else:
            texts = json.loads(base.with_suffix(".questions").read_text())
        if plans is None:
            (data / (n + ".txt")).write_text("".join(f"{i+1} {q}\n" for i, q in enumerate(texts)))
            continue
        routes = json.loads((plans / (n + ".json")).read_text())
        if n != "05":
            extra = json.loads((writer / (n + ".dated")).read_text())
            refs = json.loads((writer / (n + ".refs")).read_text())
            keys = {row[1] for row in json.loads((replay / ("100K-" + n + ".json")).read_text())["turns"]}
            assert len(extra) == len(refs) == 4
            for i, r in enumerate(refs):
                ids = r["ids"]
                assert ids and len(ids)==len(set(ids)) and set(ids) <= keys and r["why"]
                assert (len({(int(k[1:])+1)//2 for k in ids}) == 1) == (i < 2)
            texts.extend(extra)
            routes.extend(json.loads((plans / (n + ".days")).read_text()))
        compiled = []
        for i, (q, row) in enumerate(zip(texts, routes, strict=True)):
            assert row["id"] == i+1 and set(row) == {"id", "parts", "intents", "days"}
            assert 1 <= len(row["parts"]) <= 3 and all(isinstance(k, str) and k.strip() for k in row["parts"])
            assert set(row["intents"]) <= set(roles)
            for day in row["days"]:
                assert datetime.date.fromisoformat("2000-" + day).isoformat()[5:] == day
            compiled.append(dict(question=q, **row))
        base.with_suffix(".dials").write_text(json.dumps(compiled) + "\n")
        vectors = list(dict.fromkeys(texts + [k for r in compiled for k in r["parts"]]))
        base.with_suffix(".questions").write_text(json.dumps(vectors) + "\n")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:4]), Path(sys.argv[4]) if len(sys.argv) == 5 else None)
