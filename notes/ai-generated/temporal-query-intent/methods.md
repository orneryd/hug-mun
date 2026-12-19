# AI-generated methods · Temporal request compilation

Codex · 19 December 2026 · Exposed development sample · Independent review pending

[Results](README.md) · [Protocol](protocol.md) 995a915 · [Classifier](../../../scripts/ledger-first/query_intent.py) 4577307 · [Review](review.csv) c0c1c1e · [Exploratory plan](followup.md) a43c6df

## Inputs and separation

Replayed Hug-Mun 5ed739a [speech methods](../temporal-speech/methods.md) including the [three stored Luna passes and decoding settings](../temporal-specialists/methods.md), [BEAM and BEAM-10M data, hashes and licensing](../beam-full/methods.md), [corrected-v1 rubric comparison](../temporal-coverage/README.md) and [fictional reports](../temporal-agreement/methods.md). Local sources checked 19 December 2026. Derived BEAM annotations retain CC BY-SA 4.0. No fresh inference, grading calls or real reports.

Codex reviewed the 13 full questions with their endpoint fragments after locking the primary rules, before running predictions. Review knew that all source dates were plans. The reviewer also wrote the parser. The labels are provisional. They were used only in [scoring](../../../scripts/ledger-first/query_intent_score.py). The ten questions are correlated, selected on earlier failures, with no independent intent truth. Counts describe the entire selected set. A sampling interval would not resolve bias in these interpretations.

## Execution

Use the previous [fragment splitter](../../../scripts/ledger-first/endpoint_refs.py), unchanged 2,533 ingestion records, 29-token windows within 129 tokens and 16,000-character selector cap. Keep all 2,628 candidate appearances per arm, 200 questions, ordering and nominations. Parse each endpoint without the candidate text. Lost tense in the splitter remains a limitation. For example, a preceding auxiliary can disappear after splitting. The [follow-up](../../../scripts/ledger-first/query_planning.py) changes only the parsing of planning constructions and was designed on exposed errors.

[Compile and run](../../../scripts/ledger-first/query_intent_trial.py) one parameterized read for each nonempty role and candidate set in a fresh embedded [NornicDB a9ac4314e082](../../../evidence/go.mod) ledger. Use [role epochs](../../../scripts/ledger-first/role_epochs.py) at the final turn, scoped IDs from the frozen pool and the original [source, identity and uniqueness checks](../../../scripts/ledger-first/answer_gate.py). The evidence gate still runs in Hug-Mun. No performance or historical as-of claim.

```cypher
MATCH (e:Activity)-[:HAS_TIME]->(v:TimeClaim)
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
  AND v.origin IN $ids AND v.role IN $roles
RETURN e.anchor, v.origin, v.role, v.day
```

An occurrence request allows roles [1, 2], completion [2], decision [3], scheduled [4], deadline [5]. Unknown yields no lookup. A bare event may retrieve [4] only under the qualified policy. Role 4 always means planned with occurrence unknown. It may include intentions without confirmation. Results are typed records, with no generated narrative. A general occurrence match cannot certify the actor or verb on its own.

Compare every returned row to the corresponding approved record. Across the frozen pools there were 282 appearances of plans including 104 facing an occurrence or completion request per policy. No stored plan could enter those outputs. The [diagnostic](../../../scripts/ledger-first/query_intent_audit.py) groups literal dates within each endpoint after scoring. Group numbers convey equality only. Text review of the three competing party mentions is interpretive. A matching month and day alone cannot establish event identity.

## Verification

[Five Lean theorems](../../../evidence/identity/QueryIntent.lean) · [Axioms](query-intent.txt) · [Synthetic pairs](../../../scripts/ledger-first/test_query_intent.py) · [Replay](../../../scripts/ledger-first/replay-query-intent.sh)

Lean proves actual output requires stored occurrence or completion, completion requires stored completion, plans can only be withheld or remain plans, nominal matches require qualification and a plan, and unknown requests abstain. Each run compared the executable policy to 112 synthetic combinations and 5,256 candidate decisions across the two policies. The prior answer gate separately checked 1,200 paired decisions per run. These proofs assume correct input tags. They do not prove parsing, identity, database behavior or English truth.

[Primary](results/frozen.csv) and [follow-up](exploratory/frozen.csv) predictions were frozen before both rubric views. Identical role and dispatch files are referenced from the [prior results](../temporal-speech/results/frozen.csv). [Original numeric parser](exploratory/calendar.csv) and [expanded wording](exploratory/sensitivity.csv) exclude unparsed targets from numeric scoring only. No question was dropped from the pipeline. The fictional route task uses the prior one-minute tolerance and no question parser.

Apple silicon macOS, Python 3.12.16, Lean 4.23.0, Go 1.27.4 and Ruff 0.17.7. Deterministic offline runs use the previous private snapshots and installed tools. The linker warned about a duplicate Objective-C library. From the repository root run

```bash
bash scripts/ledger-first/replay-query-intent.sh "$(mktemp -d)/study"
```
