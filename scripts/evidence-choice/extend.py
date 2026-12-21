"""Exploratory cost curves on the same held snapshots, plus fresh report lookups."""

from choose import (
    ARMS,
    HERE,
    Path,
    sys,
    models,
    run_arm,
    stock,
    qwen,
    engine,
    load,
    read,
    cases,
    json,
)
from grade import matches
import csv, re, random


def dispatch():
    src = HERE.parents[1] / "notes/ai-generated/temporal-agreement/reports.csv"
    with src.open() as f:
        records = list(csv.DictReader(f))

    def words(s):
        return re.findall(r"[a-z0-9]+", s.lower())

    def window(r):
        tokens = r["text"].split()
        mid = (len(tokens) - 5) // 2
        return " ".join(tokens[mid : mid + 5])

    for i, r in enumerate(records):
        phrase = window(r)
        req = dict(
            scope="dispatch",
            subject=phrase,
            predicate="source",
            at=26,
            known=26,
            rule="one",
        )

        def overlap(x):
            return len(set(words(phrase)) & set(words(x["text"])))

        nearest = sorted(records, key=lambda x: -overlap(x))[:4]
        assert sum(phrase in x["text"] for x in records) == 1
        assert r in nearest
        cards = []
        for item in nearest:
            text = item["text"]
            hit = phrase in text
            preview = " ".join(text.split()[:8])
            common = set(words(phrase)) & set(words(preview))
            clock = any(x.isdigit() for x in common)
            owner = phrase if phrase in preview else "partial"
            flags = [
                0,
                int(owner == phrase),
                int(len(common) >= 2),
                int(clock),
                1,
                int(len(common) >= 3),
            ]
            row = dict(
                scope="dispatch",
                subject=phrase if hit else text,
                predicate="source",
                object=item["source"],
                mode="assert",
                id=item["id"],
                recorded=int(item["received"]),
                since=26,
                until=27,
                document="register",
                address=item["id"],
                quote=text,
                replaces="",
            )
            cards.append(dict(owner=owner, flags=flags, row=row))
        random.Random(295 + i).shuffle(cards)
        yield dict(
            question=f'Which reporting source used the phrase "{phrase}"?',
            req=req,
            initial=[],
            cards=cards,
            total=1,
            key=["supported", [r["id"]], [r["source"]]],
        )


def transfer(root, prior, gguf):
    weights, head = models(root, prior, gguf)
    base = list(map(json.loads, (root / "raw.jsonl").read_text().splitlines()))
    arms = (*ARMS[1:], "learned_first", "fixed_first")
    with (
        engine(root / "catalog") as send,
        qwen.server(str(gguf), root, "stock"),
        (root / "paths.jsonl").open("w") as f,
    ):
        for suite, items in [("initial", cases()), ("fiction", list(dispatch()))]:
            for i, c in enumerate(items):
                menu = load(send, c)
                slots = [m["slot"] for m in menu]
                order = base[i]["menu"] if suite == "initial" else slots
                ranked = [menu[slots.index(s)] for s in order]

                def fetch(k):
                    return read(send, slots.index(order[k]), menu, c)

                runs = {}
                for arm in arms:
                    seq = []
                    for rev in (0, 1):
                        previous = (
                            base[i]["runs"]["qwen"][rev]["opened"]
                            if suite == "initial"
                            else []
                        )
                        step = 0

                        def ask(q, left, flags):
                            nonlocal step
                            step += 1
                            if suite == "initial" and step <= 2:
                                return (
                                    previous[step - 1]
                                    if step <= len(previous)
                                    else None
                                )
                            return stock(q, left, flags)

                        r = run_arm(
                            c, ranked, arm, rev, weights, head, fetch, ask, budget=4
                        )
                        if suite == "initial" and arm in ARMS:
                            s = base[i]["runs"][arm][rev]
                            assert (
                                r["opened"][:2] == s["opened"]
                                and r["states"][:3] == s["states"]
                            )
                        seq.append(r)
                    runs[arm] = seq
                no_count = run_arm(
                    c, ranked, "fixed", False, weights, head, fetch, coverage=False
                )
                assert all(
                    x["status"] == "unknown" and x["values"] == []
                    for x in no_count["states"]
                )
                print(
                    json.dumps(
                        dict(
                            suite=suite,
                            i=i,
                            order=order,
                            paths={a: [p["opened"] for p in runs[a]] for a in arms},
                        ),
                        separators=(",", ":"),
                    ),
                    file=f,
                    flush=True,
                )
                send(-1)


def score(root, head):
    trials = list(map(json.loads, (root / "paths.jsonl").read_text().splitlines()))
    out = {}
    for suite, items in [("initial", cases()), ("fiction", list(dispatch()))]:
        subset = [t for t in trials if t["suite"] == suite]
        assert len(subset) == len(items)
        out[suite] = {}
        for arm in subset[0]["paths"]:
            exact = [0] * 4
            costs = [0] * 4
            lost = []
            for i, (c, t) in enumerate(zip(items, subset, strict=True)):
                assert i == t["i"]
                results = []
                menu = [c["cards"][k] for k in t["order"]]
                for path in t["paths"][arm]:
                    it = iter(path)

                    def replay_choice(q, n, flags):
                        return next(it, None)

                    r = run_arm(
                        c,
                        menu,
                        "qwen",
                        False,
                        [],
                        head,
                        lambda k: menu[k]["row"],
                        replay_choice,
                        budget=4,
                    )
                    assert r["opened"] == path
                    assert not any(
                        s["status"] == "supported" and not matches(s, c["key"])
                        for s in r["states"]
                    )
                    results.append(r)
                for j in range(4):
                    costs[j] += sum(min(j + 1, len(p["opened"])) for p in results)
                    ok = all(
                        matches(p["states"][min(j + 1, len(p["opened"]))], c["key"])
                        for p in results
                    )
                    exact[j] += ok
                    if not ok and j == 1:
                        lost.append(i)
            out[suite][arm] = dict(exact=exact, reads=costs, failed_at_two=lost)
    return out


if __name__ == "__main__":
    u, p, g = map(Path, sys.argv[1:4])
    if "--run" in sys.argv:
        transfer(u, p, g)
    print(json.dumps(score(u, models(u, p, g)[1]), indent=1))
