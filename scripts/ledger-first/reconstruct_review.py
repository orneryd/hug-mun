"""Generate a private offline inspection page. Never publish source passages."""

import json
import sys
from html import escape
from pathlib import Path

from clauses import csv_rows
from parallel_search import passage
from reader import load
from reconstruct_luna import ROLES, identity, inputs, packet

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hug-Mun · Recovered date evidence</title>
<style>
body{margin:0 auto;max-width:870px;padding:5%;font:17px/1.5 system-ui;background:#f6f4ee;color:#17333a}
h1{font:2.45em/1.14 Georgia;margin:.25em 0}h2{font-size:1.1em;margin:.5em 0}
small{color:#156658;font-weight:bold}article{border:1px solid #dad6c7;background:white;margin:1.3em 0;padding:1.25em;border-radius:14px}
nav{position:sticky;top:0;background:#f6f4ee;padding:.6em 0}
select,input{padding:.45em;font:inherit;border:1px solid #9faaa2;border-radius:6px;max-width:100%}
mark{background:#ffe1a1}blockquote{border-left:3px solid #e0d5b8;margin:1em 0;padding-left:1em}
section{display:flex;flex-wrap:wrap;gap:.6em}span{background:#eef6f3;padding:.4em .7em;border-radius:6px}
aside{margin-top:1em;color:#844614}summary{cursor:pointer;margin-top:.8em}
</style><body><small>HUG-MUN / AI-GENERATED / 19 DEC 2026 / PRIVATE</small>
<h1>Which action owns the date?</h1>
<p>17 newly retained date matches from 170 rejected event references. Each has a compatible calendar day in a listed source turn. The question may ask about a different action. These are Codex review notes pending independent review.</p>
<nav><input type="search" placeholder="Find a word or ID" aria-label="Search">
<select aria-label="Role"><option value="">All roles</option><option>observed</option><option>plan</option><option>deadline</option></select>
<b id="num">17 shown</b></nav>"""
END = """<script>
const q=document.querySelector("input"),role=document.querySelector("select");
function filter(){let n=0;for(const a of document.querySelectorAll("article")){
a.hidden=!!((role.value&&role.value!==a.className)||!a.textContent.toLowerCase().includes(q.value.toLowerCase().trim()));if(!a.hidden)n++}
document.getElementById("num").textContent=n+" shown"}
q.oninput=role.onchange=filter
</script></body></html>"""


def build(s, notes, dest):
    n = notes / "temporal-reconstruction"
    wanted = csv_rows(n / "inspection.csv")
    examples = {int(r["uid"]): r for r in wanted}
    bank = {x["request"]: json.loads(x["code"]) for x in csv_rows(n / "proposals.csv")}
    kept = {
        int(x["uid"]): int(x["slot"])
        for x in csv_rows(n / "results/claims.csv")
        if x["retained"] == "1"
    }
    qs = load(s / "temporal-independent-v1/split/packets.json")
    cards = {}
    for uid, (key, words) in enumerate(inputs(s, notes), 1):
        if uid not in examples:
            continue
        r = examples[uid]
        code = bank[identity(packet(words))]
        role, owns, actor, action, obj, cue, alias = code[kept[uid] - 1]
        _, scope, t, lo, hi, _, _, year = key
        text = passage(
            dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))[t]
        )
        assert owns and scope == r["name"].rsplit("-", 1)[0]

        def word(i, ws=words):
            return escape(ws[i - 1]) if i else "unknown"

        fields = "".join(
            f"<span><small>{label}</small><br>{word(idx)}</span>"
            for label, idx in (
                ("Subject", actor),
                ("Action", action),
                ("Object", obj),
                ("Cue", cue),
                ("Alias hint", alias),
            )
        )
        other = code[2 - kept[uid]]
        cards[
            uid
        ] = f"""<article class="{ROLES[role]}"><small>{escape(r["name"])} · SIDE {r["side"].upper()} · TURN {t} · {ROLES[role].upper()}</small>
        <h2>{escape(qs[r["name"]]["question"])}</h2>
        <blockquote>{escape(text[:lo])}<mark>{escape(text[lo:hi])}</mark>{escape(text[hi:])}</blockquote>
        <section>{fields}<span><small>Year</small><br>{year or "unknown"}</span></section>
        <aside>Review · {escape(r["assessment"].replace("_", " "))}</aside>
        <details><summary>Other proposed action</summary>{word(other[3])} · {ROLES[other[0]]} · owns date {bool(other[1])}</details></article>"""
    assert len(cards) == len(wanted) == 17
    with dest.open("x") as f:
        f.write("\n".join([HEAD, *(cards[i] for i in examples), END]))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
