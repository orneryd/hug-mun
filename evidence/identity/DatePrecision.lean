import Lean
namespace DatePrecision

-- Calendar parsing and scope authentication are inputs to this model.
structure Civil where
  year : Option Nat
  month : Nat
  day : Option Nat
  deriving DecidableEq

def validate (literal proposal : Civil) : Option Civil :=
  if literal = proposal then some proposal else none

theorem faithful (x y z : Civil) (h : validate x y = some z) :
    z = x ∧ z = y := by
  unfold validate at h
  split at h
  · rename_i e
    cases h
    exact ⟨e.symm,rfl⟩
  · contradiction

theorem noAddedYear (x y z : Civil) (h : validate x y = some z) (p : x.year = none) :
    z.year = none := by rw [(faithful x y z h).1,p]

theorem noAddedDay (x y z : Civil) (h : validate x y = some z) (p : x.day = none) :
    z.day = none := by rw [(faithful x y z h).1,p]

structure Anchor where
  scope : String
  uid : String
  tick : Nat
  stated : Bool
  ordinal : Option Int

structure Offset where
  scope : String
  link : String
  tick : Nat
  days : Int

structure Derived where
  origin : String
  ordinal : Int
  stated : Bool

def usable (r : Offset) (a : Anchor) :=
  r.scope != "" && r.link != "" && r.scope == a.scope && r.link == a.uid &&
  a.tick < r.tick

def derive (r : Offset) (pool : List Anchor) : Option Derived :=
  match pool.filter (usable r) with
  | [a] =>
    if a.stated then
      a.ordinal.map fun n => ⟨a.uid,n + r.days,false⟩
    else none
  | _ => none

theorem linked (r : Offset) (a : Anchor) (h : usable r a = true) :
    r.scope = a.scope ∧ r.link = a.uid ∧ a.tick < r.tick := by
  simp [usable] at h
  exact ⟨h.1.1.2,h.1.2,h.2⟩

theorem traced (r : Offset) (pool : List Anchor) (d : Derived)
    (h : derive r pool = some d) :
    ∃ a n, pool.filter (usable r) = [a] ∧ a.stated = true ∧ a.ordinal = some n ∧
      d.origin = a.uid ∧ d.ordinal = n + r.days ∧ d.stated = false := by
  unfold derive at h
  split at h
  · rename_i a eq
    split at h
    · rename_i known
      cases e : a.ordinal with
      | none => simp [e] at h
      | some n =>
        simp [e] at h
        cases h
        exact ⟨a,n,eq,known,e,rfl,rfl,rfl⟩
    · contradiction
  · contradiction

theorem remainsInferred (r : Offset) (pool : List Anchor) (d : Derived)
    (h : derive r pool = some d) : d.stated = false := by
  obtain ⟨_,_,_,_,_,_,_,p⟩ := traced r pool d h
  exact p

structure Claim where
  scope : String
  event : String
  subject : String
  action : String
  kind : String
  origin : String
  tick : Nat
  attested : Bool
  clock : Option Nat
  value : Civil

def aligned (x y : Claim) :=
  x.scope == y.scope && x.event == y.event && x.subject == y.subject &&
  x.action == y.action && x.kind == y.kind

def supports (x y : Claim) (cut : Nat) :=
  aligned x y && x.origin != y.origin && y.attested &&
  (x.tick ≤ cut) && (y.tick ≤ cut) &&
  x.value.month == y.value.month && x.value.day == y.value.day &&
  x.value.year.isNone && y.value.year.isSome &&
  (x.clock.isNone || y.clock.isNone || x.clock == y.clock)

def years (x : Claim) (cut : Nat) (pool : List Claim) :=
  (pool.filter (fun y => supports x y cut)).filterMap (fun y => y.value.year)

def resolveYear (ys : List Nat) : Option Nat :=
  match ys with
  | [] => none
  | y :: rest => if rest.all (· == y) then some y else none

theorem sameEvent (x y : Claim) (h : aligned x y = true) :
    x.scope = y.scope ∧ x.event = y.event ∧ x.subject = y.subject ∧
    x.action = y.action ∧ x.kind = y.kind := by
  simp [aligned] at h
  exact ⟨h.1.1.1.1,h.1.1.1.2,h.1.1.2,h.1.2,h.2⟩

theorem corroborator (x y : Claim) (cut : Nat) (h : supports x y cut = true) :
    aligned x y = true ∧ x.origin ≠ y.origin ∧ y.attested = true ∧
    x.tick ≤ cut ∧ y.tick ≤ cut ∧ x.value.month = y.value.month ∧
    x.value.day = y.value.day ∧ x.value.year = none := by
  simp [supports] at h
  rcases h with ⟨⟨⟨⟨⟨⟨⟨⟨⟨a,b⟩,c⟩,d⟩,e⟩,f⟩,g⟩,k⟩,_⟩,_⟩
  exact ⟨a,b,c,d,e,f,g,k⟩

theorem consensus (ys : List Nat) (v : Nat) (h : resolveYear ys = some v) :
    v ∈ ys ∧ ∀ k ∈ ys, k = v := by
  cases ys with
  | nil => contradiction
  | cons a rest =>
    simp [resolveYear,List.all_eq_true] at h
    obtain ⟨same,rfl⟩ := h
    exact ⟨List.mem_cons_self, fun k m => (List.mem_cons.mp m).elim id (same k)⟩

theorem supportExists (x : Claim) (cut : Nat) (pool : List Claim) (v : Nat)
    (h : resolveYear (years x cut pool) = some v) :
    ∃ y ∈ pool, supports x y cut = true ∧ y.value.year = some v := by
  have hm := (consensus _ _ h).1
  simp [years] at hm
  obtain ⟨y,⟨a,b⟩,c⟩ := hm
  exact ⟨y,a,b,c⟩

end DatePrecision
