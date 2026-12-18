import Lean
namespace Request

-- Comparisons are computed on half-open offsets in the original report.
structure Flags where
  nonempty : Bool
  separated : Bool
  tail : Bool
  whole : Bool
  terminal : Bool
  request : Bool
  declarative : Bool
  safe : Bool
  deriving Lean.FromJson

def accept (f : Flags) : Bool :=
  f.request && f.nonempty && f.separated && f.tail && f.declarative && f.safe

def classify (f : Flags) : String :=
  if accept f then "mixed"
  else if !f.request && f.whole && f.terminal then "plain"
  else "blocked"

def spans (lo hi cut stop : Nat) (q d s : Bool) : Flags :=
  ⟨decide (lo < hi), decide (hi ≤ cut), decide (cut < stop),
    decide (hi = stop), decide (cut = stop), q, d, s⟩

theorem boundary (lo hi cut stop : Nat) (q d s : Bool)
    (h : accept (spans lo hi cut stop q d s)) :
    lo < hi ∧ hi ≤ cut ∧ cut < stop := by
  simp [accept, spans] at h
  exact ⟨h.1.1.1.1.2,h.1.1.1.2,h.1.1.2⟩

theorem disjoint (lo hi cut stop i : Nat) (q d s : Bool)
    (h : accept (spans lo hi cut stop q d s)) (p : i < hi) : i < cut := by
  exact Nat.lt_of_lt_of_le p (boundary lo hi cut stop q d s h).2.1

theorem no_request_as_plain (f : Flags) (h : f.request) : classify f ≠ "plain" := by
  simp [classify,h]
  split <;> decide

theorem eligibility (f : Flags) (h : accept f) : f.declarative ∧ f.safe := by
  simp [accept] at h
  exact ⟨h.1.2,h.2⟩

theorem no_speculation (f : Flags) (h : f.safe = false) : accept f = false := by
  simp [accept,h]

-- Pair identifiers are local to one question, equal exactly for equal turn pairs.
def choose (base extra : List Nat) : List Nat :=
  let keep := base.take 2
  match extra.find? (fun x => !keep.contains x) with
  | some x => keep ++ [x]
  | none => base.take 3

theorem bounded (base extra : List Nat) : (choose base extra).length ≤ 3 := by
  simp only [choose]
  split <;> simp <;> omega

theorem preserved (a b : Nat) (rest extra : List Nat) :
    (choose (a :: b :: rest) extra).take 2 = [a,b] := by
  simp only [choose]
  split <;> rfl

theorem fallback (base : List Nat) : choose base [] = base.take 3 := by simp [choose]
end Request
