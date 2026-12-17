# AI-generated methods · From reports to effects

Codex · 17 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) at 52a2fa9 · [Baseline and versions](../event-frames/methods.md) at 241a30e · [BEAM data and rights](../beam-full/methods.md) · [Source manifests](../ledger-query/datasets.csv) · [Pinned Lean distribution](../ledger-identity/methods.md)

## Trust boundary

The [Lean executable](../../../evidence/identity/OccurrenceMain.lean) uses [these definitions](../../../evidence/identity/Occurrence.lean). Occurrence describes the focal action. Only report intent with assertion or attempt evidence and no denial yields happened. An explicit denial can establish nonoccurrence. Conflicting cues yield unknown. Success, failure and partial (mixed) require an occurrence and an exclusive outcome signal. Impact is independently changed, unchanged or unknown. No outcome by itself implies an effect.

Every fresh nonempty source at a strictly increasing recording sequence contributes one entry. Earlier or equal sequence numbers are ignored. A host must supply one isolated scope, stable source identities, ordering, authentication and authority. An allowed write requires a changed impact, a nonempty list of complete changes with unique subject-field pairs and a permit matching the full ordered list, source and recording sequence. A missing or mismatched permit withholds the whole list. No gate derives authorization from text. The evidence field is a nonempty host reference. The policy does not authenticate it or prove causation. It assumes the host verifies identifiers, times, scope and any field-specific constraints. A conflict in outcome does not invalidate a separately established change.

The [18 theorems](axioms.txt) include the occurrence criterion, failure with an attempt, impact independence, unknown versus unchanged, exact approval, all-or-none invalidity, retained entries, replay of the same post, earlier reads and no-write preservation. The proof is about one recording clock. It does not prove bitemporal corrections, durable storage, parser correctness or the Python and Go implementations. The [checker](../../../evidence/identity/check-occurrence.sh) uses Lean 4.23.0 and disallows proof dependencies outside the standard three previously admitted axioms. One proof needs no axioms.

[Compiled tests](../../../scripts/ledger-first/test_occurrence.py) include 336 cue combinations and adversarial approvals. In the [synthetic demonstration](../../../scripts/ledger-first/occurrence_history.py) an intentionally permissive host supplies exact permits even for attempted invalid changes. Only five changes survive. The [existing Cypher query](../../../evidence/chainprobe/state.cypher) reads status, frame and chain at eight knowledge cutoffs with effective day fixed at seven. Recording and effective time are equal for writes. Every returned state and quoted source was checked. The [viewer](index.html) embeds a snapshot of [history.csv](history.csv).

## Language and ingestion

[Host rules](../../../scripts/ledger-first/occurrence.py) reuse the previous parser spans, modes, grounded participant keys and lemmas. English lexical patterns flag code, examples, questions, conditions, goals, commands and uncertainty. They inspect the current span and limited preceding context. A report still needs an assertion or attempt signal. The host extracts separate outcome and effect cues. It does not reliably bind cues to the right verb, resolve pronouns or carry a consequence across a clause boundary. Splits and false positives are retained. The earlier 24 controls score link admission only. On [new cases](../../../scripts/ledger-first/occurrence_controls.py), the scorer chooses the first span with known occurrence, or the first span if none qualify. All four expected labels must agree on that span. We did not recombine predictions after seeing the failures.

All 100 conversations went through the compiled policy in 512-span batches. Recording positions increase within each conversation. Each batch is independently checked and retained in a private append-order file. No change proposals or permits enter BEAM. Each output ordinal and zero-write condition was checked. The [audit](../../../scripts/ledger-first/occurrence_audit.py) rechecks the counts against the log. We drew eight lowest digests of conversation and span key in each of five non-unknown outcome and impact categories. The [AI review](review.csv) records whether each isolated quote supports the assigned label. It is exploratory. No gold causal annotations were supplied.

## Comparisons

[Two fresh graph projections](stores.csv) per conversation used NornicDB e50767a95f96db85a4536309974d0d62d243c6d6 and the [existing ingest checks](../../../scripts/ledger-first/chain_ingest.py). Intent filtering retains candidate report keys, including 1,028 recovered explicit attempts with valid keys after a mode override. This arm combines rejection and recovery. Occurrence then restricts 102,774 keys to 62,249. Recorded flags live in Hug-Mun. The database stores source observations and the eligible mention links. Exclusion from an expansion track does not remove a direct hit or an independent route from the earlier split graph.

[Selection](../../../scripts/ledger-first/occurrence_read.py) reuses 96 frozen search positions, one cross-report hop and the split-aware union. Direct positions stay first. Among neighbors prioritize word overlap, then optionally known outcome, then optionally known impact, then the earlier number or change cue and source position. Use complete quotes and 16,000 characters. No tags are sent to the reader. The [400 prior packets](../event-frames/coverage.csv) matched by hash and every recorded coverage field. Eligibility follows [the earlier study](../event-frames/methods.md). Of 200 ordering questions, 191 were eligible. Of 200 updates, 164 supported the numeric check. A hit means a clause from a cited report. It need not answer the question.

Primary analysis excludes conversations 1 and 2 from each split. The primary difference was −0.04 percentage points, with a 95% paired interval of −0.14 to 0. The corresponding all-case interval was −0.13 to 0. The lost group was in 1M-09, index 4, source position e313.139. The [summary](summary.json) reports packet changes versus baseline and versus the preceding step separately. Intervals resample conversations within split 10,000 times with seed 20261217. They describe reused data.

On 32 previously studied questions, [paired checks](../../../scripts/ledger-first/frame_results.py) matched the exact prior event packets and results. Both arms additionally obeyed [individual hybrid token limits](../ledger-clauses/mock.csv). [Local prompts and decoding](../ledger-chain/methods.md) used Qwen4 35B A3B and Gemma 4 26B A4B, temperature zero, seed 20261217, thinking off. Both filenames and builds were checked, local Gemma weights rehashed and remote Qwen weights not rehashed. Caches could be warm. Both roles reused 47 identical requests and ran 17 fresh. No invalid grades or truncations. No paid calls.

The paired local difference was −1.56 percentage points with interval −3.12 to 0. [Actual reader evidence](reader-coverage.csv) had identical cited counts and numeric visibility in each pair. For 100K-02 index 11 the new arm omitted two code fragments. Its reader request, answer and judge request hashes matched the earlier [provisional split](../provisional/mock.csv). Both the old and new answers still mentioned the reference number. The earlier [hybrid](../ledger-chain/README.md) was 15.5/32 with different search and rendering. This is a local whole-answer mock, not an official BEAM evaluation.

## Reproduction

Use the [prior pinned environments and inputs](../event-frames/methods.md). Put the evaluation Python 3.12 first on PATH. Set Q to a fresh private workspace, F to the release replay, B to BEAM, C to the chain run, I to the alias run, V to the provisional run and A to the event-frame run. Set P and E to the evaluation and spaCy interpreters, N to the NornicDB clone and the prior local reader and judge variables. Run Bash from Hug-Mun. Keep text and model logs private.

```bash
set -eu
umask 077
Q=$(mktemp -d)
R=$Q/report
D=$PWD/scripts/ledger-first
G=$PWD/evidence/chainprobe
export PATH="$(dirname "$P"):$PATH" LEAN_PATH=$Q/build GOWORK=off GOMAXPROCS=2
mkdir "$LEAN_PATH" "$Q/source" "$R"
for check in provisional frames occurrence; do sh "evidence/identity/check-$check.sh"; done
cp "$LEAN_PATH/occurrence-axioms.txt" "$R/axioms.txt"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 export CC=/usr/bin/clang CXX=/usr/bin/clang++
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$G"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/chain" "$G/main.go" "$G/timeline.go")
"$P" -m unittest discover -s "$D"
"$P" "$D/occurrence_history.py" "$Q" "$R"
"$E" "$D/occurrence_controls.py" parse "$Q/controls.json"
"$P" "$D/occurrence_controls.py" run "$Q/controls.json" "$R"
"$P" "$D/occurrence.py" "$F" "$A" "$Q"
"$P" "$D/occurrence_audit.py" inspect "$F" "$Q" "$R"
"$P" "$D/occurrence_read.py" prepare "$Q" "$C" "$I" "$V" "$A" "$F"
"$P" "$D/occurrence_audit.py" score "$F" "$B" "$C" "$I" "$V" "$A" "$Q" "$R"
for role in reader judge; do
 "$P" "$D/occurrence_read.py" "$role" "$Q" "$C" "$I" "$V" "$A" "$B"
done
"$P" "$D/occurrence_read.py" results "$Q" "$C" "$I" "$V" "$A" "$R"
```

The initial prior-proof check used an older system Python without strict zip. The rerun used Python 3.12. Early drafts failed Lean compilation and the checker initially rejected an axiom-free proof. The final check recognizes that explicit output and still rejects any unapproved dependency. The prior event study's score files and this study's controls and synthetic history reproduced byte for byte after the shared harness change.
