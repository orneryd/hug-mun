# AI-generated methods · Identity proposals and trusted changes

Codex · 17 December 2026 · Research implementation · Independent review pending

[Protocol](protocol.md) at e4d559b · [Prior chain](../ledger-chain/methods.md) at cd3eb27 · [BEAM sources, versions and rights](../beam-full/methods.md) · [Frozen release inputs](../ledger-query/datasets.csv)

## Trust boundary

[Admission.lean](../../../evidence/identity/Admission.lean) defines the policy. [Main.lean](../../../evidence/identity/Main.lean) runs those definitions. The JSON interface is a trusted local harness. Never accept the envelope directly from a model. The [host](../../../scripts/ledger-first/identity.py) constructs references, selects the owner, supplies independent bindings and retains the history. The only permitted model contribution is one of three votes, same, different or unknown. The shared speaker token in a conversation is a heuristic. Only an independently supplied binding can qualify as verified. BEAM receives no such binding.

| Layer | Check |
|---|---|
| Candidate | Both references must have the same nonempty scope, owner and kind, distinct nonempty sources, an affirmative vote and no flagged ambiguity. Different nonempty bindings block the link. |
| Verification | Both bindings must be identical and nonempty. The application is responsible for authenticating that mapping. |
| History | Require the exact proposed change in the approved list and match its source, scope, owner and subject to the verified reference. Require a new ID, named field, nonempty value and recording time at or after the effective start. |
| Correction | Compare against the most recently admitted claim for the same slot. First claims have no predecessor. Revisions must name the current claim and advance recording time. |
| Publication | Compute the ordinary fold and one hypothetical retry. If their results differ, return the original history and a hold flag. Otherwise publish the first result. Individual invalid claims can be filtered from a stable batch. |

The hold rule was added after a failing reverse-order test. On the raw fold, submit the correction before its predecessor, then repeat from the returned history. Counts are 1 then 2. The [fixed regression](../../../scripts/ledger-first/test_identity.py) and [history adapter](../../../scripts/ledger-first/identity_history.py) cover both held and corrected input order. A caller must retain held input for review. Ordering still matters. Convergence under permutations, truth of references, transactional persistence and concurrency are outside the proof. The dry run favors clarity over speed.

[Check.lean](../../../evidence/identity/Check.lean) prints [proof dependencies](axioms.txt). The checker accepts only propext, Classical.choice and Quot.sound. The [toolchain](../../../evidence/identity/lean-toolchain) matches the [archived version](../../../archive/nornicdb/docs/research/formal/lean-toolchain). The local [Lean 4.23.0 distribution](https://github.com/leanprover/lean4/releases/tag/v4.23.0) was Darwin arm64, commit 50aaf682e9b74ab92880292a25c68baa1cc81c87. The tar.zst SHA-256 matched e5acf2c3a665203e1ffaaf445f0c00ac1d3edff51402a8cc08d3d0d62175fe82 on 17 December 2026. No additional theorem libraries.

## Experiments

1. The [bike fixture](../../../evidence/chainprobe/bike.jsonl) stands in for separately approved claims. A fresh store per owner and scope receives the returned log in chronological import order. Compare four [as-of reads](../../../evidence/chainprobe/state.cypher) against the prior results. Rebuild from original evidence with the approval for the correction omitted and repeat. This models withdrawal by replay from scratch.
2. The [synthetic pairs](../../../evidence/identity/pairs.csv) have invented text, manually marked mentions and intended labels. [Local Qwen](../../../scripts/ledger-first/identity_trial.py) saw only the two statements and marked phrases, once per pair. The host used those spans as candidate targets. A vote can block a proposal, with no ability to create a missing anchor. The [same Qwen4 35B A3B GSQ RCO Q2_K_XL](../ledger-chain/methods.md) on Radeon served 24 requests, possibly warm, llama.cpp b13145-efa8709c5. File name and build checked, remote weights not rehashed. Temperature zero, seed 20261217, thinking off, 12 output tokens with a three-label grammar. All stopped normally. No retries, Gemma grading or paid calls. Votes are recorded so the policy can be retested without inference.
3. Use the [previous spaCy records](../ledger-first/methods.md) and an isolated second pass through [the same embedded driver](../../../evidence/chainprobe/main.go) at NornicDB e50767a95. Select affirmative report spans containing a single eligible first-person possessive actor or target. Match the final word with a small fixed synonym list. Withhold groups with conflicting qualifiers or selected risk terms. The batch examines the full conversation, so later conflicts can suppress earlier candidate links. These are retrospective suggestions. They are unsuitable for historical knowledge queries. Connect consecutive accepted pairs as NEXT_MENTION in the second graph. Keep literal and tentative tracks separate. A link never asserts a verified change. The experiment changes both actor eligibility and normalization, so their effects cannot be separated.
4. The [audit](../../../scripts/ledger-first/identity_audit.py) combines the two sets of cross-report neighbors before the original priority sort, with identical direct hits, overlap exclusions, one-hop limit, rendering and 16,000-character budget. Compare the literal control to the original hash on every item. Reference labels enter only the audit. [Original eligibility and number checks](../ledger-chain/methods.md) apply. The primary subset excludes the earlier eight reader conversations, leaving 92 conversations and 368 questions. Nine ordering mappings were invalid. Primary numeric coverage was 133/151 in both conditions. The [paired interval](../../../scripts/ledger-first/summary_ledger.py) uses 10,000 conversation resamples within split, seed 20261217. The two ordering gains were 500K-10 and 500K-18 at zero-based index 4. Message presence cannot certify identity or answer quality.

## Reproduce

Use Bash in Hug-Mun. Set N, F, B, P as in the [prior run](../ledger-chain/methods.md), and C to that run's private chain directory containing stores. These caches contain restricted input and are excluded from Git. Use Python with assertions enabled. Keep the system C compiler ahead of Lean's bundled clang for Go. The first Go test failed to find stddef.h with bundled clang. The system compiler passed.

```bash
set -euo pipefail
umask 077
Q=$(mktemp -d)
D=$PWD/scripts/ledger-first
A=$PWD/evidence/chainprobe
R=$Q/notes/ledger-identity
mkdir -p "$Q/source" "$Q/proofs" "$R"
ln -s "$PWD/notes/ai-generated/ledger-chain" "$Q/notes/ledger-chain"
export GOWORK=off GOMAXPROCS=2 LEAN_PATH="$Q/proofs"
git -C "$N" archive e50767a95f96db85a4536309974d0d62d243c6d6 \
  go.mod go.sum pkg internal apoc plugins third_party | tar -xf - -C "$Q/source"
(cd "$Q/source"
 go test -tags noui,nolocalllm -mod=readonly -count=1 -cover "$A"/*.go
 go build -tags noui,nolocalllm -mod=readonly -o "$Q/chain" "$A/main.go" "$A/timeline.go")
sh evidence/identity/check.sh
"$P" -m unittest discover -s "$D"
"$P" "$D/identity_history.py" "$Q/chain" "$R"
"$P" "$D/identity.py" "$F" "$Q"
"$P" "$D/identity_audit.py" "$F" "$B" "$C" "$Q" "$R"
```

For fresh votes use the authenticated local loopback reader variables from [the prior trial](../ledger-clauses/methods.md) and run `"$P" "$D/identity_trial.py" "$Q" "$R"`. The unit tests replay the recorded votes without a server. The final importer reproduced all 100 policy records, graph manifests and returned path files byte for byte, as well as the three audit tables. The same control was never used as a source of identity labels.
