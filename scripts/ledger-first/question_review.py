"""Build a private, offline comparison from the two frozen question readings."""

import html
import sys
from pathlib import Path

from clauses import csv_rows
from frame_infer import tokens
from measure import save

PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hug-Mun · Question review</title>
<style>
body{font:17px/1.5 system-ui;background:#f5f3ed;color:#172f33;margin:auto;padding:4%;max-width:1040px}
h1{font: bold 2.35em Georgia;margin:0}h2{font-size:1.18em;margin:.4em 0}small,b{color:#14675e}
article{padding:1.2em;margin:1em 0;background:white;border:1px solid #ddd9ca;border-radius:12px}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(350px,100%),1fr));gap:1em}
p{margin:.35em 0}aside{color:#8c4219}nav{background:#f5f3ed;position:sticky;top:0;padding:.65em 0}
input,select{font:inherit;background:white;border:1px solid #988;border-radius:6px;padding:.35em;max-width:100%}
</style><body><small>HUG-MUN / AI-GENERATED / 19 DEC 2026 / PRIVATE REVIEW</small>
<h1>What did Luna think we asked?</h1>
<p>200 BEAM temporal questions. Each reading shows the two proposed events in question order.
Fields give the time role, action, actor and order. A dash means missing. “Check span” means the action
or order is missing from the proposed phrase. A well-formed phrase can still be wrong.</p>
<p>Codex marked pronoun targets before inference and reviewed 20 pairs afterward. Independent review pending.
A pointer chooses a word in this question. It cannot verify an identity or a date.</p>
<nav><input type="search" id="q" placeholder="Search text or ID" aria-label="Search">
<select id="filter" aria-label="Show"><option value="">All questions</option>
<option value="diff">Pronoun disagreements</option><option value="pron">Any pronouns</option>
<option value="sample">Reviewed action pairs</option><option value="bad">Check either span</option></select>
<b id="count">200 shown</b></nav>"""
END = """<script>
const q=document.querySelector('#q'),f=document.querySelector('#filter');
function show(){let n=0;for(const item of document.querySelectorAll('article')){
item.hidden=!(item.className.includes(f.value)&&item.textContent.toLowerCase().includes(q.value.trim().toLowerCase()));
if(!item.hidden)n++}document.querySelector('#count').textContent=n+' shown'}
q.oninput=f.onchange=show
</script></body></html>"""


def build(study, lab):
    checks = [csv_rows(lab / k / "referents.csv") for k in ("initial", "literal")]
    review = {r["name"]: r for r in csv_rows(study / "action-review.csv")}
    pages = [PAGE]
    rows = []
    esc = html.escape
    for a, b in zip(
        *(csv_rows(lab / k / "readings.csv") for k in ("initial", "literal")),
        strict=True,
    ):
        name = a["name"]
        assert name == b["name"] and a["question"] == b["question"]
        words = tokens(a["question"])

        def mention(i, words=words):
            return f"{words[int(i) - 1]} ({i})" if int(i) else "unresolved"

        sample = review.get(name)
        tags = ["sample"] if sample else []
        links = []
        for u, v in zip(*checks, strict=True):
            if u["name"] != name:
                continue
            assert u["position"] == v["position"] and name == v["name"]
            tags.append("pron")
            if u["proposed"] != v["proposed"]:
                tags.append("diff")
            links.append(
                f"{mention(u['position'])} → key {mention(u['target'])} · first {mention(u['proposed'])} · literal {mention(v['proposed'])}"
            )
        item = {
            "name": name,
            "question": a["question"],
            "references": " | ".join(links),
        }
        blocks = []
        for label, r in (("initial", a), ("literal", b)):
            block = f"<div><b>{label.title()}</b>"
            for side in "ab":
                span = r[side + "_span"]
                valid = r[side + "_valid"] == "1"
                if not valid:
                    tags.append("bad")
                fields = " / ".join(x.strip() or "–" for x in r[side].split("/"))
                block += f"<p>{side.upper()} · {esc(span or '–')}<br><small>{esc(fields)}</small></p>"
                if not valid:
                    block += "<aside>Check span</aside>"
                item.update(
                    {label + "_" + k: v for k, v in r.items() if k.startswith(side)}
                )
            item[label + "_review"] = sample[label] if sample else ""
            if sample:
                block += f"<aside>Review · {esc(sample[label])}</aside>"
            blocks.append(block + "</div>")
        reason = sample["literal_reason"].replace("_", " ") if sample else ""
        item["literal_note"] = reason
        rows.append(item)
        pages.append(
            f'<article class="{" ".join(tags)}"><small>{esc(name)}</small><h2>{esc(a["question"])}</h2><aside>{"<br>".join(map(esc, links))}</aside><section>{"".join(blocks)}</section>'
            + (f"<p>Literal review · {esc(reason)}</p>" if reason else "")
            + "</article>"
        )
    assert len(rows) == 200
    save(lab / "review.csv", rows)
    (lab / "review.html").write_text("\n".join([*pages, END]))


if __name__ == "__main__":
    study, lab = map(Path, sys.argv[1:])
    build(study, lab)
