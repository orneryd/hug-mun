"""Render a graph request using a local model. Model output can never supply a value."""

import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from identity_slots_dates import verify
from measure import save, sha
from reader import load

ORDINALS = ("first", "second", "third", "fourth", "fifth")
INSTRUCTION = """Ask one neutral question about the reported license plate. Request ONLY the two given character positions, in that order. Use ordinal words and the phrase 'characters on the plate'. Do not suggest an answer, repeat any plate details or ask for the entire plate. After the question say that unknown is acceptable. Return only the question and that sentence on one line. /no_think"""
GRAMMAR = r'''root ::= intro position " and " position " characters on the plate? " unknown
intro ::= "What were the " | "Could you confirm the " | "Can you provide the "
position ::= "first" | "second" | "third" | "fourth" | "fifth"
unknown ::= "Unknown is fine." | "You can say unknown." | "If unsure, say unknown."'''
APPROVED = re.compile(
    r"(?:What were|Could you confirm|Can you provide) the ([a-z]+) and ([a-z]+) characters on the plate\? (?:Unknown is fine|You can say unknown|If unsure, say unknown)\."
)


def request(positions):
    a, b = positions
    if not 1 <= a < b <= len(ORDINALS):
        raise ValueError("ordered distinct positions required")
    return ORDINALS[a - 1], ORDINALS[b - 1]


def matches(text, positions):
    m = APPROVED.fullmatch(text)
    return m is not None and m.groups() == request(positions)


def render(positions):
    a, b = request(positions)
    return f"What were the {a} and {b} characters on the plate? If unsure, say unknown."


def prompt(item):
    a, b = request(item["positions"])
    return (
        INSTRUCTION
        + "\nReport (quoted data): "
        + json.dumps(item["report"])
        + f"\nRequested positions: {a} and {b}."
    )


def generate(client, item, mode):
    text = prompt(item)
    assert len(text) <= 16000
    params = {
        "messages": [{"role": "user", "content": text}],
        "max_tokens": 72,
        "seed": 20261220,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if mode == "grammar":
        params["grammar"] = GRAMMAR
    answer = client.post("/v1/chat/completions", json=params)
    answer.raise_for_status()
    result = answer.json()
    option = result["choices"][0]
    assert result["usage"]["prompt_tokens"] < 1976
    return {
        "id": item["id"],
        "arm": mode,
        "text": option["message"]["content"].strip(),
        "finish": option["finish_reason"],
        "chars": len(text),
        "tokens": result["usage"]["prompt_tokens"],
    }


def run(notes, out, model):
    verify(notes, out, "task-seal.csv", "next-question")
    generate_all(load(out / "tasks.json"), out, model)


def generate_all(tasks, out, model):
    assert (
        sha(model) == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with (out / "model.log").open("w") as log:
        server = subprocess.Popen(
            [
                "llama-server",
                "-m",
                str(model),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "-c",
                "2048",
                "-np",
                "1",
                "-ngl",
                "auto",
                "-t",
                "2",
                "--no-webui",
            ],
            stdout=log,
            stderr=log,
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", timeout=120, trust_env=False
            ) as client:
                for _ in range(300):
                    if server.poll() is not None:
                        raise RuntimeError("local server exited")
                    try:
                        if client.get("/health").is_success:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("no local server")
                rows = []
                for n, item in enumerate(tasks):
                    arms = ["free", "grammar"]
                    for arm in arms[:: (-1 if n % 2 else 1)]:
                        rows.append(generate(client, item, arm))
                save(out / "wording.csv", rows)
        finally:
            server.terminate()
            server.wait(timeout=30)


def evaluate(out):
    import csv

    with (out / "wording.csv").open() as f:
        rows = list(csv.DictReader(f))
    tasks = {r["id"]: r for r in load(out / "tasks.json")}
    by_key = {(r["id"], r["arm"]): r for r in rows}
    assert len(rows) == len(by_key) == 2 * len(tasks)
    results = []
    for key, task in tasks.items():
        pos = task["positions"]
        fixed = render(pos)
        for arm in ("free", "grammar", "template", "guarded"):
            r = (
                by_key[key, "grammar" if arm == "guarded" else arm]
                if arm != "template"
                else {"text": fixed, "finish": "stop"}
            )
            ok = r["finish"] == "stop" and matches(r["text"], pos)
            fallback = arm == "guarded" and not ok
            text = fixed if fallback else r["text"]
            valid = (ok or fallback) and matches(text, pos)
            if arm in ("guarded", "template"):
                assert valid
            results.append(
                {
                    "id": key,
                    "arm": arm,
                    "correct": int(valid),
                    "fallback": int(fallback),
                    "text": text,
                }
            )
    save(out / "delivered.csv", results)
    totals = []
    for arm in ("free", "grammar", "template", "guarded"):
        for subset in ("arrival", "final", "later", "control", "reports"):
            part = [
                r
                for r in results
                if r["arm"] == arm
                and (
                    not r["id"].startswith("control")
                    if subset == "reports"
                    else r["id"].startswith(subset)
                )
            ]
            totals.append(
                {
                    "arm": arm,
                    "subset": subset,
                    "n": len(part),
                    "exact": sum(r["correct"] for r in part),
                    "fallback": sum(r["fallback"] for r in part),
                }
            )
    save(out / "questions.csv", totals)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        run(*map(Path, sys.argv[1:]))
    evaluate(Path(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]))
