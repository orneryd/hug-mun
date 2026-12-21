"""Exploratory test of row selection with forced choice and reversed position."""

import sys, json
from pathlib import Path
from readback import fresh
from model import mx, open_model
from adapt import attach


def tasks():
    for prompt, *_ in fresh():
        lines = prompt.splitlines()
        rows = [line for line in lines if ": " in line]
        ask = [line for line in lines if ": " not in line]
        assert len(rows) == 2 and len(ask) == 1
        yield ask[0], rows


def run(root, arm):
    model, t, _ = open_model(root / ("mixed" if arm == "adapted" else arm))
    if arm == "adapted":
        attach(model)
        model.load_weights(str(root / "copy.safetensors"), strict=False)
        model.eval()
    ids = [t.encode(k) for k in "AB"]
    assert list(map(len, ids)) == [1, 1]
    choices = mx.array([x[0] for x in ids])

    def pick(ask, rows):
        q = (
            "Which row answers the request? Output A or B only.\nA. "
            + rows[0]
            + "\nB. "
            + rows[1]
            + "\nRequest: "
            + ask
            + "\nOutput the row letter only."
        )
        text = "<start_of_turn>user\n" + q + "<end_of_turn>\n<start_of_turn>model\n"
        h = model.model(mx.array([[2] + t.encode(text)]))[:, -1, :]
        z = model.model.embed_tokens.as_linear(h)[0, choices]
        return z.tolist()

    out = [[pick(q, r), pick(q, r[::-1])] for q, r in tasks()]
    (root / ("choice-" + arm + ".json")).write_text(json.dumps(out) + "\n")


def grade(root):
    for arm in ("base", "mixed", "adapted"):
        rows = json.loads((root / ("choice-" + arm + ".json")).read_text())
        assert len(rows) == 32
        scores = [
            [a != b and int(b > a) == (i % 2) ^ k for k, (a, b) in enumerate(v)]
            for i, v in enumerate(rows)
        ]
        print(
            arm,
            "original",
            sum(s[0] for s in scores),
            "reversed",
            sum(s[1] for s in scores),
            "both",
            sum(all(s) for s in scores),
        )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "report":
        grade(root)
    else:
        run(root, sys.argv[2])
