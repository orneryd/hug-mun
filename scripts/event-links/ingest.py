"""Synthetic finite vocabulary. Only explicit assertions enter a state track."""

import json
import re
from collections import defaultdict
from pathlib import Path

# Input has an authenticated owner and two independent day numbers supplied by the source.
SOURCE = [
    ("a", 1, 1, "My bike is broken and the lamp is fixed. My bike is used."),
    ("a", 2, 2, "Will the bike be fixed? It is fixed."),
    ("a", 3, 3, "The bike is not fixed. I might get the bike fixed."),
    ("a", 7, 7, "The bike is fixed."),
    ("a", 4, 8, "The bike was fixed."),
    ("b", 1, 1, "My bike is new."),
    ("a", 4, 9, "Correction: the bike was being fixed."),
    ("a", 4, 10, "The bike was broken."),
    ("a", 2, 11, "Correction: the lamp was broken."),
    ("a", 6, 12, "I wish my bike was fixed."),
]
TRACK = {
    "new": "usage",
    "used": "usage",
    "broken": "condition",
    "fixed": "condition",
    "being fixed": "condition",
    "repaired": "condition",
}
ASSERTION = re.compile(
    r"(correction: )?(?:my|the) (bike|lamp) (?:is|was) (" + "|".join(TRACK) + r")\.?"
)


def compile_history(events):
    slots = defaultdict(dict)
    held = []
    for row, (owner, day, at, text) in enumerate(events, 1):
        if (
            not re.fullmatch("[a-z]+", owner)
            or type(day) is not int
            or type(at) is not int
            or day <= 0
            or at < day
        ):
            raise ValueError("bad scope or time")
        for j, part in enumerate(re.split(r"(?<=[.?!])\s+| and ", text.lower()), 1):
            key = f"r{row}-{j}"
            m = ASSERTION.fullmatch(part)
            if not m:
                held.append((key, "not an explicit state"))
                continue
            correction, item, value = m.groups()
            bucket = slots[owner, item, TRACK[value]]
            versions = bucket.get(day, [])
            if bool(correction) != bool(versions) or (versions and versions[-1][1] >= at):
                held.append((key, "conflict or unknown revision"))
                continue
            bucket.setdefault(day, []).append((key, at, value))
    return slots, held


def generate():
    slots, held = compile_history(SOURCE)
    statements = [
        "CREATE CONSTRAINT schedule_key FOR (h:Schedule) REQUIRE h.key IS NODE KEY",
        "CREATE CONSTRAINT schedule_epoch FOR (h:Schedule) REQUIRE temporal.epoch(h.issued,h.withdrawn) GROUP BY h.owner,h.item,h.track",
        "CREATE CONSTRAINT sk FOR (s:Slot) REQUIRE s.key IS NODE KEY",
        "CREATE CONSTRAINT ck FOR (c:Claim) REQUIRE c.key IS NODE KEY",
        "CREATE CONSTRAINT valid FOR (e:Slot) REQUIRE temporal.epoch(e.starts,e.ends) GROUP BY e.schedule",
        "CREATE CONSTRAINT known FOR (r:Claim) REQUIRE temporal.epoch(r.recorded,r.retired) GROUP BY r.slot",
    ]
    for owner, item in sorted({(o, i) for o, i, _ in slots}):
        statements.append(f"CREATE (:Thing {{owner:'{owner}',item:'{item}'}})")
    for (owner, item, track), history in slots.items():
        prefix = f"{owner}-{item}-{track}"
        for day, versions in history.items():
            for j, (key, at, value) in enumerate(versions):
                end = f",retired:{versions[j + 1][1]}" if j + 1 < len(versions) else ""
                statements.append(
                    f"CREATE (:Claim {{key:'{key}',slot:'{prefix}-{day}',value:'{value}',recorded:{at}{end}}})"
                )
                if j:
                    old = versions[j - 1][0]
                    statements.append(
                        f"MATCH (n:Claim {{key:'{key}'}}),(o:Claim {{key:'{old}'}}) CREATE (n)-[:SUPERSEDES]->(o)"
                    )
        # Only a new effective boundary changes the schedule. Corrections share existing slots.
        dates = sorted({v[0][1] for v in history.values()})
        for t, issued in enumerate(dates):
            schedule = f"{prefix}-v{issued}"
            withdrawn = f",withdrawn:{dates[t + 1]}" if t + 1 < len(dates) else ""
            statements.append(
                f"MATCH (b:Thing {{owner:'{owner}',item:'{item}'}}) CREATE (b)-[:HISTORY]->(:Schedule {{key:'{schedule}',owner:b.owner,item:b.item,track:'{track}',issued:{issued}{withdrawn}}})"
            )
            days = sorted(day for day, v in history.items() if v[0][1] <= issued)
            previous = None
            for i, day in enumerate(days):
                slot = f"{schedule}-{day}"
                end = f",ends:{days[i + 1]}" if i + 1 < len(days) else ""
                statements.append(
                    f"MATCH (h:Schedule {{key:'{schedule}'}}) CREATE (h)-[:HAS_CHANGE]->(:Slot {{key:'{slot}',schedule:h.key,starts:{day}{end}}})"
                )
                statements.append(
                    f"MATCH (s:Slot {{key:'{slot}'}}),(c:Claim {{slot:'{prefix}-{day}'}}) CREATE (s)-[:VERSION]->(c)"
                )
                if previous:
                    statements.append(
                        f"MATCH (a:Slot {{key:'{previous}'}}),(b:Slot {{key:'{slot}'}}) CREATE (a)-[:PRECEDES]->(b)"
                    )
                previous = slot
    checks = [
        ("a", "bike", "condition", 2, 2, "broken", "r1-1"),
        ("a", "bike", "condition", 5, 7, "broken", "r1-1"),
        ("a", "bike", "condition", 5, 8, "fixed", "r5-1"),
        ("a", "bike", "condition", 5, 9, "being fixed", "r7-1"),
        ("a", "bike", "condition", 5, 12, "being fixed", "r7-1"),
        ("a", "bike", "condition", 7, 12, "fixed", "r4-1"),
        ("a", "bike", "usage", 5, 12, "used", "r1-3"),
        ("a", "lamp", "condition", 5, 12, "fixed", "r1-2"),
        ("b", "bike", "usage", 5, 12, "new", "r6-1"),
    ]
    template = Path(__file__).with_name("at.cypher").read_text().strip()
    for owner, item, track, day, known, value, evidence in checks:
        query = template
        for field, v in zip(
            ("owner", "item", "track", "day", "known"), (owner, item, track, day, known), strict=True
        ):
            query = query.replace("$" + field, repr(v))
        statements.append("// " + json.dumps([[value, evidence]], separators=(",", ":")) + "\n" + query)
    return ";\n\n".join(statements) + ";\n", held


if __name__ == "__main__":
    print(generate()[0], end="")
