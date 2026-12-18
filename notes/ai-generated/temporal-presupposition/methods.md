# AI-generated methods · Corroboration of implied events

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 9e64c1c · [Pre-grading amendment](amendment.md) dc30870 · [Previous study](../temporal-requests/methods.md) 021dc19 · [BEAM authors, versions, rights and hashes](../beam-full/methods.md) · [Local correction](../temporal-coverage/README.md) · [Search snapshot](../temporal-competing/methods.md)

## Data and decisions

The [deterministic importer](../../../scripts/ledger-first/premise_ingest.py) hashes the same user turns before reading benchmark questions. It applies the prior request and field parsers to sentence openings and embedded clauses. A possible premise is a past-looking assertion associated with a request. This heuristic can miss genuine presuppositions. Plans, direct reports and possible denials have separate roles. Source offsets remain available. Resolution uses the entire conversation, including later reports. There is no online cutoff or fresh NornicDB query.

Compare the premise to other claims in the same conversation with matching actor, action and short object. Require nonempty keys, eligible premise and report, distinct turns and sentence wording, equal extracted counts and compatible known year, month, day and relation. A matching denial or pairwise field conflict in the supplied group vetoes support. Two reports must also differ in turn, wording and clause core. Separate turns can repeat one speaker's error. Support applies only to occurrence. Neither date nor duration inherits verification.

| Importer | Possible premises | Eligible | Linked | Veto | ≥1 report | ≥2 reports | Questions with hints | Questions with ≥1 / ≥2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Initial](inventory.csv) | 8,126 | 3,373 | 527 | 156 | 284 | 183 | 90 | 4 / 2 |
| [Specific](specific_inventory.csv) | 7,369 | 3,021 | 304 | 281 | 19 | 0 | 83 | 0 / 0 |
| [Guarded](guarded_inventory.csv) | 7,369 | 2,989 | 304 | 283 | 0 | 0 | 83 | 0 / 0 |

Counts overlap. Linked means at least one candidate, including denials. The veto can also apply to an ineligible premise. [Initial witnesses](links.csv) · [Specific](specific_links.csv) · [Guarded](guarded_links.csv) · [Visible premises](exposure.csv) · [Specific](specific_exposure.csv) · [Guarded](guarded_exposure.csv).

## Failure review

Before grading, manual inspection rejected all four exposed initial matches. In 500K-10-1, 1M-06-1 and 1M-09-1, the suffix heuristic read “need” as past tense. Separate requests for help or explanations collided. In 10M-04-2, truncating the object at a preposition combined equal study durations for different subjects. Only 500K-10-1 gained credit. No independent adjudication.

The specific version filters ambiguous predicates and generic objects, then requires identical nonempty normalized complements including prepositional topics. It removes recognized calendar stamps preceded by on or in. Review of all 19 surviving premises found 16 repeated normalized clauses and three auxiliary variations. In 1M-25, turns 1353 and 1857, splitting at the comma reduced 1,100 and 1,900 to the same 1. Other examples included a clipped budget (10M-08, claim 813), a partial matrix (10M-04, claim 105) and lost context around driving (1M-17, claim 57).

The guarded version is a post-grading diagnostic. It preserves numeric commas, rejects unbalanced delimiters and excludes echoes using a normalized core beginning at the verb. It changed one reader input relative to the specific version (100K-16-2), with no credit change. Exact complements may reject real paraphrases. Zero positives cannot establish precision, recall or the effect of genuine confirmation.

## Proof boundary

[Lean 4.23.0 definitions and ten theorems](../../../evidence/identity/Premise.lean) · [Axioms](premise-axioms.txt) · [Executable comparison](../../../scripts/ledger-first/premise_verify.py) · [Synthetic tests](../../../scripts/ledger-first/test_premise.py).

Positive grades require admissible report evidence. Admissibility enforces role, identity, distinct turn and wording, agreement on extracted fields and complement, and the guarded echo restriction. Vetoes and matching denials block promotion. Grade two requires two separate witnesses. Python and Lean agreed on per-candidate admissibility, veto and grade for all three inventories, with 7,639, 942 and 942 candidate comparisons respectively. Proofs assume the given flags, keys, normalized text hashes and comparison groups. They cannot establish group completeness, truth of reports or the English parser's interpretation.

## Reader and scoring

The [packet builder](../../../scripts/ledger-first/premise_trial.py) preserves field-based candidate pairs and starts from the previous split text. Select up to two visible premises sharing at least two masked content terms with the question. Rank by weighted overlap and source order, without support status or labels. Pin protected excerpts, allow clipping elsewhere and include short external report excerpts when necessary. Four external excerpts were added initially. Within each importer only the equal-length status marker changes between role-only, one-report and two-report conditions. [Audit](../../../scripts/ledger-first/premise_audit.py) checks the text, prior controls and [selections](selection.csv). Source scoring excludes three ambiguous and two missing mappings. Turn presence alone can overstate evidence.

[Reader](../../../scripts/ledger-first/leads_luna.py) gpt-6-luna, no reasoning, 1,100 output tokens maximum. [Local Gemma mock judge](../temporal-ingest/methods.md), llama.cpp b11669-620d2225c, temperature zero, seed 20261217. All 2,400 question-condition records were scored under both rubrics with no missing grades. Of 381 distinct answer inputs, 283 were cached and 98 new. Of 375 distinct grade inputs, 94 were new. [Reader estimate](usage.json) USD 0.035358125 under a cumulative USD 0.25 cap for this experiment. No paid judge. [All scores](temporal.csv) · [Diagnostic subset](grades.csv) · [Hashes](hashes.csv).

[Paired comparisons](paired-reader.csv) resample entire conversations 10,000 times with seed 20261218 and percentile limits. These intervals omit model variability and multiple-comparison adjustment. The same data informed earlier development. Scores on identical packets reuse the same outputs. An initial condition-count assertion stopped preparation before inference and was corrected to use the actual arm count.

## Replay

Use the [previous environment and private data](../temporal-requests/methods.md), Python 3.12.16 and snowballstemmer 3.2.1. Run from the repository root with absolute paths. Set p to Python, d to scripts/ledger-first, prior to temporal-requests-v1, f to ledger-first-2026-12-17, b to beam-full-2026-12-17, h to beam-m3-2026-12-17 and o to beam-temporal-v1. Use empty working and output directories lab and n. Restore the saved answer and grade caches and meter.sqlite under lab/reader before offline scoring. Grading requires the pinned local server even with cached grades. The private inputs, caches and model files are excluded from Git.

```sh
set -eu
export LEAN_PATH="$lab/build"
mkdir -p "$LEAN_PATH" "$lab/reader" "$n"
sh evidence/identity/check-premise.sh
for version in original specific guarded
do
  case "$version" in
    original) target="$lab" ; arg="" ;;
    *) target="$lab/$version" ; arg="--$version" ;;
  esac
  mkdir -p "$target"
  cp -R "$prior/pool" "$prior/fields" "$prior/split" "$target/"
  "$p" "$d/premise_ingest.py" "$f" "$prior" "$target" $arg
  "$p" "$d/premise_verify.py" "$target"
  "$p" "$d/premise_trial.py" "$f" "$prior" "$target"
done
"$p" "$d/premise_panel.py" join "$lab"
for task in answer coverage grade
do
  "$p" "$d/premise_panel.py" "$task" "$lab/reader" "$b" "$h" "$o"
done
"$p" "$d/premise_audit.py" "$lab" "$prior" "$b" "$o" "$n"
```
