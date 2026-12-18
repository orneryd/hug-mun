# AI-generated study · Can we follow a timeline inside one message?

Codex · 18 December 2026 · Previously inspected BEAM temporal reasoning · Independent review pending

**The primary test produced zero complete answers from the chain.** We could follow dated events in 41 conversations. Identifying which two events the question means was harder. After inspecting one failure we recovered a five-day answer with a revised rule. The previous reader already got it right.

## What worked

[Controlled example](../../../scripts/ledger-first/test_assertion_walk.py) with the year deliberately omitted

```text
June 1       Testing started       Stated
   │
   │         It lasted two weeks   +14 days
   ▼
Day 14       Testing ended         Inferred
   │
   │         The following day     +1 day
   ▼
Day 15       Software deployed     Inferred
```

The system computed 15 elapsed days and left the year unknown. The duration is interpreted as an exact elapsed interval. Two weeks of work alone would not establish a start date or successful completion.

[On actual BEAM reports](inventory.csv), the importer processed 727,199 assertion spans. It accepted 1,295 directly dated occurrences and attached 35 nearby dates. Of those 35 attachments, 34 involved a date before the event and one a date after it. It found zero eligible relative chains. [The specific wording we supported](cues.csv) was sparse. No assertion matched the complete day/week duration pattern. The offset pattern matched 33 assertions but none passed the remaining checks.

[Chronology check](timeline.csv) with event identities supplied separately from the question

- 41 conversations had at least two distinct full dates. All 41 forward walks gave the same interval as subtracting the endpoints.
- [236 steps](links.csv) included 50 where the later event was reported first. The longest path took 38 steps.
- All 41 interrupted paths and all 41 reverse paths were rejected.

This tests ordering and arithmetic on existing dates. A sequence of dates can include unrelated people and events.

## What happened to the BEAM score?

| Evidence policy | Original / 200 | Corrected / 200 |
|---|---:|---:|
| Previous split reader | 133 | 133.5 |
| Require different turns | 133 | 133.5 |
| Allow different assertions in one turn | 133 | 133.5 |
| Also allow adjacent evidence and offsets | 133 | 133.5 |

[Per-question checks](decisions.csv) · [Mock scores](reader.csv) · [Paired results](paired-reader.csv)

Each variant accepted 28 of 332 references from 166 split questions, 20 in the corresponding cited group. None accepted both sides of a question. The 34 unsplit questions remained in the score. All 600 experimental packets were identical to the corresponding baseline under the same 16,000-character limit. We checked and reused the saved Luna answers and Gemma grades. **No new inference, no additional cost and no measured answer gain.** These are local scores for one ability.

## Why one pair was recoverable

Even looking at every [cited turn](cited.csv) after scoring, only 3 of 195 mappable questions had an eligible occurrence on both sides. Only one had two full dates in order. Both ranked first for their respective fragments.

For that case, two weak alternatives tied with each other. Neither covered half of the requested terms. The tie still blocked the stronger match. Requiring each challenger to qualify individually recovered the five-day interval. A stricter version also required a named role in the same sentence to support a pronoun. It retained that answer. The [follow-up](rivals.csv) matched the numeric requirement on both rubrics for this one case. It was designed after inspecting the failure and was excluded from scoring.

**Next test** — Collect a separate set of unseen examples with two similar people or objects, repeated meetings and corrections. Evaluate which event a date belongs to before checking arithmetic. Include questions where the system should decline to answer. Keep the original BEAM scores separate.

[Methods and replay](methods.md) · [Lean checks](assertion-walk.txt) · [Frozen protocol](protocol.md) · [Chronology diagnostic](diagnostic.md) · [Rival diagnostic](rivals.md)
