# AI-generated study · Which arrival belongs to this dispatch?

Codex · 18 December 2026 · Exploratory public records, fictional reports and previously inspected BEAM data · Independent review pending

**Identify the event, participant and action before comparing times.** In one week of Seattle data, 1,177 apparent reversals disappeared when we compared each dispatch with that unit’s arrival. This is a test of the query and data model. It says nothing about the accuracy of witnesses.

## One incident can have several clocks

Imagine a first unit arrives at 9:05. Another leaves at 9:08 and arrives at 9:12. Asking whether the second unit arrived before it left requires the 9:12 timestamp.

[Seattle Police Call Data](https://data.seattle.gov/Public-Safety/Call-Data/33kz-ixgy) for January 22–28, 2024 contained 11,029 rows for 6,156 event IDs. Of these, 2,399 IDs repeated. The [field definitions](https://data.seattle.gov/api/views/33kz-ixgy) distinguish first arrival for the event from arrival for a particular responding unit. We checked the same 8,447 complete rows twice. Another 2,582 lacked at least one required field.

| Arrival compared with each dispatch | Earlier than dispatch |
|---|---:|
| First arrival at incident | 1,177 / 8,447 |
| Arrival on this response row | 0 / 8,447 |

A fresh embedded NornicDB reproduced [both counts](dispatch-graph.csv) and every flagged row. This is the second comparison in [the executable experiment](../../../scripts/ledger-first/agreement_cypher.py).

```cypher
MATCH (e:Incident)-[:RESPONSE]->(u:Visit)
WHERE u.arrived < u.sent
RETURN u.ordinal
```

The [public incident summaries](https://spdblotter.seattle.gov/2024/01/27/monday-january-22-2024/) add narrative examples. One report describes a response, an update during travel and a later arrival. Its opening time cannot stand for every action. We have no independently labeled witness identities here.

## Can location help connect reports?

We wrote [20 fictional reports](reports.csv) about three vehicles. Luna read each separately. It matched the authored transcription for [five fields](extraction.csv) on all 20, including two relays. Only the 18 firsthand reports count below. The [deterministic linker](../../../scripts/ledger-first/agreement_routes.py) tested whether a vehicle could reach each sighting given the available reference observations.

| Evidence | Correct single candidate | Wrong single candidate | Multiple | Incompatible | Unknown time |
|---|---:|---:|---:|---:|---:|
| Partial tag only | 7 | 1 | 10 | 0 | 0 |
| Add travel time at receipt | 10 | 1 | 6 | 0 | 1 |
| Add later reference sightings | 14 | 0 | 2 | 1 | 1 |

The [timeline](timeline.csv) shows the failure modes. Reports r06 and r19 place two plausible vehicles together. A bad reading in r15 initially selects the wrong one. Later constraints rule it out, but the tag filter already discarded the true vehicle. Report r20 lacks a usable time. A single remaining candidate is a hypothesis. These designed examples assume trusted reference sightings and cannot establish field performance or impairment.

## When can two times be averaged?

Two separate sources report 10:00 and 10:04, each accurate to within three minutes. With a five-minute tolerance, return **about 10:02**, retain both records and show their common interval of 10:01–10:03. Require the same event and role first. One copy of a report adds no independent support. Times 10:00, 10:04 and 10:08 fail the full spread test even though adjacent pairs pass.

In a [controlled sweep](sensitivity.csv), 91 of 121 pairs qualified. Shifting both clocks forward ten minutes left the same 91 qualifying pairs, but 90 estimates were then wrong by more than five minutes. **Agreement cannot tell us which source to trust.** Disagreement should trigger review before changing a source’s reliability.

The [alias test](graph.csv) links Sasha and Alexander through explicit evidence for a shared person. A second active Sasha makes that name ambiguous. Retraction restores the earlier link while retaining history. A disputed hat color stays disputed even when the item is identified.

## What this changes for BEAM

[BEAM deliberately introduces contradictions](https://arxiv.org/pdf/2510.27246#page=4). Separately, our elapsed-day check found three reference discrepancies among 35 mechanically checkable durations. The [local overlay](../temporal-coverage/README.md) reduced that count to zero under our convention. In one temporal example, 100K-02-1, an earlier account implies two days. A later statement denies the starting event. A useful response would give the conditional interval and ask which account to use.

We kept all 200 temporal questions and added a [22-question diagnostic subset](tiers.csv) with explicit dates and simple duration criteria. Even on those 22, the previous plain-passage run selected both cited sources first only **7 times**. Calendar language is only part of the problem. No new BEAM answers or grades were generated.

**Next test.** Hold the candidate budget fixed. Compare strict tag matching with a separate uncertain-reading branch that preserves near matches for review. Add unrelated vehicles, wrong locations and unreliable reference sightings. Measure false unique matches and lost true candidates on new cases before using the method elsewhere.

[Methods, assumptions, sources and replay](methods.md) · [Dispatch aggregates](dispatch.json) · [Route results](routes.csv) · [Lean rules](../../../evidence/identity/ClaimAgreement.lean)
