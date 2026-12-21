"""Frozen questions. Only the scorer reads the answer keys."""

import json, random

QUESTIONS = """Ash Harbor|gate|open|shut|Can I use the gate at Ash Harbor?
Beryl Line|service|local|rapid|What service was running on the Beryl Line?
Madder Tent|zone|red|blue|Where was the Madder Tent assigned?
West Buoy|lamp|lit|dark|Was the West Buoy lamp lit at the checkpoint?
Pollen Drum|seal|intact|broken|What condition was the seal on the Pollen Drum in?
Spruce Booth|attendant|Neve|Olin|Who was at the Spruce Booth according to the correction?
Lime Cutter|mode|running|paused|Which mode did the amended entry give for Lime Cutter?
Daisy Pass|tier|basic|gold|Which tier did Daisy Pass actually have?
Fog Basin|depth|deep|shallow|How deep was Fog Basin according to what we knew then?
Bronze Shelf|location|atrium|annex|Which room held the Bronze Shelf before the move?
Jade Barn|keeper|Lee|Uma|Do the reports agree on who kept Jade Barn?
Morrow Gate|lane|north|south|Which lane was active at Morrow Gate?
Ivory Rail|power|off|on|Was power off at Ivory Rail?
Oak Kiosk|key|silver|brass|Which key did the Oak Kiosk require?
Berry Net|signal|strong|weak|How good was the Berry Net signal?
Hearth Box|contents|linen|wool|What was stored inside Hearth Box?
Sand Terrace|visitor|Mina|Ezra|Who visited Sand Terrace?
Mint Locker|tool|saw|plane|What tools were kept in Mint Locker?
Bracken Table|token|star|ring|Which tokens belonged on Bracken Table?
Cobalt Farm|crop|peas|rye|What did Cobalt Farm grow?
prime|before|coat|polish|Was priming earlier than polishing?
slice|before|wrap|chill|Did slicing come before chilling?
map|before|drill|cap|Had mapping happened before capping?
type|before|proof|send|Was the draft typed before it was sent?
land|before|taxi|park|Did landing precede parking?
Clay Viaduct|inspection|passed|failed|Was Clay Viaduct cleared for use?
Umber Deck|safety|safe|unsafe|What can we establish about safety on Umber Deck?
Mist Tank|fill|full|empty|What was the fill state of Mist Tank?
Broom Lot|entry|allowed|barred|Was entry permitted in Broom Lot?
Hazel Boat|hire|available|taken|Was Hazel Boat available for hire?
Dawn Shed|alarm|armed|idle|Was the alarm set in Dawn Shed?
Rain Ledge|marker|present|absent|Was the marker still at Rain Ledge?
Chime Loft|stock|canvas|hemp|What stock was at Chime Loft?
Brook Unit|lock|sealed|loose|What did the last records indicate for the Brook Unit lock?
Signal Span|tag|amber|lime|Can the Signal Span tag be confirmed?
Copper Dock|post|painted|bare|What was the condition of the post on Copper Dock?
Rime Pit|cover|closed|open|Was the cover closed at Rime Pit?
Rose Sluice|valve|tight|slack|How was the Rose Sluice valve set?
Rush Alley|load|light|heavy|What was the load like in Rush Alley?
Lantern Nook|duty|Ada|Nico|Who was on duty at Lantern Nook?"""


def panel():
    for n, line in enumerate(QUESTIONS.splitlines()):
        s, p, a, b, q = line.split("|")
        req = dict(scope=f"s{n}", subject=s, predicate=p, rule="one", known=10, at=5)

        def make(i, v, **kw):
            r = dict(
                scope=req["scope"],
                subject=s,
                predicate=p,
                object=v,
                mode="assert",
                recorded=i + 1,
                since=1,
                until=15,
                replaces="",
                document="dispatch",
                address=f"line-{i}",
                id=f"u{i}",
            )
            r.update(kw)
            r["quote"] = f"{r['subject']} {r['predicate']} {v} ({r['mode']})"
            return r

        x = make(1, a)
        y = make(2, b)
        z = make(3, a)
        other = make(4, b)
        status = "supported"
        ids = "1"
        values = [a]
        if n < 5:
            rows = [x]
            if n % 2:
                rows.append(dict(y, recorded=11))
        elif n < 10:
            edit = dict(y, replaces="u1", recorded=10)
            rows = [x, edit]
            if n == 8:
                edit["recorded"] = 11
            elif n == 9:
                edit["since"] = 6
            else:
                ids, values = "2", [b]
        elif n < 15:
            rows = [x, y]
            if n == 11:
                y["recorded"] = x["recorded"]
            if n == 12:
                rows[1] = make(2, a, mode="deny")
            if n == 13:
                rows += [z]
            if n == 14:
                rows += [dict(z, replaces="u2", recorded=14)]
            status, ids, values = "contradiction", "123" if n == 13 else "12", []
        elif n < 20:
            req["rule"] = "many"
            rows = [x, y]
            ids, values = "12", [a, b]
            if n == 17:
                rows += [z]
                ids = "123"
            if n == 18:
                y["until"] = 5
                ids, values = "1", [a]
            if n == 19:
                rows += [dict(z, recorded=10)]
                ids = "123"
        elif n < 25:
            req.update(rule="strict_order", target=b)
            rows = [x, make(2, b, subject=a)]
            ids, values = "12", [b]
            if n in (21, 22):
                rows.append(make(3, s, subject=b))
                status, ids, values = "paradox", "123", []
            if n == 23:
                rows.append(make(3, b, mode="deny"))
                status, ids, values = "contradiction", "123", []
            if n == 24:
                rows[1]["recorded"] = 12
                status, ids, values = "unknown", "1", []
        elif n < 30:
            rows = [
                [make(1, a, mode="intent")],
                [make(1, a, mode="possible")],
                [dict(x, since=8, until=2)],
                [],
                [dict(x, recorded=17)],
            ][n - 25]
            status, ids, values = (
                "paradox" if n == 27 else "unknown",
                "1" if n < 28 else "",
                [],
            )
        elif n < 35:
            rows = [x, make(2, a), z, make(4, a)]
            ids = "1234"
            if n in (31, 33):
                rows[-1] = other
                status, values = "contradiction", []
            if n == 32:
                req["rule"] = "many"
                rows[-1] = other
                values = [a, b]
            if n == 34:
                rows[-1] = dict(other, replaces="u3")
                status, ids, values = "contradiction", "124", []
        else:
            rows = [x, y, z]
            ids = "13"
            if n == 35:
                y["until"] = 5
            if n == 36:
                rows[2] = dict(z, replaces="u2")
            if n == 37:
                rows[1] = make(2, a)
                rows[2] = dict(z, recorded=11)
                ids = "12"
            if n == 38:
                rows[0]["until"] = 5
                rows[2]["since"] = 6
                ids, values = "2", [b]
            if n == 39:
                rows[1] = make(2, a)
                rows[2] = make(3, a, mode="deny")
                status, ids, values = "contradiction", "123", []
        # Populate the noisy index separately from the authoritative ledger.
        decoys = [make(10 + j, a, recorded=1, predicate=f"notes{j}") for j in range(4)]
        if req["rule"] != "strict_order":
            decoys[0].update(subject="adjacent", predicate=p, quote=f"adjacent {p} {a}")
        rng = random.Random(1044 + n)
        pool = [r for r in rows + decoys if r["recorded"] <= req["known"]]
        rng.shuffle(pool)
        listed = {r["id"] for r in pool[:4]}
        entries = rows + decoys
        rng.shuffle(entries)
        archive = []
        for r in entries:
            owner = r["subject"] if rng.random() < 0.72 else "unindexed"
            flags = [
                int(bool(r["replaces"])),
                int(owner == s),
                int((r["predicate"] == p) != (rng.random() < 0.26)),
                int(r["since"] <= 5 < r["until"]),
                rng.randrange(2),
                rng.randrange(2),
            ]
            archive.append(
                dict(row=r, listed=r["id"] in listed, owner=owner, flags=flags)
            )
        yield dict(
            question=q,
            req=req,
            archive=archive,
            key=[status, ["u" + k for k in ids], sorted(values)],
        )


if __name__ == "__main__":
    for c in panel():
        print(json.dumps(c, sort_keys=True))
