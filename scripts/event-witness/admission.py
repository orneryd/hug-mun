"""Question-blind, history-local mention ledger. All candidates remain provisional."""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from contribution import features
from cover import NEG
from dialogue_pack import chats
from examples import NOTES
from inventory import addresses
from local_score import parts
from measure import save
from reports import table

# A strict, sparse candidate key. An identical dated action is still a lead.
ACTION = re.compile(
    r"\b(?:[a-z]{3,}ed|went|gave|took|got|made|sent|bought|paid|sold|met|saw|won|lost|left|ran|did|read|says|said|came|broke|wrote|built|found)\b",
    re.IGNORECASE,
)
DATE = re.compile(
    r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4})\b",
    re.IGNORECASE,
)
QUOTE = re.compile(r'^(?:>\s*|["“])')
REVISION = re.compile(r"^(?:correction|actually|amendment|retraction)\b", re.IGNORECASE)


def content(clause):
    return QUOTE.sub("", clause).rstrip('"”').strip()


def rows(key, text, parent=None, relay=False, prior=None, stats=None):
    """A nested source address is (scope, message, start, end). No global IDs."""
    stats = stats if stats is not None else Counter()
    lookup = defaultdict(list)
    if prior:
        for fragment, row in prior:
            lookup[content(fragment)].append(row)
    offset = 0
    for clause in parts(text):
        start = text.index(clause, offset)
        offset = start + len(clause)
        f = features(clause)
        norm = content(clause)
        action = ACTION.search(norm)
        dated = bool(
            action and DATE.search(norm) and not f.asks and not REVISION.search(norm)
        )
        mention = [key, start, offset]
        event = ["dated", norm] if dated else ["local", *mention]
        root = mention
        mode = (
            "question" if f.asks else "revision" if REVISION.search(norm) else "mention"
        )
        matches = lookup.get(norm, ())
        substantial = len(f.words) >= 3
        if matches and substantial and mode == "mention":
            if len(matches) != 1:
                stats["ambiguous"] += 1
            else:
                event = matches[0][2]
                mode = "echo"
                if relay or QUOTE.match(clause):
                    root = matches[0][3]
                    mode = "copy"
        if relay and mode != "copy":
            # Dependence on an earlier report does not transfer its exact fields.
            mode = "relay_" + mode
        negative = bool(NEG.search(clause))
        values = [] if f.asks else sorted(f.details)
        stats.update(
            pieces=1,
            terms=len(f.words),
            details=len(values),
            dated=int(dated),
            action=int(bool(action)),
            copies=int(mode == "copy"),
            echoes=int(mode == "echo"),
        )
        yield (
            clause,
            [
                start,
                offset,
                event,
                root,
                mode,
                sorted(f.words),
                values,
                f.qualified,
                negative,
                action.group().lower() if action else None,
            ],
        )


def write_scope(dest, scope, docs, pairs, relay=False):
    parents = {b: a for a, b in pairs}
    assert len(parents) == len(pairs)
    keep = set(parents.values())
    cache = {}
    stats = Counter()
    with gzip.GzipFile(
        filename=str(dest / (scope + ".gz")), mode="wb", compresslevel=1, mtime=0
    ) as stream:
        for key, doc in docs.items():
            parent = parents.get(key)
            if parent is not None:
                assert parent in cache
            text = doc["content"]
            items = list(
                rows(
                    key,
                    text,
                    parent,
                    relay and parent is not None,
                    cache.get(parent),
                    stats,
                )
            )
            if key in keep:
                cache[key] = items
            record = [
                scope,
                key,
                doc["role"],
                doc.get("time_anchor"),
                parent,
                hashlib.sha256(text.encode()).hexdigest(),
                [r for _, r in items],
            ]
            stream.write(json.dumps(record, separators=(",", ":")).encode() + b"\n")
    return dict(
        scope=scope,
        messages=len(docs),
        links=len(parents),
        **{
            k: stats[k]
            for k in (
                "pieces",
                "terms",
                "details",
                "dated",
                "action",
                "copies",
                "echoes",
                "ambiguous",
            )
        },
    )


def pairs(x, name):
    return [
        json.loads(row["form"])
        for row in json.loads((x / "streams" / name).read_text())
    ]


def run(s, x, out):
    dest = out / "ledger"
    dest.mkdir()
    totals = []
    for scope, ts, _ in chats(s, False):
        _, docs = addresses(ts)
        totals.append(write_scope(dest, scope, docs, pairs(x, scope + ".json")))
    raw = table(NOTES / "reports.csv")
    docs = {
        k: {
            "content": r["text"],
            "role": r["source"],
            "time_anchor": int(r["received"]),
        }
        for k, r in sorted(
            raw.items(), key=lambda item: (int(item[1]["received"]), item[0])
        )
    }
    # Process in receipt order once. Each read may use only its own admitted prefix.
    links = sorted(
        {
            tuple(p)
            for f in (x / "streams").glob("fiction-final-*.json")
            for p in pairs(x, f.name)
        }
    )
    totals.append(write_scope(dest, "fiction", docs, links, True))
    save(out / "admission.csv", totals)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
