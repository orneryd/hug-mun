import Std

/- Inputs are source-anchored predicate pairs available under the same read.
   Keys, channel ranks and term overlap are supplied by the caller. -/
namespace EventFrontier

abbrev Label := Option Nat

structure Event where
  action : Nat
  actor : Label
  object : Label

def matchKnown (x y : Label) : Prop := x ≠ none ∧ x = y
def compatible (x y : Label) : Prop := x = none ∨ y = none ∨ x = y

structure Witness where
  query : Event
  report : Event
  target : Nat
  shared : Nat

def signal (w : Witness) : Prop :=
  w.query.action = w.report.action ∧
  compatible w.query.actor w.report.actor ∧
  compatible w.query.object w.report.object ∧
  (matchKnown w.query.actor w.report.actor ∨
   matchKnown w.query.object w.report.object ∨ 0 < w.shared)

def channel (allowed : Nat → Prop) (pairs : List Witness) (k : Nat) : Prop :=
  allowed k ∧ ∃ w ∈ pairs, w.target = k ∧ signal w

theorem noMissingCredit (a : Label) : ¬ matchKnown none a ∧ ¬ matchKnown a none := by
  simp [matchKnown]

theorem openActor (p a b : Nat) (r : Label) :
    signal ⟨⟨p, none, some a⟩, ⟨p, r, some a⟩, b, 0⟩ := by
  simp [signal, compatible, matchKnown]

theorem actionRequired (w : Witness) (different : w.query.action ≠ w.report.action) :
    ¬ signal w := fun h => different h.1

theorem actorConflict (w : Witness) (x y : Nat)
    (qx : w.query.actor = some x) (ry : w.report.actor = some y) (d : x ≠ y) :
    ¬ signal w := by
  intro h
  have a := h.2.1
  simp [compatible, qx, ry, d] at a

theorem objectConflict (w : Witness) (x y : Nat)
    (qx : w.query.object = some x) (ry : w.report.object = some y) (d : x ≠ y) :
    ¬ signal w := by
  intro h
  have a := h.2.2.1
  simp [compatible, qx, ry, d] at a

theorem verbAloneFails (w : Witness) (noTerms : w.shared = 0)
    (a : ¬ matchKnown w.query.actor w.report.actor)
    (b : ¬ matchKnown w.query.object w.report.object) :
    ¬ signal w := by
  simp [signal, noTerms, a, b]

def front (ranked : List Nat) := ranked.take 4
def route (lex ranked : List Nat) := front ranked ++ lex.filter (· ∉ front ranked)

theorem bounded (ranked : List Nat) : (front ranked).length ≤ 4 := by
  simp only [front, List.length_take]
  omega

theorem fromRank (k : Nat) (ranked : List Nat) (h : k ∈ front ranked) :
    k ∈ ranked := List.mem_of_mem_take h

theorem lexicalSurvives (lex ranked : List Nat) (k : Nat) (h : k ∈ lex) :
    k ∈ route lex ranked := by
  by_cases frontHit : k ∈ front ranked <;> simp [route, frontHit, h]

theorem newNeedsWitness (lex ranked : List Nat) (allowed : Nat → Prop)
    (pairs : List Witness)
    (unionOnly : ∀ j ∈ ranked, j ∈ lex ∨ channel allowed pairs j)
    (k : Nat) (selected : k ∈ route lex ranked) (newKey : k ∉ lex) :
    k ∈ front ranked ∧ allowed k ∧ ∃ w ∈ pairs, w.target = k ∧ signal w := by
  have h : k ∈ front ranked := by simpa [route, newKey] using selected
  exact ⟨h, (unionOnly k (fromRank k ranked h)).resolve_left newKey⟩

theorem scopePreserved (lex ranked : List Nat) (allowed : Nat → Prop)
    (pairs : List Witness)
    (old : ∀ j ∈ lex, allowed j)
    (unionOnly : ∀ j ∈ ranked, j ∈ lex ∨ channel allowed pairs j)
    (k : Nat) (selected : k ∈ route lex ranked) : allowed k := by
  by_cases h : k ∈ lex
  · exact old k h
  · exact (newNeedsWitness lex ranked allowed pairs unionOnly k selected h).2.1

/- A source address includes its scope and its position in the original text.
   Each unit status is supplied by the parser adapter. -/
structure Exchange where
  parent : Nat
  reply : Nat
  units : List Bool

def complete (x : Exchange) : Prop := x.units ≠ [] ∧ ∀ u ∈ x.units, u = true

def project (x : Exchange) : Nat × Nat × Prop :=
  (x.parent, x.reply, complete x)

theorem sourceRetention (x : Exchange) :
    (project x).1 = x.parent ∧ (project x).2.1 = x.reply := ⟨rfl, rfl⟩

theorem singleGap (x : Exchange) (h : false ∈ x.units) : ¬ (project x).2.2 := by
  intro ok
  have bad : false = true := ok.2 false h
  contradiction

theorem noVacuousReading (a b : Nat) : ¬ complete ⟨a,b,[]⟩ := by
  simp [complete]

theorem incompleteSuffix (a b : Nat) (xs ys : List Bool) (h : false ∈ xs) :
    ¬ complete ⟨a,b,xs ++ ys⟩ := by
  apply singleGap
  simp [h]

def mayAsk (checked needed unbound supported : Bool) :=
  checked && needed && unbound && supported

theorem askOnlyAfterReview (a b c d : Bool) (h : mayAsk a b c d = true) :
    a = true ∧ b = true ∧ c = true ∧ d = true := by
  simp [mayAsk] at h
  exact ⟨h.1.1.1, h.1.1.2, h.1.2, h.2⟩

/- Two interpretations of the same observation disagree on the requested
   value. No deterministic reader of that observation is right in both. -/
theorem underdetermined (observe : α → β) (answer : α → γ) (u v : α)
    (same : observe u = observe v) (different : answer u ≠ answer v)
    (read : β → γ) :
    ¬ (read (observe u) = answer u ∧ read (observe v) = answer v) := by
  rintro ⟨a,b⟩
  exact different (a.symm.trans ((congrArg read same).trans b))

theorem rankCannotDisambiguate (observe : α → β) (u v : α)
    (same : observe u = observe v) (rank : β → List Nat) :
    rank (observe u) = rank (observe v) := congrArg rank same

end EventFrontier
