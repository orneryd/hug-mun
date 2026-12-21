"""Author private counterfactuals separately from analysis. Opaque IDs conceal case type."""

import json
import re
import sys
from pathlib import Path

from clauses import csv_rows
from local_reader import digest
from measure import save, sha
from packet import bank_for, checks

from lineage import REF, parse, signals


def scripts(a):
    quoted = f'The earlier note reads: "{a}"'
    return [
        ("quoted", quoted, True, False),
        (
            "summary",
            "In summary: " + " ".join(a.split()[: max(6, len(a.split()) * 2 // 3)]),
            True,
            False,
        ),
        ("relayed", "I was told " + a, True, False),
        ("unmarkedCopy", a, True, False),
        ("sameWords", a, False, False),
        ("own", "My own observation: " + a, False, False),
        (
            "change",
            "Correction: " + a + " The time should be 09:52 instead.",
            False,
            False,
        ),
        ("mixed", quoted + " I also saw the lamp flicker.", True, False),
        ("competing", quoted, False, True),
        ("newDetail", "I was told " + a + " at 19:53.", False, False),
        ("quoteOnly", f'"{a}"', False, False),
    ]


def author(s, notes, out):
    graphs, _ = checks(notes)
    tests = {}
    key = {}
    for scope in sorted(graphs.keys() - {"fiction"}):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        eligible = {}
        for k, parts in bank.items():
            for _, _, t, *_ in parts:
                if not 65 <= len(t) <= 185 or not 10 <= len(t.split()) <= 30:
                    continue
                if (
                    re.search(r'["“”<>#\x60{}\n?]', t)
                    or parse(t).role != "unmarked"
                    or len(signals(t)[0]) < 6
                ):
                    continue
                eligible.setdefault(t, k)
        ordered = sorted(eligible, key=lambda t: digest(scope + t))
        assert len(ordered) >= 5
        a, b, c, d, e = ordered[:5]
        for kind, text, support, amb in scripts(a):
            uid = digest(scope + "/" + kind)
            order = sorted([a, b, c, d, e], key=lambda t: digest(scope + "order" + t))
            src = order.index(a)
            if amb:
                order[order.index(b)] = a
            tests[uid] = [order, text]
            key[uid] = [scope, kind, chr(65 + src) if support else None]
    assert len(tests) == 1100
    fiction = []
    for row in csv_rows(notes / "temporal-agreement/reports.csv"):
        text = re.sub(r"\s+([,.])", r"\1", REF.sub("", row["text"]))
        assert not REF.search(text)
        uid = digest("reports/" + row["id"])
        cut = int(row["received"])
        tests[uid] = [[t for _, n, t in fiction if n < cut], text]
        fiction.append([row["id"], cut, text])
        key[uid] = [row["id"], "fiction", None]
    files = []
    for name, data in [("inputs", tests), ("cases", key), ("masked", fiction)]:
        file = out / (name + ".json")
        file.write_text(json.dumps(data, sort_keys=True))
        files.append({"file": file.name, "sha256": sha(file)})
    save(out / "inputs-seal.csv", files)


if __name__ == "__main__":
    author(*map(Path, sys.argv[1:]))
