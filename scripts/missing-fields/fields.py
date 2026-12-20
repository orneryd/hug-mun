"""Blind cue retrieval. A mention is never a decision about a fact."""

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from discover import graph, save, sha
from identity_slots_dates import verify
from offer import MODES, offers, pack, select
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

ARMS = ("linked", *MODES)
WHEN = re.compile(
    r"\b(?:when|date[s]?|what time|which (?:day|week|month|year)|how (?:long|early|late)|before|after|earlier|later|since|chronological(?:ly)?|timeline|duration|order of|sequence|days?|weeks?|months?|years?|hours?|minutes?|deadline)\b",
    re.IGNORECASE,
)
AMOUNT = re.compile(
    r"\b(?:how (?:many|much|often|far)|amount|number|total|difference|average|sum|count|cost|price|budget|rate|spent|percent(?:age)?|quantity|times|more than|less than|distance)\b|[$€£%]",
    re.IGNORECASE,
)
DATE = re.compile(
    r"\b(?:19\d\d|20\d\d|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|yesterday|today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d{1,2}[:/.-]\d{1,2}|\d+\s*(?:am|pm|days?|weeks?|months?|years?|hours?|minutes?))\b",
    re.IGNORECASE,
)
NUMBER = re.compile(r"\d+")
CODE = re.compile(
    r"\b(?:[A-Z]+\d[A-Z0-9]*|\d+[A-Z][A-Z0-9]*)\b|\b(?:plate|characters?|symbols?|ends? in|starts? with|last two)\b",
    re.IGNORECASE,
)


def request(text):
    return frozenset(
        k
        for k, r in (("when", WHEN), ("amount", AMOUNT), ("identifier", CODE))
        if r.search(text)
    )


@lru_cache(maxsize=65536)
def cues(text):
    return frozenset(
        k
        for k, r in (("when", DATE), ("amount", NUMBER), ("identifier", CODE))
        if r.search(text)
    )


def study(out):
    return (
        "missing-fields/" + out.name
        if out.name in ("source", "guard")
        else "missing-fields"
    )


def expand(bank, links, old):
    # Read-only provenance, no temporal claim. Never label this as PRECEDES.
    shown = {}
    for k, j, _, _ in old:
        shown.setdefault(k, set()).add(j)
    result = {}
    for k, indices in shown.items():
        rows = list(links[k])
        connected = {(j, i) for j, i, *_ in rows}
        for b, span in enumerate(bank[k]):
            if b in indices:
                continue
            a = min(indices, key=lambda j: (abs(j - b), j))
            pair = (max(a, b), min(a, b))
            if pair not in connected:
                rows.append([*pair, "source", int(bool(span[4] or bank[k][a][4]))])
        result[k] = rows
    return result


def propose(bank, links, old, needed, want, idf, priority):
    shown = {(k, j): cues(bank[k][j][2][lo:hi]) for k, j, lo, hi in old}
    eligible = {}
    for k in priority:
        options = []
        for j, i, kind, marked in links[k]:
            if ((k, j) in shown) == ((k, i) in shown):
                continue
            a, b = (j, i) if (k, j) in shown else (i, j)
            if (needed - shown[k, a]) & cues(bank[k][b][2]):
                options.append((j, i, kind, marked))
        eligible[k] = options
    choices = offers(bank, eligible, old, want, idf, priority)

    def order(k):
        terms = set().union(*(keywords(bank[k][i][2]) for i in choices[k][:2]))
        return (
            -sum(idf.get(t, 1) for t in sorted(terms & want)),
            -priority[k],
            int(k[1:]),
        )

    return {k: choices[k] for k in sorted(choices, key=order)[:20]}


def run(s, notes, previous, links_dir, out):
    verify(notes, links_dir, "input-seal.csv", "assertion-links")
    verify(notes, previous, "seal.csv", "event-budget")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    files = []
    counts = []
    with graph(out) as execute:
        for scope, docs, questions, sims in inputs(s, notes):
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            before = load(previous / "pack" / (scope + ".json"))
            links = load(links_dir / "links" / (scope + ".json"))
            assert list(bank) == list(docs) == list(links)
            idx = {k: i for i, k in enumerate(docs)}
            with np.load(matrix(s, scope)) as data:
                a = data["a"]
            _, idf = vocab(bank)
            cases = {}
            for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
                name = f"{scope}-{i + 1}"
                q = item["question"]
                old = before[name]["linked"]
                methods = {m: old for m in ARMS}
                body, view = encode(bank, old)
                needed = request(q)
                want = keywords(q)
                priority = {k: round(float(sim[idx[k]]), 6) for k in view}
                edges = (
                    expand(bank, links, old)
                    if needed and out.name == "source"
                    else links
                )
                possible = (
                    propose(bank, edges, old, needed, want, idf, priority)
                    if needed
                    else {}
                )
                chosen, stats = select(
                    execute,
                    bank,
                    possible,
                    q,
                    a[len(docs) + i].tolist(),
                    lambda k, a=a, idx=idx: a[idx[k]].tolist(),
                )
                entry = {
                    "name": name,
                    "request": "+".join(sorted(needed)),
                    "offers": len(possible),
                    "baseline": len(body),
                    **{
                        k: stats[k]
                        for k in (
                            "groups",
                            "different_neighbor",
                            "different_shuffle",
                            *MODES,
                        )
                    },
                }
                for m in MODES:
                    applied = []
                    if chosen[m]:
                        methods[m], applied = pack(
                            bank, old, chosen[m], want, idf, priority, conserve=True
                        )
                    entry[m + "_used"] = len(applied)
                    entry[m + "_chars"] = (
                        len(encode(bank, methods[m])[0]) if applied else len(body)
                    )
                counts.append(entry)
                cases[name] = methods
            file = folder / (scope + ".json")
            file.write_text(json.dumps(cases, separators=(",", ":")))
            files.append(file)
            print(scope, flush=True)
    assert len(files) == 100 and len(counts) == 2000
    save(out / "paths.csv", counts)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
