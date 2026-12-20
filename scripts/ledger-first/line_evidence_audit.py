"""Reference-only diagnostic. Keep separate from generation and model judgment."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from line_evidence_judge import questions
from line_evidence_score import historic
from measure import save
from operation_router_dense import restore_compact
from reader import load
from timeline_axes import keywords


def maximum(edges):
    """Count possible distinct matches with an augmenting path per target."""
    owners = {}

    def attempt(i, seen):
        for slot in edges[i]:
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in owners or attempt(owners[slot], seen):
                owners[slot] = i
                return True
        return False

    for i in range(len(edges)):
        attempt(i, set())
    return len(owners)


def words(text):
    return keywords(
        re.sub(
            r"^\s*(?:the\s+)?(?:llm\s+)?(?:response|answer)\s+(?:should|must)\s+(?:mention|include)\s*:?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )
    )


def menu(wanted, units, rate):
    threshold = max(2, (len(wanted) * rate + 99) // 100)
    return [j for j, unit in enumerate(units) if len(unit & wanted) >= threshold]


def run(s, base, axes, lab):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    from judge import load as evaluator

    groups = list(questions(s, lab))
    env = evaluator(s / "beam-full-2026-12-17/upstream")
    old = dict(historic(s, env, {n: q for n, q, _ in groups}))
    summary = defaultdict(Counter)
    matching = []
    previous = None
    for name, q, views in groups:
        scope, num = name.rsplit("-", 1)
        if scope != previous:
            folder = s / "beam-m3-2026-12-17/events/data" / scope
            blind = load(folder / "blind.json")
            bank = {
                "u" + k: v
                for k, v in load(base / "graph" / (scope + ".json"))[1].items()
            }
            allterms = [keywords(x[2]) for spans in bank.values() for x in spans]
            packets = load(axes / "packets" / (scope + ".json"))
            previous = scope
        i = int(num) - 1
        raw = load(folder / f"{i:02}.json")["evaluation"]
        prior = blind[i]["evidence"]
        # Exploratory control. A prompt block also includes the assistant reply.
        blocks = [x for x in re.split(r"\[Turn \d+[^\]]*\]", prior) if x.strip()]
        assert all(x.startswith(" User: ") for x in blocks)
        paragraphs = [keywords(x) for x in blocks]
        users = [
            keywords(
                re.sub(
                    r"\[[^\]]+\]",
                    "",
                    x.split("\nAssistant: ")[0].removeprefix(" User: "),
                )
            )
            for x in blocks
        ]

        _, selected = restore_compact(bank, packets[name + "_expand_192"][1])
        excerpts = [keywords(x[2]) for xs in selected.values() for x in xs]
        fields = {mode: [keywords(x) for x in lines] for mode, lines in views.items()}
        fields.update(
            prompt=paragraphs,
            user_only=users,
            expanded=excerpts,
            answer=[set().union(*fields["draft"])],
        )
        lookup = [words(label) for label in q["rubric"]]
        valid = [w for w in lookup if len(w) >= 2]
        needed = set().union(*valid)
        candidates = [x for x in allterms if len(x & needed) >= 2]
        fields["index"] = candidates
        for rate in (50, 75):
            edges = {
                k: [menu(w, units, rate) for w in valid] for k, units in fields.items()
            }
            for k, options in edges.items():
                matching.append(
                    {
                        "name": name,
                        "percent": rate,
                        "view": k,
                        "targets": len(valid),
                        "any": sum(map(bool, options)),
                        "distinct": maximum(options),
                    }
                )
            j = 0
            for idx, w in enumerate(lookup):
                credit = float(raw["llm_judge_responses"][idx]["score"])
                status = (
                    "matched"
                    if idx in old[name].values()
                    else {0: "zero", 0.5: "partial", 1: "full"}[credit]
                )
                for kind in ("all", status):
                    c = summary[rate, kind]
                    c["total"] += 1
                    if len(w) < 2:
                        c["short"] += 1
                        continue
                    c["tested"] += 1
                    for k, options in edges.items():
                        c[k] += int(bool(options[j]))
                    for k, a, b in (
                        ("spread_only", "answer", "draft"),
                        ("prompt_not_line", "prompt", "draft"),
                        ("expanded_not_prompt", "expanded", "prompt"),
                        ("index_not_prompt", "index", "prompt"),
                        ("user_not_line", "user_only", "draft"),
                        ("expanded_not_user", "expanded", "user_only"),
                    ):
                        c[k] += int(bool(edges[a][j]) and not edges[b][j])
                if len(w) >= 2:
                    j += 1
    assert all(summary[rate, "all"]["total"] == 1536 for rate in (50, 75))
    save(
        lab / "stages.csv",
        [
            dict(percent=rate, kind=kind, **{k: c[k] for k in summary[50, "all"]})
            for (rate, kind), c in summary.items()
        ],
    )
    save(lab / "capacity.csv", matching)
    print("Checked", len(matching), "match sets")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
