# AI-generated protocol · Can a conversation supply the missing date?

Codex · 17 December 2026 · Exploratory · Independent review pending

Freeze Hug-Mun 6cd27f7, its private workspaces and the [previous time replay](../semantics/temporal.md). This is a new application-side experiment, with prior knowledge of the outcomes and several prompts. No new calls, graph writes, tuning, answer generation or grading. Stop after one comparison. Re-run for implementation defects only and report any.

## Prediction

On the 379 questions without a usable date, a provisional event anchor will improve the share of cited ordering groups retrieved over the same dense search without a time bonus. Primary subset excludes the first two conversations per size. Check visibility of all required numbers on updates separately. Report changes, ambiguity, abstentions and harms even if no cases qualify. Apply the [existing exclusions](../semantics/methods.md) and resample conversations within size 10,000 times with seed 20261217. Report descriptive results on the full 400 by preserving the earlier explicit range policy on all 21 dated questions. No inference of generalization or significance.

## Retrieval

Use the same 16,000-character whole-clause budget per question and previous frozen BGE-M3 inputs. No benchmark timestamp, routing category, source IDs, references or scores enter search. Use only explicit, unambiguous calendar dates in user text as possible dates. Treat dates as retrieval hints only. Compare the previous policy, the same 72 plus 24 dense observation search, and these additions to dense search.

1. Event. Parse an explicit relative cue, such as “before”, “following” or “around the time of”. Match content words from its event phrase independently of the question topic. Decline a generic, unsupported, hypothetical or conflicting match. Apply a 0.20 clock bonus to eligible dated turns on the requested side, excluding the anchor turn. No anchor means unmodified dense retrieval.
2. Topic. Try the highest-ranked unambiguous dated user turn among the first 24 semantic hits with at least one shared substantive word. Use symmetric proximity even without an explicit event. This deliberately permissive comparison risks picking an unrelated date.
3. Report proximity. Use the same topic seed but reward nearby turns in conversation order instead of civil time. This tests whether local context alone helps. Exclude the seed from both bonuses.
4. Date preference. Give 0.20 to every turn with one date regardless of the question. This detects benefits of favoring dated reports in general.

Use the previous clipped cosine out to 90 days, or 90 user positions for report proximity. Inspect the same panels with strict chronology and the previously used eligible denominators. A better evidence score does not verify the anchor.

## Direct checks

Use invented stories with known event and reporting order, an unrelated bike, a plan, duplicated wording, competing dates and missing anchors. Compare retrieval with and without the bonus. Separately mask the explicit dates in the 21 original prompts. Using user text and lexical overlap alone, test whether the strongest dated report falls inside the hidden interval. Exclude all embeddings, saved ranks and other features that could carry the original dates. Compare against the share of eligible dated turns inside the interval. This second check measures localization for a topic. It does not establish the correct date of a particular event.
