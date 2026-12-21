"""Build location candidates for each receipt prefix. Load fixture key after sealing."""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save

from glossary import Register, normalize

DIRECTION = re.compile(
    r"\b(?P<goal>towards?|(?:headed|going|en route) to|bound for)|\b(?P<origin>from|out of)",
    re.IGNORECASE,
)


def role(text, at):
    before = text[:at].rstrip()
    match = next(
        (m for m in DIRECTION.finditer(before) if m.end() == len(before)), None
    )
    return match.lastgroup if match else "possible_site"


def sites(reg, texts, terms, typed):
    found = defaultdict(set)
    for term in terms:
        for key, spans in reg.positions.get(term, {}).items():
            if not typed or any(
                role(texts[key], a) == "possible_site" for a, _ in spans
            ):
                found[term].add(key)
    return found


def prepare(notes, graph, out):
    with (notes / "reports.csv").open() as f:
        records = list(csv.DictReader(f))
    premises = json.loads((graph / "projected/fiction.json").read_text())["rows"]
    gazetteer = json.loads((notes / "map.json").read_text())["places"]
    terms = {" ".join(normalize(k)): v for k, v in gazetteer.items()}
    assert len(terms) == len(gazetteer)
    views = []
    for stage in ("arrival", "final", "later31"):
        for i, r in enumerate(records):
            available = records[: i + 1] if stage == "arrival" else records
            texts = {row["id"]: row["text"] for row in available}
            mentions = [row for row in premises if row["Source"] in texts]
            for mode in ("recognized", "directory", "roles"):
                reg = Register(texts, mentions, terms if mode != "recognized" else ())
                mentions_here = []
                eligible = sites(reg, texts, terms, mode == "roles")
                for term, a, b in reg.find(r["text"]):
                    if term not in terms:
                        continue
                    mentions_here.append(
                        {
                            "term": term,
                            "place": terms[term],
                            "span": [a, b],
                            "role": role(r["text"], a),
                        }
                    )
                options = [
                    m
                    for m in mentions_here
                    if mode != "roles" or m["role"] == "possible_site"
                ]
                # Same spelling, alternate spelling and shared identifier are separate links.
                literal = {key for m in options for key in eligible[m["term"]]}
                linked = {
                    key
                    for m in options
                    for name, v in terms.items()
                    if m["place"] == v
                    for key in eligible[name]
                }
                assert literal <= linked <= texts.keys()
                code = {
                    k
                    for term, srcs in reg.positions.items()
                    if r["id"] in srcs and any(c.isdigit() for c in term)
                    for k in srcs
                    if k != r["id"]
                }
                views.append(
                    {
                        "id": r["id"],
                        "stage": stage,
                        "mode": mode,
                        "options": options,
                        "mentions": mentions_here,
                        "literal": sorted(literal),
                        "linked": sorted(linked),
                        "codes": sorted(code),
                        "decision": None,
                    }
                )
    (out / "locations.json").write_text(json.dumps(views, sort_keys=True))


def evaluate(notes, out):
    views = json.loads((out / "locations.json").read_text())
    with (notes / "routes-key.csv").open() as f:
        labels = {r["id"]: r for r in csv.DictReader(f)}
    totals = defaultdict(Counter)
    for row in views:
        src = row["id"]
        ref = labels[src]
        places = {x["place"] for x in row["options"]}
        assert row["decision"] is None
        # Count directed links only to earlier reports to avoid duplicate pairs.
        earlier = lambda name, row=row, src=src: {
            a for a in row[name] if a < src and labels[a]["origin"] == a
        }
        same = earlier("literal")
        linked = earlier("linked")
        tags = earlier("codes")
        group = totals[row["stage"], row["mode"]]
        if ref["origin"] != src:
            group.update(relays=1)
            continue
        other = lambda keys, ref=ref: sum(
            labels[k]["entity"] != ref["entity"] for k in keys
        )
        group.update(
            n=1,
            exact=int(places == {ref["place"]}),
            wrong_single=int(len(places) == 1 and ref["place"] not in places),
            empty=int(not places),
            ambiguous=int(len(places) > 1),
            included=int(ref["place"] in places),
            literal_pairs=len(same),
            location_pairs=len(linked),
            different_entity=other(linked),
            different_location=sum(labels[k]["place"] != ref["place"] for k in linked),
            code_pairs=len(tags),
            different_entity_code=other(tags),
        )
    assert len(views) == 180 and all(
        v["n"] == 18 and v["relays"] == 2 for v in totals.values()
    )
    save(
        out / "locations.csv",
        [dict(stage=a, mode=b, **c) for (a, b), c in totals.items()],
    )


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement"
    graph, out = map(Path, sys.argv[1:])
    prepare(base, graph, out)
    evaluate(base, out)
