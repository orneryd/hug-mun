"""Budgeted, resumable requests. SQLite is private and never committed."""

import hashlib
import json
import os
import random
import sqlite3
import threading
import time

import httpx

LOCK = threading.Lock()
CAP = 15_000_000  # microdollars for the entire full suite


class Budget(Exception):
    pass


class Client:
    def __init__(self, root):
        self.conn = sqlite3.connect(
            root / "meter.sqlite",
            timeout=60,
            check_same_thread=False,
            isolation_level=None,
        )
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS calls(id integer primary key, name text, hash text, status text, cost real, response text, info text)"""
        )
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS lookup ON calls(name,hash,status)"
        )
        self.http = httpx.Client(
            headers={
                "Authorization": "Bearer "
                + (os.getenv("OPENAI_API_KEY") or os.environ["OPENAI_KEY"])
            },
            timeout=100,
            limits=httpx.Limits(max_connections=80, max_keepalive_connections=60),
        )

    def complete(self, name, body):
        luna = body["model"] == "gpt-6-luna"
        route = "responses" if luna else "chat/completions"
        assert body["model"] in ("gpt-6-luna", "gpt-4.1-mini")
        encoded = json.dumps(body, ensure_ascii=False).encode()
        digest = hashlib.sha256(encoded).hexdigest()
        # Reserve a conservative byte bound with input cache writes included.
        ir, orr = (0.125, 0.50) if luna else (0.4, 1.6)
        limit = body["max_output_tokens" if luna else "max_completion_tokens"]
        bound = (len(encoded) + 512) * ir + limit * orr
        for attempt in range(6):
            with LOCK:
                c = self.conn
                c.execute("BEGIN IMMEDIATE")
                try:
                    cached = c.execute(
                        "SELECT hash,response FROM calls WHERE name=? AND (status='ok' OR (status='incomplete' AND name LIKE '%-answer' AND length(response)>0))",
                        (name,),
                    ).fetchone()
                    if cached:
                        if cached[0] != digest:
                            raise ValueError("input changed " + name)
                        return cached[1]
                    total = c.execute(
                        "SELECT coalesce(sum(cost),0) FROM calls"
                    ).fetchone()[0]
                    if total + bound > CAP:
                        raise Budget(name)
                    row = c.execute(
                        "INSERT INTO calls(name,hash,status,cost) VALUES(?,?,'open',?)",
                        (name, digest, bound),
                    ).lastrowid
                finally:
                    c.execute("COMMIT")
            status = "unknown"
            cost = bound
            output = ""
            info = {}
            wait = 0
            try:
                r = self.http.post("https://api.openai.com/v1/" + route, json=body)
                info = {
                    "request": r.headers.get("x-request-id"),
                    "rpm": r.headers.get("x-ratelimit-limit-requests"),
                    "tpm": r.headers.get("x-ratelimit-limit-tokens"),
                }
                if r.status_code != 200:
                    status = str(r.status_code)
                    if r.status_code < 500:
                        cost = 0
                    try:
                        err = r.json()["error"]
                        info["code"] = err.get("code")
                        info["param"] = err.get("param")
                    except (KeyError, ValueError):
                        pass
                    if r.status_code == 429:
                        wait = float(r.headers.get("retry-after", "3"))
                    if r.status_code not in (408, 429, 500, 502, 503, 504):
                        raise RuntimeError(status, info)
                else:
                    res = r.json()
                    usage = res["usage"]
                    info.update(usage=usage, model=res["model"])
                    inp = usage["input_tokens" if luna else "prompt_tokens"]
                    out = usage["output_tokens" if luna else "completion_tokens"]
                    cost = ir * inp + orr * out
                    if luna:
                        output = "".join(
                            p["text"]
                            for o in res["output"]
                            if o["type"] == "message"
                            for p in o["content"]
                            if p["type"] == "output_text"
                        )
                        done = res["status"] == "completed"
                    else:
                        output = res["choices"][0]["message"]["content"] or ""
                        done = res["choices"][0]["finish_reason"] == "stop"
                    if not output.strip() or not done:
                        status = "incomplete"
                        if not (luna and output.strip()):
                            raise ValueError("incomplete response", name)
                    else:
                        status = "ok"
            except httpx.TransportError:
                status = "transport"
            finally:
                with LOCK:
                    c.execute(
                        "UPDATE calls SET status=?,cost=?,response=?,info=? WHERE id=?",
                        (status, cost, output, json.dumps(info), row),
                    )
            if status in ("ok", "incomplete"):
                return output
            time.sleep(max(wait, min(40, 2**attempt)) + random.random())
        raise RuntimeError("transport failures", name)
