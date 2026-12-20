# AI-generated methods · Owner and event stage

Codex · 19 December 2026 · Exposed temporal development panel and synthetic controls · Independent review pending

[Plan](protocol.md) at 231a533. Reuse the [previous inputs, prompt revisions and checksums](../temporal-clarification/methods.md), [BEAM source and license](../beam-full/methods.md), [three-edit overlay](../temporal-coverage/README.md) and [protected contexts](../temporal-requery/protected/retrieval.csv). The reference annotations remain CC BY-SA 4.0. No model inference or scoring calls for the benchmark. Search of the separate paper index used local BGE-M3. The comparison is exploratory because the earlier results were known.

## Motivation

Checked on 19 December 2026. The [original catalog](../literature-20261219/catalog.csv) and [additions](../arxiv-20261219/catalog.csv) record versioned sources.

- Zhiyi Song et al., [Event Nugget and Event Coreference Annotation, 2016, PDF p. 4](https://aclanthology.org/W16-1005.pdf#page=4). One trip can have mentions with different factual status. We test whether competing mentions should all have to support the same stage.
- Ali Rahbar, [My Mom Is Not Your Mom, v1, PDF pp. 2, 5–6 and 11](https://arxiv.org/pdf/2612.25673v1#page=11). Test speaker-relative and explicit descriptions, including a shared referent. Our objects, supplied registry and template reader differ from the paper’s person benchmark.
- Enhao Huang et al., [CertMem, v1, PDF p. 4](https://arxiv.org/pdf/2612.24625v1#page=4). Unresolved alternatives can make an answer uncertain. Our strict variant retains incomplete competitors. It does not compute database repairs or reproduce CertMem.

## Rules

The [trial](../../../scripts/ledger-first/stage_owner_trial.py) wraps the [existing harness](../../../scripts/ledger-first/claim_links_trial.py). Every question retains its retrieved order and hash. The [loader](../../../scripts/ledger-first/contradiction_trial.py) checks both budgets. Candidate grouping uses the same action, identifying detail and veto rules as [before](../../../scripts/ledger-first/comparable.py). This tests ambiguity after retrieval. No durable identity is written.

- **prior** keeps the earlier uniqueness requirement.
- **stage** counts only competing mentions with a valid claim for the requested stage. Require exactly one matching claim on the sole remaining mention. A competing unknown drops out.
- **owner** adds a restriction for a possessive immediately before a Luna theme or person span. A known mismatch drops out. An unknown owner can block selection but cannot satisfy an explicit anchor. “My” uses the question narrator or the [source attribution heuristic](../../../scripts/ledger-first/origin_trial.py), which can miss an unquoted possessive without an explicit first-person subject. The tokenizer loses punctuation, so a name followed by a separate s can be misread. An anchor is a proposed relation, not legal ownership.
- **both** keeps unresolved alternatives as blockers too. A candidate is uncertain if no valid role remains or any claim failed validation.

Only an ambiguous selection can gain eligibility. The [selector](../../../scripts/ledger-first/stage_owner.py) must point to the original chosen mention. Existing safety, date, revision, competing endpoint and role checks still apply. Earlier verified answers and previously unique choices keep the baseline route. A different choice is recorded solely for diagnosis. Matching its source and partial day does not make it safe to answer. A mapped match requires the annotated turn plus compatible month and day and no explicit year disagreement. Cluster intervals resample conversations 10,000 times at seed 20261218. The two rubric views affect local duration scores only.

## Controls

Each repair script uses a small explicit grammar and one March date per statement. The requested answer is a mention ID with a unique day. Different forms vary only the possessive wording. The speaker and initial registry are inputs. For shared-known and transfer, an explicit link binds Jo to the same object at turn two. Transfer also removes Mara from the current registry while the request remains bound to her original bike. The unresolved twin has no link. The pair counts measure candidate grouping before role selection. Multiple known repairs require abstention. A possible later repair leaves the one confirmed repair eligible in the synthetic key. These are constructed cases, including repeated templates. They do not test unconstrained parsing or infer ownership changes.

The fictional negative control adds a matching reporter requirement to the [selective rule](../../../scripts/ledger-first/origin_early.py). This necessarily excludes independent peers because the [intersection](../../../scripts/ledger-first/origin_intersection.py) also requires different origins. It measures the cost of losing that channel. Observations use the original variant at each cutoff. The two relays are excluded from the denominator. Other perturbations remain in the replay for regression checks.

[Lean](../../../evidence/identity/StageOwner.lean) checks properties of typed inputs. Its last theorem applies when two identical observations require distinct outputs. The [Python comparison](../../../scripts/ledger-first/stage_owner.py) checks candidate lists and selected IDs. The proofs do not certify text parsing, labels, prior decisions, registry truth or Cypher execution.

## Replay

On arm64 macOS with Python 3.12.16, NumPy 2.5.5, Lean 4.23.0 and Go 1.27.4 in the evidence module, set SCRATCH_ROOT to the private evidence cache. Run from Hug-Mun.

```bash
bash scripts/ledger-first/replay-stage-owner.sh "$(mktemp -d)/study"
```

The [wrapper](../../../scripts/ledger-first/replay-stage-owner.sh) also accepts a validated origin-intersection replay as argument two. The [scorer](../../../scripts/ledger-first/stage_owner_score.py) checks the [frozen manifest](results/frozen.csv) before scoring. Unchanged tables are compared with the [prior outputs](../temporal-origin-intersection/results/) and the [selective control](../temporal-origin-intersection/early/distinct.csv).

The [implementation and prediction seal](https://github.com/orneryd/hug-mun/commit/e4ec206ed0ad23f8f781b6b2b521586c65927193) preceded scoring. The [identity audit](../../../scripts/ledger-first/stage_owner_audit.py) was added after seeing scores and reads the frozen choices without changing them. It counts the first unmet condition in the existing scorer’s order. In particular, action differences precede missing shared details. The [raw reporter control](results/reporter.csv) retains the shared route writer’s internal “distinct” arm label. Use the file name and the arm labels in [reports.csv](results/reports.csv) to distinguish policies.

The prerequisite replay rebuilt the embedded probe and matched archived outputs. The linker warned about a repeated -lobjc. All three focused tests passed after fixing a mistaken expectation for a query targeting the second owner. Python and Lean agreed on 270 order and owner test inputs and 1,280 study inputs. The first repeat matched all primary outputs. A further repeat including the exploratory audit matched those tables too. No database product changes or manuscript edits.
