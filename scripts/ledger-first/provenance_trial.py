"""Decision trace, counterfactual text wrappers and isolated rubric replay."""

import sys
from collections import Counter
from pathlib import Path

from assertion_trial import read_index
from clauses import csv_rows
from history_audit import audit
from measure import save, sha
from provenance import check
from provenance_controls import metrics, story
from reader import digest, load
from referent_trial import bind
from request_audit import compare
from support_trial import evidence, visible


def messages(text):
    yield "second observer", f"Jon observed that {text}.", "observation", 1, 0
    yield "same observer", f"Mara observed that {text}.", "observation", 0, 0
    yield "quote", f"Mara said, “{text}.”", "quotation", 0, 0
    yield "nested", f"Jon said, “Mara saw that {text}.”", "quotation", 0, 0
    yield "summary", f"Jon summarized Mara's report: {text}.", "summary", 0, 0
    yield (
        "withdrawal",
        f"Mara retracts her observation that {text}.",
        "correction",
        0,
        1,
    )
    yield (
        "wrong author",
        f"Jon retracts his observation that {text}.",
        "correction",
        0,
        0,
    )


def wrap(name, side, text, rows, tests, bind_voice=False):
    for variant, middle, mode, keep, edit in messages(text):
        r, cases = story(text, middle, name + side, bind_voice)
        tests.extend(cases)
        rows.append(
            {
                "name": name,
                "side": side,
                "variant": variant,
                "source": digest(text),
                "expected_mode": mode,
                "expected": keep,
                "expected_edit": edit,
                **r,
            }
        )


def trial(prior, prev, lab, notes, bind_voice=False):
    tag = "speaker-" if bind_voice else ""
    inputs = {r["scope"]: r for r in csv_rows(notes / (tag + "ingest.csv"))}
    stores = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    rows = {
        r["name"]: r for r in csv_rows(lab / "decisions.csv") if r["arm"] == "history"
    }
    packets = load(prev / "split/packets.json")
    native, selected, wrapped, tests = [], [], [], []
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        path = lab / ("speaker" if bind_voice else "provenance") / (scope + ".json")
        source = lab / "store" / path.name
        assert sha(path) == inputs[scope]["sha"] and sha(source) == stores[scope]["sha"]
        data = load(path)
        ledger = load(source)
        assert not ledger["states"]
        events = data["events"]
        tombstones = {e["retract"] for e in events if e["retract"]}
        view = bind(read_index(prior, inv), ledger["registries"]["abstract"], True)
        nodes = {x["key"]: x for group in view.values() for x in group}
        for j in (1, 2):
            name = f"{scope}-{j}"
            r = rows[name]
            text = packets[name]["evidence"]
            assert digest(text) == r["packet"] and len(text) == int(r["chars"]) <= 16000
            info = {
                "name": name,
                "packet": r["packet"],
                "chars": len(text),
                "direct": int(r["direct"]),
                "parsed": int(r["parsed"]),
                "visible": 0,
                "changed": 0,
                "root": 0,
                "derivative": 0,
            }
            for side in "ab":
                if not r[side]:
                    continue
                node = nodes[r[side]]
                if not visible(text, evidence(node)):
                    continue
                info["visible"] += 1
                rec = data["labels"][node["key"]]
                info["root"] += bool(rec["origin"])
                info["derivative"] += rec["mode"] in ("quotation", "summary", "report")
                info["changed"] += bool({rec["uid"], rec["parent"]} & tombstones)
                selected.append(
                    {
                        "name": name,
                        "side": side,
                        "key": node["key"],
                        "mode": rec["mode"],
                        "participant": int(rec["participant"]),
                        "linked": int(bool(rec["parent"])),
                        "root": int(bool(rec["origin"])),
                    }
                )
                if bind_voice:
                    selected[-1]["self_report"] = int(rec["self_report"])
                wrap(name, side, node["quote"], wrapped, tests, bind_voice)
            native.append(info)
    assert len(native) == 200
    check(tests)
    save(notes / (tag + "native.csv"), native)
    save(notes / (tag + "selected.csv"), selected)
    save(notes / (tag + "transfer.csv"), wrapped)
    save(notes / (tag + "transfer-scores.csv"), list(metrics(wrapped)))
    print(
        "endpoints",
        len(selected),
        Counter((r["mode"], r["participant"]) for r in selected),
    )
    print(
        "wrapped",
        len(wrapped),
        "checks",
        len(tests),
        "max",
        max(r["chars"] for r in wrapped),
    )
    for k, v in [
        ("mode", "expected_mode"),
        ("withdrawn", "expected_edit"),
        ("independent", "expected"),
    ]:
        print(
            k,
            sum(r[k] == r[v] for r in wrapped),
            Counter(r["variant"] for r in wrapped if r[k] != r[v]),
        )
    print(Counter(r["status"] for r in wrapped))


def grade(lab, prev, last, base, overlay, notes, bind_voice=False):
    tag = "speaker-" if bind_voice else ""
    candidate = "speaker" if bind_voice else "provenance"
    dest = lab / "panel" / "reference"
    dest.mkdir(parents=True, exist_ok=True)
    previous = dest.parent / "temporal-referents"
    if not previous.exists():
        previous.symlink_to(
            notes.parent / "temporal-referents", target_is_directory=True
        )
    audit(lab, prev, last, base, overlay, dest)
    native = {r["name"]: r for r in csv_rows(notes / (tag + "native.csv"))}
    prior = {
        r["name"]: r
        for r in csv_rows(notes.parent / "temporal-support/credit.csv")
        if r["arm"] == "independent"
    }
    results = []
    for r in csv_rows(dest / "credit.csv"):
        if r["arm"] != "history":
            continue
        n = r["name"]
        x = native[n]
        assert r | {"arm": "independent"} == prior[n]
        assert x["packet"] == r["packet"] and x["direct"] == r["direct"]
        if int(x["changed"]):
            raise ValueError("A withdrawn source requires a new answer and grade")
        results.extend([prior[n], r | {"arm": candidate}])
    assert len(results) == 400
    compare(
        results,
        ["original", "corrected", "original_pair", "corrected_pair"],
        notes,
        tag + "scores.csv",
        ["independent", candidate],
        [("independent", candidate)],
    )
    save(notes / (tag + "credit.csv"), results)


if __name__ == "__main__":
    {"trial": trial, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
