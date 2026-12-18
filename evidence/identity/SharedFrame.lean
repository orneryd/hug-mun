import SubjectLookup
open Lean
namespace SharedFrame

structure Reading where
  scope : String
  subject : String
  verb : String
  status : String
  items : List String
  others : List String
  places : List String
  dates : List String
  numbers : List String
  complete : Bool
  turn : Nat
  deriving FromJson

structure Trial where
  request : Reading
  pool : List Reading
  ranks : List Nat
  strict : Bool
  deriving FromJson

def covered (xs ys : List String) := xs.all fun x => ys.contains x

def base (q s : Reading) :=
  q.scope == s.scope && q.subject == s.subject && q.verb == s.verb &&
  q.status == s.status

def detailed (q : Reading) :=
  q.complete && !(q.items ++ q.others ++ q.places ++ q.dates).isEmpty

def compatible (q s : Reading) :=
  detailed q && covered q.items s.items && covered q.others s.others &&
  covered q.places s.places && covered q.dates s.dates && covered q.numbers s.numbers

def eligible (t : Trial) (s : Reading) :=
  t.ranks.contains s.turn && base t.request s &&
    (!t.strict || compatible t.request s)

def distinct : List Nat → List Nat
  | [] => []
  | x :: xs => if x ∈ xs then distinct xs else x :: distinct xs

theorem membership (v : Nat) (xs : List Nat) : v ∈ distinct xs ↔ v ∈ xs := by
  induction xs with
  | nil => simp [distinct]
  | cons x xs ih =>
    simp only [distinct]
    split
    · rename_i hx
      rw [ih,List.mem_cons]
      exact ⟨Or.inr,fun h => h.elim (fun e => e.symm ▸ hx) id⟩
    · simp [ih]

def turns (t : Trial) := distinct ((t.pool.filter (eligible t)).map Reading.turn)

def select (t : Trial) : Option Nat :=
  match turns t with
  | [v] => some v
  | _ => none

def order (t : Trial) :=
  match select t with
  | some v => SubjectLookup.promote v t.ranks
  | none => t.ranks

theorem sameIdentity (q s : Reading) (h : base q s = true) :
    q.scope = s.scope ∧ q.subject = s.subject ∧ q.verb = s.verb ∧ q.status = s.status := by
  simp [base] at h
  exact ⟨h.1.1.1,h.1.1.2,h.1.2,h.2⟩

theorem planCannotComplete (q s : Reading) (qDone : q.status = "D")
    (sPlan : s.status = "P") : base q s = false := by
  simp [base,qDone,sPlan]

theorem inclusion (a b : List String) (h : covered a b = true) :
    ∀ x ∈ a, x ∈ b := by
  simpa [covered,List.all_eq_true] using h

theorem allRoles (q s : Reading) (h : compatible q s = true) :
    detailed q = true ∧ (∀ x ∈ q.items, x ∈ s.items) ∧
    (∀ x ∈ q.others, x ∈ s.others) ∧ (∀ x ∈ q.places, x ∈ s.places) ∧
    (∀ x ∈ q.dates, x ∈ s.dates) ∧ (∀ x ∈ q.numbers, x ∈ s.numbers) := by
  simp only [compatible,Bool.and_eq_true] at h
  exact ⟨h.1.1.1.1.1,inclusion _ _ h.1.1.1.1.2,inclusion _ _ h.1.1.1.2,
         inclusion _ _ h.1.1.2,inclusion _ _ h.1.2,inclusion _ _ h.2⟩

theorem strictRequirements (t : Trial) (s : Reading)
    (k : t.strict = true) (h : eligible t s = true) :
    s.turn ∈ t.ranks ∧ base t.request s = true ∧ compatible t.request s = true := by
  simp [eligible,k] at h
  exact ⟨h.1.1,h.1.2,h.2⟩

theorem unique (t : Trial) (v : Nat) (h : select t = some v) :
    turns t = [v] := by
  unfold select at h
  split at h
  · rename_i u eq
    cases h
    exact eq
  · contradiction

theorem selectedEvidence (t : Trial) (v : Nat) (h : select t = some v) :
    ∃ s ∈ t.pool, eligible t s = true ∧ s.turn = v := by
  have mem : v ∈ turns t := by rw [unique t v h]; simp
  simp [turns,membership] at mem
  obtain ⟨s,⟨inPool,ok⟩,e⟩ := mem
  exact ⟨s,inPool,ok,e⟩

theorem noChangeOnAmbiguity (t : Trial) (u v : Nat) (more : List Nat)
    (h : turns t = u :: v :: more) : order t = t.ranks := by
  simp [order,select,h]

theorem retained (t : Trial) (k : Nat) : k ∈ order t ↔ k ∈ t.ranks := by
  unfold order
  cases select t with
  | none => rfl
  | some v => exact SubjectLookup.sameSources v k t.ranks

end SharedFrame
