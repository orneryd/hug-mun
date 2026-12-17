"""Host-owned envelopes and deterministic, tentative owner/alias tracks."""

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from itertools import pairwise
from pathlib import Path

from chain_ingest import key, run, topic
from clauses import NOTES, csv_rows
from reader import digest

EXE = Path(__file__).resolve().parents[2] / "evidence" / "identity" / "Main.lean"
ALIASES = {
    "bicycle": "bike",
    "automobile": "car",
    "cellphone": "phone",
    "smartphone": "phone",
    "television": "tv",
    "sofa": "couch",
    "apartment": "flat",
    "refrigerator": "fridge",
    "aeroplane": "airplane",
    "photograph": "photo",
    "veterinarian": "vet",
    "physician": "doctor",
    "occupation": "job",
    "vacation": "holiday",
}
RISK = re.compile(
    r"\b(?:other|another|different|second|third|replacement|replaced|new|old|both|two|former|previous|additional|extra|next)\b",
    re.IGNORECASE,
)
SKIP = {
    "own",
    "one",
    "ones",
    "all",
    "life",
    "way",
    "time",
    "thing",
    "things",
    "mind",
    "day",
    "name",
    "more",
    "part",
    "first",
    "last",
    "best",
    "current",
    "something",
    "anything",
}


@contextmanager
def kernel():
    with subprocess.Popen(
        ["lean", "--run", EXE.name],
        cwd=EXE.parent,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:

        def evaluate(pairs=(), approved=(), prior=(), requests=()):
            data = {
                "pairs": pairs,
                "approved": approved,
                "prior": prior,
                "requests": requests,
            }
            proc.stdin.write(json.dumps(data, ensure_ascii=False) + "\n")
            proc.stdin.flush()
            msg = proc.stdout.readline()
            if not msg:
                raise RuntimeError("Lean rejected the batch")
            result = json.loads(msg)
            if len(result["decisions"]) != len(pairs):
                raise ValueError("unaligned decisions")
            return result

        try:
            yield evaluate
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Lean subprocess failed")


def ref(scope, owner, source, kind, binding=""):
    return {
        "scope": scope,
        "owner": owner,
        "source": source,
        "kind": kind,
        "binding": binding,
    }


def pair(a, b, ambiguous=False, vote="same"):
    if type(vote) is not str or vote not in ("same", "different", "unknown"):
        raise ValueError("vote must be a single allowed value")
    return {"a": a, "b": b, "ambiguous": ambiguous, "vote": vote}


def anchor(record, quote):
    # Only the speaker's explicit possession qualifies. An actor or target
    # must be present in this exact quote, not only in an adjacent clause.
    if record["mode"] != "report":
        return None
    choices = set()
    for role in ("actor", "target"):
        words = topic(record[role]).split()
        if len(words) < 2 or words[0] != "my" or words[-1] in SKIP:
            continue
        if not all(w.isalpha() for w in words[1:]):
            continue
        if not re.search(r"\b" + r"[\s-]+".join(words) + r"\b", quote.casefold()):
            continue
        head = ALIASES.get(words[-1], words[-1])
        choices.add((head, " ".join(words[1:-1])))
    return next(iter(choices)) if len(choices) == 1 else None


def proposals(scope, msgs, records):
    buckets = defaultdict(list)
    for r in records:
        text = msgs[r["src"]][r["start"] : r["stop"]]
        item = anchor(r, text)
        if item:
            kind, detail = item
            ident = key(r["src"], r["start"])
            buckets[kind].append(
                (ref(scope, "speaker", ident, kind), detail, bool(RISK.search(text)))
            )
    for rows in buckets.values():
        # Avoid a generic description bridging two differently qualified objects.
        variants = {qualifier for _, qualifier, _ in rows if qualifier}
        unsafe = len(variants) > 1 or any(flag for _, _, flag in rows)
        for (a, _, _), (b, _, _) in pairwise(rows):
            yield pair(a, b, unsafe)


def materialize(rows, decisions):
    tracks = {}
    for proposal, decision in zip(rows, decisions, strict=True):
        if decision == "candidate":
            a, b = proposal["a"]["source"], proposal["b"]["source"]
            if b in tracks:
                raise ValueError("fork or cycle")
            tracks[b] = tracks.setdefault(a, "possible/" + a)
        elif decision not in ("review", "reject"):
            raise ValueError("unexpected confirmed identity in unbound corpus")
    return tracks


def experiment(root, work):
    (work / "stores").mkdir()
    with kernel() as gate:

        def policy(scope, msgs, records, folder):
            pairs = list(proposals(scope, msgs, records))
            out = gate(pairs)
            assert not out["held"] and not out["history"]
            decisions = out["decisions"]
            tracks = materialize(pairs, decisions)
            item = {
                "scope": scope,
                "count": len(pairs),
                "outcomes": dict(Counter(decisions)),
                "sha": digest([pairs, decisions]),
            }
            (folder / "policy.json").write_text(json.dumps(item))
            return tracks

        for m in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
            print(*run(root, work, m, policy), flush=True)


if __name__ == "__main__":
    experiment(*map(Path, sys.argv[1:]))
