"""Materialize co-reporting separately from three directed claims."""

import itertools
import json
import re
import sys
from pathlib import Path

from clauses import NOTES, csv_rows
from dual_graph import build, gate
from dual_infer import evidence, observations
from reader import digest, load

CO = "CO_MORBID"
BEFORE = "PRECEDES"
RESULT = "RESULTED_IN"
CAUSE = "CAUSED"
DIRECTED = (BEFORE, RESULT, CAUSE)
# A positional conjunction or raw change verb is insufficient for CAUSE.
ORDER = re.compile(
    r"^(?:(?:and|but)\s+)?(?:then\b|after(?:wards?| that)\b|subsequently\b|later\b|next,)"
)
REVERSE = re.compile(
    r"\b(?:before that|earlier|previously|prior to that|at the same time|simultaneously)\b"
)
CAUSAL = re.compile(
    r"^(?:(?:and|but)\s+)?(?:(?:which|that|this|doing so)\s+(?:directly\s+)?(?:caused|led to|resulted in)\s+\S|(?:as a (?:direct )?result|consequently),?\s+\S|(?:thereby|causing|resulting in)\s+\S)"
)
UNSURE = re.compile(
    r"\b(?:if|maybe|possibly|perhaps|might|may|could|would|should|probably|hypothetically|example|unsure|uncertain|not sure|suppose|assume)\b|[?`]"
)
PREFIX = re.compile(
    r"^(?:(?:but|and|yet|however|then|so|unfortunately|fortunately)[, ]+)*"
)
REF = r"(?:(?:it|this|that|they|the (?:attempt|fix|change|repair|operation|test|process|update))\s+)?"
OUTCOMES = {
    "F": re.compile(
        "^"
        + REF
        + r"(?:failed|was unsuccessful|didn't (?:work|help|succeed|resolve|fix)|did not (?:work|help|succeed|resolve|fix)|didn't seem to work|isn't working|wasn't working|still doesn't work|(?:is|was) not working)\b|^it's not working\b"
    ),
    "S": re.compile("^" + REF + r"(?:succeeded|worked|was successful|passed)\b"),
    "P": re.compile(
        "^"
        + REF
        + r"(?:(?:only )?(?:partially|partly) (?:worked|succeeded)|had mixed results)\b|^with mixed results\b"
    ),
    "Z": re.compile(
        "^"
        + REF
        + r"(?:stayed the same|remained unchanged|had no (?:effect|impact)|made no difference|didn't change)\b|^nothing changed\b"
    ),
}


def cues(a, b):
    left = a.strip().lower().replace("’", "'")
    right = b.strip().lower().replace("’", "'").lstrip(",; ")
    order = bool(ORDER.match(right) or re.search(r"\b(?:and )?then[, ]*$", left))
    causal = bool(CAUSAL.match(right))
    body = PREFIX.sub("", right)
    results = [k for k, pattern in OUTCOMES.items() if pattern.search(body)]
    if not (order or causal or results):
        return None
    if results:
        for k in evidence(right):
            if k in "SFZP" and k not in results and not (k == "S" and "P" in results):
                results.append(k)
    return {
        "thenCue": order,
        "directCause": causal,
        "results": results,
        "reverseCue": bool(REVERSE.search(right)),
        "uncertain": bool(
            UNSURE.search(left + " " + right)
            or re.search(r"\b(?:as|to|the|a|an)$", right)
        ),
    }


def candidate(p):
    return {
        "pair": p,
        **(
            cues(p["a"]["text"], p["b"]["text"])
            or {
                "thenCue": False,
                "directCause": False,
                "results": [],
                "reverseCue": False,
                "uncertain": False,
            }
        ),
    }


def scan(scope, meta, root, oc, dual, prior, votes, folder):
    original = load(dual / "pairs" / (scope + ".json"))["items"]
    known = {(p["a"]["id"], p["b"]["id"]): p for p in original}
    groups = load(prior / "stores" / scope / "groups.json")
    records = []
    count = 0
    for a, b in itertools.pairwise(observations(scope, root, oc, meta)):
        if a["turn"] != b["turn"]:
            continue
        count += 1
        key = (a["id"], b["id"])
        old = known.pop(key, None)
        if old is None and not cues(a["text"], b["text"]):
            continue
        x, y = groups.get(key[0]), groups.get(key[1])
        p = {
            "a": a,
            "b": b,
            "support": evidence(b["text"]),
            "apart": bool(x and y and x[0] == y[0] and x != y),
            "id": digest([scope, *key]),
        }
        if old is not None:
            assert all(old[k] == v for k, v in p.items())
        p.update(
            matched=old is not None, vote=votes[p["id"]] if old is not None else "N"
        )
        records.append(p)
    assert not known
    (folder / (scope + ".json")).write_text(
        json.dumps({"adjacent": count, "pairs": records})
    )
    return records


def project(records, apply):
    for start in range(0, len(records), 128):
        batch = records[start : start + 128]
        queries = [candidate(p) for p in batch]
        for p, c, labels in zip(batch, queries, apply(queries), strict=True):
            assert labels == sorted(set(labels)) and (not labels or CO in labels)
            assert (CO in labels) == (not p["apart"])
            yield {
                "id": p["id"],
                "left": p["a"]["id"],
                "right": p["b"]["id"],
                "matched": p["matched"],
                "apart": p["apart"],
                "vote": p["vote"],
                "results": "".join(c["results"]),
                "types": "|".join(labels),
                "linked": "Y" if labels else "N",
            }


def run(work, root, oc, dual, prior):
    folder = work / "candidates"
    folder.mkdir(exist_ok=True)
    rows = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    votes = {
        r["id"]: r["context"] for r in csv_rows(NOTES / "chain-context" / "links.csv")
    }

    def provide(scope):
        return scan(scope, rows[scope], root, oc, dual, prior, votes, folder)

    with gate("relations") as apply:
        build(
            work,
            root,
            oc,
            None,
            provider=provide,
            projector=lambda rows: list(project(rows, apply)),
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
