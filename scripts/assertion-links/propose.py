"""Ingest candidates from immutable source spans. No question input or write API."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from measure import save, sha
from packet import bank_for, checks
from timeline_axes import keywords

SUBJECT = re.compile(
    r"^(?:Then |Later )?([A-Z][a-z]+)\s+(?:\w+ed|saw|took|got|lost|said|was|has|will|is|did|made)\b"
)
ANAPHOR = re.compile(
    r"^(?:then |later )?(?:she|he|it|they|this|these|that|those|its|her|his|their)\b",
    re.IGNORECASE,
)
TIME = re.compile(
    r"\b(?:\d{1,2}:\d{2}|today|yesterday|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b",
    re.IGNORECASE,
)
HEADER = re.compile(r"^(?:#{1,6}\s|\*\*[^*]+\*\*)|:$")
CONTINUE = re.compile(
    r"^(?:and|then|because|so|which|when|after|before|during|until|since|while|also|next|finally|instead)\b",
    re.IGNORECASE,
)
ACTORS = {
    "She",
    "He",
    "It",
    "They",
    "We",
    "This",
    "That",
    "There",
    "What",
    "When",
    "Who",
    "How",
    "Where",
    "You",
    "The",
    "My",
    "Our",
    "Then",
}
GENERIC = keywords(
    "help need want make trying look going work could like please really example know thanks issue question thing time give things one think"
)


def describe(row):
    _, _, raw, _, blocked, dates = row
    subject = SUBJECT.search(raw)
    actor = subject[1] if subject and subject[1] not in ACTORS else ""
    dated = bool(dates or TIME.search(raw))
    years = frozenset(d[0] for d in dates if d[0])
    words = keywords(raw) - GENERIC
    return (
        actor,
        years,
        words,
        dated,
        bool(ANAPHOR.search(raw)),
        bool(HEADER.search(raw)),
        bool(CONTINUE.search(raw)),
        blocked,
    )


def propose(spans):
    # A reason describes why to read both statements. It never resolves a pronoun.
    info = [describe(r) for r in spans]
    paths = []
    for j, (name, y, w, dated, pron, _, cont, blocked) in enumerate(info):
        if not w and not dated:
            continue
        for i in range(max(0, j - 3), j):
            actor, years, terms, prior_time, _, head, _, qualified = info[i]
            if (
                not terms
                or (actor and name and actor != name)
                or (years and y and years.isdisjoint(y))
            ):
                continue
            if any(row[5] for row in info[i + 1 : j]):
                continue
            common = {t for t in w & terms if t.isalpha()}
            if actor and name:
                kind = "participant"
            elif common:
                kind = "term"
            elif j != i + 1:
                continue
            elif head:
                kind = "heading"
            elif pron:
                kind = "reference"
            elif cont:
                kind = "continuation"
            elif dated != prior_time:
                kind = "time"
            else:
                continue
            paths.append([j, i, kind, int(blocked or qualified)])
    return paths


def ingest(s, notes, out):
    folder = out / "links"
    folder.mkdir()
    graphs, _ = checks(notes)
    stats = []
    locks = []
    for scope, h in graphs.items():
        bank = bank_for(s / "event-spans-v1", scope, h)
        links = {k: propose(rows) for k, rows in bank.items()}
        counts = Counter(p[2] for rows in links.values() for p in rows)
        stats.append(
            {
                "scope": scope,
                "reports": len(bank),
                "assertions": sum(map(len, bank.values())),
                "with_link": sum(map(bool, links.values())),
                "marked": sum(p[3] for rows in links.values() for p in rows),
                **{
                    k: counts[k]
                    for k in (
                        "participant",
                        "term",
                        "heading",
                        "reference",
                        "continuation",
                        "time",
                    )
                },
            }
        )
        file = folder / (scope + ".json")
        file.write_text(json.dumps(links, separators=(",", ":")))
        locks.append({"file": str(file.relative_to(out)), "sha256": sha(file)})
    assert (
        len(stats) == 101
        and "fiction" in graphs
        and len([x for x in graphs if x != "fiction"]) == 100
    )
    save(out / "ingestion.csv", stats)
    save(out / "input-seal.csv", locks)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
