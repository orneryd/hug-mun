import Lean

namespace Promotion
open Lean

-- The host binds spans to immutable user reports. A verified mention says
-- nothing about the identity of the underlying object.
structure Report where
  scope : String
  topic : String
  source : String
  turn : Nat
  phrase : String
  passage : String
  anchored : Bool
  specific : Bool
  deriving FromJson

structure Claim where
  source : String
  field : String
  unit : String
  value : String
  subject : String
  day : Nat
  basis : String
  explicitValue : Bool
  untilTurn : Option Nat
  deriving FromJson

structure Pair where
  before : Report
  after : Report
  known : Nat
  deriving FromJson

def grounded (r : Report) : Bool :=
  r.anchored && r.specific && r.scope != "" && r.topic != "" &&
  r.source != "" && r.phrase != "" && r.passage != "" && 0 < r.turn

def recurring (p : Pair) : Bool :=
  grounded p.before && grounded p.after &&
  p.before.scope == p.after.scope && p.before.topic == p.after.topic &&
  p.before.phrase == p.after.phrase && p.before.source != p.after.source &&
  p.before.passage != p.after.passage && p.before.turn < p.after.turn &&
  p.after.turn ≤ p.known

-- Supplied by the ingestion boundary, never inferred from similarity.
structure Request where
  pair : Pair
  left : Claim
  right : Claim
  conflicts : List Claim
  deriving FromJson

def live (c : Claim) (n : Nat) : Bool := c.untilTurn.all (n < ·)

def attested (r : Report) (c : Claim) (known : Nat) : Bool :=
  c.source == r.source && c.explicitValue && c.field != "" && c.unit != "" &&
  c.value != "" && live c known

def corroborated (q : Request) : Bool :=
  recurring q.pair && attested q.pair.before q.left q.pair.known &&
  attested q.pair.after q.right q.pair.known && q.left.field == q.right.field &&
  q.left.unit == q.right.unit && q.left.value == q.right.value

-- Conflicts are scoped by the host to the same effective slot, visible
-- through known. Even a unit mismatch blocks promotion.
def agrees (q : Request) (c : Claim) : Bool :=
  !live c q.pair.known || (c.value == q.left.value && c.unit == q.left.unit)

def verified (q : Request) : Bool :=
  corroborated q && q.left.subject != "" && q.left.subject == q.right.subject &&
  0 < q.left.day && q.left.day == q.right.day &&
  q.left.basis == "exact" && q.right.basis == "exact" &&
  q.conflicts.all (agrees q)

def decidePair (q : Request) : List Bool :=
  [recurring q.pair, corroborated q, verified q]

theorem sources {p : Pair} (h : recurring p) :
    grounded p.before ∧ grounded p.after ∧ p.before.source ≠ p.after.source ∧
    p.before.passage ≠ p.after.passage := by
  simp [recurring] at h
  grind

theorem sharedPhrase {p : Pair} (h : recurring p) :
    p.before.scope = p.after.scope ∧ p.before.topic = p.after.topic ∧
    p.before.phrase = p.after.phrase := by
  simp [recurring] at h
  grind

theorem cutoff {p : Pair} (h : recurring p) :
    p.before.turn < p.after.turn ∧ p.after.turn ≤ p.known := by
  simp [recurring] at h
  grind

theorem noCopies {p : Pair} (h : p.before.passage = p.after.passage) :
    recurring p = false := by simp [recurring,h]

theorem needsReports {q : Request} (h : corroborated q) :
    recurring q.pair ∧ attested q.pair.before q.left q.pair.known ∧
    attested q.pair.after q.right q.pair.known := by
  simp [corroborated] at h
  grind

theorem sameValue {q : Request} (h : corroborated q) :
    q.left.field = q.right.field ∧ q.left.unit = q.right.unit ∧
    q.left.value = q.right.value := by
  simp [corroborated] at h
  grind

theorem needsAuthority {q : Request} (h : verified q) :
    corroborated q ∧ q.left.subject ≠ "" ∧ q.left.subject = q.right.subject := by
  simp [verified] at h
  grind

theorem sameSlot {q : Request} (h : verified q) :
    0 < q.left.day ∧ q.left.day = q.right.day := by
  simp [verified] at h
  grind

theorem exactOnly {q : Request} (h : verified q) :
    q.left.basis = "exact" ∧ q.right.basis = "exact" := by
  simp [verified] at h
  grind

theorem noGuess {q : Request} (h : q.left.subject = "") :
    verified q = false := by simp [verified,h]

theorem noConflict {q : Request} {c : Claim} (h : verified q) (m : c ∈ q.conflicts)
    (active : live c q.pair.known) :
    c.value = q.left.value ∧ c.unit = q.left.unit := by
  simp only [verified,Bool.and_eq_true,List.all_eq_true] at h
  have a := h.2 c m
  simpa [agrees,active] using a

-- With a complete conflict list two accepted reports for the same slot
-- cannot supply different values at the same recorded-time cutoff.
theorem singleValue {q r : Request} (hq : verified q) (hr : verified r)
    (same : q.pair.known = r.pair.known) (included : r.left ∈ q.conflicts) :
    r.left.value = q.left.value ∧ r.left.unit = q.left.unit := by
  have a := (needsReports (needsAuthority hr).1).2.1
  simp only [attested, Bool.and_eq_true] at a
  exact noConflict hq included (same.symm ▸ a.2)

theorem notBeforeSupport {q : Request} (h : verified q) :
    q.pair.after.turn ≤ q.pair.known :=
  (cutoff (needsReports (needsAuthority h).1).1).2

theorem retired {r : Report} {c : Claim} {n k : Nat}
    (h : c.untilTurn = some k) (ended : k ≤ n) : attested r c n = false := by
  simp [attested,live,h,Nat.not_lt.mpr ended]

-- A separate view over the same ledger. Rejection cannot remove an association.
def views (xs : List Request) := (xs, xs.filter verified)

theorem associationsPreserved (xs : List Request) : (views xs).1 = xs := rfl

theorem onlyVerified {q : Request} {xs : List Request} :
    q ∈ (views xs).2 ↔ q ∈ xs ∧ verified q := by simp [views]

end Promotion
