import ReviewQueue

namespace ReviewIntake
open ReviewQueue

-- One durable receipt, immutable request, single serialized writer.
structure Receipt where
  req : Request
  received : Nat

inductive Cause where
  | temporal | cardinality | unavailable | gap

inductive Route where
  | review | hold | backfill

-- An unexpected service failure leaves the receipt outstanding. A gap
-- still requires authority (gate), completion at receipt and a current base.
def classify (r : Receipt) (v : Version) (reason : Cause) : Option Route :=
  match reason with
  | .temporal | .cardinality => some .review
  | .unavailable => none
  | .gap =>
    if r.req.gate = true ∧ r.req.base = v.number ∧
        r.req.lo < r.req.hi ∧ r.req.hi ≤ r.received then some .backfill
    else some .hold

-- A committed route is immutable on redelivery. The worker can re-run
-- only an unresolved step. The version for review stays bound to receipt.
def resume (r : Receipt) (v : Version) (old : Option Route) (c : Cause) :=
  old.orElse fun _ => classify r v c

theorem once (r : Receipt) (v w : Version) (a b : Cause) (path : Route)
    (done : resume r v none a = some path) :
    resume r w (resume r v none a) b = some path := by
  rw [done]
  rfl

theorem recover (r : Receipt) (v w : Version) (c : Cause) :
    resume r w (resume r v none .unavailable) c = classify r w c := by
  rfl

theorem reviewOnlyConflict (r : Receipt) (v : Version) (c : Cause) :
    resume r v none c = some .review ↔ c = .temporal ∨ c = .cardinality := by
  cases c <;> simp [resume, Option.orElse, classify]
  split <;> simp

theorem completedGap (r : Receipt) (v : Version) (c : Cause)
    (published : resume r v none c = some .backfill) :
    c = .gap ∧ r.req.base = v.number ∧ r.req.gate = true ∧
      r.req.lo < r.req.hi ∧ r.req.hi ≤ r.received := by
  cases c <;> simp [resume, Option.orElse, classify] at *
  exact ⟨published.2.1, published.1, published.2.2⟩

theorem staleReview (r : Receipt) (v : Version) (advice : Bool)
    (moved : r.req.base ≠ v.number) :
    publish v {r.req with approval := advice} = v := by
  exact stale _ _ moved

end ReviewIntake
