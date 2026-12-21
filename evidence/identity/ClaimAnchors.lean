import ActionWindows

namespace ClaimAnchors

-- A world is a feasible history supplied by the evidence model. The peer
-- list is evaluated for the report's own place and minute in THAT history.
structure View where
  actor : Nat
  tick : Nat
  peers : List Nat

def required (ws : List View) (a : Nat) : Prop :=
  ws ≠ [] ∧ ∀ w ∈ ws, a ∈ w.peers

def attributed (ws : List View) : Option Nat :=
  ActionWindows.consensus (ws.map View.actor)

def minute (ws : List View) : Option Nat :=
  ActionWindows.consensus (ws.map View.tick)

theorem emptyIsConflict (a : Nat) : ¬ required [] a := by
  simp [required]

theorem conditionalPresence {ws : List View} {w : View} {a : Nat}
    (all : required ws a) (included : w ∈ ws) : a ∈ w.peers :=
  all.2 w included

theorem refine {ws vs : List View} {a : Nat}
    (all : required ws a) (someLeft : vs ≠ []) (sub : ∀ v ∈ vs, v ∈ ws) :
    required vs a :=
  ⟨someLeft, fun v hv => all.2 v (sub v hv)⟩

theorem independentClock {ws : List View} {x y : View} {t : Nat}
    (hx : x ∈ ws) (hy : y ∈ ws) (different : x.actor ≠ y.actor)
    (agreement : minute ws = some t) :
    attributed ws = none ∧ x.tick = t ∧ y.tick = t := by
  exact ⟨ActionWindows.noGuess _ x.actor y.actor (List.mem_map_of_mem hx)
    (List.mem_map_of_mem hy) different,
    ActionWindows.allAgree _ t agreement _ (List.mem_map_of_mem hx),
    ActionWindows.allAgree _ t agreement _ (List.mem_map_of_mem hy)⟩

-- Even two named participants and a fixed minute do not license attribution.
theorem counterexample :
    let ws : List View := [⟨1, 10, [1,2]⟩, ⟨2, 10, [1,2]⟩]
    required ws 1 ∧ required ws 2 ∧ minute ws = some 10 ∧ attributed ws = none := by
  simp [required, minute, attributed, ActionWindows.consensus]

-- Changing the set of histories may invalidate even a prior common fact.
theorem correction :
    let old : List View := [⟨1,10,[1,2]⟩]
    required old 2 ∧ ¬ required (⟨1,10,[1]⟩ :: old) 2 := by
  simp [required]

end ClaimAnchors
