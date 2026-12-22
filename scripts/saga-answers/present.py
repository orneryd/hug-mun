"""Materialize all displayed evidence. Only provenance and navigation use IDs."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from chunks import words
from handoff import load, pack, resolve


def show(row, lo, hi, observed):
    text = row["original"]

    def literal(pair):
        return text[slice(*pair)] if pair and lo <= pair[0] < pair[1] <= hi else None

    actions = []
    for _, _, a, b, lemma, actor, obj, flags in row["proposed_actions"]:
        if lo <= a < b <= hi:
            actions.append([a, b, literal(actor), text[a:b], literal(obj), flags])
    quantities = []
    for a, b, unit, *_ in observed:
        if lo <= a < b <= hi:
            quantities.append([a, b, text[a:b], unit])
    hints = []
    for u in row["checked_units"]:
        a, b = u["span"]
        if lo <= a < b <= hi:
            hints.append([a, b, u["reason"], text[a:b]])
    return {
        "id": row["id"],
        "role": row["speaker"],
        "recorded": row["recorded"],
        "occurrence_time": None,
        "span": [lo, hi],
        "length": len(text),
        "quote": text[lo:hi],
        "action_candidates": actions,
        "observations": quantities,
        "parser_checks": hints,
    }


def standalone(bundle):
    # This validator receives only the serialized query result.
    rows = {r["id"]: r for r in bundle["sources"]}
    assert len(rows) == len(bundle["sources"])
    for r in rows.values():
        start, end = r["span"]
        assert 0 <= start <= end <= r["length"] and len(r["quote"]) == end - start
        for a, b, s, v, o, _ in r["action_candidates"]:
            assert start <= a < b <= end and r["quote"][a - start : b - start] == v
            assert all(term is None or term in r["quote"] for term in (s, o))
        for a, b, literal, _ in r["observations"]:
            assert (
                start <= a < b <= end and r["quote"][a - start : b - start] == literal
            )
        for a, b, _, text in r["parser_checks"]:
            assert start <= a < b <= end and r["quote"][a - start : b - start] == text
    for a, relation, b in bundle["links"]:
        assert a in rows and b in rows and relation
    return {k: v["span"] for k, v in rows.items()}


def response(sample, fetch, values):
    selection = {r["id"]: r for r in sample["passages"]}
    edges = {(u, "reply", a) for u, a in sample["reply_pairs"] if a}
    terms = words(sample["question"])
    for k, r in selection.items():
        for role, form, left, right in r["mention_links"]:
            if terms & words(form):
                if left:
                    edges.add((left, f"next_mention {role} {form}", k))
                if right:
                    edges.add((k, f"next_mention {role} {form}", right))
    queue = list(selection) + [k for a, _, b in sorted(edges) for k in (a, b)]
    rows = {}
    reviewed = set()
    for k in queue:
        if k in rows:
            continue
        row = fetch(k)
        rows[k] = row
        for other in row["review_with"]:
            a, b = sorted([k, other])
            edges.add((a, "check_accounts", b))
            reviewed.update((a, b))
            queue.append(other)
    sources = []
    for k, row in rows.items():
        a, b = 0, len(row["original"])
        if k in selection and k not in reviewed and row["speaker"] == "assistant":
            a, b = selection[k]["span"]
        sources.append(show(row, a, b, values[k]))
    return {
        "scope": sample["scope"],
        "question": sample["question"],
        "status": "evidence_only",
        "gap": sample["event_gap"],
        "completeness": "unknown",
        "occurrence": "unverified",
        "check_accounts": "review candidates only",
        "order": "mention order only",
        "time_basis": "recorded is message time. Dates in quotes have unverified roles.",
        "columns": {
            "action_candidates": ["start", "end", "actor", "verb", "object", "cues"],
            "observations": ["start", "end", "literal", "candidate_unit"],
            "parser_checks": ["start", "end", "reason", "quote"],
        },
        "sources": sources,
        "links": sorted(edges),
    }


def run(s, out, mode):
    directory = out / (mode + "-responses")
    directory.mkdir(exist_ok=True)
    stats = Counter()
    for item in map(
        json.loads, (s / "field-observations-v1/final/fields.jsonl").open()
    ):
        scope = item["scope"]
        index = load(out / "handoff" / (scope + ".json"))["records"]
        values = defaultdict(list)
        for k, *v in item["values"]:
            values[k].append(v)
        with (
            (out / "handoff" / (scope + ".rows")).open("rb") as f,
            (directory / (scope + ".jsonl")).open("wb") as dest,
        ):
            for q in map(json.loads, (out / mode / (scope + ".preview")).open()):
                data = response(q, lambda k, index=index: resolve(f, index, k), values)
                raw = pack(data)
                standalone(json.loads(raw))
                dest.write(raw)
                stats.update(
                    questions=1,
                    bytes=len(raw),
                    sources=len(data["sources"]),
                    links=len(data["links"]),
                    reviews=sum(r == "check_accounts" for _, r, _ in data["links"]),
                )
    assert stats["questions"] == 2000
    print(stats)
    for view in load(out / mode / "fiction.json"):
        name = "fiction-{stage}-{source}.json".format(**view)
        docs = load(out / "handoff" / name)["records"]
        shown = [docs[k] for k in view["follow"]]
        # Fictional statements retain receipt and original uncertainty, including '?'.
        assert all(r["original"] and r["identity"] == "unresolved" for r in shown)
        (directory / name).write_bytes(
            pack(
                {"request": view["source"], "sources": shown, "identity": "unresolved"}
            )
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]), sys.argv[3])
