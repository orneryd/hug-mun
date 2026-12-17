"""Build derived evidence only after all requested outputs exist."""

import csv
import hashlib
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from point import cases
from run import CUE, request


def numeric(text):
    clean = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    return {Decimal(v) for v in re.findall(r"[0-9]+(?:\.[0-9]+)?", clean)}


def ids(obj):
    if isinstance(obj, (str, int)):
        obj = [obj]
    if not isinstance(obj, list) or any(type(v) not in (str, int) for v in obj):
        return set()
    return {str(v) for v in obj}


def targets(q, turns, hits):
    labels = q.get("source_chat_ids")
    if not isinstance(labels, dict) or not (new := ids(labels.get("updated_info"))):
        return "unlabeled", "", 0
    lookup = {}
    for i, t in enumerate(turns, 1):
        lookup.setdefault(str(t["id"]), []).append((i, t["role"]))
    if not new <= lookup.keys():
        return "missing", "", 0
    if any(len(lookup[t]) != 1 for t in new):
        return "ambiguous", "", 0
    if any(lookup[t][0][1] != "user" for t in new):
        return "nonuser", "", 0
    wanted = {lookup[t][0][0] for t in new}
    gold = "".join(tag for tag, i, _ in hits if i in wanted)
    return "valid", gold, int(bool(new & ids(labels.get("original_info"))))


def row(key, q, turns, hits, output):
    reason, gold, shared = targets(q, turns, hits)
    actual = numeric(q["answer"])
    order = sorted(hits, key=lambda h: h[1])
    timeline = "".join(tag for tag, _, _ in order)
    cues = "".join(tag for tag, _, s in order if CUE.search(s))
    result = {
        "case": key,
        "eligibility": reason,
        "updated": gold,
        "shared": shared,
        "chronological": timeline,
        "cues": cues,
        "positions": " ".join(str(i) for _, i, _ in hits),
        "numeric": int(bool(actual)),
        "visible": int(
            bool(actual) and actual <= numeric("\n".join(t for _, _, t in hits))
        ),
    }
    # Keep exact equality auditable without storing excerpts or literal answers.
    symbols = {}

    def mask(numbers):
        return ".".join(
            sorted(symbols.setdefault(x, str(len(symbols))) for x in sorted(numbers))
        )

    result["reference"] = mask(actual)
    for arm in ["rank", "time", "point"]:
        item = json.loads((output / f"{key}-{arm}.json").read_text())
        input_hits = hits
        if arm == "point":
            result["db"] = item["selected"]
            assert result["db"] == max(hits[:3], key=lambda t: t[1], default=("?",))[0]
            input_hits = [hit for hit in hits if hit[0] == result["db"]]
        body = request(q["question"], input_hits, arm != "rank")
        assert item["hash"] == hashlib.sha256(body).hexdigest()
        tag = item.get("tag", "?")
        result[arm] = tag
        result[arm + "_status"] = item["status"]
        result[arm + "_input"] = item["usage"]["prompt_tokens"]
        result[arm + "_output"] = item["usage"]["completion_tokens"]
        result[arm + "_sha"] = item["hash"]
        raw = item.get("numbers", "")
        values = numeric(raw)
        result[arm + "_numbers"] = mask(values)
        result[arm + "_split"] = mask(
            set().union(*(numeric(x) for x in raw.split(",")))
        )
        result[arm + "_match"] = int(
            bool(actual) and item["status"] == "stop" and values == actual
        )
        selected = next((s for k, _, s in input_hits if k == tag), "")
        result[arm + "_grounded"] = int(bool(values) and values <= numeric(selected))
    return result


def build(folder, large, output, file):
    rows = [
        row(key, q, turns, hits, output) for key, q, turns, hits in cases(folder, large)
    ]
    assert len(rows) == 160
    with file.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
