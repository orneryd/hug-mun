import Lean
namespace Qualified

-- Event keys include scope, actor, action and distinguishing terms.
-- Positive date codes, faithful keys and independently worded source flags
-- are supplied by the parser. Day here is a month/day code, never report time.
structure Mention where
  event : String
  role : Nat
  day : Nat
  year : Nat
  turn : Nat
  wording : String
  condition : String
  deriving Lean.FromJson

structure Check where
  source : Mention
  candidates : List Mention
  cut : Nat
  years : Bool
  plans : Bool
  deriving Lean.FromJson

def eligible (s d : Mention) (cut : Nat) : Bool := decide (
  s.event ≠ "" ∧ s.event = d.event ∧ s.role = d.role ∧
  0 < s.day ∧ s.day = d.day ∧ s.condition = "" ∧ d.condition = "" ∧
  s.turn ≤ cut ∧ d.turn ≤ cut ∧ s.turn ≠ d.turn ∧
  s.wording ≠ d.wording ∧ 0 < d.year)

def donors (c : Check) := c.candidates.filter fun d => eligible c.source d c.cut

def resolve (c : Check) : Nat :=
  if c.source.year ≠ 0 then c.source.year
  else if c.years then
    match donors c with
    | [] => 0
    | d :: ds => if ds.all (fun x => x.year == d.year) then d.year else 0
  else 0

def retain (c : Check) : Bool := decide (c.plans ∧ c.source.role = 3 ∧
  c.source.condition ≠ "" ∧ c.source.event ≠ "" ∧ c.source.turn ≤ c.cut)

def assertible (c : Check) : Bool := decide (
  c.source.condition = "" ∧ c.source.event ≠ "" ∧ c.source.turn ≤ c.cut ∧
  0 < c.source.role ∧ c.source.role ≤ 5 ∧ 0 < c.source.day ∧ 0 < resolve c)

theorem stated (c : Check) (h : c.source.year ≠ 0) : resolve c = c.source.year := by
  simp [resolve,h]

theorem provenance (c : Check) (m : c.source.year = 0) (h : resolve c ≠ 0) :
    ∃ d ∈ c.candidates, eligible c.source d c.cut ∧ d.year = resolve c := by
  unfold resolve at *
  simp only [m, ne_eq, not_true_eq_false, if_false] at *
  split <;> simp_all
  cases e : donors c with
  | nil => simp [e] at h
  | cons d ds =>
    have hd : d ∈ donors c := by simp [e]
    simp only [donors,List.mem_filter] at hd
    refine ⟨d, hd.1, hd.2, ?_⟩
    simp [e] at h
    simp only
    rw [if_pos h.1]

theorem consensus (c : Check) (m : c.source.year = 0) (h : resolve c ≠ 0)
    (x : Mention) (hx : x ∈ donors c) : x.year = resolve c := by
  simp [resolve,m] at h ⊢
  split <;> simp_all
  cases e : donors c with
  | nil => simp [e] at hx
  | cons d ds =>
    simp only [e, List.mem_cons] at hx
    simp [e] at h
    simp only
    rw [if_pos h.1]
    rcases hx with rfl | hs
    · rfl
    · exact h.1 x hs

theorem conflict (c : Check) (m : c.source.year = 0) (a b : Mention)
    (ha : a ∈ donors c) (hb : b ∈ donors c) (different : a.year ≠ b.year) :
    resolve c = 0 := by
  by_cases h : resolve c = 0
  · exact h
  · exact False.elim (different ((consensus c m h a ha).trans (consensus c m h b hb).symm))

theorem donorBounds (s d : Mention) (t : Nat) (h : eligible s d t) :
    s.event = d.event ∧ s.role = d.role ∧ s.day = d.day ∧ d.turn ≤ t ∧
    s.turn ≠ d.turn ∧ s.wording ≠ d.wording ∧ 0 < d.year := by
  simp only [eligible,decide_eq_true_eq] at h
  grind

theorem noDonor (c : Check) (m : c.source.year = 0) (h : donors c = []) :
    resolve c = 0 := by simp [resolve,m,h]

theorem qualifiedOnly (c : Check) (h : retain c) :
    c.source.role = 3 ∧ c.source.condition ≠ "" ∧ c.source.turn ≤ c.cut := by
  simp only [retain,decide_eq_true_eq] at h
  grind

theorem noPromotion (c : Check) (h : c.source.condition ≠ "") :
    assertible c = false := by simp [assertible,h]

theorem missingYear (c : Check) (h : resolve c = 0) :
    assertible c = false := by simp [assertible,h]

end Qualified
