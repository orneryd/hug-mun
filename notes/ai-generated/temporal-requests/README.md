# AI-generated study · Should questions be excluded from event search?

Codex · 18 December 2026 · Previously inspected BEAM data · Independent review pending

**Keep questions searchable.** A request can include important evidence about a changed deadline. The split-only reader had the highest mock score, yet excluding request text from candidate selection lost 44 net first-choice source matches. The reader could still see the raw passages. This makes reader hints worth testing independently from search.

## Results

All 200 temporal questions used up to 16,000 evidence characters. Luna answered and local Gemma judged with partial credit. Five questions lack unambiguous source mappings. All were graded. This is an exploratory assessment of one ability.

| Method | First pair /195 | Within three /195 | Original points /200 | Corrected-v1 points /200 |
|---|---:|---:|---:|---:|
| Combined search | 57 | 75 | 130 | 130.5 |
| Strict fields | 59 | 75 | 129 | 129.5 |
| Split reports and requests | 15 | 24 | **133** | **133.5** |
| Show strict suggestions | 59 | 75 | 128 | 128.5 |
| Change third suggestion | 59 | **81** | 129.5 | 130 |
| Show split suggestions | 15 | 24 | 130.5 | 131 |
| Split and change third suggestion | 15 | 24 | 130.5 | 131 |

[Search](search.csv) · [Mock scores](reader.csv) · [Paired score changes](paired-reader.csv) · [Per-question evidence](selection.csv) · [Per-question grades](temporal.csv)

The planned combined condition gained 1.5 rubric points over strict fields, or 0.75 percentage points. The 95% interval spanned −2.75 to +4.25 percentage points. Against combined search it gained half a rubric point. The [22-question panel](panel.csv) slipped from 13 to 11.5 original points.

Split alone improved five scores and lost one relative to strict fields, up 2 percentage points with an interval of +0.25 to +4.25. Against combined search the change was +1.5 percentage points with an interval of −0.50 to +3.75. These secondary comparisons use previously inspected data and a single mock judge. [Scoring inconsistencies](review.md) affect interpretation.

## What happened

- [Ingestion](inventory.csv) found 6,010 possible mixed sentences across 163,559 user reports. It kept 6,295 assertion spans, including 678 plans. [Only 1,619](overlap.csv) had offsets absent from the earlier set of eligible spans. Their semantic accuracy is unknown.
- [Source visibility](paired-search.csv) stayed at 172/195 for both groups and 36/59 for all parsed dates. At least one previously matched turn lost all eligible assertions in [every one of the 47 first-choice losses](losses.csv). On the [nine earlier cases](nine.csv), top-three hits fell from nine to zero. A hard filter also removed useful background embedded inside questions.
- Offering a different third suggestion while keeping the original search gained seven top-three matches and lost one. Answer credit gained just half a point over strict fields. [The offline check](association.csv) retained all 59 first choices. It reached 76 within three with split alternatives, 77 with split alternatives followed by the old alternatives, and 81 with the old alternatives alone.

**Next test.** Keep the original broad search for suggestions. Store requests, proposed events and observations separately. Give the reader the same quotes and vary only the annotation identifying what was asserted, planned or asked. Require evidence before promoting an observation. Test a fresh set of mixed questions and independently adjudicate the changed answers.

[Protocol](protocol.md) · [Post hoc check](diagnostic.md) · [Methods, proof limits and replay](methods.md)
