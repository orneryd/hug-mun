# AI-generated study · Who changed the booking, and when?

Codex · 18 December 2026 · Authored examples and previously inspected BEAM temporal questions · Independent review pending

**Keep the original pronoun. Give search a second reading with a possible name.** In a small test the same opening sentence led to two different later explanations. Automatically committing the name would have made one history wrong. The added structure recovered one known scheduled event on BEAM. Answer scores stayed flat.

[Methods, assumptions and replay](methods.md) · [Example graph](graph.json) · [Prior study](../temporal-compounds/README.md)

## Who did what?

> Mara and I picked up my red bike and she paid for the repair.

```text
Pickup ── ACTOR ──► Group ── MEMBER ──► Mara
   │                   └──── MEMBER ──► I
   └───── THEME ──► Red bike

Payment ── PAYER ──► “she” ── MAY_REFER_TO ──► Mara
   └──── PAID_FOR ──► Repair ── POSSIBLY_ABOUT ──► Red bike
```

The pickup gives us a reason to look for Mara. Both readings come from the same statement. We still have one source. “By she I meant Mara” can settle the payer. “The repair was for my red bike” can settle the object. A correction to one leaves the other alone. Earlier answers remain available by report cutoff.

[16 authored pronoun cases](context-results.csv) scored the name produced by the action parser. Withholding includes one quote the parser was supposed to skip.

| Before parsing | Correct name | Wrong name | Withheld |
|---|---:|---:|---:|
| Original wording only | 0 | 0 | 16 |
| Nearest eligible name | 10 | 2 | 4 |
| One candidate in context | 7 | 1 | 8 |

The stricter rule cost three correct names to avoid one error. The tests include repeated openings and deliberately hidden people. They cannot tell us which rule works better in general.

On [16 separate role examples](role-results.csv), explicit answers and candidate counts matched all 16 expected records. Filling unresolved fields with the nearest candidate would have asserted 16 unsupported identities across 32 fields. In [follow-ups](followups.csv), four of five early payer guesses and three of four item guesses matched the first clarification. Nine more fields had no single guess. These are repeated synthetic statements.

## What happened when?

| Report | Decision | Latest planned date | Actual |
|---|---|---|---|
| Booked March 1 for March 10 | March 1 | March 10 | Unknown |
| Moved March 3 to March 12 | March 1 | March 12 | Unknown |
| Attended March 13 | March 1 | March 12 | March 13 |

If cancelled instead, the active date disappears. The original decision and the move remain in the history. A guessed actor can preview a move without changing the record.

On [28 written scenarios](clock-results.csv), the first booking alone answered all five fields correctly in 12. Following accepted changes got 28. A separate [mechanical test](transfer.csv) passed both endings for 26 extracted activity descriptions. Those 52 histories have invented dates and follow-ups.

## What changed on BEAM?

[200 temporal questions from 100 histories](scores.csv). Same top 24 per side and 16,000-character evidence limit. This replay reused answers and local mock grades.

| View | Matched source endpoints | Original credit | Corrected credit |
|---|---:|---:|---:|
| Previous split actions | 20 | 133/200 | 133.5/200 |
| Include first booking | 21 | 133/200 | 133.5/200 |
| Follow schedule changes | 21 | 133/200 | 133.5/200 |

The extra match was [a previously identified call](../temporal-compounds/appointments.csv). Its question already received full credit. Only one question had both endpoints verified for direct arithmetic. The parser recognized 26 bookings, 18 unattached occurrence reports and no linked schedule revisions. It missed or lacked opportunities to test the history rule in natural data.

The revised name detector proposed 94 names. The action parser recovered 20 of those as subjects. Five matches were visible across the ranked question sides, and none of those sides explicitly named the proposed person. No reference labels establish how many guesses were right. Retrieval ranks stayed fixed, so this experiment cannot measure whether indexing the proposed names would retrieve better evidence.

**Next test.** Label the 94 possible links and a sample of missed cases without showing reviewers the predictions. Compare retrieval with and without a searchable name index. Keep the same evidence budget and track wrong-person matches alongside recovered sources.
