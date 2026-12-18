# AI-generated methods · Shared events

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 06d4a17 · [Previous replay](../intersection/methods.md) 98086ea · [BEAM authors, splits and rights](../beam-full/methods.md) · [Clause inventory](../ledger-query/datasets.csv) · [Vector and question hashes](../implicit-time/inputs.csv) · [BGE-M3](../beam-m3/methods.md) · [NornicDB retrieval](../entity-first/methods.md)

## What changed at ingestion

The [offline importer](../../../scripts/ledger-first/shared_ingest.py) uses the previous [occurrence decisions](../occurrence/methods.md), [participant proposals](../../../scripts/ledger-first/entity_inputs.py), [date roles](../date-roles/methods.md) and [typed links](../relations/methods.md). A record's key is its conversation plus source turn and character offset. Each record retains the source span, original sequence, report turn, provisional subject, actor, action, target, intent, attempt, occurrence, outcome, impact, dated claims, digit flag and facet references. The first import stopped on the second clause when the sequence was assumed to be a turn. The corrected importer checks consecutive sequence independently and uses the original turn. It completed before selection. No raw passages or vectors are published.

Subjects come from a normalized name and the prior identity partition within a conversation. Unknowns stay empty. The last occurrence of a subject in one turn points to its first in the next turn mentioning it. This records reporting order. A changed impact with a subject and occurrence flags a possible transition. Neither a state value nor a validity interval is inferred. A report can describe an older event. The [manifest](stores.csv) gives counts and private file hashes. The importer consumes only messages and dated reports from the entity export, ignoring its query and embedding fields.

A directed outcome or consequence may be attached as a facet of the left action. Require one possible parent, no outgoing proposal from the child, distinct nonempty keys, same nonempty conversation and positive turn, a reported occurrence on the left, no denied occurrence on the right, no recorded separation and no differing known subjects. An absent subject permits a provisional attachment. This can join unrelated statements. Both observations and their original IDs survive. Ambiguous associations remain searchable through the old raw links. Only the accepted subset contributes new owner references. There is no claim of human-validated precision.

The [Lean selector](../../../evidence/identity/Shared.lean) ran on the proposed links. [Eight theorems](axioms.txt) cover the Boolean specification, source and turn restrictions, conflict, separation, kind and occurrence guards, and an abstract list extension that retains existing entries and rejects oversized additions. Uniqueness, separation and text interpretation are host inputs. The Python renderer and parser are outside the proof. The [prior verifier](../../../evidence/identity/Intersection.lean) still requires supported claims and independent provenance. Mapping a facet changes only the event key sent to that verifier. The source ID stays distinct. [Synthetic tests](../../../scripts/ledger-first/test_shared_events.py) include competing and cyclic parents, different bicycles, failed repair, budget overflow and a shared event with no independent confirmation.

## Selection and measurement

The [experiment](../../../scripts/ledger-first/shared_replay.py) extends the [previous runner](../../../scripts/ledger-first/intersection_replay.py). It uses precomputed NornicDB hybrid candidates, cached BGE-M3 and frozen local Qwen 35B search hints with the [previous decoding parameters](../intersection/methods.md). The corpus is retrospective. A later mention can affect identity and vectors may include a following reply. Only user excerpts render. This is a Python application experiment with no engine rebuild, new Cypher, model calls, generation or judging.

A keeps hybrid, dense and date ranking. D uses the previous two coupled searches. Both must reproduce every scored field and packet digest in both budgets. R adds the report links to temporal search. S uses R's exact same raw traversal and reconciles both sides by action ID for the agreement bonus. Navigation is bidirectional for retrieval. Agreement on a linked observation does not establish temporal direction, causality or independent evidence. Feedback uses common turns as before. Each branch takes up to 24 hits per round for up to four rounds. [Traces](rounds.csv) describe R and S. [Queries](queries.csv) record stopping and frozen hint hashes.

N, M and G preserve A. N considers adjacent clauses within a turn. M prioritizes those containing a digit. G first tries clauses one hop away via the new report links, PRECEDES or accepted facets, then adjacent clauses. Each tier ranks by original word overlap then earlier source location. Skip oversized candidates and append at most 24 whole clauses. These arms can do more work and use more space. N and M can expose different text but cannot add a turn. At A's actual length, the protected methods return A by construction.

[Ceiling](ceiling.csv) uses 16,000 characters. [Matched](matched.csv) also caps each alternative at that question's A length. The [prior scorer and exclusions](../implicit-time/methods.md) measure presence of cited turns and visibility of all required numeric literals in excerpts from cited turns. Nine ordering and 36 update prompts are ineligible for their metric. A fragment from the correct turn can count even if the answer is absent. The primary subset excludes the first two conversations per size. [Paired intervals](intervals.json) use 10,000 bootstrap draws over conversations within size, seed 20261217, 95% percentile limits in percentage points, no multiplicity adjustment. No unseen test set or claim of generalization.

## Reproduction

Use private inputs as in the [previous run](../intersection/methods.md#evaluation-and-reproduction), including Z/votes. H is the entity-first workspace. P is Python 3.12.16 with NumPy 2.5.5 and PyArrow 26.0.1 on Apple silicon, with Lean 4.23.0 on PATH. N is the source NornicDB checkout. Run from Hug-Mun. This is one fixed comparison. A repeat checks byte identity after preserving the original facet ID in the verifier and adding private diagnostics. No retuning.

```bash
set -eu
umask 077
L=$(mktemp -d)
Y=$L/results
D=$PWD/scripts/ledger-first
export LEAN_PATH=$L/build PYTHONPATH=$D VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir "$L/build" "$L/stores" "$Y"
sh evidence/identity/check-intersection.sh
sh evidence/identity/check-shared.sh
cp "$L/build/shared-axioms.txt" "$Y/axioms.txt"
for t in test_shared_events test_intersection test_implicit_anchor test_semantic_time
do
  "$P" -m unittest discover -s "$D" -p "$t.py" -v
done
"$P" "$D/shared_ingest.py" "$F" "$O" "$H" "$L" "$Y"
"$P" "$D/shared_replay.py" "$L" "$Z" "$F" "$Q" "$U" "$C" "$I" "$V" "$A" "$O" "$B" "$M" "$R" "$Y"
"$P" "$D/shared_audit.py" "$L" "$F" "$R" "$B" "$Y"
"$P" scripts/verify.py --source "$N"
```

## Exploratory audit after scoring

The [audit](../../../scripts/ledger-first/shared_audit.py) checks input and proposal hashes, recounts results and reconstructs all 1,600 A, G, M and N packets from private positions. The initial diagnostic export mistakenly reused the final question's positions across each conversation. Reconstruction failed. The corrected export captures positions at selection time for each question. A regression test covers that case. The inclusion of original source IDs and both diagnostic exports left the scored comparisons byte-identical.

[Screening](screening.csv) checks the provisional subject assignments on the 91 proposed pairs against the stored facet references. “Absent” means one or both participants were unidentified. [Endpoints](endpoints.csv) counts distinct clause endpoints incident to both types of edge before and after projecting to action keys. Report overlap uses the new report chain only, excluding query-specific hybrid paths. Structural overlap can exist even when both paths never reach an intersection on a question.

For [gains](gains.csv), keep A and add only the already selected G clauses reachable from A through the named type. Types may overlap. For [gaps](gaps.csv), use the frozen scorer on the six incomplete A updates, giving it all neighbors, all parsed clauses of the same turns, all parsed clauses anywhere, then complete original text of A's selected turns. These are retrospective checks with scoring metadata and unrestricted text. They are excluded from the matched results.

The final gap columns use the answer-derived literal set to check each unselected parsed clause in A's turns individually. The smallest sufficient increase in rendered characters includes gap markers. This diagnostic cannot select evidence in a real query. It tests whether one additional whole clause could suffice without dropping any original clause. The original packet scoring is unchanged.
