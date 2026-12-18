# AI-generated study · Can one event format serve both statements and questions?

Codex · 18 December 2026 · Previously studied BEAM temporal questions and authored examples · Independent review pending

**The earlier rule still leads.** Local Qwen produced useful leads, but requiring complete structured matches left only two selections. The best result came from keeping the earlier detail check available. None of the rankings changed the text delivered to the answerer.

[Methods, sources and replay](methods.md) · [Previous study](../temporal-subjects/README.md)

## Mara's visit

“When will Mara arrive to pick me up and pay for my bike repair?” asks for an expected arrival. The two purposes do not establish that pickup or payment happened. The question itself supplies no time.

In this [constructed example](expectations.json), assume a message predicts March 4 at 3 PM. A calendar entry independently identifies the same visit. A later observation reports arrival at 3:12 PM.

| Evidence visible so far | Expected arrival | Actual arrival | Pickup and payment |
|---|---|---|---|
| Message | March 4, 3 PM, year unknown | Unknown | Unknown |
| Also calendar entry | March 4, 2027, 3 PM | Unknown | Unknown |
| Also observation | March 4, 2027, 3 PM | March 4, 2027, 3:12 PM | Unknown |

Qwen labeled both future statements as completed and selected “did” as the action in the past question. The [first attempt](arrival-results.csv) withheld every answer. A [narrow rule for explicit tense](tense-results.csv) recovered the readings above. The example supplies the person ID, event link and separate origins. Automatic discovery of those links remains open.

## Why the year matters

Of 1,008 direct month/day mentions with no year, Qwen preserved 846. It added a year to 162. In 75 of those it also dropped the day. The [validator rejected all 162 changes](sparse-breakdown.csv). The calendar parser alone handled all 314 distinct spellings in this already date-filtered pool.

Among [728 yearless readings](years.csv) that passed the event checks, one had a full date with the same actor, action, status and month/day in another turn. The details differed. No missing year was promoted.

## What changed on BEAM?

| Rule | Correct source ranked first / 390 |
|---|---:|
| Hybrid | 188 |
| Previous detail rule | **191** |
| Satisfy actor, action and status only | 187 |
| Also satisfy requested roles and numbers | 189 |
| Also normalize date fields | 189 |
| Strict match, otherwise previous detail rule | **191** |

[All results](scores.csv) · [Changed rankings](changes.csv) · [Answer replay](answer-replay.csv). The original rubric gave **133/200** and corrected-v1 gave **133.5/200**. These are cached mock grades. The reader saw the same evidence in the same order with a 16,000-character ceiling. The rankings changed within the same 24 candidates per side.

[Where the strict rule stopped](selection.csv) explains the result. Of 400 requested endpoints, 142 passed the initial question checks. Only 30 retained a complete description with a distinguishing detail. Five found an actor/action/status candidate. Two satisfied all required fields. Both selected the cited source. Neither produced a new two-date answer.

**Next test.** Keep explicit names, numbers, dates and tense under deterministic checks. Ask the model to label only the unresolved spans, especially objects and participants. Compare this on fresh histories before changing the default. A missing model label should leave the original words available for search.
