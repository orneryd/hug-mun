"""Retrospective coverage on answerable cases only. No execution fallback."""

from compare import fixtures, Path, sys, score, json


def observation(r, panel):
    g = score.check(panel, r)
    return (
        g["exact"]
        and g["verified"] == g["total"] == g["dated"]
        and not (g["stale"] or g["badretry"])
    )


def report(root):
    def read(a):
        return json.loads((root / f"result-{a}.json").read_text())["graph"]

    panel = [
        json.loads(s) for s in (fixtures / "questions.jsonl").read_text().splitlines()
    ]
    first = read("2")
    result = {}
    for arm in ["8", "mixed", "vocab", "ffn", "q4", "q6", "q8", "base"]:
        extra = [[], []]
        for r, s in zip(first, read(arm), strict=True):
            assert (r["live"], r["id"]) == (s["live"], s["id"])
            if observation(r, panel):
                if observation(s, panel):
                    assert r["data"] == s["data"] and r["text"] == s["text"]
            elif (
                r["data"]["result"] == "clarify"
                and not r["writes"]
                and not r["data"]["rows"]
                and observation(s, panel)
            ):
                extra[int(r["live"])].append(r["id"])
        result[arm] = extra
    return result


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=1))
