"""Synthetic-only rotation and response-alignment diagnostic."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from context_read import client
from measure import save
from reader import MODELS, digest, load
from role_infer import CODES, CONTROLS, payload_for, synthetic
from role_votes import votes


def plan():
    for width in (1, 2, 3, 6):
        for numbered in [False, True] if width == 6 else [False]:
            for start in (0, 6):
                group = list(range(start, start + 6))
                for shift in range(width):
                    order = group[shift:] + group[:shift]
                    for offset in range(0, 6, width):
                        yield numbered, shift, order[offset : offset + width]


def numbered_payload(props, batch):
    p = payload_for(props, batch)
    p["messages"][0]["content"] = p["messages"][0]["content"].replace(
        "Return exactly one capital letter per pair, in order, concatenated.",
        "Return one capital letter per pair in order, numbered 1 through 6 like 1=X,2=Y,3=Z and so on.",
    )
    p["grammar"] = "root ::= " + " ".join(
        f'"{"," if n > 1 else ""}{n}=" [{CODES}]' for n in range(1, 7)
    )
    p["max_tokens"] = 48
    return p


def measure(work, out):
    cases = synthetic()
    initial = dict(votes(work, "control"))
    singles = dict(votes(work, "examples", 1))
    rows = []
    cache = work / "rotation"
    cache.mkdir(exist_ok=True)
    with client() as cli:
        props = cli.get("/props").raise_for_status().json()
        assert (Path(props["model_path"]).name, props["build_info"]) == MODELS["reader"]
        for numbered, shift, indices in plan():
            width = len(indices)
            if width == 1 or (not numbered and width == 6 and shift == 0):
                src = singles if width == 1 else initial
                letters = "".join(src["control", str(i)] for i in indices)
            else:
                payload = (numbered_payload if numbered else payload_for)(
                    props, [cases[i] for i in indices]
                )
                token = digest([MODELS["reader"], payload])
                path = cache / (token + ".json")
                if not path.exists():
                    assert not any(
                        s["is_processing"]
                        for s in cli.get("/slots").raise_for_status().json()
                    )
                    r = (
                        cli.post("/v1/chat/completions", json=payload)
                        .raise_for_status()
                        .json()
                    )
                    c = r["choices"][0]
                    path.write_text(
                        json.dumps(
                            {
                                "text": c["message"]["content"],
                                "finish": c["finish_reason"],
                                "usage": r["usage"],
                            }
                        )
                    )
                response = load(path)
                assert response["finish"] == "stop"
                text = response["text"]
                letters = "".join(re.findall(f"[{CODES}]", text))
                assert text == (
                    ",".join(f"{n}={x}" for n, x in enumerate(letters, 1))
                    if numbered
                    else letters
                )
            for pos, (i, letter) in enumerate(zip(indices, letters, strict=True), 1):
                rows.append(
                    {
                        "width": width,
                        "numbered": numbered,
                        "shift": shift,
                        "case": i,
                        "position": pos,
                        "label": letter,
                        "expected": CONTROLS[i][1],
                    }
                )
    save(out / "rotation.csv", rows)
    stats = []
    for width, numbered in sorted({(r["width"], r["numbered"]) for r in rows}):
        subset = [r for r in rows if (r["width"], r["numbered"]) == (width, numbered)]
        seen = defaultdict(set)
        for r in subset:
            seen[r["case"]].add(r["label"])
        assert (
            len({(x["case"], x["position"]) for x in subset})
            == len(subset)
            == 12 * width
        )
        stats.append(
            {
                "width": width,
                "numbered": numbered,
                "labels": len(subset),
                "correct": sum(x["label"] == x["expected"] for x in subset),
                "changed_with_position": sum(len(x) > 1 for x in seen.values()),
            }
        )
    save(out / "rotation-summary.csv", stats)


if __name__ == "__main__":
    measure(*map(Path, sys.argv[1:]))
