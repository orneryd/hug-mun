"""Post-exposure lookup for nominal appointment references. No occurrence arithmetic."""

import re
import sys
from pathlib import Path

from axes_trial import excerpt
from clauses import LIMIT, csv_rows
from compound_actions import APPOINTMENT, STOP, eligible, parse_parts, resolve
from endpoint_refs import fragments
from fields_ingest import calendar_fields
from independent_gate import features, preserved
from measure import save, sha
from reader import digest, load
from resolve_audit import labels

DENY = re.compile(
    r"\b(?:cancell?ed|ended|started|rescheduled|moved|attended|finished|missed|postponed|completed|already|did|had|was|held|took|won't|passed|rejected)\b",
    re.IGNORECASE,
)
NOUN = re.compile(
    r"^my\s+(?:\w+\s+){0,3}(meeting|appointment|call|interview|visit|reservation|session|booking|conference)\b",
    re.IGNORECASE,
)


def appointments(scope, t, text, start, stop):
    parts = parse_parts(scope, t, text, start, stop)
    if len(parts) < 2:
        return
    for test in resolve(parts, True)[2]:
        x, prev = test["item"], test["prev"]
        phrase = text[x["lo"] : x["hi"]]
        m = APPOINTMENT.match(phrase)
        if not m or x["allowed"] or STOP.search(phrase) or DENY.search(phrase):
            continue
        actor = x["actor"]
        if actor is None and prev and eligible(x, prev):
            actor = prev["actor"]
        date = calendar_fields(phrase)
        if (
            not actor
            or actor["names"] != ["i"]
            or not date["day"]
            or date["relation"] != "on"
        ):
            continue
        yield {
            "turn": t,
            "key": digest([x["source"], x["seq"]]),
            "kind": m[0].split()[-1].lower(),
            "evidence": text[start:stop],
            "phrase": phrase,
            "occurred": False,
            "date": date,
        }


def lookup(ref, ranked, text, items):
    q = ref.strip()
    m = NOUN.match(q)
    if not m or DENY.search(q) or STOP.search(q):
        return None
    wanted = features(
        q[3:]
    )  # The possessive is checked by the explicit participant gate.
    found = [
        x
        for x in items
        if x["turn"] in ranked
        and x["kind"] == m[1].lower()
        and len(wanted) >= 2
        and wanted <= features(x["phrase"])
        and preserved(q, x["phrase"])
        and x["evidence"] in excerpt(text, x["turn"])
    ]
    return found[0] if len(found) == 1 else None


def run(f, prior, prev, lab, base, notes):
    inventories = {r["scope"]: r for r in csv_rows(prior / "inventory.csv")}
    index = {}
    for row in csv_rows(lab / "notes/temporal-compounds/inventory.csv"):
        scope = row["scope"]
        src = f / "inputs" / (scope + ".json")
        snapshot = lab / "actions" / src.name
        assert sha(src) == inventories[scope]["input"] and sha(snapshot) == row["sha"]
        raw = dict(load(src))
        index[scope] = [
            x
            for entry in load(snapshot)["ledger"]
            for x in appointments(
                scope, entry["turn"], raw[entry["turn"]], entry["lo"], entry["hi"]
            )
        ]
    frozen = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    for p in ("ranks.json", "split/packets.json"):
        assert sha(prev / p) == frozen[p]
    ranks = load(prev / "ranks.json")
    packets = load(prev / "split/packets.json")
    rows = []
    for r in csv_rows(lab / "choices.csv"):
        if r["arm"] != "replace":
            continue
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        packet = packets[name]
        text = packet["evidence"]
        assert digest(text) == r["packet"] and len(text) <= LIMIT
        refs = fragments(packet["question"])
        if not refs:
            continue
        for j, k in enumerate("ab"):
            if r[k]:
                continue
            x = lookup(refs[j], ranks[name + k.upper()]["rrf"], text, index[scope])
            if x:
                assert not x["occurred"]
                rows.append(
                    {
                        "name": name,
                        "side": k,
                        "key": x["key"],
                        "turn": x["turn"],
                        "kind": "scheduled",
                    }
                )
    gold = {name: g for name, _, _, g in labels(base)}
    for row in rows:
        g = gold[row["name"]]
        row["cited"] = int(row["turn"] in g["ab".index(row["side"])]) if g else ""
    print(
        "appointments",
        sum(map(len, index.values())),
        "matched",
        len(rows),
        "cited",
        sum(r["cited"] or 0 for r in rows),
    )
    if rows:
        save(notes / "appointments.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
