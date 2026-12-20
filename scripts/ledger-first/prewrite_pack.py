"""Repartition the top reports, preserving the original source offsets."""

from collections import defaultdict

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router_dense import short
from prewrite import STUDY, encode
from reader import load
from repeated_pack import trial
from role_match_score import report_scores
from source_inventory import arrangement


def page(bank, pool, q, offset):
    if not pool:
        return [], 0
    assert len(pool) <= 192
    rows, cost = trial(bank, pool, [q], ("value",))["value"]
    rows = [list(x) for x in rows]
    cost += sum(len(short(offset + i)) - len(short(i)) for i in range(len(rows)))
    if cost > 16000:
        # Keep every source. Reserve the extra digits by trimming the longest slice.
        for r in sorted(rows, key=lambda r: r[2] - r[3]):
            delta = min(cost - 16000, r[3] - r[2] - 1)
            cost -= delta
            r[3] -= delta
            if cost == 16000:
                break
    assert cost <= 16000
    return rows, cost


def dual(bank, candidates, q, alternate):
    a, b = (
        (candidates[::2], candidates[1::2])
        if alternate
        else (candidates[:192], candidates[192:])
    )
    first, x = page(bank, a, q, 0)
    second, y = page(bank, b, q, len(first))
    combined = arrangement(first + second)
    text, seen = encode(bank, combined)
    assert (
        len(text) == x + y
        and set(seen) == set(candidates)
        and len(seen) == len(candidates)
    )
    return combined, x, y


def police(notes, out):
    prior = out / "context"
    verify(notes, prior, "seal.csv", STUDY + "/context")
    assert sha(prior / "links.csv") == sha(notes / STUDY / "context/links.csv")
    records = csv_rows(notes / "temporal-agreement/reports.csv")
    index = defaultdict(dict)
    for name, arm, h, menu in load(prior / "options.json"):
        if h:
            index[name][arm] = menu
    lab = out / "packing"
    rows = csv_rows(prior / "links.csv")
    views = load(prior / "relations.json")
    for row in rows:
        name = row["stage"] + "-" + row["report"]
        keys = [int(k[1:]) for k in sorted(views[name]["visible"])]
        bank = {
            f"u{k}": [[0, len(records[k - 1]["text"]), records[k - 1]["text"]]]
            for k in keys
        }
        for mode in ("contiguous", "alternating"):
            rows2, x, y = dual(bank, list(bank), "", mode == "alternating")
            _, seen = encode(bank, rows2)
            assert all(seen[k] == [tuple(raw[0])] for k, raw in bank.items())
            for menu in index[name].values():
                assert all(seen["u" + str(k)] == [(a, b, txt)] for k, a, b, txt in menu)
            row[mode + "_chars"] = x + y
    save(lab / "links.csv", rows)
    report_scores(notes, lab, "links.csv", ("lex_model", "graph_model"))
