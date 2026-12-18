import Lean
open Lean
namespace SubjectLookup

inductive Ref where
  | pronoun
  | byName (choices : List String)
  | byId (uid : String)

def resolve : Ref → Option String
  | .pronoun => none
  | .byName [uid] | .byId uid => if uid = "" then none else some uid
  | .byName _ => none

theorem noPronoun : resolve .pronoun = none := rfl

theorem ambiguous (a b : String) (xs : List String) :
    resolve (.byName (a :: b :: xs)) = none := rfl

theorem unique (xs : List String) (u : String) (h : resolve (.byName xs) = some u) :
    xs = [u] ∧ u ≠ "" := by
  match xs with
  | [] => contradiction
  | [a] =>
    simp [resolve] at h
    exact ⟨by rw [h.2], h.2 ▸ h.1⟩
  | _ :: _ :: _ => contradiction

structure Check where
  scope : String
  owner : String
  subject : String
  predicate : String
  wanted : String
  deriving FromJson

def accept (c : Check) (r : Ref) : Bool :=
  c.scope != "" && c.scope == c.owner && c.subject != "" &&
  resolve r == some c.subject && c.predicate == c.wanted && c.wanted != ""

theorem sameScope (c : Check) (r : Ref) (h : accept c r = true) :
    c.scope = c.owner ∧ resolve r = some c.subject ∧ c.predicate = c.wanted := by
  simp [accept] at h
  exact ⟨h.1.1.1.1.2,h.1.1.2,h.1.2⟩

theorem noPronounRead (c : Check) : accept c .pronoun = false := by
  simp [accept,resolve]

theorem exactId (c : Check) (u : String) (h : accept c (.byId u) = true) :
    u = c.subject := by
  have p := (sameScope c _ h).2.1
  simp [resolve] at p
  exact p.2

def promote (v : Nat) (ranking : List Nat) :=
  if v ∈ ranking then v :: ranking.filter (· != v) else ranking

theorem sameSources (v t : Nat) (ranking : List Nat) :
    t ∈ promote v ranking ↔ t ∈ ranking := by
  unfold promote
  split
  · rename_i hv
    simp only [List.mem_cons,List.mem_filter,bne_iff_ne]
    by_cases eq : t = v
    · subst t
      simp [hv]
    · simp [eq]
  · rfl

end SubjectLookup
