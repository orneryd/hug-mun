"""Offer activity-bound observations for reading. Never publish a value."""

import json
import re
import sys
from pathlib import Path

import numpy as np
from discover import graph, save, sha
from fields import expand, request
from identity_slots_dates import verify
from offer import MODES, offers, pack, select
from packet import bank_for, checks
from prewrite import encode
from reader import load
from source_inventory import vocab
from span_read import inputs
from timeline_axes import keywords
from window_pack import matrix

from measured_spans import tokenize, topics

ARMS = ("linked", "source", "Flat", "Neighbor", "Shuffle", "Unprotected", "Pair")
RULES = {
    "money": r"\b(?:paid|pay|budget|costs?|prices?|money|spend|spent|saving[s]?|investment|expenses?|dollars?)\b|[$€£]",
    "ratio": r"\b(?:percent(?:age)?|score|progress|accuracy|proportion|rate)\b|%",
    "bytes": r"\b(?:size|storage|memory|space|bytes?|mb|gb|kb)\b",
    "duration": r"\b(?:lasted|how long|duration|weeks?|hours?|minutes?|months?|years?|days?|seconds?)\b",
    "identifier": r"\b(?:plate|identifier|serial|model|version|tag|code|characters?)\b",
}
ROLES = {k: re.compile(v, re.IGNORECASE) for k, v in RULES.items()}


def family(unit):
    dim = unit.partition("@")[0]
    if dim in {"USD", "dollar", "EUR", "GBP"}:
        return "money"
    if dim in {"s", "week", "year", "month"}:
        return "duration"
    if dim in {"calendar", "clock"}:
        return "when"
    return dim


def roles(q):
    result = {k for k, r in ROLES.items() if r.search(q)}
    broad = request(q)
    if "when" in broad:
        result.add("when")
    if "amount" in broad:
        result.add("amount")
    return result


def annotate(bank, observations, k, j):
    row = bank[k][j]
    return [
        {
            "Start": a,
            "End": b,
            "Raw": row[2][a:b],
            "Unit": unit,
            "Value": value,
            "Activity": terms,
            "Qualified": bool(row[4]),
        }
        for a, b, unit, value, terms in observations[k][j]
    ]


def protect(observations, old):
    return {
        (k, j)
        for k, j, x, y in old
        if any(a < y and x < b for a, b, *_ in observations[k][j])
    }


def candidates(bank, links, observations, old, q, idf, priority, identifier=False):
    edges = expand(bank, links, old)
    focus = topics(q)
    needed = {"identifier"} if identifier else roles(q)
    shown = {(k, j): bank[k][j][2][x:y] for k, j, x, y in old}
    supplied = {
        (k, unit, value)
        for k, j, x, y in old
        for a, b, unit, value, _ in observations[k][j]
        if x <= a and b <= y
    }
    given = (
        {(unit, value) for _, _, unit, value, _ in tokenize(q)}
        if not identifier
        else set()
    )
    selected = {}
    weights = {}

    def weight(words):
        return sum(idf.get(w, 1) for w in sorted(words & focus))

    for k, options in edges.items():
        best = None
        for j, i, kind, flag in options:
            if ((k, j) in shown) == ((k, i) in shown):
                continue
            a, b = (j, i) if (k, j) in shown else (i, j)
            if not observations[k][b]:
                continue
            left, right = bank[k][a][2], bank[k][b][2]
            if (
                max(len(left), len(right)) > 480
                or not keywords(left)
                or not keywords(right)
            ):
                continue
            anchor = weight(topics(shown[k, a]))
            for _, _, unit, value, terms in observations[k][b]:
                if (k, unit, value) in supplied or (unit, value) in given:
                    continue
                role = family(unit)
                if identifier and role != "identifier":
                    continue
                local = weight(set(terms))
                exact = role in needed
                broad = "amount" in needed and role not in ("identifier", "when")
                if not (local or exact or (broad and anchor)):
                    continue
                score = (2 * local + anchor + 4 * exact + broad) / (
                    1 + len(right) / 480
                )
                key = (score, -abs(b - a), -b, -a)
                if best is None or key > best[0]:
                    best = (key, [j, i, kind, flag])
        selected[k] = [] if best is None else [best[1]]
        if best:
            weights[k] = best[0][0]
    choices = offers(bank, selected, old, keywords(q), idf, priority)
    return {
        k: choices[k]
        for k in sorted(choices, key=lambda k: (-weights[k], -priority[k], int(k[1:])))[
            :20
        ]
    }


def run(s, notes, prior, last, out, *, session=graph, observe=None):
    verify(notes, out, "inventory.csv", "measure-paths")
    verify(notes, prior, "input-seal.csv", "assertion-links")
    verify(notes, last, "seal.csv", "missing-fields/source")
    graphs, _ = checks(notes)
    folder = out / "pack"
    folder.mkdir()
    files = []
    counts = []
    with session(out / "graph") as execute:
        for scope, docs, questions, sims in inputs(s, notes):
            path = scope + ".json"
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            before = load(last / "pack" / path)
            links = load(prior / "links" / path)
            obs = load(out / "observations" / path)
            assert list(bank) == list(docs) == list(links) == list(obs)
            idx = {k: i for i, k in enumerate(docs)}
            with np.load(matrix(s, scope)) as data:
                vec = data["a"]
            _, idf = vocab(bank)
            cases = {}
            for i, (item, sim) in enumerate(zip(questions, sims, strict=True)):
                name = f"{scope}-{i + 1}"
                q = item["question"]
                old = before[name]["linked"]
                methods = {"linked": old, "source": before[name]["Pair"]}
                body, view = encode(bank, old)
                priority = {k: round(float(sim[idx[k]]), 6) for k in view}
                options = candidates(bank, links, obs, old, q, idf, priority)
                chosen, stats = select(
                    execute,
                    bank,
                    options,
                    q,
                    vec[len(docs) + i].tolist(),
                    lambda k, vec=vec, idx=idx: vec[idx[k]].tolist(),
                    evidence=lambda k, j, bank=bank, obs=obs: annotate(bank, obs, k, j),
                )
                if observe is not None:
                    observe(name, chosen)
                keep = protect(obs, old)
                entry = {
                    "name": name,
                    "explicit": int(bool(roles(q))),
                    "offers": len(options),
                    "protected": len(keep),
                    **{
                        k: stats[k]
                        for k in (
                            "groups",
                            "annotations",
                            "different_neighbor",
                            "different_shuffle",
                            *MODES,
                        )
                    },
                }
                for m in ARMS[2:]:
                    pairs = chosen["Pair" if m == "Unprotected" else m]
                    methods[m], applied = (
                        pack(
                            bank,
                            old,
                            pairs,
                            keywords(q),
                            idf,
                            priority,
                            conserve=True,
                            retain=() if m == "Unprotected" else keep,
                        )
                        if pairs
                        else (old, [])
                    )
                    entry[m + "_used"] = len(applied)
                    entry[m + "_chars"] = (
                        len(encode(bank, methods[m])[0]) if applied else len(body)
                    )
                counts.append(entry)
                cases[name] = methods
            file = folder / path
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
