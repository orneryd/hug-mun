# AI-generated study · Does a separate search for event identity help?

Codex · 19 December 2026 · Exploratory reuse · Independent review pending

**We found 34 more pairs of cited passages. We found zero additional pairs with matching dates.** Qwen still selected 41 of 195 mapped pairs. The primary prediction failed. The official-style [full-suite results](../beam-m3/README.md) are unchanged.

A bike repair and a sale can appear in different sentences. Finding a second mention of the bike helps locate the story. It gives us no authority to transfer Friday from the sale to the repair.

## What reached the reader

We kept six possible dates per event and searched separately for six statements that could identify it. Only the original dated options reached Qwen. Provisional links could change their order. The internal search grew, while the reader kept the same 24-turn, 16,000-character limit.

| Internal candidates per event | Both cited sources | Both sources with compatible dates |
| --- | ---: | ---: |
| Six dated | 108 | 100 |
| Six dated plus six identity candidates | 142 | 100 |
| Twelve dated | 113 | 105 |
| Twelve of any kind | 145 | 92 |

Each column counts questions out of 195. The combined search gained 34 source pairs and lost none, a paired 95% interval of +12.04 to +23.44 percentage points. It protected date recall by construction. A cited turn can contain several events. These counts measure availability. The two wider single lists are diagnostic controls and were never shown to Qwen.

Only 33 of 400 endpoints received a ranking hint. Thirteen involved different statements. Four prompts changed across three questions. The deterministic first choice rose from 55 to 56 matched pairs. The gain on 1M-23-1 still lacked a year. On 500K-03-1 Qwen lost one matching endpoint, with the other already missing. Even before selection, just nine mapped pairs passed every eligibility check.

[Candidate availability](availability.csv) · [Paired changes](changes.csv) · [Rankings](order.csv) · [Selections](hits.csv)

## Did the answers change?

| Checked Qwen answers | Right | Wrong | Withheld |
| --- | ---: | ---: | ---: |
| Original, 150 numeric targets | 5 | 1 | 144 |
| Corrected v1, same predictions | 6 | 0 | 144 |
| Original, 121 narrower targets | 3 | 1 | 117 |
| Corrected v1, narrower targets | 4 | 0 | 117 |

All four rows tie the [previous reader](../temporal-assertion-choice/README.md). The correction changes scoring. No additional evidence was recovered. [All selectors and checks](scores.csv) · [Per-question decisions](decisions.csv)

## What the full suite tells us

We replayed the frozen hybrid ranking on 2,000 questions. **1,444** had nonempty, uniquely mapped user references under our conservative rule. We excluded 209 absent, 16 empty, one unmatched, 41 ambiguous and 289 involving non-user turns. These are limitations of this measurement. They do not establish dataset errors.

| Allocation inside 16,000 characters | At least one intact assertion from every cited user turn | Every cited user turn in full |
| --- | ---: | ---: |
| Original hybrid | 790 | 716 |
| Share space equally | 800 | 703 |
| Give user passages priority | 800 | 719 |

User priority gained ten sets of turns without losing one, paired 95% interval +0.20 to +1.31 points. It also preserved every previously visible user prefix across all 2,000 questions. It removed 1,115,338 assistant characters in aggregate (9.0%). A preserved assertion could be irrelevant. We did not generate or grade full-suite answers.

**644 of 1,444 already lacked at least one cited user turn before packing.** The largest gap is ordering. Only 5 of 191 had all cited turns ranked. For 57, the annotations list more than 24 unique user turns. Some references may substitute for others, so this is a limit on retrieving every citation, not a ceiling on correct answers.

[By ability](packing.csv) · [Paired intervals](packing-pairs.csv) · [Per-question audit](pack-hits.csv)

## Fictional reports

At both cutoffs all visible reports fit in every allocation. The [unchanged movement check](../temporal-assertion-choice/controls.csv) recognized four of four, with no false positives and 16 withheld including two relays. In 18 direct reports, the candidate set contained the correct vehicle 16 times at each cutoff. Unique correct assignments rose from 5 to 10 as evidence arrived, ambiguities fell from 11 to 6, two stayed unknown and abstentions fell from 13 to 8. No conflicts or wrong assignments. This is a replay. [Vehicle outcomes](vehicles.csv)

**Next test.** Retrieve one small piece of evidence per distinct event before selecting whole turns. Link each piece to its source and measure coverage of individual events, alternative citations and order separately. Preserve contradictory evidence. Hold the reader budget fixed and check whether dropping assistant context changes answers.

[Methods, proofs and replay](methods.md)
