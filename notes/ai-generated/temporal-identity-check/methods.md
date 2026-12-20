# AI-generated methods · Event identity and source agreement

Codex · 19 December 2026 · Local offline replay · Independent review pending

Base [orneryd/hug-mun 1695496](https://github.com/orneryd/hug-mun/tree/16954968e0d45986b41fb618ce6baf89b569ed26/notes/ai-generated/temporal-event-scope). [Plan](plan.md) bcddaa3, [picks](seal.csv) 16b1a40, [distances](answer-seal.csv) acc0b67. [Exploratory agreement plan](vote-plan.md) 3b5fd89, [picks](vote/seal.csv) 06ffd06, [distances](vote/answer-seal.csv) 6c8a7ce. Reference shapes were added after scoring. No new labels, training, paid inference or official judge.

## Inputs

Use the [BEAM snapshot, license and rubrics](../beam-full/methods.md), [input checksums](../temporal-attention-window/results/inventory.csv), [fictional reports and cutoffs](../temporal-agreement/routes-plan.md) and [previous scope checks](../temporal-event-scope/methods.md). The original [one-assertion experiment](../temporal-assertion-choice/methods.md) used trimmed passages. This extension uses the [full conversation split](../temporal-event-spans/methods.md) and [two fixed searches](../temporal-event-requery/methods.md). They preserve dates or search recursively. Evaluate each separately. The 16,000-character cap applies to each evidence window and separately to combined request text per question before chat formatting.

The [reader](../../../scripts/ledger-first/choice_reader.py) shows up to six assertions and permits one letter or abstention for each event. All 800 example-free Qwen3.5 9B Q4_K_M decisions were replayed. Local serial llama.cpp b11669-620d2225c, context 8,192 tokens, seed 20261219, temperature zero, thinking disabled, maximum five output tokens. Report predictions are frozen too. No new Qwen sampling. Reuse [event-year verification](../temporal-event-year/methods.md) and compare the two baseline readers with sealed scope results before scoring.

## What changed

Zhiyi Song et al., [Event Nugget and Event Coreference Annotation, §3.3, pp. 39–40](https://aclanthology.org/W16-1005.pdf#page=3), discuss linking mentions with differing factual status. This motivates separating a proposed identity from what a source establishes. Our rules are independent heuristics. See the [library record](../literature-20261219/catalog.csv).

[Mask](../../../scripts/ledger-first/identity_slots_inputs.py) recognized calendar mentions, standalone 19xx and 20xx years, clock times and selected minute offsets. Other time language may survive. The underlying shortlist and prior model could see dates. Parse 15,428 distinct masked strings including event targets, fictional reports and controls with [Explosion en_core_web_sm 3.8.0](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0) and spaCy 3.8.11, NER disabled, one process and batch size 48. Sources accessed 19 December 2026.

[Frame extraction](../../../scripts/ledger-first/identity_slots.py) favors verbs governing date placeholders. It accepts a named subject, “I” or a named passive agent. Object terms can include contextual nouns and adjectives. A missing subject stays unknown. Recognized actor conflicts and direct negations zero that comparison. Rank by the sum of window-specific inverse frequency weights for shared object terms plus 150 for matching action, 30 for actor and 100 for matching both action and object. Require action or object overlap. Break ties by original order. The strict arm also requires all three fields. Support for Qwen requires action and object, while agreement compares top choices. Each comparison uses a single frame pair.

[Projection](../../../scripts/ledger-first/identity_slots_index.py) wrote 15,536 dated assertions and 16,469 proposed action frames into 100 isolated NornicDB databases. We checked every tuple on readback. There were 5,339 nonempty actors, 15,000 predicates and 14,629 nonempty object sets. The matcher reads those exports. [Voting](../../../scripts/ledger-first/identity_slots_vote.py) counts distinct channels per candidate and endpoint in Cypher and checks the counts independently. Zero abstains. The fallback keeps the first result unless both other channels agree on a different nonzero handle. The backed arm keeps only Qwen picks matching another channel. Fiction uses the literal movement type, the same type conditioned on a vehicle subject and the model choice. These signals are correlated. The existing whole-report and selected-span safeguards remain mandatory.

[Calendar calculation](../../../scripts/ledger-first/identity_slots_dates.py) checks sealed picks, requires distinct statements and one date per statement, and runs [scoped day chains](../../../scripts/ledger-first/event_year_trial.py) in NornicDB. The primary study used 746 calendar scenarios and the follow-up 499. The checked column applies the existing time-role and caution rules. Mention requires explicit years. Conditional explores the same-year assumption and never verifies missing years. [Scoring](../../../scripts/ledger-first/identity_slots_score.py) opens references after the seals. Both rubrics use identical predictions. Withheld cases stay in the denominator. Results include the 121-question narrower subset. Intervals use 10,000 paired conversation resamples with seed 20261218, without multiplicity correction. No held-out replication. The full-source audit uses labels only to measure availability in cited turns.

## Proof boundary and replay

[Eight Lean theorems](../../../evidence/identity/IdentitySlots.lean) cover required fields, conflicts, negation, two votes for any winner, the condition for replacing a first choice and restrictions on keeping Qwen picks. [Executable replay](../../../evidence/identity/IdentitySlotsMain.lean) compares 25,394 support decisions and 880 votes, including 80 report rows across cutoffs and clock modes. This assumes correct inputs and distinct channel slots. It does not certify the parser, ranking, labels, database or actual event. The [earlier selection proofs](../../../evidence/identity/AssertionChoice.lean) cover distinct selected assertions and day differences.

The [24-turn replay](../../../scripts/ledger-first/replay-choice.sh) also rebuilt the earlier assertion graph and matched its tables. It ran separately from the two retrieval views below.

Use the previous [recursive replay workspace](../temporal-event-requery/methods.md) and a new output directory. macOS arm64, Python 3.12.16, Lean 4.23.0 and the same embedded database [source check](../temporal-assertion-choice/methods.md). Use absolute private paths. The [script](../../../scripts/ledger-first/replay-identity-slots.sh) compares every public CSV. Private texts, parser outputs and model weights are excluded.

```sh
umask 077
export SCRATCH_ROOT
uv venv --python 3.12.16 "$PARSER"
wheel=en_core_web_sm-3.8.0-py3-none-any.whl
curl -fsSL "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/$wheel" -o "$PARSER/$wheel"
echo "1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85  $PARSER/$wheel" | shasum -a 256 -c -
uv pip install --python "$PARSER/bin/python" -r notes/ai-generated/temporal-identity-check/parser-requirements.txt "$PARSER/$wheel"
bash scripts/ledger-first/replay-identity-slots.sh "$REPLAY" "$NEW" "$PARSER/bin/python"
```
