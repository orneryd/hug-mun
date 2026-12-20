import ReviewQueue

namespace AtomicReview
open ReviewQueue

-- One request, one serialized writer. A receipt carries the new version
-- number only when the decision approved a change. Other requests may have
-- advanced the timeline before this worker retries.
structure Record where
  live : Version
  receipt : Option Nat

def prepare (v : Version) (r : Request) : Record :=
  let next := publish v r
  ⟨next, if next.number = v.number then none else some next.number⟩

-- Commit exposes both fields or neither. This is an assumption about storage.
def finish (v : Version) (r : Request) (commit : Bool) : Record :=
  if commit then prepare v r else ⟨v, none⟩

theorem noPartial (v : Version) (r : Request) (c : Bool) (n : Nat)
    (approved : (finish v r c).receipt = some n) :
    (finish v r c).live.number = n ∧ n ≠ v.number := by
  cases c
  · simp [finish] at approved
  · simp [finish, prepare] at *
    exact ⟨approved.2, approved.2 ▸ approved.1⟩

theorem completeAudit (v : Version) (r : Request) (c : Bool)
    (changed : (finish v r c).live.number ≠ v.number) :
    (finish v r c).receipt = some (finish v r c).live.number := by
  cases c <;> simp_all [finish, prepare]

theorem retryAfterAbort (v : Version) (r : Request) :
    finish (finish v r false).live r true = finish v r true := by
  rfl

theorem interveningChange (v : Version) (r other : Request)
    (atStart : r.base = v.number)
    (moved : (publish v other).number ≠ v.number) :
    finish (publish (finish v r false).live other) r true =
      ⟨publish v other, none⟩ := by
  simp [finish, prepare, competingApproval v other r atStart moved]

end AtomicReview
