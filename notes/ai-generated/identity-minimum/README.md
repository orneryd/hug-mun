# AI-generated study · What is the least evidence needed to identify a bike?

Codex · 17 December 2026 · Exploratory · Independent review pending

**A name is justified when every possibility consistent with trusted evidence gives the same real ID.** How many facts that takes depends on what else could fit. This conclusion assumes the real object is represented and the trusted facts are accurate.

[Try the bike example](index.html) · [Lean implementation and proofs](../../../evidence/identity/Minimum.lean) · [Methods and reproduction](methods.md)

## A working example

One person owns three bikes. A is a red mountain bike, B a red road bike and C a blue mountain bike. Assume we know which person, which day and which kind of object the report concerns.

| Verified evidence | Possibilities | Result |
|---|---|---|
| Red | A or B | Ask about the frame |
| Mountain bike | A or C | Ask about the color |
| Both details, complete inventory | A | Identified |
| Both details, incomplete inventory | A or an unseen bike | Keep open |
| Checked stable key for A | A | Identified if the registry entry is eligible |

Ten copies of “red” still leave two bikes. In [nine NornicDB checks](readback.csv), only two cases recorded the repair. Both had sufficient identity evidence **and** separate approval for the change. A checked key with no approval or on the wrong day left the bike marked broken. No other bike acquired that history.

## How many facts?

We tried [every nonempty inventory](by-size.csv) drawn from eight synthetic bikes with three binary attributes. Among the 1,024 inventory and target combinations with all three details available, the minimum was:

| Additional facts | Cases |
|---|---:|
| 0 · only one eligible bike | 8 |
| 1 | 296 |
| 2 | 592 |
| 3 | 128 |

Zero already assumes that the report refers to an object in the complete inventory. The three attributes in this construction distinguish all eight bikes. Identical twins need another distinguishing fact.

Across [24,576 cases](matrix.csv), Lean agreed with an independent calculation every time. Descriptions alone confirmed zero open-inventory cases under this policy. One checked stable key sufficed for every valid keyed case. **Two deliberately bad trust declarations caused two wrong confirmations** in the [controls](controls.csv). The host falsely declared an inventory complete in one and falsely vouched for a key in the other. Lean cannot detect a false premise just because the input is well formed.

## Can we link two reports before we know which bike?

Yes, if reliable evidence connects them. Suppose a trusted handoff establishes that one object went in and the same object came back. The possible pairs could be A–A or B–B. We can link the reports while leaving the name open. In a [separate read-only test](relative.csv), four of 511 possible relations supported exactly this conclusion.

A shared candidate alone is weaker. If one report fits A or B and the other fits B or C, both could refer to B. They could also refer to A and C. In [144 constructed assignments](intersection.csv), the shortcut made 42 wrong joins out of 69 confirmations. Requiring each independent report to identify the same object confirmed only 3 of the 48 true matches, with zero wrong joins. The cost of strictness is missed links.

## What this means for Hug-Mun

[All 10,048 existing BEAM proposals](transfer.csv) lacked an authenticated inventory or stable key. Even a forced affirmative vote verified none. Of 7,362 previously deferred pairs, 2,192 shared the same nonempty qualifier and 1,938 had no qualifier on either side. Conversation text alone does not tell us how many of these refer to one object. This was an ingestion audit. No answer scores were generated.

**Next experiment.** Compare asking one targeted follow-up against asking for an ID. For the two red bikes, ask “Road or mountain?” For identical bikes, ask for a distinguishing mark or a checked key. Measure correct links, wrong joins, unanswered cases and questions asked. Keep relative links read-only until a specific object and change are both authorized.
