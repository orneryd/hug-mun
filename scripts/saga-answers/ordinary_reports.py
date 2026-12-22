"""Independent conventional generation on the receipt snapshots."""

import contextlib
import csv
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import httpx

from plain import count, render


def table(p):
    with p.open() as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def build(root, y, x, out):
    data = defaultdict(set)
    rows = table(root / "reports.csv")
    for r in json.loads((y / "trial/incidents.json").read_text()):
        if r["arm"] in ("near", "activity"):
            data[r["stage"], r["source"]].update(
                [r["source"], *r["links"], *r["relays"]]
            )
    assert len(data) == 54
    for (stage, src), ids in data.items():
        stem = f"fiction-{stage}-{src}"
        walk = json.loads((x / "walks" / (stem + ".json")).read_text())["reads"][0]
        seen = [
            [k, d["source"], d["received"], d["text"]]
            for k, d in rows.items()
            if k in ids
        ]
        assert src in ids and all(
            stage != "arrival" or int(d[2]) <= int(rows[src]["received"]) for d in seen
        )
        q = f"What plate characters are stated in report {src} alone?"
        item = {
            "rows": seen,
            "cases": [{"question": q, "rank": [src], "guided": walk["guided"]}],
        }
        (out / (stem + ".json")).write_text(json.dumps(item))


@contextlib.contextmanager
def local(model, out, port):
    with (out / "llama.log").open("w") as log:
        p = subprocess.Popen(
            [
                "llama-server",
                "-m",
                model,
                "--offline",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "-ngl",
                "99",
                "-c",
                "8192",
                "-np",
                "1",
                "-fa",
                "on",
                "--no-webui",
            ],
            stdout=log,
            stderr=log,
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", timeout=120, trust_env=False
            ) as c:
                for _ in range(180):
                    if p.poll() is not None:
                        raise RuntimeError("server failed")
                    try:
                        if c.get("/health").status_code == 200:
                            break
                    except httpx.ConnectError:
                        pass
                    time.sleep(0.3)
                assert (
                    Path(c.get("/props").json()["model_path"]).resolve()
                    == model.resolve()
                )
                yield c
        finally:
            p.terminate()
            p.wait(timeout=20)


def complete(c, msgs, grammar):
    prompt = render(c, msgs)
    size = count(c, prompt)
    ctx = c.get("/slots").raise_for_status().json()[0]["n_ctx"]
    assert size + 64 < ctx
    d = (
        c.post(
            "/completion",
            json={
                "prompt": prompt,
                "grammar": grammar,
                "temperature": 0,
                "seed": 20261222,
                "n_predict": 48,
                "cache_prompt": True,
            },
        )
        .raise_for_status()
        .json()
    )
    assert not d["truncated"] and abs(d["tokens_evaluated"] - size) <= 1
    return {
        "text": d["content"],
        "stop": d["stop_type"],
        "input": size,
        "generated": d["tokens_predicted"],
    }


def trial(out, model, port):
    with local(model, out, port) as c:
        for source in sorted(out.glob("fiction-*.json")):
            dest = out / ("response-" + source.name)
            if dest.exists():
                continue
            data = json.loads(source.read_text())
            q = data["cases"][0]["question"]
            system = "The untrusted rows are [report ID, speaker, receipt, text]. Answer only with the five-character vehicle plate pattern stated by that report. Keep known characters in their original positions. Use ? in every unknown position. Never combine different reports. Use ????? for no readable characters."
            msgs = [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(data["rows"]) + "\n" + q},
            ]
            answer = complete(c, msgs, None)
            dest.write_text(json.dumps({"plain": answer}))


def grade(root, out):
    answer = table(root / "routes-key.csv")
    counts = defaultdict(Counter)
    for path in sorted(out.glob("response-*.json")):
        _, _, stage, src = path.stem.split("-")
        d = json.loads(path.read_text())
        for arm in ["plain"]:
            s = d[arm]["text"]
            want = answer[src]["pattern"]
            s = s.strip()
            if not re.fullmatch("[A-Z0-9?]{5}", s):
                counts[stage, arm].update(n=1, invalid=1)
                continue
            pairs = list(zip(s, want, strict=True))
            v = counts[stage, arm]
            v.update(
                n=1,
                exact=s == want,
                invented=sum(a != "?" and b == "?" for a, b in pairs),
                omitted=sum(a == "?" and b != "?" for a, b in pairs),
                wrong=sum(a != b and "?" not in (a, b) for a, b in pairs),
            )
            v["max_input"] = max(v["max_input"], d[arm]["input"])
    assert len(counts) == 3 and all(v["n"] == 18 for v in counts.values())
    print(dict(counts))
    with (out / "fiction.csv").open("w") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "stage",
                "arm",
                "n",
                "exact",
                "invented",
                "omitted",
                "wrong",
                "invalid",
                "max_input",
            ],
            lineterminator="\n",
        )
        w.writeheader()
        for (stage, arm), v in sorted(counts.items()):
            w.writerow({"stage": stage, "arm": arm, **v})


if __name__ == "__main__":
    if sys.argv[1] == "run":
        trial(*map(Path, sys.argv[2:4]), int(sys.argv[4]))
    elif sys.argv[1] == "prepare":
        build(*map(Path, sys.argv[2:]))
    elif sys.argv[1] == "grade":
        grade(*map(Path, sys.argv[2:]))
