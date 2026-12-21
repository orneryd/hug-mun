"""Exploratory. Require a reporting construction, then match within its scope."""

import re
import sys
from pathlib import Path

from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from reader import load

from lineage import EDIT, FIRST, QUOTE, Claim, parse, probe
from trace_index import run

MARK = re.compile(
    r"(?:^|(?<=[.!?])\s+)(?:(?:i(?: am|'m) |we are )?(?:only repeating|relaying|quoting|passing along)|(?:the earlier note reads|the earlier report says|the message said|they said|i was told|as previously reported|as reported|in summary|to sum up|recap|summary|as (?:we|you|i) (?:said|mentioned|discussed)))\b",
    re.IGNORECASE,
)
SHIFT = re.compile(r"(?:[.!?]\s+|\s+(?:but|however|whereas)\s+)", re.IGNORECASE)
REQUEST = re.compile(
    r"^(?:who|what|why|how|can|could|would|should|please|do you|will you|i want to|i plan to|let.s)\b",
    re.IGNORECASE,
)
HEADER = re.compile(r"^(?:summary|recap)\b", re.IGNORECASE)


def scope(t):
    original = parse(t)
    s = t.strip()
    if REQUEST.search(s) or s.endswith("?"):
        return Claim("request", s, True)
    if original.role == "change":
        return original
    q = QUOTE.search(s)
    if q and original.role in {"quote", "mixed"}:
        return original
    m = MARK.search(s)
    if not m:
        return (
            original
            if original.role in {"firsthand", "unmarked"}
            else Claim("unbound", s, True)
        )
    tail = s[m.end() :]
    if HEADER.search(m[0].strip()) and not tail.lstrip().startswith(":"):
        return Claim("unbound", s, True)
    body = tail.lstrip(" ,:-.")
    nested = MARK.match(body)
    if nested and nested[0].casefold() == "they said":
        body = body[nested.end() :].lstrip(" ,:-.")
    parts = SHIFT.split(body, maxsplit=1)
    focus = parts[0].strip()
    if not focus or EDIT.search(focus):
        return Claim("unbound", s, True)
    own = bool(s[: m.start()].strip() or len(parts) > 1 or FIRST.search(s))
    return Claim("summary" if original.role == "summary" else "relay", focus, own)


def controls(notes, base, out):
    verify(notes, out, "inputs-seal.csv", "source-traces")
    folder = out / "focused"
    folder.mkdir(exist_ok=True)
    (folder / "probe").symlink_to(base / "graph/probe")
    data = []
    with graph(folder) as execute:
        for uid, (history, text) in load(out / "inputs.json").items():
            before = {chr(65 + i): (i + 1, t) for i, t in enumerate(history)}
            rec = probe(execute, before, text, len(history) + 1, scope)
            data.append(
                {
                    "id": uid,
                    "role": rec["role"],
                    "own": int(rec["own"]),
                    "paths": rec["paths"],
                    "guided": rec["guided"] or "",
                    "guarded": rec["guarded"] or "",
                }
            )
    save(out / "focused.csv", data)
    save(
        out / "focus-seal.csv",
        [{"file": "focused.csv", "sha256": sha(out / "focused.csv")}],
    )


if __name__ == "__main__":
    s, notes, prior, out = map(Path, sys.argv[1:])
    controls(notes, prior / "base", out)
    run(s, notes, prior, out / "focused", scope)
