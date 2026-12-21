"""Inspect direct report fields at the fixture's three knowledge cuts."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from group_reports import groupkeys
from measure import save
from reports import table


def clock(text, received):
    # This controlled fixture has one clock hour, starting at 21:00.
    m = re.search(r"\b9:([0-5]\d)\b", text)
    if m:
        return int(m[1]), "approximate" if "around" in text.lower() else "stated"
    if re.search(r"\btwo minutes (?:ago|back)\b", text, re.IGNORECASE):
        return received - 2, "relative"
    return None, "unknown"


def prepare(root, notes):
    raw = table(notes / "reports.csv")
    sites = {
        (x["stage"], x["id"]): sorted(
            {a["place"] for a in x["options"] if a["role"] == "possible_site"}
        )
        for x in json.loads((root / "locations.json").read_text())
        if x["mode"] == "roles"
    }
    patterns = {
        (r["stage"], r["id"]): r["pattern"]
        for r in json.loads((root / "fragments.json").read_text())
    }
    for stage, t in (("arrival", "receipt"), ("final", "final"), ("later31", "later")):
        for name, r in raw.items():
            tick = int(r["received"])
            text = r["text"]
            pattern = patterns[t, name]
            origin = groupkeys(
                r, pattern, {i for i, x in raw.items() if int(x["received"]) <= tick}
            )["cited"]
            minute, basis = clock(text, tick)
            yield {
                "id": name,
                "stage": stage,
                "origin": origin,
                "minute": minute,
                "basis": basis,
                "site": sites[stage, name],
                "pattern": pattern,
                "glare": "glare" in text.lower(),
                "speed": re.findall(
                    r"\b\d+(?:\.\d+)?\s*(?:mph|km/h)\b", text, re.IGNORECASE
                ),
                "decision": None,
            }


def run(out):
    notes = (
        Path(__file__).resolve().parents[2] / "notes/ai-generated/temporal-agreement"
    )
    path = out / "fiction/slots.json"
    path.write_text(json.dumps(list(prepare(path.parent, notes)), sort_keys=True))
    keys = table(notes / "routes-key.csv")
    counts = []
    for stage in ("arrival", "final", "later31"):
        c = Counter()
        for r in json.loads(path.read_text()):
            if r["stage"] != stage:
                continue
            k = keys[r["id"]]
            assert r["decision"] is None and r["origin"] == k["origin"]
            if r["origin"] != r["id"]:
                c.update(relays=1)
                continue
            m = int(k["minute"])
            need = k["pattern"]
            p = r["pattern"]
            c.update(
                direct=1,
                site_exact=int(r["site"] == [k["place"]]),
                minute_present=int(m >= 0),
                minute_hit=int(m >= 0 and r["minute"] == m),
                invented_minute=int(m < 0 and r["minute"] is not None),
                relative=int(r["basis"] == "relative"),
                approximate=int(r["basis"] == "approximate"),
                pattern_exact=int(p == need),
                partial=int("?" in p and bool(p.strip("?"))),
                absent=int(not p.strip("?")),
                unsupported_characters=sum(
                    x != "?" and x != y for x, y in zip(p, need, strict=True)
                ),
                full=int("?" not in p),
                full_glare=int("?" not in p and r["glare"]),
                speed_leads=int(bool(r["speed"])),
            )
        assert c["direct"] == 18 and c["relays"] == 2
        counts.append(dict(stage=stage, **c))
    save(out / "reports.csv", counts)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
