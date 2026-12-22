"""Score intact offsets. Neither pointers nor a different part of the same row suffice."""

import ast
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dual_pack import flatten, sources
from evaluate_events import panels_for
from measure import save

from handoff import addresses, chats, load, pack
from present import standalone


def compact(bundle):
    # Keep analysis in the database. Omit large frame arrays from the visible window.
    return {
        **bundle,
        "passages": [
            {
                **{
                    k: v
                    for k, v in r.items()
                    if k not in {"possible_actions", "review"}
                },
                "actions": len(r["possible_actions"]),
                "checks": [[u["span"], u["reason"]] for u in r["review"]],
            }
            for r in bundle["passages"]
        ],
    }


def grade(s, y, out, mode, fields):
    root = out / mode
    total = defaultdict(Counter)
    path = out / (mode + "-small")
    path.mkdir(exist_ok=True)
    seen = set()
    for scope, ts, meta in chats(s, True):
        seen.add(scope)
        ix, docs = addresses(ts)
        directory = load(out / "handoff" / (scope + ".json"))
        parents = {a: u for u, a in directory["replies"]}
        full = {k: [0, len(v["content"])] for k, v in docs.items()}
        lengths = {k: len(v["content"].encode()) for k, v in docs.items()}
        observations = defaultdict(list)
        for k, *rest in fields[scope]:
            observations[k].append(rest)
        alt = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        qs = [
            (q, p)
            for cat, group in ast.literal_eval(meta).items()
            for q, p in zip(group, alt[cat], strict=True)
        ]
        views = load(root / (scope + ".json"))
        preview = list(map(json.loads, (root / (scope + ".preview")).open()))
        if mode in ("chunks", "deep"):
            inline = list(
                map(
                    json.loads,
                    (out / (mode + "-responses") / (scope + ".jsonl")).open(),
                )
            )
            assert len(inline) == len(qs)
        assert len(views) == 4 * len(qs) == 80
        with (path / (scope + ".jsonl")).open("wb") as dest:
            for i, ((q, b), sample) in enumerate(zip(qs, preview, strict=True)):
                assert q["question"] == b["question"] == sample["question"]
                small = compact(sample)
                dest.write(pack(small))
                for r in small["passages"]:
                    assert r["text"] == docs[r["id"]]["content"][slice(*r["span"])]
                raw = q.get("source_chat_ids")
                assert raw == b.get("source_chat_ids")
                status, _ = sources(raw, ix)
                if status not in ("valid", "nonuser"):
                    continue
                want = {ix[k][0] for k in flatten(raw)}
                if not want:
                    continue
                panels = panels_for(
                    [("original", q), ("corrected", b)],
                    docs,
                    parents,
                    observations,
                    want,
                    status,
                )
                for view in views[i * 4 : i * 4 + 4]:
                    assert i == view["i"]
                    spans = view["spans"]
                    n = view["n"]
                    whole = {k: full[k] for k in spans}
                    arms = {"excerpt": spans, "exchange": whole}
                    if n == 6:
                        assert spans == {r["id"]: r["span"] for r in small["passages"]}
                        if mode in ("chunks", "deep"):
                            answer = inline[i]
                            assert (
                                answer["question"] == q["question"]
                                and answer["scope"] == scope
                            )
                            arms["inline"] = standalone(answer)
                            for row in answer["sources"]:
                                assert (
                                    row["quote"]
                                    == docs[row["id"]]["content"][slice(*row["span"])]
                                )
                        for label, channels in [
                            ("timeline", ["timeline"]),
                            ("near", ["near"]),
                            ("guided", ["guided"]),
                            ("linked", ["timeline", "near", "guided"]),
                        ]:
                            arms[label] = whole | {
                                k: full[k] for field in channels for k in view[field]
                            }
                    for label, available in arms.items():
                        c = total[n, label]
                        complete = {k for k, v in available.items() if full[k] == v}
                        cost = sum(
                            lengths[k]
                            if k in complete
                            else len(docs[k]["content"][slice(*v)].encode())
                            for k, v in available.items()
                        )
                        c.update(
                            n=1,
                            touched=len(want & available.keys()),
                            whole=len(want & complete),
                            lists=want <= complete,
                            body=cost,
                            links=view["links"],
                        )
                        if label == "inline":
                            c.update(wire=len(pack(inline[i])))
                        if n == 6 and label == "excerpt":
                            c.update(wire=len(pack(small)), expanded=len(pack(sample)))
                        for (version, kind), panel in panels.items():
                            if panel:
                                prefix = version + "_" + kind
                                hit = all(
                                    any(
                                        k in available
                                        and available[k][0] <= a < b <= available[k][1]
                                        for k, a, b in xs
                                    )
                                    for xs in panel.values()
                                )
                                c[prefix + "_n"] += 1
                                c[prefix] += hit
    assert len(seen) == 100
    cols = sorted(set().union(*total.values()))
    with (out / (mode + "_beam.csv")).open("w") as f:
        w = csv.DictWriter(f, fieldnames=["anchors", "arm", *cols], lineterminator="\n")
        w.writeheader()
        for (n, arm), c in sorted(total.items()):
            assert c["n"] == 1733
            w.writerow(dict(anchors=n, arm=arm, **c))
    labels = {
        r["id"]: r
        for r in csv.DictReader(
            (
                Path(__file__).resolve().parents[2]
                / "notes/ai-generated/temporal-agreement/routes-key.csv"
            ).open()
        )
    }
    receipts = {
        (r["stage"], r["source"]): r
        for r in load(y / "trial/incidents.json")
        if r["arm"] == "all"
    }
    stats = defaultdict(Counter)
    for row in load(root / "fiction.json"):
        stage, src = row["stage"], row["source"]
        r = receipts[stage, src]
        visible = {src, *r["links"], *r["relays"]}
        need = {
            k
            for k in visible
            if k != src
            and labels[k]["entity"] == labels[src]["entity"]
            and labels[k]["origin"] == k
        }
        for phase in ["first", "follow"]:
            shown = set(row[phase])
            assert shown <= visible and row["identity"] == "unresolved"
            stats[stage, phase].update(
                n=1,
                required=len(need),
                hits=len(need & shown),
                lists=need <= shown,
                other=sum(labels[k]["entity"] != labels[src]["entity"] for k in shown),
                shown=len(shown),
            )
    save(
        out / (mode + "_fiction.csv"),
        [dict(stage=g, arm=a, **v) for (g, a), v in sorted(stats.items())],
    )


if __name__ == "__main__":
    s, y, out = map(Path, sys.argv[1:4])
    FIELDS = {
        r["scope"]: r["values"]
        for r in map(
            json.loads, (s / "field-observations-v1/final/fields.jsonl").open()
        )
    }
    grade(s, y, out, sys.argv[4], FIELDS)
