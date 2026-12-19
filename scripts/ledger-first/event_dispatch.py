"""Apply the same consensus rule to explicitly cited sightings, never to a whole route."""

from clauses import csv_rows
from event_evidence import cited_origin, resolve
from group_compare import keyed
from measure import save
from specialist_extract import fictional


def apply(gn, base, baseline, out, cases):
    reports, _ = fictional(gn)
    observations = keyed(base / "police/full/output/checked-timeline.csv", "id")
    proposed = {
        r["report"]: r
        for r in csv_rows(base / "output/citations.csv")
        if r["mode"] == "full"
    }
    routes = keyed(baseline / "routes.csv", "report", "arm")
    earlier = {}
    event = {}
    stamps = {}
    ids = {}
    claims = {}
    for r in sorted(reports, key=lambda r: int(r["received"])):
        i = r["id"]
        src = cited_origin(r, proposed.get(i), earlier)
        ids[i] = len(ids) + 1
        event[i] = event[src] if src != i else i
        obs = observations[i,]
        stamp = (obs["minute"], obs["place"])
        claims[i] = {
            "uid": ids[i],
            "event": ids[event[i]],
            "stamp": stamps.setdefault(stamp, len(stamps) + 1),
            "role": 8,
            "fits": False,
        }
        earlier[i] = r
    result = []
    audit = []
    for r in reports:
        i = r["id"]
        for arm in ("arrival", "final"):
            original = routes[i, arm]
            cutoff = (
                int(r["received"])
                if arm == "arrival"
                else max(int(x["received"]) for x in reports)
            )
            members = [
                k
                for k in event
                if event[k] == event[i] and int(earlier[k]["received"]) <= cutoff
            ]
            row = {
                "xs": [claims[k] for k in members],
                "group": True,
                "focus": False,
                "lead": ids[i],
            }
            cases.append(row)
            agrees = bool(resolve(**row)[0])
            tags = [routes[k, arm]["checked"] for k in members]
            incompatible = any(
                len(set(col) - {"?"}) > 1 for col in zip(*tags, strict=True)
            )
            # Use only sighting fields here. Later route hypotheses cannot change the earlier ones.
            blocked = not agrees or incompatible
            answer = original.copy()
            if blocked:
                answer.update(reason="conflict", answer="", attributed="")
            if event[i] != i:
                answer["attributed"] = ""
            result.append(answer)
            audit.append(
                {
                    "report": i,
                    "arm": arm,
                    "root": event[i],
                    "reports": len(members),
                    "conflict": int(blocked),
                    "separate": int(event[i] == i),
                }
            )
    save(out / "routes.csv", result)
    save(out / "origins.csv", audit)
