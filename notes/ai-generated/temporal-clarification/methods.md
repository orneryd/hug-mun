# AI-generated methods · Same-speaker updates

Codex · 19 December 2026 · Exploratory study · Independent review pending

[Results](README.md) · [Plan](protocol.md) dea7465 · [Frozen predictions](results/frozen.csv) and implementation [8f87b5f](https://github.com/orneryd/hug-mun/commit/8f87b5fa8a3257416c8004eba1254bbfdabe2558). Sources checked locally 19 December 2026.

## Evidence

Use orneryd/hug-mun 892a58d and the [prior study](../temporal-origin-intersection/methods.md). Retain the [BEAM authors, pinned data, license and checksums](../beam-full/methods.md), [three-edit sensitivity overlay](../temporal-coverage/README.md), [ordered contexts](../temporal-requery/protected/retrieval.csv), [inventory](../temporal-requery/results/inventory.csv) and [archived Luna outputs](../temporal-precision/methods.md) with their previous prompts and settings. BEAM annotations retain CC BY-SA 4.0. No fresh model calls, grading or spend. Prior scores were known.

The [loader](../../../scripts/ledger-first/contradiction_trial.py) checks context hashes and costs including headers. Each of 200 questions keeps up to 24 turns and 16,000 characters. A fresh embedded NornicDB instance reads back 2,240 event mentions, 2,248 claims, 1,464 proposed modifier links and 2,768 precision readings before the [shared harness](../../../scripts/ledger-first/claim_links_trial.py) executes temporal queries. Grouping and fictional updates run in Python. No database changes.

## Decision rules

[Study.inspect](../../../scripts/ledger-first/clarification_trial.py) compares pairs in turn order within one question and endpoint. Require a common action, shared identifying field and no existing veto. Keep pairs touching the chosen mention and all pairs of its competitors. These are endpoint-specific comparisons, not unique events. The same author means the [attribution heuristic](../../../scripts/ledger-first/origin_trial.py) recognized matching observers or first-person narration. It can miss the speaker or mistake a question for testimony.

[Grouping](results/groups.csv) uses the previous file layout. For this run prior retains uniqueness, turn requires every candidate pair to cross turns, agree on month and day without explicit year conflict, and each have one grounded, unconditional claim in the requested role. The wording column additionally requires the same known narrator. Both adds a shared identifier, matching ordinal or a local reference such as “that same” with one earlier related mention. These cues can refer to a recurring object. Only the selected mention can provide an answer date, subject to existing checks. The year update in [proposals](results/proposals.csv) is diagnostic. It requires the strongest link and a supplied year. No automatic correction detection or free pronoun resolution was assumed.

[Fourteen Lean theorems](../../../evidence/identity/Clarification.lean) cover authorization, chronology, ambiguity, revisions, append-only history, no new witness when the owner already contributed, and required evidence for strict grouping. Coverage proves a pair count given enumerated inputs. Distinct pair enumeration, field extraction, speaker identity and correctness of any real-world claim remain assumptions. [Axiom inventory](clarification.txt). [Python](../../../scripts/ledger-first/clarification.py) and Lean agreed on 55 candidate updates, 10 delayed field checks and [17 constructed updates](results/controls-update.csv), plus 1,600 group decisions and 21 controls. Codes 0 through 4 denote rejected, filled, repeated, disputed and corrected. A disputed value is withheld. A correction must target the current version. The history checks exercise individual transitions with supplied versions.

Before scoring, a [regression test](../../../scripts/ledger-first/test_clarification.py) exposed reuse of the second endpoint’s candidates when the first endpoint was evaluated again. Keying by question and side fixed it. All saved outputs matched the earlier attempt. The first Lean comparison also required explicit array serialization of three return values. Both fixes preceded the freeze.

## Fictional replay and scoring

Use the [reports](../temporal-agreement/reports.csv), [map and anchors](../temporal-agreement/map.json), checked times and [range policy](../temporal-precision/methods.md). The [selective peer comparison](../temporal-origin-intersection/early/distinct.csv) reproduced exactly. For the [delayed test](../../../scripts/ledger-first/clarification_routes.py), separate the last readable symbol of each direct, nonempty fresh plate pattern after extraction. Release it one minute later, keeping the observation time, source, three vehicles, positions and total information fixed. This tests an already addressed update. The ignore arm never uses that symbol. The unsplit arm has it from receipt. At each cutoff evaluate only available anchors. The split flag denotes eligibility in these three arms.

The [scorer](../../../scripts/ledger-first/clarification_score.py) verifies hashes before reading [fictional keys](../temporal-agreement/routes-key.csv) or BEAM references. Original source matching uses 195 questions with mapped evidence. The [paired intervals](../../../scripts/ledger-first/competing_audit.py) resample conversations 10,000 times at seed 20261218. Observed change and both interval bounds were zero for each comparison because all decisions matched. This cannot establish equivalent performance elsewhere. The [local duration checks](../../../scripts/ledger-first/contradiction_score.py) score both rubric views separately.

## Replay

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Lean 4.23.0 and Go 1.27.4 for the embedded probe. Set SCRATCH_ROOT to the prior private cache.

```bash
bash scripts/ledger-first/replay-clarification.sh "$(mktemp -d)/study"
```

The [wrapper](../../../scripts/ledger-first/replay-clarification.sh) also accepts a verified origin-intersection replay directory as argument two. We rebuilt that prerequisite separately, then used this option. The linker warned about duplicate -lobjc. All five focused tests passed. The offline repeat matched all 20 output tables byte for byte. Unchanged files remain in the prior study. Its arm names describe different interventions there.
