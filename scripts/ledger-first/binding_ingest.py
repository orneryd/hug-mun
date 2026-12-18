"""Source-anchored, local measurement proposals. No queries, labels or answer keys."""

import gzip
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

from clauses import NOTES, csv_rows
from clock_dates import STAMP, M, civil
from dual_graph import gate
from measure import save, sha
from reader import digest, load

UNITS = {}
for unit, factor, aliases in [
    ("ratio", ".01", "% percent"),
    ("s", ".001", "ms milliseconds millisecond"),
    ("s", "1", "s seconds second sec"),
    ("s", "60", "min minute minutes"),
    ("s", "3600", "h hour hours hr hrs"),
    ("s", "86400", "day days"),
    ("kg", "1", "kg kilograms kilogram"),
    ("kg", ".001", "g grams gram"),
    ("m", "1", "m meters meter metres metre"),
    ("m", "1000", "km kilometers kilometres"),
    ("m", ".01", "cm"),
    ("m", ".001", "mm"),
    ("bytes", "1", "byte bytes"),
    ("bytes", "1000000", "mb"),
    ("bytes", "1000000000", "gb"),
    ("USD", "1", "usd"),
    ("EUR", "1", "€ eur"),
    ("GBP", "1", "£ gbp"),
    ("dollar", "1", "$ dollar dollars"),
    ("requests/s", "1", "requests/s req/s rps"),
]:
    for a in aliases.split():
        UNITS[a] = (unit, Decimal(factor))
UNIT = re.compile(
    r"^\s*("
    + "|".join(re.escape(x) for x in sorted(UNITS, key=len, reverse=True))
    + r")(?!\w)",
    re.IGNORECASE,
)
METRICS = [
    "cost",
    "price",
    "budget",
    "balance",
    "revenue",
    "income",
    "profit",
    "savings",
    "expenses",
    "latency",
    "duration",
    "time",
    "coverage",
    "accuracy",
    "precision",
    "recall",
    "rate",
    "progress",
    "completion",
    "efficiency",
    "uptime",
    "growth",
    "percentage",
    "distance",
    "length",
    "height",
    "weight",
    "size",
    "capacity",
    "usage",
    "throughput",
]
NAME = r"\b(" + "|".join(METRICS) + r")\b"
LEFT = re.compile(
    NAME
    + r"(?:\s+(?:is|of|was|at|to|now|currently|has|been|reached|updated|changed|increased|decreased|from|by|about|equals|stood|dropped|fell|rose|set|averaged|around|approximately|remains|improved|reduced|went)){0,6}\s*[:=]?\s*$",
    re.IGNORECASE,
)
RIGHT = re.compile(r"^\s*(?:of\s+|in\s+)?" + NAME, re.IGNORECASE)
COUNT = re.compile(r"^\s+([a-z][a-z-]{1,28}s)\b", re.IGNORECASE)
RATE = re.compile(r"^\s*(?:/|per\b)\s*([a-z]+)\b", re.IGNORECASE)
PERIODS = {
    alias: unit
    for unit, aliases in [
        ("s", "s sec second seconds"),
        ("min", "min minute minutes"),
        ("h", "h hr hour hours"),
        ("day", "day days"),
    ]
    for alias in aliases.split()
}
NOTCOUNT = {
    "weeks",
    "months",
    "years",
    "was",
    "has",
    "its",
    "this",
    "is",
    "as",
    "versus",
    "less",
    "means",
    "times",
    "others",
    "various",
    "his",
    "always",
    "costs",
    "shows",
    "allows",
    "fits",
    "looks",
    "makes",
    "gives",
    "seems",
    "needs",
    "takes",
    "uses",
    "requires",
    "plus",
    "status",
    "thanks",
    "works",
}
ID = re.compile(
    r"(?:[/#]|\b(?:v|version|id|build|release|revision|port|model)\s*[:=-]?\s*)$",
    re.IGNORECASE,
)
PARTIAL = re.compile(
    rf"\b(?:{M}\s+\d{{1,2}}(?:st|nd|rd|th)?|\d{{1,2}}[/-]\d{{1,2}}(?:[/-]\d{{2,4}})?|(?:19|20)\d{{2}})\b",
    re.IGNORECASE,
)
INTENT = re.compile(
    r"\b(?:target(?:ing)?|goal|aim(?:ing)?|propos(?:e|ing|al)|hypothetical|example|planned|expect|expected|estimate|estimated|forecast|wish|proposed|possible|potential|assume)\b",
    re.IGNORECASE,
)
DELTA = re.compile(
    r"\b(?:by|increase of|decrease of|difference of|reduction of|grew|increased|decreased|fell|rose)\s*$",
    re.IGNORECASE,
)
PRIOR = re.compile(
    r"\b(?:from|formerly|previously|originally|used to be)\s*$", re.IGNORECASE
)
DATESIG = re.compile(
    r"\b(since|effective(?: from)?|valid from|as of|on|from|until|before|through|to)\s*$",
    re.IGNORECASE,
)


def period(text):
    marks = list(STAMP.finditer(text))
    if not marks:
        return 0, 0
    intervals = []
    for m in marks:
        cue = DATESIG.search(text[: m.start()])
        if not cue:
            return 0, 0
        try:
            intervals.append((cue[1].casefold(), civil(m[0])))
        except ValueError:
            return 0, 0
    kind, first = intervals[0]
    if len(intervals) == 1 and kind in {"on", "as of"}:
        return first, first + 1
    if kind not in {"since", "from", "effective", "effective from", "valid from"}:
        return 0, 0
    if len(intervals) == 1:
        return first, 0
    if len(intervals) == 2 and intervals[1][0] in {"until", "before", "through", "to"}:
        return first, intervals[1][1] + int(intervals[1][0] == "through")
    return 0, 0


def parse(text, start, end, raw):
    pre, post = text[:start], text[end:]
    if any(
        m.start() < end and start < m.end()
        for exp in (STAMP, PARTIAL)
        for m in exp.finditer(text)
    ):
        return "date", "", "", raw
    if re.search(r"\d\.$", pre) or (
        re.fullmatch(r"[1-5]\d{2}", raw)
        and re.search(
            r"\b(?:api|http|https|status(?: code)?|response code)\s*[:=]?\s*$",
            pre,
            re.IGNORECASE,
        )
    ):
        return "identifier", "", "", raw
    if ID.search(pre) or (pre and pre[-1].isalnum()) or re.match(r"^\.\d", post):
        return "identifier", "", "", raw
    money = re.search(r"([$€£])\s*$", pre)
    if money:
        pre = pre[: money.start()]
    suffix = UNIT.match(post)
    token = money[1] if money else suffix[1].casefold() if suffix else ""
    if suffix:
        post = post[suffix.end() :]
    noun = COUNT.match(post)
    tail = post[noun.end() :] if noun and noun[1].lower() not in NOTCOUNT else post
    if re.match(r"^\s*(?:/|per\b)", tail, re.IGNORECASE):
        period_match = RATE.match(tail)
        denominator = PERIODS.get(period_match[1].lower()) if period_match else None
        if (
            not denominator
            or not noun
            or token
            or money
            or re.match(r"^\s*/", tail[period_match.end() :])
        ):
            return "unbound", "", "", raw
        relation = (
            "prior" if PRIOR.search(pre) else "delta" if DELTA.search(pre) else "level"
        )
        return (
            relation,
            "throughput",
            noun[1].lower() + "/" + denominator,
            raw.replace(",", ""),
        )
    before = LEFT.search(pre)
    after = RIGHT.match(post)
    if money and suffix or before and after and before[1].lower() != after[1].lower():
        return "ambiguous", "", "", raw
    relation = (
        "prior" if PRIOR.search(pre) else "delta" if DELTA.search(pre) else "level"
    )
    if not token:
        match = COUNT.match(post)
        if (
            match
            and match[1].lower() not in NOTCOUNT
            and not before
            and not after
            and raw.isdigit()
        ):
            return (
                ("count" if relation == "level" else relation),
                "count/" + match[1].lower(),
                "count",
                str(int(raw)),
            )
        return "unbound", "", "", raw
    unit, factor = UNITS[token]
    value = Decimal(raw.replace(",", "").replace("−", "-")) * factor
    metric = (before or after)[1].lower() if before or after else ""
    if not metric:
        return "unbound", "", unit, raw
    return relation, metric, unit, format(value.normalize(), "f")


def facts(scope, k, obs, row, text):
    lo, hi = period(text)
    for start, end, raw, *_ in row["values"]:
        relation, metric, unit, value = parse(text, start, end, raw)
        yield {
            "scope": scope,
            "source": k,
            "subject": obs["subject"],
            "report": obs["recorded"],
            "first": lo,
            "stop": hi,
            "revises": "",
            "metric": metric,
            "unit": unit,
            "value": value,
            "relation": relation,
            "direct": bool(metric),
            "asserted": row["reported"]
            and not row["negative"]
            and not INTENT.search(text),
            "exact": 0 <= start < end <= len(text) and text[start:end] == raw,
        }


def req(f, day=0, known=None, previous=None):
    return {
        "fact": f,
        "day": day,
        "known": f["report"] if known is None else known,
        "previous": previous,
    }


def ingest(prev, pr, root, lab, out):
    seals = {r["scope"]: r for r in csv_rows(NOTES / "shared-events" / "stores.csv")}
    sources = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    summary = []
    review = []
    seen = {
        r["source_prefix"] for r in csv_rows(NOTES / "event-properties" / "sample.csv")
    }
    with gate("binding") as apply:
        for r in csv_rows(NOTES / "event-properties" / "stores.csv"):
            scope = r["scope"]
            old = prev / "stores" / (scope + ".json.gz")
            index = pr / "stores" / old.name
            src = root / "inputs" / (scope + ".json")
            assert (
                sha(old) == seals.pop(scope)["records_sha"]
                and sha(index) == r["index_sha"]
                and sha(src) == sources.pop(scope)["input_sha"]
            )
            msgs = dict(load(src))
            obs = json.loads(gzip.decompress(old.read_bytes()))
            records = json.loads(gzip.decompress(index.read_bytes()))
            store = {}
            totals = Counter()
            pending = []

            def flush(pending=pending, store=store, totals=totals):
                if not pending:
                    return
                for f, (eligible, (visible, (conflict, replaces))) in zip(
                    pending, apply([req(f) for f in pending]), strict=True
                ):
                    assert f["exact"] and not conflict and not replaces
                    totals[f["relation"]] += 1
                    totals["admitted"] += eligible
                    totals["dated"] += bool(visible and f["first"])
                    totals["visible"] += visible
                    store.setdefault(f["source"], []).append([f, eligible, visible])
                pending.clear()

            for k, row in records.items():
                if not row["values"]:
                    continue
                a = obs[k]
                text = msgs[a["recorded"]][a["offset"] : a["stop"]]
                pending.extend(facts(scope, k, a, row, text))
                if len(pending) >= 512:
                    flush()
            flush()
            for k, values in store.items():
                token = digest([scope, k])[:12]
                if token in seen or any(x[2] for x in values):
                    review.append((token, scope, k, token in seen))
            assert sum(map(len, store.values())) == int(r["literals"])
            target = lab / "stores" / old.name
            target.write_bytes(
                gzip.compress(
                    json.dumps(store, separators=(",", ":")).encode(),
                    compresslevel=2,
                    mtime=0,
                )
            )
            summary.append(
                {
                    "scope": scope,
                    "literals": int(r["literals"]),
                    **{
                        k: totals[k]
                        for k in (
                            "date",
                            "identifier",
                            "ambiguous",
                            "unbound",
                            "level",
                            "count",
                            "delta",
                            "prior",
                            "admitted",
                            "visible",
                            "dated",
                        )
                    },
                    "index_sha": sha(target),
                }
            )
            print(scope, flush=True)
    assert len(summary) == 100 and not seals and not sources
    save(out / "stores.csv", summary)
    sample = (
        sorted(x for x in review if x[3]) + sorted(x for x in review if not x[3])[:20]
    )
    assert len(sample) == 32
    for token, scope, k, old in sample:
        values = json.loads(
            gzip.decompress((lab / "stores" / (scope + ".json.gz")).read_bytes())
        )[k]
        a = json.loads(
            gzip.decompress((prev / "stores" / (scope + ".json.gz")).read_bytes())
        )[k]
        text = dict(load(root / "inputs" / (scope + ".json")))[a["recorded"]][
            a["offset"] : a["stop"]
        ]
        print(
            token,
            [
                (
                    f["value"],
                    f["unit"],
                    f["metric"],
                    f["relation"],
                    f["first"],
                    f["stop"],
                )
                for f, _, ok in values
                if ok
            ],
            repr(text[:280]),
            flush=True,
        )


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
