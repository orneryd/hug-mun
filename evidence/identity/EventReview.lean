namespace EventReview

-- Addresses belong to one authorized immutable snapshot.
abbrev Records := Nat → Prop

def Extend (a b : Records) : Records := fun i => a i ∨ b i

def Complete (needed seen : Records) := ∀ i, needed i → seen i

inductive Status where
  | pending
  | disputed
  | unverified
  deriving DecidableEq

def status (challenged openGap : Bool) : Status :=
  if openGap then .pending else if challenged then .disputed else .unverified

theorem retained (a b : Records) {i} (h : a i) : Extend a b i := Or.inl h

theorem addMissing (needed seen : Records) :
    Complete needed (Extend seen (fun i => needed i ∧ ¬ seen i)) := by
  intro i req
  by_cases h : seen i
  · exact Or.inl h
  · exact Or.inr ⟨req, h⟩

theorem openEndpoint {needed seen : Records} {i} (h : needed i) (missing : ¬ seen i) :
    ¬ Complete needed seen := fun ok => missing (ok i h)

theorem bothEnds {needed seen : Records} {i j} (h : Complete needed seen)
    (a : needed i) (b : needed j) : seen i ∧ seen j := ⟨h i a, h j b⟩

theorem recheck {initial next seen : Records} {j} (newReq : next j) (miss : ¬ seen j) :
    ¬ Complete (Extend initial next) seen := openEndpoint (Or.inr newReq) miss

theorem missingBlocks (c : Bool) : status c true = .pending := rfl

theorem staysDisputed : status true false = .disputed := rfl

theorem restore {α : Type} (msg : List α) (start width : Nat) :
    msg.take start ++ ((msg.drop start).take width ++ (msg.drop start).drop width) = msg := by
  rw [List.take_append_drop, List.take_append_drop]

end EventReview
