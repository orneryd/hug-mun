"""Project the selected evidence, then resolve fields independently of scoring."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from client import DB
from measure import save, sha
from reader import load
from repeated_events import cache, chosen_material, pack, reorder, select
from repeated_search import BASES, PAIRS, STUDY, shortlist
from role_match_boost import candidates
from role_match_graph import projection
from role_match_inputs import bundles
from role_match_reports import reports
from timeline_axes import index, keywords

POLICE = ("lexical", "fields")


def fictional(notes, base, windows, out, parsed, checks):
    def choose(mat, queries, parsed, frames, speakers):
        assert not any(speakers.values())
        bank = {int(k[1:]): v for k, v in mat.items()}
        q = queries[0]
        options = shortlist(candidates(q, *index(bank, keywords(q)), {}), set(bank))[
            "words"
        ]
        rank = select(parsed[q][1], [frames[t, j] for t, j in options], False, checks)
        return {"lexical": [options], "fields": [reorder(options, rank)]}, []

    reports(notes, base, windows, out, parsed, [], choose, POLICE)
    controls = []
    for r in csv_rows(notes / STUDY / "controls.csv"):
        rank = select(
            parsed[r["query"]][1],
            [parsed[r[k]][1] for k in ("first", "second")],
            True,
            checks,
        )
        controls.append({"case": r["case"], "choice": rank})
    save(out / "decisions.csv", controls)


def resolve(views, options, bank, parsed, db, widths, checks):
    requested = {}
    for key, (q, draft, mat) in views.items():
        for m in PAIRS:
            source = mat if m == "protected" else bank
            requested[key, m] = (q, draft, chosen_material(source, options[key][m]))
    frames, n = projection(db, requested, parsed)
    choices = {}
    for key, (q, draft, mat) in views.items():
        width = int(key.rsplit("_", 1)[1])
        result = {}
        for m in BASES:
            source = mat if m == "protected" else bank
            raw = options[key][m]
            selected = raw
            if m != "protected":
                selected, cost, turns = pack(bank, raw, width)
                widths.append(
                    {
                        "key": key,
                        "method": m,
                        "chars": cost,
                        "turns": turns,
                        "omitted": sum(map(len, raw)) - sum(map(len, selected)),
                    }
                )
            result[m] = selected
            if m not in PAIRS:
                continue
            ranked = []
            for text, addresses in zip([q, *draft], selected, strict=True):
                groups = []
                for t, j in addresses:
                    lo, hi = source["u" + str(t)][j][:2]
                    groups.append(frames.get((t, lo, hi), []))
                rank = select(parsed[text][1], groups, True, checks)
                row = reorder(addresses, rank)
                assert sorted(row) == sorted(addresses)
                ranked.append(row)
            result[PAIRS[m]] = ranked
        choices[key] = result
    return choices, n


def run(s, notes, base, axes, packets, out, windows=None):
    parsed = cache(out)
    checks = []
    if windows:
        fictional(notes, base, windows, out, parsed, checks)
        (out / "police.json").write_text(json.dumps(checks))
        return
    options = load(out / "shortlist.json")
    choices, scopes, widths = {}, [], []
    for scope, views in bundles(s, notes, base, axes, packets):
        bank = {
            "u" + k: v for k, v in load(base / "graph" / (scope + ".json"))[1].items()
        }
        with DB(base / "probe", out / "frame.log") as db:
            result, n = resolve(views, options, bank, parsed, db, widths, checks)
        choices.update(result)
        scopes.append({"scope": scope, "frames": n})
        print(scope, n, flush=True)
    assert len(choices) == 4000 and len(widths) == 12000
    save(out / "frames.csv", scopes)
    save(out / "budgets.csv", widths)
    (out / "choices.json").write_text(json.dumps(choices, separators=(",", ":")))
    (out / "beam.json").write_text(json.dumps(checks))


def seal(out):
    checks = load(out / "beam.json") + load(out / "police.json")
    with (out / "checks.jsonl").open("w") as f:
        for i in range(0, len(checks), 1000):
            print(json.dumps(checks[i : i + 1000], separators=(",", ":")), file=f)
    print(len(checks), "field checks")
    save(
        out / "seal.csv",
        [
            {"file": k, "sha256": sha(out / k)}
            for k in (
                "texts.json",
                "parsed.jsonl",
                "shortlist.json",
                "frames.csv",
                "choices.json",
                "budgets.csv",
                "reports-run.csv",
                "history.csv",
                "pair-checks.json",
                "decisions.csv",
                "checks.jsonl",
            )
        ],
    )


if __name__ == "__main__":
    (seal if len(sys.argv) == 2 else run)(*map(Path, sys.argv[1:]))
