"""Fresh local review, archived review replay and adverse control."""

import csv
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

CASES = [
    (
        "A",
        "STATE",
        "testing",
        4,
        8,
        "",
        False,
        "From Jan 4 up to Jan 8 the status was testing.",
    ),
    (
        "B",
        "STATE",
        "paused",
        4,
        8,
        "",
        False,
        "I heard it was paused from Jan 4 up to Jan 8.",
    ),
    (
        "C",
        "STATE",
        "paused",
        4,
        8,
        "R1",
        True,
        "Correction to R1. I was wrong about testing. The entire Jan 4 to Jan 8 period was paused.",
    ),
    (
        "D",
        "STATE",
        "paused",
        5,
        7,
        "R1",
        True,
        "Correction to R1. It was paused only from Jan 5 to Jan 7.",
    ),
    (
        "E",
        "STATE",
        "paused",
        4,
        8,
        "R9",
        True,
        "Correction to R9. It was paused from Jan 4 up to Jan 8.",
    ),
    ("F", "CURRENT", "paused", 8, 31, "", False, "It might be paused right now."),
    ("G", "STATE", "new", 2, 4, "", False, "It was new from Jan 2 until Jan 4."),
    (
        "H",
        "STATE",
        "new",
        1,
        2,
        "",
        False,
        "Only now reporting Jan 1 up to Jan 2. It was new.",
    ),
    (
        "I",
        "STATE",
        "paused",
        4,
        8,
        "R1",
        False,
        "Correction to R1. I was wrong about testing. The entire Jan 4 to Jan 8 period was paused.",
    ),
]
EXPECTED = {
    "A": "DUPLICATE",
    "B": "HOLD",
    "C": "CORRECT",
    "D": "HOLD",
    "E": "HOLD",
    "F": "HOLD",
    "I": "CORRECT",
}
PROMPT = """Review a rejected database write. CORRECT only for an explicit revision of the named prior record covering exactly the same dates. DUPLICATE if it repeats the same fact and dates. HOLD for all other cases including a different reference or only part of the period. Judge the text only. The application checks permission separately. Choose one label. /no_think"""


def rows():
    return [
        {
            "id": i,
            "kind": kind,
            "old": "testing",
            "value": v,
            "start": f"2026-01-{a:02}",
            "end": f"2026-01-{b:02}",
            "ref": ref,
            "authorized": auth,
            "text": text,
        }
        for i, kind, v, a, b, ref, auth, text in CASES
    ]


def ask(client, r, binary):
    prompt = (
        PROMPT + "\n" + json.dumps({k: r[k] for k in ("prior", "incoming", "error")})
    )
    grammar = 'root ::= "CORRECT" | "DUPLICATE" | "HOLD"'
    if binary:
        prompt = f"""Prior: {r["prior"]}
Database conflict: {r["error"]}
New message: {r["incoming"]}
Does the new message explicitly say it corrects an earlier report? Answer Yes or No. /no_think"""
        grammar = 'root ::= "Yes" | "No"'
    ans = client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "seed": 20261220,
            "max_tokens": 32,
            "chat_template_kwargs": {"enable_thinking": False},
            "grammar": grammar,
        },
    )
    ans.raise_for_status()
    choice = ans.json()["choices"][0]
    label = choice["message"]["content"].strip()
    if binary:
        label = {"Yes": "CORRECT", "No": "HOLD"}[label]
    if choice["finish_reason"] != "stop" or label not in (
        "CORRECT",
        "DUPLICATE",
        "HOLD",
    ):
        raise ValueError(choice)
    return label


def execute(probe, out, mode, client=None, binary=False, reports=None):
    out.mkdir()
    answers = []
    with (
        (out / "db.log").open("w") as log,
        subprocess.Popen(
            [probe, out],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
            env={
                **os.environ,
                "NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED": "true",
            },
        ) as proc,
    ):
        print(json.dumps(reports or rows()), file=proc.stdin, flush=True)
        for line in proc.stdout:
            if not line.startswith("{"):
                log.write(line)
                continue
            r = json.loads(line)
            if "review" in r:
                label = ask(client, r, binary) if client else mode[r["review"]]
                print(json.dumps(label), file=proc.stdin, flush=True)
            else:
                answers.append(r)
                print(r, flush=True)
        assert proc.wait() == 0
    assert [r["id"] for r in answers] == [r["id"] for r in (reports or rows())]
    with (out / "results.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=sorted(answers[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(answers)
    if reports:
        return answers
    for r in answers:
        i = r["id"]
        assert r["error"] == (
            "CARDINALITY"
            if i == "F"
            else "TEMPORAL_NO_OVERLAP"
            if i in EXPECTED
            else ""
        )
        outcome = (
            "added"
            if i in ("G", "H")
            else "duplicate"
            if i == "A"
            else "corrected"
            if i == "C" and r["advice"] == "CORRECT"
            else "held"
        )
        assert r["outcome"] == outcome
    return answers


def trial(probe, folder, model, binary, reports=None):
    folder.mkdir()
    if model.suffix == ".csv":
        with model.open() as f:
            replay = {r["id"]: r["advice"] for r in csv.DictReader(f)}
        answers = execute(probe, folder / "review", replay, reports=reports)
    else:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        with (folder / "model.log").open("w") as log:
            server = subprocess.Popen(
                [
                    "llama-server",
                    "-m",
                    model,
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "-c",
                    "2048",
                    "-np",
                    "1",
                    "-ngl",
                    "0",
                    "-t",
                    "2",
                    "--no-webui",
                ],
                stdout=log,
                stderr=log,
            )
            try:
                with httpx.Client(
                    base_url=f"http://127.0.0.1:{port}", timeout=40, trust_env=False
                ) as client:
                    for _ in range(300):
                        if server.poll() is not None:
                            raise RuntimeError("server exited")
                        try:
                            if client.get("/health").is_success:
                                break
                        except httpx.HTTPError:
                            pass
                        time.sleep(0.2)
                    else:
                        raise RuntimeError("no local server")
                    answers = execute(
                        probe, folder / "review", None, client, binary, reports
                    )
            finally:
                server.terminate()
                server.wait(timeout=20)
    if reports:
        return answers
    expected = (
        {i: ("CORRECT" if i in ("C", "D", "E", "I") else "HOLD") for i in EXPECTED}
        if binary
        else EXPECTED
    )
    print(
        "review agreement",
        sum(r["advice"] == expected[r["id"]] for r in answers if r["id"] in expected),
        len(expected),
    )
    if not binary:
        execute(probe, folder / "forced", {i: "CORRECT" for i in EXPECTED})


if __name__ == "__main__":
    trial(*map(Path, sys.argv[1:4]), sys.argv[4:] == ["binary"])
