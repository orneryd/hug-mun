"""Reconstruct draft assertions and query NornicDB for ordered, source-linked views."""

import json
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import digest, load
from timeline_axes import STUDY as AXES
from timeline_axes import keywords
from timeline_axes_graph import select

STUDY = "temporal-line-evidence"
ARMS = ("draft", "context", "split", "both")
LIMIT = 16000


def materials(notes, base, lab):
    previous = notes / AXES
    for r in csv_rows(previous / "seal.csv"):
        if r["file"] in ("inputs.csv", "cases.json"):
            assert sha(lab / r["file"]) == r["sha256"]
        if r["file"] == "reader.csv":
            assert sha(previous / r["file"]) == r["sha256"]
    model = {r["name"]: r["letters"] for r in csv_rows(previous / "reader.csv")}
    saved = {(r["name"], r["mode"]): r for r in csv_rows(previous / "orders.csv")}
    docs = []
    scope = None
    for name, x in load(lab / "cases.json").items():
        folder = name.rsplit("-", 1)[0]
        if folder != scope:
            bank = load(base / "graph" / (folder + ".json"))[1]
            scope = folder
        picks, status = select(x, model.pop(name, ""))
        marker = saved[name, "qwen"]
        assert status == marker["status"] and int(marker["assigned"]) == sum(
            p is not None for p in picks
        )
        for i, (line, p) in enumerate(zip(x["lines"], picks, strict=True)):
            record = {
                "name": name,
                "slot": i,
                "line": line,
                "turn": -1,
                "offset": 0,
                "source": "",
                "eligible": False,
            }
            if p:
                t, j, _ = p
                a, b, text, role, blocked, _ = bank[str(t)][j]
                assert b - a == len(text)
                record.update(
                    turn=t, offset=a, source=text, eligible=not blocked and role == "O"
                )
            docs.append(record)
    assert not model
    for r in csv_rows(notes / "temporal-agreement/reports.csv"):
        docs.append(
            {
                "name": r["id"],
                "slot": 0,
                "line": r["text"],
                "turn": -1,
                "offset": 0,
                "source": "",
                "eligible": False,
            }
        )
    (lab / "records.json").write_text(json.dumps(docs))
    (lab / "texts.json").write_text(
        json.dumps(list(dict.fromkeys(r[k] for r in docs for k in ("line", "source"))))
    )


def parts(text, cuts):
    if not text:
        return [(0, 0)]
    assert cuts[0] == 0 and cuts[-1] == len(text)
    out = list(pairwise(cuts))
    assert all(a < b for a, b in out) and "".join(text[a:b] for a, b in out) == text
    return out


def phrase(line, src, options):
    best = []
    for a, b, role in options:
        quote = src[a:b]
        if not (0 <= a < b <= len(src)) or quote.casefold() in line.casefold():
            continue
        words = keywords(quote)
        common = words & keywords(line)
        if not common or not words - keywords(line):
            continue
        best.append(
            (-len(common), -int(role.startswith("nsubj")), len(words - common), a, b)
        )
    return min(best)[-2:] if best else (0, 0)


def graph(db, docs, syntax):
    lines = []
    children = []
    refs = []
    for i, r in enumerate(docs):
        text, src = r["line"], r["source"]
        lines.append({"id": i, "turn": r["turn"], "body": text})
        for a, b in parts(text, syntax[text][0]):
            children.append({"id": i, "lo": a, "hi": b, "body": text[a:b]})
        if r["eligible"]:
            a, b = phrase(text, src, syntax[src][1])
            if b:
                refs.append(
                    {
                        "id": i,
                        "lo": a + r["offset"],
                        "hi": b + r["offset"],
                        "body": src[a:b],
                    }
                )
    db.run("CREATE CONSTRAINT draft_unique FOR (d:Draft) REQUIRE d.id IS NODE KEY")
    write_batches(
        db,
        "UNWIND $batch AS x CREATE (:Draft {id:x.id,turn:x.turn,body:x.body})",
        lines,
    )
    for label, rel, rows in (
        ("Clause", "HAS_CLAUSE", children),
        ("Phrase", "POSSIBLE_CONTEXT", refs),
    ):
        if not rows:
            continue
        write_batches(
            db,
            f"""UNWIND $batch AS x MATCH (d:Draft {{id:x.id}})
        CREATE (d)-[:{rel}]->(:{label} {{lo:x.lo,hi:x.hi,body:x.body}})""",
            rows,
        )

    def read(rel):
        return db.run(f"""MATCH (d:Draft)-[:{rel}]->(p)
            RETURN d.id AS serial,p.lo AS startAt,p.hi AS endAt,p.body AS body ORDER BY serial,startAt""")

    got = read("HAS_CLAUSE")
    mentions = read("POSSIBLE_CONTEXT")
    assert got == [list(x.values()) for x in children] and mentions == [
        list(x.values()) for x in refs
    ]
    return got, mentions


def render(texts, hint):
    return [
        (f"Possible topic from source “{hint}” — " if hint else "") + x.strip()
        for x in texts
    ]


def project(base, lab):
    docs = load(lab / "records.json")
    syntax = dict(zip(load(lab / "texts.json"), load(lab / "syntax.json"), strict=True))
    with DB(base / "probe", lab / "line-db.log") as db:
        got, mentions = graph(db, docs, syntax)
    chunks = defaultdict(list)
    for i, a, b, text in got:
        chunks[i].append((a, b, text))
    quote = {i: (a, b, t) for i, a, b, t in mentions}
    packets = {}
    fragments = {}
    decisions = []
    with (lab / "lines.jsonl").open("w") as port:
        for i, r in enumerate(docs):
            name = r["name"]
            content = [v for _, _, v in chunks[i]]
            assert "".join(content) == r["line"]
            a, b, hint = quote.get(i, (0, 0, ""))
            anchor = a - r["offset"] if hint else 0
            assert r["source"][anchor : anchor + len(hint)] == hint
            print(
                json.dumps(
                    [
                        [len(r["line"]), [[lo, hi] for lo, hi, _ in chunks[i]]],
                        [len(r["source"]), [anchor, len(hint)]],
                    ]
                ),
                file=port,
            )
            if name.startswith("r"):
                fragments[name] = content
                continue
            views = packets.setdefault(name, {key: [] for key in ARMS})
            for mode, out in views.items():
                out.extend(
                    render(
                        content if mode in ("split", "both") else [r["line"]],
                        hint if mode in ("context", "both") else "",
                    )
                )
            decisions.append(
                {
                    "name": name,
                    "slot": r["slot"],
                    "parts": len(content),
                    "candidate": int(r["turn"] != -1),
                    "eligible": int(r["eligible"]),
                    "quote": int(bool(hint)),
                    "fingerprint": digest([name, r["turn"], a, b, hint, content]),
                }
            )
    assert len(fragments) == 20 and len(packets) == 234
    sizes = []
    for name, views in packets.items():
        for mode, v in views.items():
            size = len("\n".join(v))
            assert size <= LIMIT
            sizes.append(
                {
                    "name": name,
                    "mode": mode,
                    "lines": len(v),
                    "chars": size,
                    "sha256": digest(v),
                }
            )
    save(lab / "sizes.csv", sizes)
    save(lab / "decisions.csv", decisions)
    (lab / "views.json").write_text(json.dumps(packets))
    (lab / "fragments.json").write_text(json.dumps(fragments))
    saved = [
        "records.json",
        "syntax.json",
        "lines.jsonl",
        "fragments.json",
        "views.json",
        "sizes.csv",
        "decisions.csv",
    ]
    save(lab / "seal.csv", [{"file": k, "sha256": sha(lab / k)} for k in saved])


if __name__ == "__main__":
    {"materials": materials, "project": project}[sys.argv[1]](*map(Path, sys.argv[2:]))
