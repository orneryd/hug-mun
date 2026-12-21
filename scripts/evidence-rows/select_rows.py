"""Rank possible addresses. No approval, world selection or truth inference."""

import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fields_ingest import stem

from intake import BLOCK, extract

IGNORE = {
    "a",
    "an",
    "the",
    "is",
    "am",
    "was",
    "were",
    "it",
    "their",
    "our",
    "to",
    "me",
    "i",
    "my",
    "on",
    "in",
    "of",
    "and",
    "or",
    "that",
    "at",
    "you",
    "they",
    "we",
    "has",
    "had",
    "before",
    "from",
    "which",
    "what",
    "would",
    "with",
    "have",
    "time",
    "can",
    "should",
    "between",
    "when",
    "after",
    "did",
    "how",
    "long",
    "much",
    "many",
    "days",
    "day",
    "months",
    "month",
    "weeks",
    "years",
    "by",
    "there",
    "do",
    "during",
    "for",
    "until",
}
WORDS = re.compile(r"[\w]+")
HELP = re.compile(
    r"[,;—]\s*(?:(?:and|so)\s+)?(?:could|would|can|will) you\b", re.IGNORECASE
)


def terms(s):
    return frozenset(stem(x) for x in WORDS.findall(s.lower()) if x not in IGNORE)


def prefix_role(row):
    _, kind, _, role, issue, _, text, _a, b = row
    if kind != "date" or issue != "qualified":
        return role
    m = HELP.search(text)
    if not m or m.start() < b:
        return role
    pre = text[: m.start()].strip()
    if BLOCK.search(pre) or not re.match(r"^(?:I|We|My|Our|The)\s", pre, re.IGNORECASE):
        return role
    fields = [f for f in extract(pre) if f[0] == "date"]
    if len(fields) != 1 or fields[0][1] != row[2]:
        return role
    return fields[0][2]


class Bank:
    def __init__(self, fields):
        self.fields = fields
        self.index = defaultdict(set)
        self.roles = []
        self.counts = Counter()
        for j, row in enumerate(fields):
            self.roles.append(prefix_role(row))
            self.counts[(row[1], row[3], row[4], self.roles[-1])] += 1
            if row[4] == "report_clock":
                continue
            text, a, b = row[6:]
            for w in terms(text[:a] + " " + text[b:]):
                self.index[row[1], w].add(j)

    def query(self, req, kind, base, guided, limit=5):
        scores = Counter()
        for w in sorted(terms(req["text"])):
            bucket = self.index.get((kind, w), ())
            gain = math.log1p(len(self.fields) / (1 + len(bucket)))
            for j in bucket:
                scores[j] += gain
        positions = {k: i for i, k in enumerate(guided)}
        eligible = set(base)
        # Rank by question overlap. Traversal order resolves equal scores only.
        ordered = sorted(
            scores,
            key=lambda j: (
                -scores[j],
                positions.get(self.fields[j][0], len(positions)),
                j,
            ),
        )
        result = {}
        for name, allowed in [
            ("base", eligible),
            ("guided", set(guided)),
            ("all", None),
        ]:
            ids = [
                j for j in ordered if allowed is None or self.fields[j][0] in allowed
            ]
            top = ids[:limit]
            values = {self.fields[j][2] for j in ids}
            result[name] = {
                "total": len(ids),
                "distinct": len(values),
                "omitted": len(ids) - len(top),
                "picks": top,
            }
        return result


def run(out):
    plans = json.loads((out / "plans.json").read_text())
    counts = Counter()
    with (out / "choices.jsonl").open("x") as f:
        for line in (out / "native.jsonl").open():
            g = json.loads(line)
            bank = Bank(g["fields"])
            counts.update(bank.counts)
            rows = []
            for plan, hits in zip(plans.pop(g["scope"]), g["answers"], strict=True):
                assert len(hits["base"]) == 24
                pieces = []
                for req in plan["requests"]:
                    if plan["field"] == "report":
                        pieces.append(
                            {
                                "status": "unsupported"
                                if plan["operation"] == "unparsed"
                                else "mentions_only",
                                "sources": hits["guided"][:5],
                            }
                        )
                    else:
                        pieces.append(
                            bank.query(req, plan["field"], hits["base"], hits["guided"])
                        )
                rows.append(pieces)
            print(
                json.dumps({"scope": g["scope"], "choices": rows, "roles": bank.roles}),
                file=f,
            )
    assert not plans
    from measure import save

    save(
        out / "intake.csv",
        [
            {"kind": k[0], "role": k[1], "issue": k[2], "prefix_role": k[3], "count": n}
            for k, n in sorted(counts.items())
        ],
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
