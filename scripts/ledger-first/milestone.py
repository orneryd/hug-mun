"""Source-local date links. No questions, reference dates or scoring data."""

import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from clock_dates import STAMP, civil
from measure import save
from reader import digest, load
from temporal_classify import dated

GATE = Path(__file__).resolve().parents[2] / "evidence/identity/MilestoneMain.lean"
CUE = re.compile(
    r"\b(on|by|for|before|after|since|until|from|as of|today is|today['’]s date is|scheduled for|set for|no later than)\s*$",
    re.IGNORECASE,
)
NEG = re.compile(
    r"\b(?:never|not|didn['’]t|if|unless|neither|either|instead|cancel\w*|postpon\w*|maybe|around|roughly|about|approximately)\b",
    re.IGNORECASE,
)
PURPOSE = re.compile(
    r"^(?:to (?:allow|leave|reserve)(?: me| us)?|leaving|allowing) ((?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|a) (?:days?|weeks?|months?)) for (.+)",
    re.IGNORECASE,
)
LATER = re.compile(
    r"^(?:and )?(?:then )?(?:exactly )?(\d{1,3}) (days?|weeks?) (later|earlier)\b[ ,]+(.+)",
    re.IGNORECASE,
)
RELATIVE = re.compile(r"^(?:and )?(yesterday|tomorrow)\b[ ,]+(.+)", re.IGNORECASE)


def phrase(text, tail=False):
    words = text.strip(" ,").split()
    return " ".join(words[-9:] if tail else words[:9])


def propose(scope, turn, text):
    mark = STAMP.search(text)
    if not mark:
        return None
    try:
        day = civil(mark[0])
    except ValueError:
        return None
    left = text[: mark.start()]
    right = re.split(r"->->|[?!;\n]|\.(?:\s|$)", text[mark.end() :], 1)[0].strip(" ,")
    cue = CUE.search(left)
    if not cue or any(
        s in text for s in ("\x60" * 3, "INSERT INTO", "http://", "https://")
    ):
        return None
    kind = cue[1].lower()
    clause = re.split(r"[,;!?\n]|\.(?:\s|$)", left[: cue.start()])[-1].strip()
    if kind in ("since", "before", "after", "until", "from"):
        return None
    mode = "on"
    label = phrase(clause, True)
    if kind in ("by", "no later than") or re.search(
        r"\b(?:deadline|due)\b", clause, re.IGNORECASE
    ):
        mode = "by"
    elif kind.startswith("today") or kind == "as of":
        mode, label = "anchor", "reference day"
    elif kind in ("for", "set for") and not re.search(
        r"\b(?:schedul\w*|plan\w*|book\w*|arrang\w*|set|meeting|appointment|target\w*|reserv\w*)\b",
        clause,
        re.IGNORECASE,
    ):
        return None
    if not label and kind == "on":
        label = phrase(right.split(",")[0])
    if not label or not re.search(r"[^\W\d_]{3}", label) or STAMP.search(clause):
        return None
    disputed = bool(
        NEG.search(clause)
        or (not clause and NEG.search(label))
        or re.match(r"^(?:or|instead of|rather than)\b", right, re.IGNORECASE)
    )
    target, relation, offset, duration = "", "none", 0, ""
    if m := PURPOSE.match(right):
        target = phrase(m[2].split(",")[0])
        relation, duration = "purpose", m[1]
    elif m := LATER.match(right):
        target = phrase(m[4].split(",")[0])
        offset = int(m[1]) * (7 if m[2].lower().startswith("week") else 1)
        if m[3].lower() == "earlier":
            offset *= -1
        relation = "offset"
    elif mode == "anchor" and (m := RELATIVE.match(right)):
        target = phrase(m[2].split(",")[0])
        offset = 1 if m[1].lower() == "tomorrow" else -1
        relation = "offset"
    if target and (
        NEG.search(target)
        or STAMP.search(right)
        or not re.search(r"[^\W\d_]{3}", target)
    ):
        target, relation, offset, duration = "", "none", 0, ""
    link = {
        "scope": scope,
        "turn": turn,
        "label": label,
        "literal": day,
        "mode": mode,
        "disputed": disputed,
        "target": target,
        "relation": relation,
        "offset": offset,
    }
    return {
        "link": link,
        "start": mark.start(),
        "end": mark.end(),
        "duration": duration,
        "span": mark[0],
        "reportHash": digest(text),
    }


def decide(links):
    out = subprocess.run(
        ["lean", "--run", str(GATE)],
        input=json.dumps(links) + "\n",
        text=True,
        check=True,
        capture_output=True,
    )
    result = json.loads(out.stdout)
    assert len(result) == len(links)
    return result


def hint(item, result):
    stated, inferred = result
    if stated is None:
        assert inferred is None
        return ""
    link = item["link"]
    assert stated == link["literal"] == civil(item["span"])
    mode = {"on": "on", "by": "deadline by", "anchor": "reference"}[link["mode"]]
    parts = [f'stated date ({mode}), "{link["label"]}"?']
    if link["target"]:
        if inferred is None:
            parts.append(f'{item["duration"]} for "{link["target"]}", start unknown')
        else:
            parts.append(
                f'inferred {date.fromordinal(inferred)} for "{link["target"]}" ({link["offset"]:+d} days)'
            )
    return " / ".join(parts)


def ingest(base, lab):
    items, counts = [], Counter()
    inputs = sorted((base / "inputs").glob("*-??.json"))
    assert len(inputs) == 100
    for path in inputs:
        messages = dict(load(path))
        for turn, literal, day, _ in dated(messages.items()):
            counts[path.stem] += 1
            item = propose(path.stem, turn, messages[turn])
            if item:
                assert literal == item["span"] and day == item["link"]["literal"]
                items.append(item)
    assert sum(counts.values()) == 4266
    results = decide([item["link"] for item in items])
    rows = []
    for item, result in zip(items, results, strict=True):
        item["result"] = result
        item["hint"] = hint(item, result)
        x = item["link"]
        rows.append(
            {
                "scope": x["scope"],
                "turn": x["turn"],
                "mode": x["mode"],
                "relation": x["relation"],
                "accepted": int(result[0] is not None),
                "derived": int(result[1] is not None),
                "record": digest(item),
            }
        )
    (lab / "bindings.json").write_text(json.dumps(items))
    save(lab / "bindings.csv", rows)
    print(
        len(rows),
        Counter((r["mode"], r["relation"], r["accepted"], r["derived"]) for r in rows),
    )


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
