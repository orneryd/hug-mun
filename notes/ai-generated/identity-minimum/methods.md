# AI-generated methods · Minimum identity evidence

Codex · 17 December 2026 · Exploratory · Independent review pending

[Primary protocol](protocol.md) at 13b30e6 · [Post hoc relative identity plan](relative-plan.md) at 236f245 · [Prior admission model](../ledger-identity/methods.md) at 4e5f13e · [Data, licenses and split history](../beam-full/methods.md)

## Formal claim and limits

The [executable rule](../../../evidence/identity/Minimum.lean) works on one host-supplied observation at a time. The host authenticates the scope, owner, kind, evidence reference, effective day, inventory snapshot, completeness statement and facts attached to this exact mention. It must use stable, non-recycled registry IDs within scope, with snapshots as known at the relevant knowledge cutoff. Authority, source integrity and completeness are assumptions. Never pass the [local harness envelope](../../../evidence/identity/Resolve.lean) through from model output. A serial-looking substring in prose has no authority here.

1. Filter to the same owner, scope and kind at the effective day. Lifetimes have inclusive starts and exclusive ends. Require well-formed context, unique nonempty active IDs and consistent supplied facts. Missing inventory attributes leave an alternative possible. An explicit mismatch eliminates it.
2. The special field `id` means a binding independently checked by the host. An incomplete inventory without this binding gets an additional outside possibility. A binding must still match a current registry entry. Missing matches, inconsistent claims and unresolved alternatives all withhold the name. A trusted exhaustive constraint from another source could justify completeness. This study does not prove that every system must use a registry key.
3. Resolve the full set before searching its subsets. Among subsets yielding the same ID, compute the smallest cardinality. Contradictory evidence cannot be silently dropped to obtain a match. Computational cost is exponential. The diagnostic JSON entry point limits exhaustive queries to ten facts. The mathematical results apply to finite lists without that cap.
4. For independent mentions, require identical resolved IDs and the [existing admission checks](../../../evidence/identity/Admission.lean). The [new write function](../../../evidence/identity/Minimum.lean) also requires the observation day to match the effective start. It exercises one commit against a fixed prior log. The prior batch publication policy remains separate.
5. For dependent mentions, trusted joint possibilities can establish agreement without a name. The read-only function `together` accepts symbolic pairs. It requires a nonempty collection whose members all agree on equality or all agree on difference. A mixed or empty collection gives no decision. No label from this path is sent to the writer.

[21 new theorem checks](axioms.txt) cover the exact naming criterion, truth conditional on inclusion, the outside possibility, distinct alternatives, independent agreement, exhaustive subset enumeration, minimum existence and optimality, eligibility, a checked key, duplicate and order invariance, verified joins, write preconditions, replay, and relative agreement. The [checker](../../../evidence/identity/check-minimum.sh) rebuilds the 16 earlier proofs, checks warnings as errors and checks declared dependencies against propext, Classical.choice and Quot.sound. The model makes no guarantee about parsing, authentication, real-world truth, compiled runtime behavior, the Python adapter, storage or transactions.

## Experiments

- [Finite census](../../../scripts/ledger-first/minimum_matrix.py). Eight objects span red or blue, road or mountain, small or large. Cross 255 nonempty inventories with each included target and every subset of three fields. Repeat for a declared complete inventory, an open inventory with the same visible entries and an open inventory with an additional checked key. The key is one additional fact. For each complete case the independent Python calculation finds the smallest selection whose excluded rivals cover all other objects. For open cases the comparison uses the specified outside possibility and known key. No cases excluded. Exhaustive counts over this finite design have no sampling intervals. The local long-form CSV SHA-256 is 4f80d9ecfc78e666a83acfd4b61d1e2b3dc32382e1295d52d28334806d146bcf.
- [Counterexamples and database](../../../scripts/ledger-first/minimum_controls.py). Twenty-five single-reference controls include two false host attestations. For independent references enumerate all 49 ordered pairs of nonempty subsets of three IDs. Count every possible assignment within each pair. These are 144 constructed worlds, with no assumed real-world frequencies. The extension checks all 511 nonempty subsets of nine joint assignments and an empty-input guard. The database test projects each resulting trusted log into a fresh [pinned NornicDB store](../ledger-chain/methods.md). Read day 5 as known through days 5 and 6 and check both unrelated bikes. The initial report is broken on day 1. The repair took effect on day 4 and arrived on day 6.
- [Transfer audit](../../../scripts/ledger-first/minimum_transfer.py). Recompute the 100 original source and [proposal fingerprints](../ledger-identity/stores.csv) first. For the earlier group-level deferrals, 2,494 followed conflicting qualifiers alone, 768 risk terms alone and 4,100 both. These flags can come from elsewhere in the group. Pair-level qualifier counts are a separate partition. Give every pair an affirmative vote and remove the earlier ambiguity veto in a counterfactual stress test. Supply no trusted attributes, bindings or roster. The zero confirmations test the boundary, not real identity accuracy. No new reader, judge, paid call or hidden reference labels.
- [Regression suite](../../../scripts/ledger-first/test_minimum.py). Includes attribute reordering, duplicate and inconsistent evidence, tag reuse, different scopes and the single-intersection trap. [Interactive example](index.html) uses 32 recorded Lean results from all combinations of the two attributes, a key, completeness and a fourth matching bike. Prompts are illustrative.

## Reproduction

Run Bash in Hug-Mun. Use Lean 4.23.0 and the [prior Python and Go environments](../ledger-identity/methods.md). The same Darwin arm64 Lean archive digest was checked again on 17 December 2026. N is the NornicDB clone, P the absolute Python 3.12 evaluation executable and F the private [release replay](../ledger-query/reproduce.md). Only the final transfer audit requires F. Enable Python assertions. Use system clang ahead of the Lean tools for Go.

```bash
set -euo pipefail
umask 077
Q=$(mktemp -d)
D=$PWD/scripts/ledger-first
A=$PWD/evidence/chainprobe
R=$Q/report
mkdir "$Q/build" "$Q/source" "$R"
export LEAN_PATH="$Q/build" GOWORK=off GOMAXPROCS=2
sh evidence/identity/check-minimum.sh
"$P" -m unittest discover -s "$D"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$A"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/chain" "$A/main.go" "$A/timeline.go")
"$P" "$D/minimum_matrix.py" "$Q" "$R"
"$P" "$D/minimum_controls.py" "$Q/chain" "$R"
"$P" "$D/minimum_transfer.py" "$F" "$R"
```

The repeated run matched the original matrix, size summary, controls, independent-pair counts, readbacks, transfer audit and long-form cases byte for byte. The post hoc relation table was added after the primary run. No historical study or manuscript was edited.
