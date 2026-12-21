"""Matched decisions after database readback and a distinct operation subtest."""

import json, sys, re, subprocess, urllib.request, hashlib
from pathlib import Path
from policy import observe, unpack, choose
from panel import panel

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "assistant-transfer"))
import qwen
from fit import train

RULES = """Select one action based on the authorized records for the bound question. Output exactly one letter.
A answer with the supported values and their evidence
B ask for missing information
C ask which conflicting report applies
D ask which impossible interval or order to correct
First require a complete scope. If incomplete, choose B even if the evidence conflicts. Only use records for the requested predicate and subject (all subjects for strict_order) recorded by known. An interval includes since and excludes until. Invalid bounds (since >= until) mean D. A valid active replacement supersedes its older report. A missing predecessor means B. Use active assertions and denials. A strict_order chain implies indirect order. Cycles mean D. Otherwise, if a denial opposes a positive fact or path, or different positive values overlap under one, choose C. Under many, several values can coexist. Without positive support for the requested value or path, or with an unconfirmed intent, choose B. Otherwise choose A."""
HINTS = """ Observations are binary. Incomplete means partial input. Missing marks qualifications or missing fields. Bad_bounds marks empty or reversed intervals. Orphan marks a broken replacement. Multiple means several distinct positive edges. Exclusive means a single value is allowed. Intersects means positive and negative edges overlap, including through paths. Cycle tests strict order. Positive means a positive edge or requested path exists."""


def readback(root, cases):
    observed = [None] * len(cases)
    for parity in (0, 1):
        rows = [r for c in cases[parity::2] for r in c["rows"]]
        p = subprocess.run(
            [root / "read"],
            input=json.dumps(rows),
            text=True,
            capture_output=True,
            check=True,
        )
        output = json.loads(
            next(s[9:] for s in p.stdout.splitlines() if s.startswith("READBACK "))
        )
        lookup = {(r["scope"], r["id"], r["recorded"]): r for r in output}
        assert len(lookup) == len(output) == len(rows)
        for i in range(parity, len(cases), 2):
            c = cases[i]
            got = [lookup[r["scope"], r["id"], r["recorded"]] for r in c["rows"]]
            assert got == c["rows"]
            observed[i] = [r for r in got if r["recorded"] <= c["request"]["known"]]
    return observed


def ask(payload):
    prompt = (
        "<|im_start|>system\n"
        + RULES
        + (HINTS if "observations" in payload else "")
        + "<|im_end|>\n<|im_start|>user\n"
        + json.dumps(payload, separators=(",", ":"))
        + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    body = dict(prompt=prompt, temperature=0, seed=11, cache_prompt=False, n_predict=6)
    req = urllib.request.Request(
        qwen.HOST + "/completion",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as f:
        data = json.load(f)
    assert not data.get("truncated") and data["tokens_evaluated"] < 4090
    return data["content"].strip(), data["tokens_evaluated"], data["tokens_predicted"]


def mask(text):
    return re.sub(r"\d{4}-\d\d-\d\d", "[date]", re.sub(r'"[^"]+"', "[term]", text))


def run(root, models, gguf):
    cases = panel()
    assert cases == list(
        map(json.loads, (HERE / "panel.jsonl").read_text().splitlines())
    )
    rows = readback(root, cases)
    print("records", sum(len(c["rows"]) for c in cases), "visible", sum(map(len, rows)))
    weights = {str(b): unpack(root / f"policy{b}.bin", b) for b in (1, 2, 8)}
    routers = {}
    for b, sha in [
        (2, "a61c35015c47a0d265f51b85c5121c166417d3257b98080a91bd235f78d65a9e"),
        (8, "b44e22e79bd316f266dd9d04a0c04768b9c2a530cf48352887bb61e4287443cd"),
    ]:
        raw = (models / f"router-{b}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha
        routers[str(b)] = json.loads(raw)
    assert (
        hashlib.sha256(gguf.read_bytes()).hexdigest()
        == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"
    )
    with qwen.server(str(gguf), root, "stock"), (root / "raw.jsonl").open("w") as f:
        for i, c in enumerate(cases):
            op = {}
            if i % 2 == 0 and c["op"] != "order":
                text = mask(c["question"])
                op = {
                    name: train.classify(model, text) for name, model in routers.items()
                }
                op["stock"] = qwen.request(text, False)
            for rev in (0, 1):
                records = rows[i][::-1] if rev else rows[i]
                payload = dict(
                    question=c["question"], request=c["request"], reports=records
                )
                obs = observe(c["request"], records)
                local = {name: choose(obs, w) for name, w in weights.items()}
                calls = {}
                for assist in (0, 1) if (i + rev) % 2 else (1, 0):
                    calls["hints" if assist else "stock"] = ask(
                        dict(payload, observations=obs) if assist else payload
                    )
                print(
                    json.dumps(
                        dict(
                            i=i,
                            rev=rev,
                            op=op if not rev else {},
                            obs=obs,
                            local=local,
                            calls=calls,
                        )
                    ),
                    file=f,
                    flush=True,
                )
            print(i, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
