"""Build topic epochs from user text and input vectors only."""

import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

CUT = re.compile(
    r"(?<=[.!?;])\s+|\s+(?:and then|but then|but|then|and)\s+(?=(?:I\b|we\b|they\b|the\b|it\b|my\b|now\b|later\b))",
    re.IGNORECASE,
)
CUES = [
    (
        "problem",
        r"\b(error|broken|failed|fails|failure|issue|trouble|unable|not working|not fixed|can.t|didn.t work|doesn.t work|snapped)\b",
    ),
    ("plan", r"\b(planning|plan to|want to|going to|will|would like to|should|could|intend)\b"),
    (
        "done",
        r"\b(fixed|resolved|repaired|solved|completed|implemented|succeeded|worked|finished|working now)\b",
    ),
    ("question", r"\?"),
]


def fragments(text):
    bounds = [0] + [m.end() for m in CUT.finditer(text)] + [len(text)]
    for start, end in itertools.pairwise(bounds):
        part = text[start:end].strip()
        if part:
            lo = text.index(part, start)
            yield (
                lo,
                lo + len(part),
                next((k for k, pat in CUES if re.search(pat, part, re.IGNORECASE)), "report"),
            )


def words(text):
    return sorted(set(re.findall(r"\b\w+\b", text.lower())))


def thread(lines, mini, full):
    openers = []
    groups = {}
    events = []
    last = {}
    for i, r in enumerate(lines):
        if openers:
            sim = mini[openers] @ mini[i]
            best = int(np.argmax(sim))
        if not openers or sim[best] < 0.5:
            openers.append(i)
            anchor = i
        else:
            anchor = openers[best]
        t = anchor + 1
        groups.setdefault(t, []).append(i)
        for lo, hi, kind in fragments(r["text"]):
            seq = len(events) + 1
            if t in last:
                last[t]["ends"] = seq
            event = {
                "topic": t,
                "starts": seq,
                "ends": None,
                "kind": kind,
                "source": r["id"],
                "pos": i,
                "lo": lo,
                "hi": hi,
                "detail": r["text"][lo:hi],
            }
            events.append(event)
            last[t] = event
    topics = []
    for t, idx in groups.items():
        vec = full[idx].mean(axis=0)
        text = "\n".join(lines[i]["text"] for i in idx)
        topics.append(
            {
                "topic": t,
                "content": text,
                "words": words(text),
                "vec": (vec / np.linalg.norm(vec)).tolist(),
            }
        )
    return topics, events


def build(lab, split, out):
    src = lab / "embeddings" / split
    rows = [json.loads(v) for v in (src / "rows.jsonl").read_text().splitlines()]
    m3 = np.load(src / "full.npy", mmap_mode="r")
    mini = np.load(src / "mini.npy", mmap_mode="r")
    assert len(rows) == len(m3) == len(mini)
    qs = json.loads((lab / "ordering" / split / "input.json").read_text())["queries"]
    dest = out / split
    dest.mkdir(parents=True, exist_ok=True)
    for j in range(35):
        scope = qs[2 * j]["conv"]
        idx = [i for i, v in enumerate(rows[:-70]) if v["scope"] == scope]
        topics, events = thread([rows[i] for i in idx], mini[idx], m3[idx])
        questions = []
        for n in [2 * j, 2 * j + 1]:
            q = qs[n]
            assert rows[n - 70]["text"] == q["question"] and q["conv"] == scope == rows[n - 70]["scope"]
            questions.append(
                {
                    "scope": scope,
                    "terms": words(q["kw"]),
                    "query": q["kw"],
                    "embedding": m3[n - 70].tolist(),
                }
            )
        data = {"scope": scope, "topics": topics, "events": events, "questions": questions}
        (dest / f"{j:02}.json").write_text(json.dumps(data, allow_nan=False))
        print(split, j, len(topics), len(events), flush=True)


if __name__ == "__main__":
    for s in ("500K", "1M"):
        build(Path(sys.argv[1]), s, Path(sys.argv[2]))
