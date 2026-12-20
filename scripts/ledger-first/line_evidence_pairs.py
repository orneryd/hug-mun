"""Calibration only. Capture exact BEAM equivalence requests against saved draft lines."""

import shutil
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

from clauses import csv_rows
from competing_audit import interval
from line_evidence import STUDY
from line_evidence_judge import evaluate_calls, questions
from measure import save
from reader import digest, load


def requests(s, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from finish import Cache
    from judge import Judge
    from judge import load as evaluator

    env = evaluator(s / "beam-full-2026-12-17/upstream")
    root = s / "beam-m3-2026-12-17/events"
    cached = Cache(root)
    groups = list(questions(s, lab))
    data = []

    class Capture:
        def __init__(self, judge=None):
            self.judge = judge
            self.records = []

        def invoke(self, prompt):
            if not self.judge:
                from types import SimpleNamespace

                self.records.append(prompt)
                return SimpleNamespace(content="NO")
            value = self.judge.invoke(prompt)
            self.records.append((prompt, "yes" in value.content.lower()))
            return value

    for name, q, _ in groups:
        scope, num = name.rsplit("-", 1)
        lines = load(root / "data" / scope / "answers.json")[int(num) - 1].split("\n")
        data.append((name, q["rubric"], lines))
    out = []
    with closing(cached.conn):
        for pos, (name, ref, lines) in enumerate(data):
            folder, k = name.rsplit("-", 1)
            record = Capture(Judge(cached, f"{folder}-{int(k) - 1:02}"))
            _, mapped = env["align_with_llm"](reference=ref, system=lines, llm=record)
            positive = [p for p, v in record.records if v]
            negative = [p for p, v in record.records if not v]
            negative.sort(key=digest)
            other, _, rotated = data[(pos + 2) % len(data)]
            assert other.rsplit("-", 1)[0] != folder
            matched = [(i, label) for i, label in enumerate(mapped) if label in ref]
            for j, ((i, label), yes) in enumerate(zip(matched, positive, strict=True)):
                probe = Capture()
                for second in (lines[i], rotated[i % len(rotated)]):
                    env["llm_equivalence"](
                        first_paragraph=label, second_paragraph=second, llm=probe
                    )
                assert yes == probe.records[0]
                controls = [("positive", yes), ("other", probe.records[1])]
                if negative:
                    controls.append(("negative", negative[j % len(negative)]))
                for kind, messages in controls:
                    p = {
                        "messages": messages,
                        "model": "gemma-ledger.gguf",
                        "temperature": 0,
                        "max_tokens": 8,
                        "seed": 20261220,
                        "chat_template_kwargs": {"enable_thinking": False},
                    }
                    # Require the full YES or NO token sequence.
                    p["grammar"] = 'root ::= "YES" | "NO"'
                    assert sum(len(m["content"]) for m in messages) <= 16000
                    out.append(
                        {
                            "name": name,
                            "mode": kind,
                            "slot": i,
                            "hash": digest(p),
                            "payload": p,
                        }
                    )
    return sorted(out, key=lambda r: r["hash"])


def run(s, notes, lab, live):
    calls = requests(s, lab)
    path = lab / "pair-choices.csv"
    if live:
        evaluate_calls(lab, calls, path, True)
    elif not path.exists():
        shutil.copyfile(notes / STUDY / path.name, path)
    cases = csv_rows(path)
    for r, x in zip(cases, calls, strict=True):
        assert all(str(x[k]) == r[k] for k in ("name", "mode", "slot", "hash"))
    results = []
    for m in ("positive", "negative", "other"):
        sub = [r for r in cases if r["mode"] == m]
        counts = Counter(r["code"] for r in sub)
        assert set(counts) <= {"YES", "NO", "invalid"}
        ids = {r["name"] + "-" + r["slot"]: int(r["code"] == "YES") for r in sub}
        assert len(ids) == len(sub)
        # Preserve the conversation as the resampling unit, even across both questions.
        values = {
            name.rsplit("-", 2)[0] + "-" + str(i): v
            for i, (name, v) in enumerate(ids.items())
        }
        bounds = interval({k: 0 for k in values}, values)
        results.append(
            {
                "mode": m,
                "low_yes_pct": bounds["low_pp"],
                "high_yes_pct": bounds["high_pp"],
                "cases": len(sub),
                "questions": len({r["name"] for r in sub}),
                "unique": len({r["hash"] for r in sub}),
                "yes": counts["YES"],
                "no": counts["NO"],
                "invalid": counts["invalid"],
            }
        )
    assert results[0]["cases"] == 224
    save(lab / "pair-results.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), live=len(sys.argv) > 4)
