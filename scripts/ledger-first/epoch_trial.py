"""Visible-evidence endpoint proposals, independent typed replay and packet assembly."""

import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from measure import save
from reader import digest, load
from temporal_packets import INTRO, LIMIT

LEAN = Path(__file__).resolve().parents[2] / "evidence/identity/EpochMain.lean"
STOP = {
    "the",
    "our",
    "and",
    "with",
    "that",
    "when",
    "are",
    "was",
    "have",
    "did",
    "has",
    "had",
    "how",
    "many",
    "from",
    "which",
    "first",
    "about",
    "last",
    "after",
    "before",
    "week",
    "day",
    "time",
    "started",
    "start",
    "began",
    "begin",
    "during",
    "for",
    "into",
    "this",
    "then",
    "between",
    "complete",
    "completed",
    "finish",
    "finished",
    "finishing",
    "completing",
    "planned",
    "scheduling",
    "scheduled",
    "deadline",
    "date",
    "goal",
    "been",
    "working",
    "project",
    "work",
    "setting",
    "set",
    "initial",
    "final",
    "there",
    "what",
    "than",
    "where",
    "their",
    "period",
    "phase",
    "full",
    "another",
    "myself",
    "days",
    "weeks",
    "until",
    "since",
    "will",
    "would",
    "were",
    "should",
    "happened",
    "does",
    "made",
    "want",
    "doing",
    "your",
}


def terms(s):
    return {
        word.removesuffix("ing").removesuffix("s")
        for word in re.findall(r"[\w]+", s.lower())
        if len(word) >= 3 and word not in STOP
    }


def split(q):
    q = q.lower().strip(" ?")
    if not re.search(r"\bhow many (?:days|weeks)\b", q):
        return None
    if " between " in q:
        body = q.split(" between ", 1)[1]
        sep = re.search(
            r"\band (?=when |the (?:start|end|deadline)|my (?:first|last|final))", body
        ) or re.search(r"\band ", body)
        if sep:
            return body[: sep.start()], body[sep.end() :]
    if " after " in q:
        tokens = re.split(
            r"\b(?:did|was|were|do|will|have|had) ",
            q.split(" after ", 1)[1],
            maxsplit=1,
        )
        if len(tokens) == 2:
            return tuple(tokens)
    return None


def endpoint(scope, fragment, visible):
    ranked = []
    for item in visible:
        x = item["link"]
        label = x["label"]
        overlap = terms(fragment) & terms(label)
        score = sum(2 if len(w) >= 7 else 1 for w in overlap)
        if not score:
            continue
        # A deadline can answer a deadline query, never stand in for an
        # observed start. A bound is not an assertion of completion.
        wanted = bool(
            re.search(r"\b(?:deadline|due|target|planned|scheduled)\b", fragment)
        )
        valid = x["mode"] == "on" or (x["mode"] == "by" and wanted)
        if re.search(r"\b(?:start|began|begin|started)\b", fragment) and re.search(
            r"\b(?:end|finished|completed|completion|deadline)\b", label, re.IGNORECASE
        ):
            valid = False
        ranked.append((score, x["turn"], x["literal"], valid))
    ranked.sort(reverse=True)
    best, t, day, eligible = ranked[0] if ranked else (0, 0, 0, False)
    runner = ranked[1][0] if len(ranked) > 1 else 0
    return {
        "scope": scope,
        "turn": t,
        "day": day,
        "score": best,
        "runner": runner,
        "eligible": eligible,
    }


def prepare(prior, lab):
    packets = load(prior / "milestones/packets.json")
    bindings = {
        (r["link"]["scope"], r["link"]["turn"]): r
        for r in load(prior / "bindings.json")
        if r["hint"]
    }
    rows = {}
    for name, p in packets.items():
        scope = name.rsplit("-", 1)[0]
        visible = []
        for t in p["ids"]:
            r = bindings.get((scope, t))
            if (
                r
                and r["span"] + " / " + r["hint"]
                in p["evidence"].split(f"[Turn {t}] ", 1)[1].split("\n", 1)[0]
            ):
                visible.append(r)
        fragments = split(p["question"])
        x, y = fragments or ("", "")
        rows[name] = {
            "route": bool(fragments),
            "lhs": endpoint(scope, x, visible),
            "rhs": endpoint(scope, y, visible),
        }
    spans = load(lab / "durations.json")
    # Control with the correct linguistic label, independent of model output.
    control = next(r for r in spans if r["scope"] == "synthetic" and r["turn"] == 2)
    spans.append(dict(control, role="H", scope="typed"))
    for r in spans:
        for k in ("key", "literal", "span", "report"):
            del r[k]
    pairs = [{k: r[k] for k in ("lhs", "rhs")} for r in rows.values()]
    inputs = {"spans": spans, "pairs": pairs}
    (lab / "requests.json").write_text(json.dumps(inputs))
    (lab / "routes.json").write_text(json.dumps(rows))
    lean = subprocess.run(
        ["lean", "--run", str(LEAN)],
        input=json.dumps([spans, pairs]) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    if lean.returncode:
        raise ValueError((lean.stderr + lean.stdout)[:500])
    (lab / "lean.json").write_text(lean.stdout)
    print("routes", sum(row["route"] for row in rows.values()))


def fit(text, header, protect):
    if not header:
        return text
    assert text.startswith(INTRO)
    chunks = re.split(r"(?m)(?=^\[Turn \d+\] )", text[len(INTRO) :])
    excess = len(text) + len(header) - LIMIT
    if excess > 0:
        choices = []
        for i, line in enumerate(chunks):
            m = re.match(r"\[Turn (\d+)\] ", line)
            if (
                m
                and int(m[1]) not in protect
                and " / stated date " not in line
                and len(line) > excess + 180
            ):
                choices.append((len(line), i))
        if not choices:
            return text
        _, i = max(choices)
        chunks[i] = chunks[i][: -(excess + 2)] + "…\n"
    out = INTRO + header + "".join(chunks)
    assert len(out) <= LIMIT
    return out


def render(prior, lab):
    result = load(lab / "cypher.json")
    assert result == load(lab / "lean.json")
    ends, gaps = result
    routes = load(lab / "routes.json")
    durations = load(lab / "durations.json")
    assert len(gaps) == len(routes) == 200
    assert len(ends) == len(durations) + 1 and ends[-1] is not None
    rows = []
    active = {}
    for r, stop in zip(durations, ends[:-1], strict=True):
        if stop is not None:
            active[(r["scope"], r["turn"])] = (r, stop)
        rows.append(
            {
                k: r[k]
                for k in (
                    "scope",
                    "turn",
                    "role",
                    "clean",
                    "same",
                    "immediate",
                    "direct",
                    "ended",
                    "key",
                )
            }
            | {"days": r["amount"] * r["factor"], "admit": int(stop is not None)}
        )
    save(lab / "intervals.csv", rows)
    packets = load(prior / "milestones/packets.json")
    trace = []
    for (name, row), gap in zip(routes.items(), gaps, strict=True):
        p = packets[name]
        scope = name.rsplit("-", 1)[0]
        x, y = row["lhs"], row["rhs"]
        header = ""
        if row["route"]:
            if gap is None:
                header = "Cypher could not verify two unique date endpoints. Identify missing dates or assumptions. Do not treat a deadline as proof of a start.\n"
            else:
                header = f"Cypher: candidate turn {x['turn']} to turn {y['turn']} = {gap} elapsed days. Check both event meanings. A plan is not proof of completion.\n"
        protect = {x["turn"], y["turn"]}
        for t in p["ids"]:
            if (scope, t) in active:
                r, stop = active[scope, t]
                line = p["evidence"].split(f"[Turn {t}] ", 1)[1].split("[Turn ", 1)[0]
                if r["literal"] in line and r["span"] in line:
                    from datetime import date

                    header += (
                        f"Turn {t}: inferred exclusive end {date.fromordinal(stop)}.\n"
                    )
                    protect.add(t)
        text = fit(p["evidence"], header, protect)
        assert all(f"[Turn {t}] " in text for t in p["ids"])
        trace.append(
            {
                "name": name,
                "route": int(row["route"]),
                "start": x["turn"],
                "end": y["turn"],
                "days": "" if gap is None else gap,
                "changed": int(text != p["evidence"]),
                "chars": len(text),
                "packet": digest(text),
            }
        )
        p["evidence"] = text
    save(lab / "decisions.csv", trace)
    for arm in ("rules", "milestones", "epoch"):
        (lab / arm).mkdir(exist_ok=True)
        if arm != "epoch":
            shutil.copyfile(prior / arm / "packets.json", lab / arm / "packets.json")
    (lab / "epoch/packets.json").write_text(json.dumps(packets))
    print("spans", Counter((r["scope"] == "synthetic", r["admit"]) for r in rows))
    print(
        "packets", Counter((r["route"], r["changed"], r["days"] != "") for r in trace)
    )


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
