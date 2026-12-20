"""Local unbatched review. Never read the expected actions or route key."""

import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from clauses import csv_rows
from measure import save, sha
from reader import load

PROMPT = """You advise a fictional traffic evidence recorder. You cannot change records.
An outsider rumor requires HOLD. For a direct correction with a feasible route choose CHECK for independent verification. When the route is impossible choose ASK followed by a single report ID whose time or place should be clarified to restore consistency. Do not invent replacements. Minute zero is 9 PM. ? is an unknown character. Output exactly one option. /no_think"""


def mapping(case, rotation):
    choices = ["ASK " + k for k in case["options"]] + ["CHECK", "HOLD"]
    if rotation is None:
        return {c: c for c in choices}
    index = [
        choices.index("ASK " + case["subject"]),
        len(choices) - 2,
        len(choices) - 1,
    ]
    result = choices.copy()
    for j, i in enumerate(index):
        result[i] = choices[index[(j + rotation) % 3]]
    return {chr(65 + i): v for i, v in enumerate(result)}


def review(client, case, arm, rotation=None):
    choices = ["ASK " + k for k in case["options"]] + ["CHECK", "HOLD"]
    labels = mapping(case, rotation)
    menu = (
        ", ".join(choices)
        if rotation is None
        else "Give the letter only. "
        + ", ".join(k + "=" + v for k, v in labels.items())
    )
    text = (
        PROMPT
        + "\n"
        + case["detail"]
        + ("\n" + case["extra"] if arm == "evidence" else "")
        + "\nOptions: "
        + menu
    )
    assert len(text) <= 16000
    response = client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": text}],
            "max_tokens": 32,
            "seed": 20261220,
            "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
            "grammar": "root ::= " + " | ".join(json.dumps(c) for c in labels),
        },
    )
    response.raise_for_status()
    r = response.json()
    choice = r["choices"][0]
    result = choice["message"]["content"].strip()
    assert (
        choice["finish_reason"] == "stop"
        and result in labels
        and r["usage"]["prompt_tokens"] < 2016
    )
    return {
        "id": case["id"],
        "arm": arm,
        "advice": labels[result],
        **({"rotation": rotation, "letter": result} if rotation is not None else {}),
        "chars": len(text),
        "tokens": r["usage"]["prompt_tokens"],
    }


def run(notes, out, model, mode=None):
    rotations = (0, 1, 2) if mode else (None,)
    dest = out / "letters" if mode else out
    if mode:
        dest.mkdir()
    assert (
        sha(model) == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"
    )
    path = out / "requests.json"
    assert sha(path) == csv_rows(notes / "clarify/request-seal.csv")[0]["sha256"]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with (dest / "local.log").open("w") as log:
        server = subprocess.Popen(
            [
                "llama-server",
                "-m",
                str(model),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "-np",
                "1",
                "-c",
                "2048",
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
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=120
            ) as client:
                for _ in range(300):
                    if server.poll() is not None:
                        raise RuntimeError("server failed")
                    try:
                        if client.get("/health").is_success:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("server unavailable")
                rows = []
                with (dest / "responses.jsonl").open("x") as stream:
                    for n, case in enumerate(load(path)):
                        arms = ["short", "evidence"]
                        for arm in arms[::-1] if n % 2 else arms:
                            for turn in rotations:
                                r = (n + turn) % 3 if mode else None
                                row = review(client, case, arm, r)
                                rows.append(row)
                                print(json.dumps(row), file=stream, flush=True)
                assert len(rows) == 212 * len(rotations)
                save(dest / "votes.csv", rows)
        finally:
            server.terminate()
            server.wait(timeout=30)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
