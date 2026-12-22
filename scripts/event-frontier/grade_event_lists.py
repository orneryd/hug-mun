"""Inspect the frozen event and lexical shortlists after sealing delivery."""

import json
import sys
from collections import Counter
from pathlib import Path

import score_grammar
from measure import save
from reply_event_lists import ARMS


def run(s, prior, out):
    rows = json.loads((out / "audit.json").read_text())
    stages = Counter()

    def inspect_gap(scope, i, gap, d, pos):
        r = rows[scope][i]
        event = r["events"]
        for k in gap:
            j = pos[k]
            lex = d["neutral_pairrank"][i, j]
            fused = d["fusedrank"][i, j]
            top = 0 < fused <= 4
            hit = k in event
            stages.update(
                required=1,
                no_query=int(not r["parsed"]),
                no_verb=int(r["parsed"] and not hit and k not in r["reasons"]),
                role_conflict=int(r["reasons"].get(k) == "conflict"),
                no_anchor=int(r["reasons"].get(k) == "anchor"),
                event=int(hit),
                event_only=int(hit and not lex),
                event_four=int(k in event[:4]),
                parent_only=int(not hit and k in r["via"]),
                entered=int(top and not 0 < lex <= 4),
                exited=int(0 < lex <= 4 and not top),
                first_four=int(top),
                bought_four=int(top and d["fusedheld"][i, j]),
                bought_later=int(fused > 4 and d["fusedheld"][i, j]),
                missed_four=int(top and not d["fusedheld"][i, j]),
            )

    score_grammar.run(
        s,
        prior,
        out,
        arms=ARMS,
        primary="fused",
        own_list=True,
        inspect_gap=inspect_gap,
    )
    assert (
        sum(
            stages[k]
            for k in ("no_query", "no_verb", "role_conflict", "no_anchor", "event")
        )
        == stages["required"]
        == 59
    )
    save(out / "funnel.csv", [dict(stages)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
