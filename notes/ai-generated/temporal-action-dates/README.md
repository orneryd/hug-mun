# AI-generated analysis · Which action owns the date?

Codex · 19 December 2026 · Exploratory · Independent review pending

**One question needs a different action. One needs clarification.** We tested a routing rule on two examples we had already seen. Every search order reproduced the same two outcomes. We have no evidence of improved answer accuracy.

| Related record | Requested information | Choice |
|---|---|---|
| Test day | Start of preparation | Keep the test date separate. Seek evidence of studying. |
| First session | Original plan compared with a reschedule | Ask whether the user means when the booking was made or when the session was meant to happen. |

[Observed decisions](results/routing.csv) · [Counts](results/summary.csv) · [Protocol](protocol.md) 20f23e9

Five of 400 endpoints per order had related noun phrases. Two lacked the corresponding nomination and one was already selected. The other two produced the outcomes above. The rule generated a clarification flag. No human answered it. The replacement still lacks a confirmed connection and a year.

## What ran

The [classifier](../../../scripts/ledger-first/action_date.py) reads question fragments and [frozen contextual matches](../temporal-nominals/results/frozen.csv). It detects preparation, attendance and related actions separately from the scheduled activity. An original decision contrasted with a replacement referring to “it” can trigger a clarification. Pronoun agreement remains unverified. Limited English patterns can miss paraphrases or pick up an unrelated verb. This diagnostic has no write path into final answers.

The [five Lean proofs](../../../evidence/identity/ActionDate.lean) require a unique nomination, preserve accepted answers, separate related actions and restrict each routing choice given the flags. [Axiom report](action-date.txt) · [Tests](../../../scripts/ledger-first/test_action_date.py). Python and Lean agreed on 1,152 generated combinations and 1,200 endpoint decisions. No proof of parsing or real-world identity follows.

## Controls and replay

Reused the [413f795 inputs, budgets, citations, software and licenses](../temporal-nominals/methods.md), checked 19 December 2026. No additional text, inference or payments. Prior experiments used 29 local tokens within 129, 2,628 appearances per order and a 16,000-character selector cap. The [runner](../../../scripts/ledger-first/replay-action-date.sh) checks frozen hashes, repeats the routing and independently rescores unchanged choices. Results matched the 18 earlier files.

Both [original and corrected-v1](../temporal-nominals/results/calendar.csv) kept zero issued intervals across 200 questions, 121 strict labels and [153 expanded labels](../temporal-nominals/results/sensitivity.csv). Prior-order endpoint matches stayed at 18 of 20, with two wrong sources. [Twenty fictional reports](../temporal-nominals/results/police.csv) supplied no phrase candidates. Rescoring [18 origins](../temporal-nominals/results/dispatch.csv) gave 8 correct at receipt, 10 withheld (9 ambiguous, 1 unknown), then 13 correct, 5 withheld (3 ambiguous, 1 unknown, 1 mismatch). No wrong answers or answer-level conflicts. No fresh report extraction in this follow-up.

```bash
bash scripts/ledger-first/replay-action-date.sh "$(mktemp -d)/study"
```

We passed the full nominal replay directory as the optional second argument. A useful prospective test would withhold fresh paired stories in which the booking, scheduled visit, preparation and actual visit each have distinct dates. Vary the question alone and check whether the selected evidence changes with it.
