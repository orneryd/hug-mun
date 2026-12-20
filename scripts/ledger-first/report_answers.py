"""One assertion per endpoint on the two sealed report projections."""

import json
import sys
from pathlib import Path

import httpx
from choice_reader import call, payload, shortlist, size
from clauses import csv_rows
from measure import save, sha
from reader import digest, load
from window_pack import questions
from witness_gate import requests

READERS = ("hybrid", "reserve")


def prepare(s, notes, lab, study="temporal-event-spans", readers=READERS):
    study = notes / study
    for r in csv_rows(study / "extended.csv"):
        assert sha(lab / r["file"]) == r["sha256"]
    asks = questions(s, notes)
    graphs = {r["scope"]: r["sha"] for r in csv_rows(lab / "graphs.csv")}
    for r in csv_rows(lab / "views.csv"):
        scope = r["scope"]
        path = lab / "view" / (scope + ".json")
        file = lab / "graph" / (scope + ".json")
        assert sha(path) == r["sha"] and sha(file) == graphs[scope]
        _, graph = load(file)
        contexts = load(path)
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        for num in (1, 2):
            name = f"{scope}-{num}"
            ask = asks.pop(name)
            q = ask[0]
            # The temporal subset uses the same task positions as window_pack.
            assert q == blind[num - 3]["question"]
            targets = requests(ask)
            for arm in readers:
                _, _, selected = contexts[num - 3][arm]
                bank = []
                for k, ids in selected.items():
                    for i in ids:
                        lo, hi, body, kind, blocked, dates = graph[k[1:]][i]
                        if dates:
                            bank.append(
                                {
                                    "turn": int(k[1:]),
                                    "start": lo,
                                    "end": hi,
                                    "text": body,
                                    "role": kind,
                                    "blocked": blocked,
                                    "dates": dates,
                                }
                            )
                lists = list(shortlist(bank, targets))
                while True:
                    prompts = [
                        payload(q, t, [bank[i] for i in seq], False)
                        for t, seq in zip(targets, lists, strict=True)
                    ]
                    if sum(map(size, prompts)) <= 16000:
                        break
                    lists[
                        max(
                            (k for k in (0, 1) if lists[k]),
                            key=lambda k: size(prompts[k]),
                        )
                    ].pop()
                yield name, arm, bank, targets, lists, prompts
    assert not asks


def infer(s, notes, lab, study="temporal-event-spans", readers=READERS, prior=None):
    cache = lab / "answers"
    cache.mkdir(exist_ok=True)
    reuse = {
        r["request"]: r
        for r in csv_rows(notes / "temporal-assertion-choice/choices.csv")
    }
    if prior is not None:
        reuse.update({r["request"]: r for r in csv_rows(prior)})
    records = []
    with httpx.Client(
        base_url="http://127.0.0.1:19236", timeout=90, trust_env=False
    ) as client:
        for n, arm, _, _, _, prompts in prepare(s, notes, lab, study, readers):
            for i, p in enumerate(prompts):
                key = digest(p)
                path = cache / (key + ".json")
                if key in reuse:
                    x = reuse[key]
                    origin = "prior"
                else:
                    if not path.exists():
                        path.write_text(json.dumps(call(client, p)))
                    x = load(path)
                    origin = "local"
                assert x["request"] == key and int(x["chars"]) == size(p)
                records.append(
                    {
                        "name": n,
                        "arm": arm,
                        "side": i,
                        "request": key,
                        "origin": origin,
                        "choice": x["choice"],
                        "chars": x["chars"],
                        "tokens": x["tokens"],
                    }
                )
            if len(records) % 40 == 0:
                print(len(records), len(list(cache.glob("*.json"))), flush=True)
    assert len(records) == 800
    save(lab / "reader.csv", records)


if __name__ == "__main__":
    infer(*map(Path, sys.argv[1:]))
