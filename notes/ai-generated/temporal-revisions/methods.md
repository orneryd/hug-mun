# AI-generated methods · Independent schedule revisions

Codex · 19 December 2026 · Exposed cases · Independent review pending

[Findings](README.md) · [Protocol](protocol.md) cb620c2 · [Rules](../../../scripts/ledger-first/revision_rules.py) c44658d · [Runner](../../../scripts/ledger-first/replay-revisions.sh)

## Comparison

Sources inspected locally on 19 December 2026. Rebuilt orneryd/hug-mun 3d99c03 [participant study](../temporal-participants/methods.md) and its earlier controls. Retained the [BEAM and BEAM-10M versions, splits, licenses and hashes](../beam-full/methods.md), [corrected-v1 rubric](../temporal-coverage/README.md), [Luna prompts, settings and stored choices](../temporal-specialists/methods.md), [question parser](../temporal-query-intent/methods.md) and [fictional reports](../temporal-agreement/methods.md). Derived BEAM annotations retain CC BY-SA 4.0. No new inference, paid calls or real police data.

The [trial](../../../scripts/ledger-first/revision_trial.py) sees 2,533 date windows, at most 29 tokens locally within the previous 129-token budget. Each search order keeps 2,628 appearances, the original nominations and the 16,000-character selector limit. No resampling. The explicit participant grammar with both checks reproduced all 600 control rows. The linked policy allows a new schedule only with a verified predecessor present in the candidate set. The reported policy additionally offers a partial lead when an explicit change request matches a locally named activity, including in the companion fragment for “it.” Existing eligibility, lead and uniqueness checks still apply.

The [scorer](../../../scripts/ledger-first/revision_score.py) uses the [frozen outputs](results/frozen.csv) before joining the prior trace, source keys and rubrics. Calendar compatibility requires matching month and day, and matching years when both are known. Wrong-source counts concern individual endpoints. Five unmapped questions remain in the interval panel. Rubric changes apply to interval scoring. The 20 fictional reports ran through the earlier participant pipeline again. The revision screen used each unique time cue and returned no candidates, so the [route decisions](results/routes.csv) were carried forward and rescored. No new identity inference ran. One exposed question recurs across two search orders. No independent effect size follows from that change.

## Verification boundary

[Graph operations](../../../scripts/ledger-first/revision_graph.py) · [Tests](../../../scripts/ledger-first/test_revision_rules.py) · [Ten Lean theorems](../../../evidence/identity/ScheduleRevision.lean) · [Axioms](schedule-revision.txt)

A fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) held 280 schedule records and seven proposed revisions. A revision points to a new schedule via PROPOSES. Its optional HAS_LINK edge targets a separately versioned RevisionLink pointing to the older schedule via PREVIOUS. We read back all records at turn zero, each revision turn and the final turn. The temporal constraint covers each link's evidence lifetime. Report turns determine visibility and are separate from scheduled days.

```cypher
MATCH (r:ScheduleRevision)-[:HAS_LINK]->(l:RevisionLink)-[:PREVIOUS]->(s:Schedule)
WHERE r.since <= $cut AND s.since <= $cut AND l.since <= $cut
  AND (l.until IS NULL OR $cut < l.until)
RETURN r.uid,s.uid,l.since,l.evidence
```

Automatic linking requires a shared scoped identifier. A later citation is a trusted synthetic input. We did not extract citations from natural language. Competing parents or children prevent confirmation. The tests check earlier snapshots after withdrawal, the retained original and a missing year. No BEAM case exercised a positive automatic link. Repeated use of the same identifier can leave several potential predecessors.

Lean and Python agreed on 432 synthetic link inputs and 192 offers. The proofs assume valid date encodings, correct labels, trusted grounding and accurate counts. They cover scope, report order, expiry, uniqueness, distinct full dates, schedule-only offers and withholding arithmetic for missing years or links. The append proof concerns list membership. Neither the parser nor the database is formally verified.

## Exploratory diagnosis

After scoring, the [boundary audit](../../../scripts/ledger-first/revision_boundary.py) joined a title and period before a capitalized token in copies of all matching windows. Of [35 matches](boundary.csv), 32 gained clause context. Four gained a schedule classification and one lost it. Correctness of those changes is unknown. For mention 1954 the original [splitter](../../../scripts/ledger-first/speech_roles.py) dropped the ordinal and activity. The longer fragment restored “first” without producing an accepted role. This diagnostic never changed predictions.

## Reproduction

Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4 in the evidence module and Ruff 0.17.7. From the repository root with the earlier private snapshots available, run

```bash
bash scripts/ledger-first/replay-revisions.sh "$(mktemp -d)/study"
```

The optional second argument is an absolute directory from a participant replay. We rebuilt that dependency first and reused it for the comparisons. The linker warned about a duplicate Objective-C library. All 17 result files and the separate boundary audit matched on replay. The initial language test for a reported postponement included introductory words in the activity. We corrected the phrase boundary before scoring and retained the regression case.
