"""Turn untrusted lexical cues into decisions using the checked Lean executable."""

import gzip
import json
import os
import re
import subprocess
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from chain_ingest import run
from clauses import NOTES, csv_rows
from event_frames import classifier, propose
from reader import digest, load


def rx(expr):
    return re.compile(expr, re.IGNORECASE)


CODE = rx(
    r"(?:`{3}|=>|\b(?:def|class|function|import|const|let|var)\s+\w+|\w+\([^)]*\)\s*[;{]|\b(?:example|sample code|pseudo-?code)\b)"
)
QUESTION = rx(
    r"^\s*(?:how|why|what|which|where|when|who|can|could|would|should|do|did|does|is|are|will|have|has)\b"
)
REQUEST = rx(
    r"^\s*(?:(?:please|kindly|help me|tell me|show me|provide|give me|explain|suggest|write|list|describe|recommend)\b)"
)
PLAN = rx(
    r"\b(goal|target|aim|objective|hope|wish|intend|want|need|plan|planning|planned|will|going to|scheduled|supposed to|looking to|would like)\b"
)
HYPOTHETICAL = rx(r"\b(if|unless|suppose|imagine|would|hypothetical)\b")
HEDGE = rx(r"\b(maybe|perhaps|might|may|could|possibly|unsure|uncertain)\b")
ATTEMPT = rx(r"\b(?:tried|attempted|made an attempt|gave it a try)\b")
DENIED = rx(
    r"\b(?:did not|didn't|never|wasn't|hasn't|haven't|hadn't|not yet)\s+(?!work\b|succeed\b|help\b|fix\b)"
)
PAST = rx(
    r"\b(?:[a-z]{3,}ed|was|were|had|did|bought|got|took|went|ran|made|broke|lost|found|met|sent|received|began|built|won|saw|gave|became|came|fell|grew|spent|wrote|paid|started|has|have|is|are|am)\b|['’](?:ve|m|s)\b"
)
PARTIAL = rx(r"\b(?:partly|partial(?:ly)?|somewhat|mixed results?)\b")
SUCCESS = rx(r"\b(?:succeeded|successful(?:ly)?|worked|passed|managed to|resolved)\b")
FAIL = rx(
    r"\b(?:failed|failure|unsuccessful(?:ly)?|unable to|couldn't|didn't work|did not work|didn't succeed|did not succeed|did not help|didn't help|didn't fix|did not fix)\b"
)
SAME = rx(
    r"\b(?:unchanged|no (?:effect|impact|change|difference)|stayed the same|remained the same|still (?:broken|unchanged)|nothing changed|didn't change|did not change)\b"
)
CHANGE = rx(
    r"\b(?:increased|decreased|reduced|dropped|rose|fell|became|damaged|broke|replaced|worsened|improved|restored|changed to|now works|working again|caused)\b"
)


def signals(p, actor="", prefix="", in_code=False):
    q = p["quote"].strip().replace("’", "'")
    text = prefix + q
    tried = bool(
        ATTEMPT.search(q) or (q.lower().startswith("to ") and ATTEMPT.search(prefix))
    )
    failed = bool(FAIL.search(q))
    intent = "report"
    if in_code or CODE.search(q):
        intent = "example"
    elif p["mode"] == "question" or "?" in q or QUESTION.match(text):
        intent = "question"
    elif HYPOTHETICAL.search(text):
        intent = "conditional"
    elif PLAN.search(text):
        intent = "plan"
    elif REQUEST.match(text) or (
        not actor
        and p["action"]
        and q.lower().split(" ", 1)[0] == p["action"]
        and not tried
    ):
        intent = "request"
    elif HEDGE.search(text) or (p["mode"] == "modal" and not tried):
        intent = "uncertain"
    denied = bool(
        DENIED.search(q)
        or (p["mode"] == "negative" and not failed and not SAME.search(q))
    )
    mixed = bool(PARTIAL.search(q))
    return {
        "intent": intent,
        "asserted": bool(
            not denied
            and not tried
            and PAST.search(q)
            and (actor or p["subject"]["text"] or failed)
        ),
        "attempted": tried and not denied,
        "denied": denied,
        "success": bool(
            SUCCESS.search(q)
            and not mixed
            and not re.search(r"\b(?:not|never|wasn't) successful", q, re.IGNORECASE)
        ),
        "failure": failed and not mixed,
        "mixed": mixed,
        "changed": bool(CHANGE.search(q)),
        "unchanged": bool(SAME.search(q)),
    }


def extract(scope, r, msg):
    q = msg[r["start"] : r["stop"]]
    p = propose(scope, r, q)
    before = msg[: r["start"]]
    prefix = re.split(r"[.!?\n]", before[-120:])[-1].lstrip()
    return p, signals(p, r["actor"], prefix, before.count("`" * 3) % 2 == 1)


@contextmanager
def gate():
    with subprocess.Popen(
        [str(Path(os.environ["LEAN_PATH"]) / "occurrence")],
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:

        def evaluate(events, auth=(), reads=()):
            child.stdin.write(
                json.dumps(
                    {"events": events, "auth": auth, "reads": reads}, ensure_ascii=False
                )
                + "\n"
            )
            child.stdin.flush()
            return json.loads(child.stdout.readline())

        try:
            yield evaluate
        finally:
            child.stdin.close()
        if child.wait():
            raise RuntimeError("Lean gate failed")


def event(seq, pos, cues, changes=()):
    return {"recorded": seq, "source": pos, "cues": cues, "proposed": list(changes)}


def classify_stream(scope, msgs, records, folder, previous, run_gate, key_gate):
    counts = Counter()
    phases = {}
    tracks = {}
    old = load(previous / "keys.json")
    assert digest(old) == load(previous / "counts.json")["keys_sha"]
    with gzip.open(folder / "events.jsonl.gz", "wt", compresslevel=1) as ledger:
        for start in range(0, len(records), 512):
            batch = [
                extract(scope, r, msgs[r["src"]]) for r in records[start : start + 512]
            ]
            events = [
                event(i, p["source"], cues)
                for i, (p, cues) in enumerate(batch, start + 1)
            ]
            result = run_gate(events)["rows"]
            # Only explicit attempts may recover a frame missed by the old mode.
            restored = [
                {**p, "mode": "report"}
                for p, cues in batch
                if cues["attempted"]
                and cues["intent"] == "report"
                and p["mode"] != "report"
            ]
            recovered = {
                p["source"]: digest(k)
                for p, k in zip(
                    restored, key_gate(restored) if restored else [], strict=True
                )
                if k
            }
            for (p, cues), entry, (seq, (decision, writes)) in zip(
                batch, events, result, strict=True
            ):
                pos = p["source"]
                assert not writes and seq == entry["recorded"]
                ledger.write(json.dumps([entry, decision], ensure_ascii=False) + "\n")
                happened = decision["occurrence"] == "happened"
                counts["intent_" + cues["intent"]] += 1
                for k, val in decision.items():
                    counts[k + "_" + val] += 1
                if happened and cues["attempted"]:
                    counts["attempts"] += 1
                    if decision["outcome"] == "failure":
                        counts["failed_attempts"] += 1
                if decision["outcome"] != "unknown" or decision["impact"] != "unknown":
                    phases[pos] = [decision["outcome"], decision["impact"]]
                if cues["intent"] == "report" and (pos in old or pos in recovered):
                    ident = old[pos][0] if pos in old else recovered[pos]
                    tracks[pos] = [ident, happened]
                    counts["intent_keys"] += 1
                    counts["occurrence_keys"] += int(happened)
                    counts["recovered"] += int(pos not in old)
    assert sum(
        v
        for k, v in counts.items()
        if k.startswith("occurrence_") and k != "occurrence_keys"
    ) == len(records)
    for name, obj in (("tracks", tracks), ("signals", phases), ("counts", counts)):
        (folder / (name + ".json")).write_text(json.dumps(obj))
    return {k: v[0] for k, v in tracks.items() if v[1]}


def experiment(root, prior, work):
    for arm in ("occur", "intent"):
        folder = work / arm
        (folder / "stores").mkdir(parents=True)
        (folder / "chain").symlink_to(work / "chain")

    def broad(scope, msgs, records, folder):
        return {
            k: v[0]
            for k, v in load(work / "occur" / "stores" / scope / "tracks.json").items()
        }

    with gate() as execute, classifier() as key_gate:

        def policy(scope, msgs, records, folder):
            return classify_stream(
                scope,
                msgs,
                records,
                folder,
                prior / "event" / "stores" / scope,
                execute,
                key_gate,
            )

        rows = csv_rows(NOTES / "ledger-query" / "datasets.csv")
        for m in sorted(
            rows, key=lambda r: (int(r["key"].split("-")[1]) > 2, int(r["rows"]))
        ):
            print(*run(root, work / "occur", m, policy), flush=True)
        for m in rows:
            print("intent", *run(root, work / "intent", m, broad), flush=True)


if __name__ == "__main__":
    experiment(*map(Path, sys.argv[1:]))
