# AI-generated study · Three separate Luna passes

Codex · 18 December 2026 · Exposed temporal panels · Independent review pending

**Separate passes helped find evidence. They did not improve the checked BEAM result.** In the fictional reports, separating vehicle identity recovered all four missed plate patterns. The activity pass also invented links to 14 other reports.

[Pre-run predictions](protocol.md) · [Methods, limits and replay](methods.md) · [Usage](usage.csv)

## BEAM

Each success requires finding the right conversation turn and a compatible date for **both** events in a question. We processed 200 temporal questions. Five lack usable source mappings. These are retrieval results. No final answers were graded.

| What the selector saw | Earlier joint extraction | Separate passes on multi-date groups | Separate passes everywhere |
|---|---:|---:|---:|
| Original passages alone | 55/195 | 55/195 | 55/195 |
| Passages with provisional hints | 55/195 | 59/195 | **66/195** |
| Passages with checked hints | 58/195 | 58/195 | **58/195** |

[Paired changes](full/paired.csv) · The primary prediction of more than 58 checked pairs failed. Six gains canceled six losses. The 95% interval for the change was −3.09 to +3.11 percentage points. Provisional hints gained 15 and lost four against the previous provisional run, a secondary difference of +5.64 points (+1.52 to +10.15). One exposed panel and multiple comparisons limit the inference.

[Same 12 elapsed-time questions across all arms](full/calendar.csv)

| Input | Original rubric | Corrected-v1 |
|---|---:|---:|
| Passages alone | 7/12 | 9/12 |
| Previous checked hints | 8/12 | 10/12 |
| Three passes, provisional | 8/12 | 10/12 |
| Three passes, checked | 7/12 | 9/12 |

The overlay changes the grading target. Every method used identical selections for both views. The [full coverage table](full/durations.csv) includes the other cases, many of which lack two complete dates or an exact day or week target.

## Where the evidence went

The [time pass](full/join-counts.csv) proposed 1,726 BEAM roles. The three passes agreed on a unique action word for 1,072. Of these, [338 lacked a required anchor, 389 more lacked a supported cue and 136 more failed the remaining checks](full/relations.csv). That left [209 stored claims](full/projection.csv), down from [407](../temporal-joint-roles/literal/projection.csv). Actor words were captured for 748 joined roles. The selector used the original event fields, leaving actor resolution untested.

[Testing example](full/coexist.csv) · NornicDB returned both the February 1 completion and February 8 deadline. The deadline year remained unknown. We found zero BEAM activities carrying both roles under this local identity rule. On [26 controls](full/controls.csv) checking removed three false occurrences but retained eight of 13 actual occurrences. On 20 previously inspected BEAM mentions it retained zero of five actual occurrences.

[Exploratory audit](full/raw-success.csv) · Only 19 of the 66 successful provisional selections had hints on both selected passages. Another 31 had one, and 16 had none. Hints on competing passages may also affect selection. The [fixed pool](full/ceiling.csv) offered matching candidates for both events on only 103 of 195 questions. Better verification alone cannot recover missing candidates.

## Fictional police reports

[Field scores](full/fields-police.csv) · [Single-pass substitutions](full/swaps.csv) · [Timeline](police/checked-timeline.csv)

| Method | Plate patterns | Report origins | Correct at receipt | Correct later |
|---|---:|---:|---:|---:|
| [Joint](../temporal-joint-roles/literal/dispatch-links.csv) | 16/20 | 20/20 | 8/18 | 12/18 |
| Change identity alone | 20/20 | 20/20 | 10/18 | 14/18 |
| All three passes | 20/20 | 6/20 | 10/18 | 14/18 |

All three passes together matched all 20 locations, colors and [time fields](police/clock.csv), including one unknown time. Two relays were excluded by the authored key when scoring vehicle matches. At receipt, one match was wrong, six were ambiguous and one lacked enough information. Later, none were wrong, two were ambiguous, one conflicted and one remained unknown. This recovers the [earlier observation baseline](../temporal-agreement/timeline.csv).

**Why origin matters** · The [second report](../temporal-agreement/reports.csv) arrived at minute seven. Luna attributed it to report seven, which arrived five minutes later. The route calculation ignores origin. In a separate [post-run check](full/citations.csv), requiring an explicit reference to an earlier report retained the two real relays and flagged all 14 unsupported links, including 11 pointing into the future. Those 14 sources remain unresolved. Rejecting a citation supplies no evidence of firsthand observation.

## Next test

Keep provisional hints available to guide search. Require separate evidence before recording a fact. Compare the same hints with and without unsupported competitors, freeze the candidate lists, and measure whether the 14 pairs lost when checking can be recovered without bringing back false occurrences. For reports, offer only source IDs actually cited and available at receipt, with explicit options for firsthand and unknown. Test new paraphrases and out-of-order relays before generalizing.
