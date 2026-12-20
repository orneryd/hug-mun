# AI-generated study · Can we keep the evidence intact?

Codex · 20 December 2026 · Reused development questions · Independent review pending

**Alternating old and new reports helped.** Of 1,444 questions citing identifiable user reports, 1,202 received at least one complete assertion from every cited report. The dated search delivered 1,152. The change gained 55 questions and lost five, or +3.46 percentage points (95% paired interval +2.47 to +4.52). Counting any visible fragment instead, seven questions lost a citation. The metric accepts any intact assertion in the report, even an unrelated one. It does not certify that a reader can answer correctly.

[Plan](plan.md) · [Both rubric versions](suite.csv) · [Paired results](paired.csv) · [Average allocations](means.csv)

| Policy | All reports visible / 1,444 | Intact in each / 1,444 | Expected events matched / 1,536 |
|---|---:|---:|---:|
| Earlier discussion openings | 1,170 | 1,157 | 712 |
| Dated search on both pages | 1,209 | 1,152 | 759 |
| Finish partial reports first | 1,201 | 1,201 | 770 |
| Alternate completion and new openings | 1,202 | 1,202 | 771 |
| Rescore alternating list with its discussion links | 1,202 | 1,197 | 778 |

An average first page had 25.26 reports represented only by fragments. Alternation completed 24.81, compared with 1.63 for dated search. It added 100.52 new reports instead of 120.78. The linked variant scored candidate terms together with additional query terms in the discussion opening if the report matched the question and shared a term with the opening. This is weak association. It can connect unrelated claims.

On 200 ordering questions, linked selection gained 19 wording matches over dated search. Mean question coverage rose from 51.05% to 52.09% (+1.04 points, interval −0.08 to +2.18, 33 wins and 22 losses). This change is uncertain. Only eight questions matched every target by this rule, unchanged. Unrelated two-term matches rose from 56 to 59. The 10M subset rose from 87 to 90 of 222. [Per question](ordering.csv) · [By length](breakdown.csv) · [Totals](order-total.csv) · [Intervals](changes.csv)

## When to include both speakers

The [exploratory switch](routing-plan.md) chose the linked search on 221 questions about chronology without a direct request for assistant advice. It used an earlier two-speaker packet for the other 1,779. It sees only question wording. The earlier [reply study](../temporal-guided-events/README.md) established how strongly speaker choice affected coverage. These are reused observations.

| Policy | User sources / 1,444 | Includes assistant / 289 | Combined / 1,733 | Event matches / 1,536 |
|---|---:|---:|---:|---:|
| Always include replies | 1,209 | 96 | 1,305 | 615 |
| Always use linked search | 1,202 | 0 | 1,202 | 778 |
| Switch to ordinary discussion openings | 1,203 | 91 | 1,294 | 711 |
| Switch to linked search | 1,209 | 91 | 1,300 | 777 |

Compared with always including replies, the linked switch gained 8.68 points in mean event coverage (interval +6.25 to +11.08). It lost five complete sets overall (six gains, eleven losses, −0.29 points, interval −0.75 to +0.17). Two net mixed-source losses came from extraction and three from multi-session reasoning. This comparison changes the search policy and the space reserved for replies together. [Decisions](switch.csv) · [Categories](roles.csv) · [Comparisons](effects.csv)

## Which reports were necessary?

In the separate [fictional graph](../temporal-agreement/routes-plan.md), complete cross-report constraints identified 11 of 18 vehicles at receipt and 15 after later evidence. The remaining seven and three respectively were withheld as ambiguous, with zero wrong matches and zero conflicts. We excluded two relays. The [observation table](police/observations.csv) and [totals](police/witness.csv) reproduce the previous results.

Given the registry sightings available at receipt, ten reports uniquely identified a vehicle on their own. Report r18 allowed three candidates alone. To isolate one, it needed r17 together with either r11 or r16. No single other report sufficed. For r10 and r15 an extra report ruled out one of three candidates, leaving two. After later registry sightings, each of the 18 reports by itself reproduced the final candidate set. This includes three genuinely ambiguous sets. More context cannot guarantee a single identity in those cases.

The [minimum sets](police/support.csv) come from holding the cutoff, travel bounds and registry fixed, then testing subsets of other firsthand reports in increasing size. A set must preserve every feasible identity, including alternatives. This is retrospective explanation, not a way to choose evidence without first evaluating the graph. [Algorithm](../../../scripts/ledger-first/intact_police.py) · [Methods and limitations](methods.md)

## Shortening replies lost evidence

The [post-hoc audit](replies/mixed.csv) assigned each of 289 mixed questions its first unmet condition under the two-speaker control. In 74, at least one cited user turn was missing. In another 46, an assistant reply's parent was missing. In 73, all required parents were visible, but one or more cited replies were omitted even though a set of short sentences could fit. The remaining 96 had a visible excerpt from every cited turn.

The [follow-up](replies/plan.md) tried to shorten existing replies and spend the savings on additional replies. It preserved every prior reply ID. The shorter policy raised mixed coverage from 96 to 99 of 289. However, on the 281 questions with measurable terms, the average share of available rubric vocabulary recovered from cited replies fell from 20.59% to 19.42%. It improved 16 questions and worsened 51. The more conservative version retained 20.58% and recovered one additional citation set. Both fell short of the planned wording requirement. We keep the original reply selection. [Comparisons](replies/comparison.csv) · [Per question](replies/terms.csv) · [Counts including the switch](replies/counts.csv)

**Next test.** Preserve the sentence carrying the answer even when it uses words absent from the question. For each linked exchange, retrieve the request and a candidate response together. Compare question overlap with selecting the sentence that supplies a requested value, date, action or person. Measure complete citations and lost answer terms separately before testing a reader.
