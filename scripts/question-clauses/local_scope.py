"""An exploratory parallel reading. Original qualifications remain available."""

import json
import re
import sys
from pathlib import Path

from dated_clause import HYP, NEG, QUESTION, REVIEW
from parse_dates import parse

TAIL = re.compile(
    r"[,;—]\s*(?:(?:and|so|but)\s+)?(?=(?:what|which|why|when|where|how|should|would|can|could|do|did|does|was|were|is|are|will|has|have)\b)",
    re.IGNORECASE,
)
RISK = re.compile(
    r"\b(?:if|unless|assuming|suppose|imagine|wish|maybe|perhaps|hypothetical|rumou?r|denied|incorrect|mistaken|thought|think|believe|said|reported|seems?)\b|[“”\"]",
    re.IGNORECASE,
)


def local(frame, text, tokens):
    prior = frame["mode"]
    pred = frame["predicate"]
    if pred is None or prior == "metadata":
        return prior
    v = next(i for i, t in enumerate(tokens) if t[0] == pred[0])
    start, _verb, _lemma, tag, dep, _parent = tokens[v]
    end = frame["span"][1]
    children = [t for t in tokens if t[5] == v and t[0] != start]
    if any(t[4] == "neg" for t in children):
        return "negative_or_cancelled"
    if any(t[4] == "mark" and t[1].lower() in {"if", "unless"} for t in children):
        return "conditional"
    marks = [
        t
        for t in children
        if t[4] == "mark"
        and t[1].lower() in ("because", "since", "when", "after", "before", "while")
    ]
    if marks and dep == "advcl":
        clause = text[min(t[0] for t in marks) : max(end, pred[1])]
        if not (
            NEG.search(clause)
            or REVIEW.search(clause)
            or RISK.search(clause)
            or HYP.search(clause)
        ):
            return "embedded"
    if dep in ("relcl", "acl") and prior == "question":
        return "presupposed"
    tail = TAIL.search(text, end)
    if (
        not tail
        or pred[1] > tail.start()
        or tag not in ("VBD", "VBN")
        or frame["role"] not in ("completed", "occurred")
    ):
        return prior
    prefix = text[: tail.start()]
    if (
        RISK.search(prefix)
        or NEG.search(prefix)
        or REVIEW.search(prefix)
        or QUESTION.match(prefix.strip())
        or "?" in prefix
    ):
        return prior
    if not frame["subjects"] or dep in ("acl", "relcl", "ccomp", "advcl", "xcomp"):
        return prior
    if any(t[3] == "MD" for t in tokens if t[0] < tail.start()):
        return prior
    if dep == "conj" and not re.search(
        r"\b(?:and|but|so)\s+(?:I|we|they|he|she)\b", text[:start], re.IGNORECASE
    ):
        return prior
    if prior in ("question", "presupposed") or (dep == "conj" and prior == "embedded"):
        return "statement"
    return prior


def main(parent, out):
    traces = dict(map(json.loads, (parent / "tokens.jsonl").read_text().splitlines()))
    plans = json.loads((parent / "plans.json").read_text())
    fragments = sorted(
        {
            r["text"]
            for ps in plans.values()
            for p in ps
            if p["operation"] == "interval"
            for r in p["requests"]
        }
    )
    verbs = {
        s: next(
            (
                t[2].lower()
                for t in ts
                if t[3].startswith("VB") and t[2] not in ("be", "do", "have")
            ),
            None,
        )
        for s, ts in zip(fragments, parse(fragments), strict=True)
    }
    (out / "request-verbs.json").write_text(json.dumps(verbs))
    (out / "typed").mkdir()
    for path in sorted((parent / "typed").glob("*.json")):
        rows = json.loads(path.read_text())
        frames = json.loads((parent / "frames" / path.name).read_text())
        for pos, f in frames.items():
            row = rows[int(pos)]
            row[4] = local(f, row[6], traces[row[6]])
        (out / "typed" / path.name).write_text(json.dumps(rows))
    (out / "plans.json").write_bytes((parent / "plans.json").read_bytes())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
