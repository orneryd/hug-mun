"""New, manually keyed snapshots with noisy provisional catalog descriptions."""

import json, random
from datetime import date, timedelta

# Each line supplies an independent subject, requested relation, two domain values,
# a question and four imperfect catalog hints. Six signs in each hint mean:
# predecessor, entity, field, effective time, source collection, expected record type.
# Letters are fixtures only. Neither the selector nor its trainer sees these labels.
DATA = """Pine Cabinet|finish|wax|linen|How was @ finished on #?|011111 011100 010111 001011
Orchid Pass|access|restricted|public|How much access did @ allow on #?|011011 011100 001111 010111
Moss Kiln|mode|idle|running|Which mode was @ in on #?|001111 011001 010101 011100
Keel Parcel|depot|east|west|Which depot had @ as of #?|010111 011100 001101 010110
Lapis Loop|direction|inbound|outbound|In which direction did @ run on #?|011110 011101 011000 001111
Thyme Bed|cover|glass|mesh|What covered @ on #?|011100 011011 001110 010101
Marble Lease|term|long|short|What term applied to @ after the amendment?|110011 011111 011010 001101
Loam Oven|rating|low|high|What rating survived the revision for @?|101011 011111 010011 011000
Fern Rack|color|rust|jade|After the correction what color was @?|111001 011110 011011 001101
Paper Crane|stage|queued|released|What stage did the corrected record put @ in?|100111 011111 001110 011001
Wick Relay|owner|Vera|Zane|Who owned @ under the corrected entry?|011101 011011 001111 010011
Cinder Permit|class|red|amber|Which class is on the amended @?|111100 011111 011010 001101
Shell Cabinet|material|oak|ash|Which material do the logs agree on for @?|011111 011011 011100 001111
Twill Dock|zone|eight|five|Can you establish the zone of @?|010111 011111 011000 001011
Birch Dial|setting|wide|narrow|Can the setting on @ be pinned down?|011110 011101 011000 001011
Lemon Pier|berth|south|north|Which berth was assigned to @?|011001 001111 011101 010110
Slope Beacon|signal|green|white|What signal did @ display?|011111 011111 001100 010011
Copper Ward|shift|day|night|Which shift applied to @?|001111 011100 010111 011000
Mica Room|occupant|Bram|Cleo|Who shared @ on #?|011111 011011 011100 001101
Bay Cart|cargo|clay|lime|List the cargo on @ for #.|011001 001111 011110 010001
Salt Annex|keyholder|Iris|Hale|Who held keys to @ as of #?|011100 011011 001101 010111
Cloud Pass|route|opal|coral|Which routes served @ on #?|010111 011111 011101 001110
Dune Desk|language|Welsh|Greek|Which languages were available at @?|011111 011101 011110 011000
Port Bell|crew|Ivo|Lia|Name the crew responsible for @.|011010 011001 010101 001111
spin|before|wash|hang|Did @ precede hang?|011111 001111 011100 001010
fire|before|glaze|pack|Was @ done before pack?|011011 001101 011100 001110
verify|before|stamp|file|Was @ earlier than file?|010111 001111 011100 001001
stow|before|tow|moor|Can we put @ before moor?|011100 001011 011011 001110
dry|before|sand|buff|Does the record establish @ before buff?|011111 001111 010110 011001
melt|before|pour|cool|Is @ known to precede cool?|011001 001111 011110 001011
Sable Case|status|held|sent|Where does @ stand?|011011 011100 010011 001111
Brick Canoe|condition|broken|fixed|How is @ holding up?|011111 001111 011000 010011
Walnut Crane|inspection|due|passed|What inspection result is on file for @?|010110 011011 001101 010101
Lily Press|type|manual|electric|What type of equipment is @?|011100 001001 010111 011011
Cliff Hut|roof|copper|slate|What material is on the roof of @?|011111 001110 010011 001000
Oat Rail|track|one|two|Which track serves @?|011101 001111 010101 011100"""


def cases():
    out = []
    for i, line in enumerate(DATA.splitlines()):
        name, pred, a, b, q, headers = line.split("|")
        day = 5 + i % 5
        scope = f"s{i}"

        def row(j, val, **kw):
            r = dict(
                scope=scope,
                id=f"d{j}",
                subject=name,
                predicate=pred,
                object=val,
                since=1,
                until=20,
                recorded=2,
                mode="assert",
                replaces="",
                document=f"book{i}",
                address=f"line{j}",
            )
            r.update(kw)
            r["quote"] = f"{r['subject']} {r['predicate']} {r['object']} ({r['mode']})"
            return r

        req = dict(
            scope=scope, subject=name, predicate=pred, rule="one", at=day, known=15
        )
        # Full snapshot membership is independent of the index. Include alternate
        # subjects or predicates as catalog distractors.
        start = []
        pages = [row(j, a, predicate="other" + str(j)) for j in range(1, 5)]
        status, basis, values = "supported", [1], [a]
        omitted = []
        if i < 6:
            pages[0] = row(1, a)
        elif i < 12:
            start = [row(0, b, replaces="d1", recorded=11)]
            pages[0] = row(1, a)
            basis, values = [0], [b]
        elif i < 18:
            start = [row(0, a)]
            pages[0] = row(1, b)
            status, basis, values = "contradiction", [0, 1], []
        elif i < 24:
            req.update(rule="many")
            pages[:2] = [row(1, a), row(2, b)]
            basis, values = [1, 2], [a, b]
        elif i < 30:
            req.update(rule="strict_order", target=b)
            start = [row(0, a)]
            pages[0] = row(1, "join", subject=a)
            pages[1] = row(2, b, subject="join")
            basis, values = [0, 1, 2], [b]
            if i >= 28:
                start.append(row(5, name, subject=b))
                status, basis, values = "paradox", [0, 1, 2, 5], []
        elif i < 33:
            omitted = [row(8, a)]
            status, basis, values = "unknown", [], []
        elif i == 33:
            start = [row(0, a)]
            basis = [0]
        elif i == 34:
            start = [row(0, b, mode="intent")]
            status, basis, values = "unknown", [0], []
        else:
            start = [row(0, a), row(5, b)]
            status, basis, values = "contradiction", [0, 5], []

        def matches(r):
            return r["predicate"] == pred and (
                req["rule"] == "strict_order" or r["subject"] == name
            )

        total = sum(map(matches, start + pages + omitted))
        cards = []
        for j, h in enumerate(headers.split()):
            signs = list(map(int, h))
            cards.append(
                dict(
                    flags=signs,
                    owner=(a if i in range(24, 30) else name)
                    if signs[1]
                    else ("join" if i in range(24, 30) and j == 1 else "elsewhere"),
                    row=pages[j],
                )
            )
        random.Random(810 + i).shuffle(cards)
        question = q.replace("@", name).replace(
            "#", str(date(2032, 2, 1) + timedelta(days=day - 1))
        )
        out.append(
            dict(
                question=question,
                req=req,
                initial=start,
                total=total,
                cards=cards,
                key=[status, sorted(f"d{k}" for k in basis), sorted(values)],
            )
        )
    return out


if __name__ == "__main__":
    for c in cases():
        print(json.dumps(c, sort_keys=True))
