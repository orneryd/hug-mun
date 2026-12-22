"""Source-local review hints. Never copy normalized offsets to original messages."""

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from conservative import assess
from dialogue_pack import chats
from examples import NOTES
from exchange_gate import load
from grammar_vote import events
from index_events import REFERENCE
from local_score import parts
from measure import save
from read_review import snapshot
from reports import table
from units import clean


def locate(text):
    start = 0
    for piece in parts(text):
        a = text.index(piece, start)
        start = a + len(piece)
        yield a, start, clean(piece)


def offsets(original, a, b):
    # Rebuild the normalized unit from non-space runs and remember each position.
    mapping = []
    for word in re.finditer(r"\S+", original[a:b]):
        if mapping:
            mapping.append(a + word.start() - 1)
        mapping.extend(range(a + word.start(), a + word.end()))
    assert len(mapping) == len(clean(original[a:b]))

    def address(pair):
        i, j = pair
        assert 0 <= i < j <= len(mapping)
        x, y = mapping[i], mapping[j - 1] + 1
        assert clean(original[x:y]) == clean(clean(original[a:b])[i:j])
        return [x, y]

    return address


def describe(text, a, b, readings, dependency=(), rejected=False):
    unit = clean(text[a:b])
    addr = offsets(text, a, b)
    reason = "decode_error" if rejected else assess(unit, readings)
    note = {
        "span": [a, b],
        "unit_sha256": hashlib.sha256(text[a:b].encode()).hexdigest(),
        "reason": reason,
        "readings": [],
        "references": [],
    }
    for rows in readings:
        actions = []
        for row, event in zip(rows, events(unit, "unit", rows), strict=True):
            action = {
                "lemma": event.lemma,
                "predicate": addr(row[2:4]),
                "cues": row[-1],
            }
            for field, pair, value in (
                ("actor", row[5], event.actor),
                ("object", row[6], event.patient),
            ):
                action[field] = addr(pair) if value else None
            actions.append(action)
        note["readings"].append(actions)
    if reason != "open":
        return note
    for row in dependency:
        for field, pair in (("actor", row[5]), ("object", row[6])):
            if not pair or unit[slice(*pair)].casefold() not in REFERENCE:
                continue

            # Every returned reading must agree on one predicate and its open slot.
            def unbound(actions, row=row, field=field):
                matches = [
                    e
                    for e in actions
                    if e["predicate"][0] == addr(row[2:4])[0]
                    and e["lemma"].casefold() == row[4].casefold()
                ]
                return (
                    len(matches) == 1
                    and matches[0][field] is None
                    and not matches[0]["cues"]
                )

            if (
                readings
                and all(unbound(actions) for actions in note["readings"])
                and not row[-1]
            ):
                note["references"].append(
                    {"slot": field, "span": addr(pair), "predicate": addr(row[2:4])}
                )
    return note


def clarification(text, note, needed, *, context_checked):
    """Caller passes only slots still needed after checking linked sources."""
    if not context_checked or note["reason"] != "open":
        return None
    parts = []
    unit = text[slice(*note["span"])]
    if hashlib.sha256(unit.encode()).hexdigest() != note["unit_sha256"]:
        raise ValueError("stale review")
    for r in note["references"]:
        if (r["predicate"][0], r["slot"]) in needed:
            ref = text[slice(*r["span"])]
            verb = text[slice(*r["predicate"])]
            parts.append(
                f"In the phrase containing “{verb}”, who or what does “{ref}” refer to?"
            )
    return " ".join(parts) or None


def run(s, prior, root):
    cache = {}
    spa = json.loads((prior / "spacy.json").read_text())
    for folder in [prior, *sorted(p for p in root.iterdir() if p.is_dir())]:
        rejected = set(json.loads((folder / "expanded-rejected.json").read_text()))
        units, rows = load(folder)
        for j, (unit, readings) in enumerate(zip(units, rows, strict=True)):
            cache[unit] = (
                readings,
                spa[j][0] if folder == prior else [],
                j in rejected,
            )
    mapping = json.loads((prior / "map.json").read_text())
    stats = defaultdict(Counter)

    def annotate(scope, k, text):
        kind = "fiction" if scope == "fiction" else "beam"
        stat = stats[kind]
        stat.update(sources=1)
        items = []
        for a, b, unit in locate(text):
            stat.update(units=1)
            if unit not in cache:
                stat.update(unchecked=1)
                continue
            entry = describe(text, a, b, *cache[unit])
            stat[entry["reason"]] += 1
            stat.update(
                checked=1,
                with_reference=int(bool(entry["references"])),
                hints=len(entry["references"]),
            )
            items.append(entry)
        return {
            "source": [scope, k],
            "checked_units": items,
            "other_units": "unchecked",
        }

    with (root / "reviews.jsonl").open("w") as dest:

        def emit(row):
            dest.write(json.dumps(row, separators=(",", ":"), sort_keys=True) + "\n")

        for scope, ts, _ in chats(s, False):
            _, docs, parents, *_ = snapshot(s, scope, ts)
            links = {k: parents[k] for _, d in mapping["queries"][scope] for k in d}
            for k in sorted(links.keys() | set(links.values())):
                emit({**annotate(scope, k, docs[k]["content"]), "parent": links.get(k)})
        for k, r in table(NOTES / "reports.csv").items():
            emit(annotate("fiction", k, r["text"]))
    columns = sorted(set().union(*stats.values()))
    save(
        root / "reviews.csv",
        [{"corpus": k, **{c: v[c] for c in columns}} for k, v in stats.items()],
    )
    examples = []
    units, _ = load(prior)
    for j in mapping["probes"]:
        t = units[j]
        note = describe(t, 0, len(t), *cache[t])
        examples.append(
            {
                "example": t,
                "review": note,
                "if_still_needed": clarification(
                    t,
                    note,
                    {(r["predicate"][0], r["slot"]) for r in note["references"]},
                    context_checked=True,
                ),
            }
        )
    (root / "probes.json").write_text(
        json.dumps(examples, indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
