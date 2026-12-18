"""One public source span per metered Luna request, no answer keys or conversation IDs."""

import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from frame_dates import prompt, sparse
from frame_infer import body as indexed
from frame_infer import questions, sources
from leads_luna import body, identity
from measure import save

CAP = 2_000_000


def payload(text, is_date):
    request = prompt(text) if is_date else indexed(text)
    system, user = request["messages"]
    task = body(system["content"], "", request["max_tokens"])
    task["input"] = user["content"]
    return task


def phase(client, items, lab, stage):
    tasks = {}
    rows = []
    for scope, key, text, _ in items:
        data = payload(text, stage == "dates")
        h = identity(data)
        tasks[h] = data
        rows.append({"scope": scope, "key": key, "request": h})
    print(stage, len(rows), len(tasks), flush=True)

    def ask(h):
        return client.complete(h, tasks[h]).strip()

    keys = list(tasks)
    ask(keys[0])
    with ThreadPoolExecutor(max_workers=6) as pool:
        for i, _ in enumerate(pool.map(ask, keys[1:]), 2):
            if i % 100 == 0:
                print(stage, i, flush=True)
    results = {
        k: v
        for k, v in client.conn.execute(
            "select hash,response from calls where status='ok'"
        )
    }
    bad = 0
    for row in rows:
        value = results.get(row["request"], "").strip()
        pattern = (
            r"(?:U|[+-]P\d+D|(?:\d{4}-|--)\d\d(?:-\d\d)?)"
            if stage == "dates"
            else r"[DPCNU][0-9|,]+"
        )
        if not re.fullmatch(pattern, value):
            bad += 1
            value = ""
        row["code"] = value
    save(lab / (stage + ".csv"), rows)
    print(stage, "invalid", bad, flush=True)


def run(prior, ref, prev, lab):
    if os.getenv("ALLOW_LUNA") != "yes" or not __debug__:
        raise ValueError("live inference disabled")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    import api

    api.CAP = CAP
    client = api.Client(lab)
    try:
        literals = sorted(set(sparse(prior, ref)))
        assert len(literals) == 314
        phase(
            client,
            [("date", str(i), s, None) for i, s in enumerate(literals)],
            lab,
            "dates",
        )
        phase(client, sources(prior, ref), lab, "statements")
        phase(client, questions(prev, ref), lab, "queries")
    finally:
        used = client.conn.execute("select sum(cost),count(*) from calls").fetchone()
        print("microdollars, attempts", used, flush=True)
        client.http.close()
        client.conn.close()


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
