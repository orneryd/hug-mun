"""Native top-five lists from frozen fold inputs. No answer key or verification writes."""

import subprocess
import sys
from pathlib import Path

import numpy as np
from activity_fields import LABELS, fields
from activity_vectors import frames, unit
from clauses import csv_rows
from dial_native import compare
from measure import save, sha
from parallel_search import passage
from reader import digest, load
from reconstruct_luna import inputs
from requery import cost, index
from window_pack import CAPS, matrix, questions


def records(s, notes, lab, *, vectors=False):
    known = {
        key[1:]: i for i, (key, _) in enumerate(inputs(s, notes), 1) if key[0] == "beam"
    }
    inventory = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    controls = {
        r["name"]: r
        for r in csv_rows(notes / "temporal-requery/protected/retrieval.csv")
        if r["arm"] == "question"
    }
    last = None
    cache = {}
    seen = set()
    for r in csv_rows(lab / "windows.csv"):
        n, arm = r["name"], r["arm"]
        assert (n, arm) not in seen
        seen.add((n, arm))
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            last = scope
            ip = s / "ledger-first-2026-12-17/inputs" / (scope + ".json")
            assert sha(ip) == inventory[scope]["inputs"]
            raw = dict(load(ip))
            if vectors:
                assert sha(matrix(s, scope)) == inventory[scope]["cache"]
                with np.load(matrix(s, scope)) as v:
                    cache = dict(zip(raw, v["a"][:-20], strict=True))
        turns = list(map(int, r["turns"].split()))
        original = list(map(int, controls[n]["turns"].split()))
        assert turns[: len(original)] == original
        if arm == "base":
            assert turns == original
        docs = {t: passage(raw[t]) for t in turns}
        limit, cap = CAPS[arm]
        assert len(docs) == len(turns) <= (cap or len(raw))
        assert sum(cost(t, x) for t, x in docs.items()) == int(r["chars"]) <= limit
        assert digest(list(docs.values())) == r["context"]
        bank, idf = index(scope, docs, known)
        yield n, arm, bank, idf, cache
    assert seen == {(n, a) for n in controls for a in CAPS}


def role(w, wanted):
    r = w.src
    if not wanted or not r["role"] or r["condition"]:
        return 0
    return 1 if wanted == r["role"] else -1


def run(s, notes, cache, plugin, lab):
    old = notes / "temporal-attention-dials/results"
    hashes = {r["file"]: r["sha256"] for r in csv_rows(old / "sealed.csv")}
    assert sha(plugin / "output/adapted.json") == hashes["adapted.json"]
    p = load(plugin / "plugin-weights.json")
    assert p == load(plugin / "output/adapted.json")["weights"]
    frozen = {(r["name"], r["side"]): r for r in csv_rows(old / "native.csv")}
    off = {(r["name"], r["side"]): r["ungated"] for r in csv_rows(old / "ablation.csv")}
    prior = {
        (r["name"], r["side"]): r
        for r in csv_rows(notes / "temporal-activity-action/results/decisions.csv")
        if r["arm"] == "prior"
    }
    sources, queries = frames(s, notes, cache)
    text = fields(s, notes)
    keys = {n: digest(words) for n, (_, words, _) in questions(s, notes).items()}
    rows = []
    motions = []
    with (
        (lab / "native.log").open("w") as log,
        subprocess.Popen(
            [str(lab / "native")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
        ) as proc,
    ):
        reports = csv_rows(notes / "temporal-agreement/reports.csv")
        assert (
            len(reports) <= 24
            and sum(cost(j, r["text"]) for j, r in enumerate(reports, 1)) <= 16000
        )
        for r in reports:
            x, _ = sources["report", r["id"]]
            docs = [
                (i, label, queries["label", label, "a"], 0, False)
                for i, label in enumerate(LABELS, 1)
            ]
            result = compare(proc, text["report", r["id"], "a"][0], x, docs, p)
            value = result.pop("ungated", 0)
            for cut in ("arrival", "final"):
                motions.append(dict(report=r["id"], cut=cut, **result, off=value))
        reused = {}
        for n, arm, bank, _, turns in records(s, notes, lab, vectors=True):
            frames_by_id = {}
            fallback = {}
            for j, w in bank.items():
                key = ("source", digest(w.words))
                if key in sources:
                    frames_by_id[j] = sources[key][0]
                else:
                    frames_by_id[j] = np.zeros((3, 1024))
                    fallback[j] = unit(turns[w.turn].astype(np.float64))
            assert arm != "base" or not fallback
            for k in "ab":
                qkey = ("question", keys[n], k)
                wanted = int(prior[n, k]["wanted"])
                incumbent = int(prior[n, k]["uid"]) // 2
                assert not incumbent or incumbent in bank
                sig = (
                    n,
                    k,
                    tuple(
                        (j, w.turn, digest(w.words)) for j, w in sorted(bank.items())
                    ),
                )
                if sig not in reused:
                    docs = [
                        (
                            j,
                            " ".join(w.words),
                            frames_by_id[j],
                            role(w, wanted),
                            j == incumbent,
                        )
                        for j, w in sorted(bank.items())
                    ]
                    reused[sig] = compare(
                        proc,
                        " ".join(text[qkey]),
                        queries[qkey],
                        docs,
                        p,
                        turn_vectors=fallback,
                    )
                picks = reused[sig]
                if arm == "base":
                    for field in ("order", "native", "stage2", "reason"):
                        assert str(picks[field]) == frozen[n, k][field], (n, k, field)
                    assert str(picks.get("ungated", 0)) == off[n, k]
                rows.append(
                    {
                        "name": n,
                        "side": k,
                        "arm": arm,
                        "old": incumbent,
                        "wanted": wanted,
                        "bank": len(bank),
                        "proxy": len(fallback),
                        "order": picks["order"],
                        "native": picks["native"],
                        "on": picks["stage2"],
                        "off": picks.get("ungated", 0),
                    }
                )
            if len(rows) % 240 == 0:
                print(len(rows), len(reused), flush=True)
        proc.stdin.close()
        assert proc.wait() == 0
    assert len(rows) == 2400 and len(motions) == 40
    save(lab / "native.csv", rows)
    save(lab / "motion.csv", motions)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
