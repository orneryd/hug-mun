"""Rank the fixed date pool, independently test eligibility on fixed nominations."""

import re
import sys
from collections import defaultdict
from pathlib import Path

from answer_passages import fact
from clauses import csv_rows
from client import DB
from endpoint_refs import fragments
from epoch_trial import terms
from linked_actions import (
    choose,
    eligible,
    features,
    frame,
    graph,
    order,
    verify,
    words,
)
from measure import save, sha
from nominal_plan import HEADS
from question_audit import anchors, proposals, valid
from reader import load
from specialist_extract import fictional

MODES = ("seven", "shared", "initial", "initial_refs", "literal", "literal_refs")


def locate(sentence, ref):
    ws = words(ref)
    if not ws:
        return set()
    whole = [w.lower() for w in sentence]
    hits = [i for i in range(len(whole)) if whole[i : i + len(ws)] == ws]
    return set(range(hits[0] + 1, hits[0] + 1 + len(ws))) if len(hits) == 1 else set()


def hints(sentence, ref, data):
    positions = locate(sentence, ref)
    heads = [
        v["action"]
        for v in (data["a"], data["b"])
        if valid(v) and v["action"] in positions
    ]
    head = features(sentence[heads[0] - 1]) if len(heads) == 1 else set()
    extras = set()
    for i, j in anchors(sentence, data).items():
        if i in positions and j not in positions:
            w = sentence[j - 1]
            if (sentence[i - 1].lower() in {"it", "its"} and w.lower() in HEADS) or (
                sentence[i - 1].lower() not in {"it", "its"}
                and w[0].isupper()
                and len(w) > 1
            ):
                extras.update(features(w))
    return head, extras


def ordered_pair(ref, pair):
    kinds = [k for _, k in frame(ref)]
    left, right = pair
    return left != right and any(
        k == left and right in kinds[i + 1 :] for i, k in enumerate(kinds)
    )


def scores(ref, sentence, outputs, candidates, records, graph, pairs):
    legacy = terms(ref)
    content = features(ref)
    kinds = {k for _, k in frame(ref)}
    pos = order(words(ref))
    model = [hints(sentence, ref, p) for p in outputs]
    scores = []
    directed = []
    exposed = 0
    for uid in candidates:
        s = records[uid]["window"]
        basic = sum(2 if len(w) >= 7 else 1 for w in legacy & terms(s))
        seen = features(s)
        actions = graph.get(uid, [])
        shared = len(content & seen) + int(any(x["kind"] in kinds for x in actions))
        if pos:
            shared += int(any(a["ordinal"] == pos for a in actions))
        vote = uid in pairs and ordered_pair(ref, pairs[uid])
        exposed += vote
        directed.append(shared + int(vote))
        values = [basic, shared]
        for head, alias in model:
            same = shared + int(bool(head & seen))
            values.extend([same, same + int(bool(alias & seen))])
        scores.append(values)
    result = {}
    for i, mode in enumerate(MODES):
        result[mode] = (
            candidates[max(range(len(scores)), key=lambda j: scores[j][i])]
            if any(x[i] for x in scores)
            else 0
        )
    winner = candidates[directed.index(max(directed))] if any(directed) else 0
    return (
        result | {"initial_terms": len(model[0][1]), "literal_terms": len(model[1][1])},
        winner,
        exposed,
    )


def dispatch(gn, source, out, lab):
    reports, _ = fictional(gn)
    rows = []
    for r in reports:
        previous = re.search(
            r"\b(?:repeating|relaying|quoting|citing)\s+(r\d+)\b",
            r["text"],
            re.IGNORECASE,
        )
        rows.append(
            {
                "key": r["id"],
                "since": int(r["received"]),
                "root": previous[1] if previous else r["id"],
            }
        )
    with DB(lab / "ledgerprobe", lab / "dispatch.log") as db:
        db.run(
            "CREATE CONSTRAINT report_key FOR (a:Reporting) REQUIRE a.key IS NODE KEY"
        )
        db.run(
            "UNWIND $rows AS r CREATE (:Reporting {key:r.key,since:r.since})",
            {"rows": rows},
        )
        db.run(
            """UNWIND $rows AS r MATCH (a:Reporting {key:r.key})
          WHERE a.key=r.root CREATE (a)-[:DESCRIBES]->(:Sighting {key:r.key,since:r.since})""",
            {"rows": rows},
        )
        db.run(
            """UNWIND $rows AS r MATCH (a:Reporting {key:r.key}) MATCH (b:Reporting {key:r.root})-[:DESCRIBES]->(x:Sighting)
          WHERE b.since<a.since CREATE (a)-[:RELAYS]->(b) CREATE (a)-[:DESCRIBES]->(x)""",
            {"rows": rows},
        )
        seen = {}
        last = max(r["since"] for r in rows)
        for cut in sorted({0, *[r["since"] for r in rows]}):
            got = db.run(
                """MATCH (r:Reporting)-[:DESCRIBES]->(s:Sighting)
            WHERE r.since <= $cut AND s.since <= $cut RETURN r.key,s.key""",
                {"cut": cut},
            )
            assert sorted(got) == sorted(
                [[r["key"], r["root"]] for r in rows if r["since"] <= cut]
            )
            for uid, root in got:
                if cut == last:
                    seen[uid, "final"] = root
                seen.setdefault((uid, "arrival"), root)
    origins = csv_rows(source / "origins.csv")
    assert len(seen) == len(origins) == 40
    for r in origins:
        assert r["root"] == seen[r["report"], r["arm"]]
    save(out / "origins.csv", origins)
    save(out / "routes.csv", csv_rows(source / "routes.csv"))


def run(base, prev, notes, prior, lab):
    source = prior / "output"
    out = lab / "output"
    for row in csv_rows(source / "frozen.csv"):
        assert sha(source / row["file"]) == row["sha256"]
    records = load(base / "records.json")
    links, edges, scopes = graph(lab, records)
    save(
        out / "actions.csv",
        [
            x
            for _, xs in sorted(links.items())
            for x in sorted(xs, key=lambda y: y["key"])
        ],
    )
    save(out / "edges.csv", [{"source": a, "target": z} for a, z in edges])
    index = {x["key"]: x for group in links.values() for x in group}
    pairs = {}
    for a, z in edges:
        left, right = index[a], index[z]
        assert left["uid"] == right["uid"] and left["uid"] not in pairs
        pairs[left["uid"]] = (left["kind"], right["kind"])
    directed = []
    records = {r["uid"]: r for r in records}
    dispatch(notes / "temporal-agreement", source, out, lab)
    packets = prev / "split/packets.json"
    queries = load(packets)
    plans = load(base / "plans.json")
    data = defaultdict(list)
    for file in ("questions.csv", "literal.csv"):
        for name, _, sentence, proposal in proposals(
            packets, notes / "temporal-actions" / file
        ):
            data[name].append((sentence, proposal))
    rows = []
    picks = []
    checks = []
    ranking = []
    for r in csv_rows(source / "decisions.csv"):
        if r["method"] != "titles":
            continue
        name = r["name"]
        scope = name.rsplit("-", 1)[0]
        packet = queries[name]
        refs = fragments(packet["question"]) or ("", "")
        row = r | {"method": "actions"}
        rows.append(r | {"method": "baseline"})
        for side, ref, ids in zip("AB", refs, plans[name]["ids"], strict=True):
            if r["arm"] == "prior":
                ranked, winner, exposed = scores(
                    ref,
                    data[name][0][0],
                    [v for _, v in data[name]],
                    ids,
                    records,
                    links,
                    pairs,
                )
                directed.append(
                    {"name": name, "side": side, "votes": exposed, "directed": winner}
                )
                ranking.append({"name": name, "side": side, "pool": len(ids), **ranked})
            eligible_ids = []
            requested = int(r["role" + side])
            want = {k for _, k in frame(ref)}
            for uid in ids:
                rec = records[uid]
                for action in links.get(uid, []):
                    f = fact(
                        rec,
                        scope,
                        scopes[scope],
                        ref,
                        packet,
                        {uid: {action["role"]}},
                        requested=requested,
                    )
                    x = {
                        "scope": action["scope"],
                        "queryScope": scopes[scope],
                        "key": action["key"],
                        "dateOwner": action["owner"],
                        "role": action["role"],
                        "wantedRole": requested,
                        "ordinal": action["ordinal"],
                        "wantedOrdinal": order(words(ref)),
                        "source": f["grounded"],
                        "certain": bool(action["certain"]),
                        "consistent": bool(
                            action["kind"] in want
                            and f["matched"]
                            and re.search(r"\bi\b", ref, re.IGNORECASE)
                        ),
                        "direct": bool(action["direct"]),
                    }
                    checks.append(x)
                    if eligible(x):
                        eligible_ids.append(uid)
            old = int(r["id" + side])
            pick = {"keys": eligible_ids, "existing": old}
            picks.append(pick)
            chosen = choose(pick)
            if (
                not old
                and chosen
                and chosen == int(r["lead" + side])
                and r["stage" + side] == "no_role"
            ):
                row["id" + side] = chosen
                row["stage" + side] = "full" if records[chosen]["year"] else "partial"
                row["eligible" + side] = 1
        a, b = int(row["idA"]), int(row["idB"])
        if (
            (a, b) != (int(r["idA"]), int(r["idB"]))
            and a
            and b
            and a != b
            and row["stageA"] == row["stageB"] == "full"
            and records[a]["turn"] != records[b]["turn"]
        ):
            from datetime import date

            def stamp(u):
                return date(*(records[u][k] for k in ("year", "month", "day")))

            row["elapsed"] = abs((stamp(b) - stamp(a)).days)
        rows.append(row)
    assert len(ranking) == 400 and sum(x["pool"] for x in ranking) == 2628
    verify(checks, picks)
    print(len(checks), "typed checks", len(picks), "choices", flush=True)
    save(out / "directed.csv", directed)
    save(out / "rank.csv", ranking)
    save(out / "decisions.csv", rows)
    save(
        out / "frozen.csv",
        [{"file": p.name, "sha256": sha(p)} for p in sorted(out.glob("*.csv"))],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
