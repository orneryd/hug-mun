import Std

/- A vote changes priority only. Each event and its lexical labels are supplied
   by the host. There is no claim about completeness or correctness of a parse. -/
namespace GrammarVote

structure Event where
  action : Nat
  subject : Option Nat
  object : Option Nat

def hit (x y : Option Nat) : Nat := if x ≠ none ∧ x = y then 3 else 0

def score (x y : Event) : Nat :=
  if x.action = y.action then 2 + hit x.subject y.subject + hit x.object y.object else 0

def best (q : Event) (ds : List Event) := (ds.map (score q)).foldr max 0
def vote (qs ds : List Event) := (qs.map (fun q => best q ds)).foldr max 0

theorem unknownNoPoints (x : Option Nat) : hit none x = 0 := by simp [hit]

theorem otherAction (x y : Event) (h : x.action ≠ y.action) : score x y = 0 := by
  simp [score, h]

theorem perfectPair (x y : Event) : score x y = 8 ↔
    x.action = y.action ∧ x.subject ≠ none ∧ x.subject = y.subject ∧
    x.object ≠ none ∧ x.object = y.object := by
  unfold score hit
  split <;> try split <;> split
  all_goals grind

theorem rolesReversed (p a b : Nat) (h : a ≠ b) :
    score ⟨p, some a, some b⟩ ⟨p, some b, some a⟩ = 2 := by
  simp [score, hit, h, Ne.symm h]

theorem failedReport (qs : List Event) : vote qs [] = 0 := by
  induction qs with
  | nil => rfl
  | cons q qs ih =>
    change max (best q []) (vote qs []) = 0
    rw [ih]
    rfl

theorem failedQuestion (ds : List Event) : vote [] ds = 0 := by rfl

theorem maximumWitness (f : α → Nat) (xs : List α) (n : Nat)
    (pos : 0 < n) (h : (xs.map f).foldr max 0 = n) :
    ∃ x ∈ xs, f x = n := by
  induction xs with
  | nil => simp at h; omega
  | cons x xs ih =>
    simp only [List.map_cons, List.foldr_cons] at h
    by_cases eq : f x = n
    · exact ⟨x,by simp,eq⟩
    · obtain ⟨y,mem,hy⟩ := ih (by omega)
      exact ⟨y,List.mem_cons_of_mem _ mem,hy⟩

theorem singleWitness (qs ds : List Event) (n : Nat)
    (pos : 0 < n) (h : vote qs ds = n) :
    ∃ q ∈ qs, ∃ d ∈ ds, score q d = n := by
  obtain ⟨q,hq,hb⟩ := maximumWitness (fun q => best q ds) qs n pos h
  exact ⟨q,hq,maximumWitness (score q) ds n pos hb⟩

theorem noSplice (qs ds : List Event) (h : vote qs ds = 8) :
    ∃ q ∈ qs, ∃ d ∈ ds, q.action = d.action ∧ q.subject ≠ none ∧ q.subject = d.subject ∧
      q.object ≠ none ∧ q.object = d.object := by
  obtain ⟨q,hq,d,hd,hs⟩ := singleWitness qs ds 8 (by decide) h
  exact ⟨q,hq,d,hd,(perfectPair q d).mp hs⟩

end GrammarVote
