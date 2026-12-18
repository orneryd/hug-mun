"""Cross eight interpretations with two alternate subjects and an ambiguous one."""

import sys
from pathlib import Path

from context_read import client
from dual_graph import gate
from measure import save
from promotion import claim, record
from reader import MODELS
from semantic_gate import request
from semantic_infer import classify

CASES = [
    ("E", "measured latency of 12 ms"),
    ("U", "recorded latency under 12 ms"),
    ("L", "recorded latency above 12 ms"),
    ("T", "set a latency target of 12 ms"),
    ("D", "reduced latency by 12 ms"),
    ("A", "observed latency of roughly 12 ms"),
    ("W", "measured jitter of 12 ms and latency of 40 ms"),
    ("X", "could not confirm a latency of 12 ms"),
]


def cases():
    names = {"A": "North relay AX42", "B": "South relay BY86"}
    menu = {}
    earlier = {}
    for i, (letter, name) in enumerate(names.items(), 1):
        quote = f"We installed the {name}."
        menu[letter] = [
            record("test", letter, f"e{i}.0", i, quote, name.casefold(), True)
        ]
        earlier[letter] = [quote]
    for role, tail in CASES:
        for key, name in list(names.items()) + [("-", "relay")]:
            quote = f"For the {name} we {tail}."
            obs = record("test", key, "e3.0", 3, quote, name.casefold(), True)
            attr = claim(obs["source"], "latency", "ms", "12", explicit=True)
            yield role, key, obs, attr, menu, quote, earlier


def run(work, out):
    rows = []
    with client() as cli, gate("semantics") as apply:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        for i, (role, key, x, a, menu, text, earlier) in enumerate(cases()):
            vote = classify(work, cli, props, "control", i, a, text, earlier)
            role_out, link = apply([request(x, a, menu, text, vote)])[0]
            rows.append(
                {
                    "case": i,
                    "expected_role": role,
                    "expected_link": key,
                    "qwen": vote,
                    "guarded_role": role_out,
                    "guarded_link": vote[1] if link else "-",
                }
            )
    save(out / "controls.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
