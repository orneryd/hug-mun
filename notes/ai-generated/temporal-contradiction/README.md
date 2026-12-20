# AI-generated results · Can contradictions prevent mistaken identity?

Codex · 19 December 2026 · Exposed BEAM temporal panel and fictional reports · Independent review pending

**The identity check caught one of 19 earlier mistakes. It added no verified answers.** The useful clue was a place. The question described a visit at home and the competing passage described a meeting at a bookstore. In 17 of those 19 cases the parser extracted no identity detail it could use to reject the alternative. [Prior example 500K-30-1](../temporal-reconsider/README.md) · [Field audit](results/availability.csv)

[Protocol](protocol.md) · [Methods, source versions and replay](methods.md) · [Lean rules](../../../evidence/identity/Contradiction.lean)

## What changed on BEAM

Each question needs two events. A match below requires the mapped source and a compatible calendar day. Missing years are allowed at this step. Both versions used the same 200 predictions per policy. Source mappings cover 195 questions.

| Policy | Selected / 390 | Matching dates / 390 | Both dates / 195 | Verified endpoints |
|---|---:|---:|---:|---:|
| Previous guarded choices | 262 | 117 | 33 | 9 |
| Reject incompatible identity fields | 262 | 117 | 33 | 9 |
| Also reject a different date role | 245 | 108 | 27 | 9 |
| Also treat different names as incompatible | 245 | 108 | 27 | 9 |

[Counts](results/summary.csv) · [Changed selections](results/changes.csv) · [Paired intervals](results/paired.csv)

Two comparisons answer different questions.

- **Would this have stopped the previous ranking errors?** Of 50 earlier attempts to replace an existing selection, the identity check would have vetoed one harmful change, none of five repairs and none of 26 changes between unmatched dates. The previous guarded policy already prevented that loss. [Veto audit](results/veto.csv)
- **Can it repair the guarded selections?** It found zero identity conflicts among the 262 selected endpoints. Only eight had even one comparable strict field. There is little evidence here about how well replacement works once a genuine contradiction is available. The name check had very few comparisons too. [Field counts](results/coverage.csv) · [Selections](results/selections.csv)

The date-role rule withdrew 17 choices and supplied no replacements. Nine withdrawals lost a matching source and day. Eight removed unmatched choices. Fifteen withdrawals involved a source classified as a deadline. Among the earlier 19 pairs with incomplete years, matches fell to 15. The paired change for all questions was −3.08 percentage points, with a 95% conversation bootstrap interval of −5.61 to −1.02. [Role audit](results/roles.csv)

A deadline can help locate a project even when it cannot establish completion. A matching day alone cannot establish that completion either. Keep the project available for further search and check the requested fact independently.

## Did any answer change?

**No.** Every policy produced the same two duration answers on both original and corrected-v1. The strict parser scored 1/121 with 120 withheld and one additional answer outside its grammar. The expanded parser scored 2/150 with 148 withheld. Both had zero wrong answers within their scored sets. These are local duration checks on a development panel. No official judge ran. [Predictions](results/predictions.csv) · [Both rubric views](results/calendar.csv)

## Fictional police reports

The same 18 independent reports were scored at receipt and after later reference sightings. Two relays were excluded. Each row shows the count at receipt → final. These are synthetic cases with at most three candidates.

| Evidence | Correct | Wrong | Ambiguous | Conflicting | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Checked plate fragment | 5 → 5 | 0 → 0 | 13 → 13 | 0 → 0 | 0 → 0 | 13 → 13 |
| Travel times | 5 → 12 | 0 → 0 | 12 → 5 | 0 → 0 | 1 → 1 | 13 → 6 |
| Both checked | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |
| Unchecked fragment plus travel | 10 → 14 | 1 → 0 | 6 → 2 | 0 → 1 | 1 → 1 | 7 → 4 |

[Dispatch counts](results/dispatch.csv) · [Report decisions](results/sightings.csv) · [Fictional key](../temporal-agreement/routes-key.csv)

For r15 the unchecked fragment pointed to vehicle 2 at receipt. Later travel evidence left no compatible vehicle under that reading. The checked version kept all three possibilities open and later selected vehicle 1 correctly. The combined checked result matches the [previous control](../temporal-reconsider/results/dispatch.csv). One small authored scenario cannot estimate field accuracy.

## Next test

Try extracting the activity, its object and participant roles as short, source-linked phrases from both the question and the passage. For example, a particular class and a debate practice can both involve starting. Compare these phrases before considering dates. Preserve ambiguous alternatives and track which time belongs to each claim. Measure whether more than two of the 19 previous losses become comparable while preserving the five repairs. Test on fresh examples before claiming generalization.
