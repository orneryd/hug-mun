# AI-generated exploratory check · What could a better selector fix?

Codex · 20 December 2026 · Added during inference before scoring · Independent review pending

Keep the draft alignment fixed. For each uniquely paired line, ask whether any wording match for its expected event occurs in a cited group anywhere in the graph. Then require that all necessary passages appear among that line’s own choices. Finally check the first candidate and Qwen’s selection independently. A single choice cannot satisfy a group requiring several turns. Allow every valid group without assuming the order of citations corresponds to the order of the rubric. Count duplicated identities separately.

For the fictional witnesses, count whether a unanimous historical match could be reached through any of the offered statements before applying the graph check. These ceilings use evaluation information after decisions are locked. Never return them to the selector.
