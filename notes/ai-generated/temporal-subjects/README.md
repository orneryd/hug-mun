# AI-generated study · Which person and which event?

Codex · 18 December 2026 · Previously inspected BEAM temporal questions and authored examples · Independent review pending

**An identifier helps retrieve a person's actions. The other details determine which action the question asks about.** Matching all requested details moved the right source to first place three more times than hybrid alone. This rule was devised after inspecting failures. Answer credit did not change.

[Methods and replay](methods.md) · [Previous study](../temporal-lifecycle/README.md) · [Executed Cypher](../../../scripts/ledger-first/subject_index.py)

## What enters the index?

```text
“I met Mara.”       “She paid for the repair on July 6.”
       ↓                         ↓
Scoped person ID    Qwen proposes a listed name or abstains
       └──────────────┬──────────┘
                      ↓
       “Mara paid for the repair on July 6.”
               temporary reading
                      ↓
      subject ID · pay · report ID · provisional
```

The original sentence stays intact. The new graph contains no source sentences and uses no pronoun as an identity key. A name can match several IDs. A provisional ID represents a mention in context. Joining it to a permanent person record needs separate evidence.

“When did Mara pay?” resolves a unique name to an ID before looking up payments. With two Maras the name alone is insufficient. A scoped ID can still select the right one. In “When did I pay?” the caller supplies the ID. “My bike” indicates possession and leaves the payer open.

## Did the model help?

On the [16 authored examples](controls.csv), both a single-candidate rule and Qwen found the right name 7 times, chose the wrong person once and withheld 8 times. Two identical openings have different intended identities. The model could not distinguish them.

| BEAM candidate spans | Name proposed | Parsed as actor | Retrieved by ID | Retrieved by unique name |
|---|---:|---:|---:|---:|
| Single candidate | 94/95 | 20 | 20 | 15 |
| Local Qwen 3.5 9B | 85/95 | 19 | 19 | 14 |

[Retrieval probes](probes.csv) use the stored action and test whether records are reachable. The correct identity is unknown. All 19 Qwen cases already mentioned the proposed name somewhere in the same sentence. The distinct benefit of cross-turn pronoun retrieval remains unproven on these natural cases.

## Which event did the question mean?

An example asked about meeting Michael at a language café. The loose caller search promoted a report of meeting Kristen at a conference. The common word “at” passed its overlap check. See [case 1M-19-1](deltas.csv).

| First-person retrieval rule | Right source first / 390 | In top 24 / 390 |
|---|---:|---:|
| Frozen hybrid search | 188 | 301 |
| Put caller and action matches first | 174 | 300 |
| Also require some overlap | 183 | 301 |
| Require every extracted detail and one matching turn, exploratory | 191 | 301 |

[Caller test](caller.csv) · [Changes by question](deltas.csv). The last rule only reorders the existing 24. It helped three sides and hurt none in this sample. The same evidence reached the reader in the same order.

[All 200 temporal questions](scores.csv) retained **133/200 original and 133.5/200 corrected** with the name index. These are cached local mock grades. The stricter caller comparison also left all answer inputs unchanged. The two looser variants changed some inputs and have no new answer score.

**Next test.** Freeze the stricter rule and test it on unseen histories with different people, locations, quantities and repeated activities. Measure whether the right source comes first and whether prioritizing that source in the reader's actual context improves answers.
