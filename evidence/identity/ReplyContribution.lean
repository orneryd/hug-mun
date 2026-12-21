import ReplyFrontier

/- Assume fixed token IDs, correctly identified cues, addresses and charges.
   This models the parent-aware policy on the authorized snapshot. -/
namespace ReplyContribution

def fresh (parent reply : List Nat) (x : Nat) : Bool :=
  reply.contains x && !(parent.contains x)

def terms (q parent reply : List Nat) :=
  min 3 (q.eraseDups.filter (fresh parent reply)).length

theorem repeated (x : Nat) (p r : List Nat) :
    fresh p (x :: x :: r) x = fresh p (x :: r) x := by
  simp [fresh]

theorem repeatedVote (q p r : List Nat) (x : Nat) :
    terms q p (x :: x :: r) = terms q p (x :: r) := by
  have eq : fresh p (x :: x :: r) = fresh p (x :: r) := funext (fun _ => by
    simp [fresh])
  rw [terms, terms, eq]

theorem echo (q p : List Nat) : terms q p p = 0 := by
  have eq : fresh p p = fun _ => false := by
    funext x
    simp [fresh]
  simp [terms, eq]

theorem newOnly (p r : List Nat) (x : Nat) (h : fresh p r x = true) :
    x ∈ r ∧ x ∉ p := by
  simpa [fresh] using h

structure Cue where
  contact : Bool
  requestedNew : Bool
  question : Bool
  polar : Bool
  qualified : Bool

def detail (c : Cue) := c.contact && c.requestedNew
def direct (c : Cue) := c.contact && c.question && c.polar && !c.qualified

def points (q p r : List Nat) (c : Cue) :=
  terms q p r + 2 * (detail c).toNat + 2 * (direct c).toNat

theorem needsTopic (c : Cue) (h : c.contact = false) :
    detail c = false ∧ direct c = false := by simp [detail,direct,h]

theorem noHedge (c : Cue) (h : direct c = true) :
    c.question = true ∧ c.qualified = false := by
  simp [direct] at h
  exact ⟨h.1.1.2,h.2⟩

theorem shortAnswer (q p : List Nat) :
    points q p [] ⟨true,false,true,true,false⟩ = 2 := by
  simp [points,terms,fresh,detail,direct]

theorem bounded (q p r : List Nat) (c : Cue) : points q p r c ≤ 7 := by
  unfold points terms
  cases detail c <;> cases direct c <;> simp [Bool.toNat] <;> omega

theorem scoreBound (q p r : List Nat) (c : Cue) (base : Nat) :
    base + 10000000 * points q p r c ≤ base + 70000000 := by
  have := bounded q p r c
  omega

open ReplyFrontier
theorem protectedBudget {v f : Nat → Prop} {l : Nat → Nat → Prop}
    {n cap : Nat} {p q : Page} (w : Walk v f l n cap p q)
    (ok : p.bytes ≤ n ∧ p.reserved ≤ cap) :
    (q.bytes ≤ n ∧ q.reserved ≤ cap) ∧
    (∀ k, f k → p.has k → q.has k) ∧
    (∀ k, q.has k → p.has k ∨ reachable v l k) :=
  ⟨capped w ok, fun _ h => retain w h, fun _ => onlyLinked w⟩

end ReplyContribution
