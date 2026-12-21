import ReplyContribution

/- Fixed query, parent, segmentation and extracted cues. A piece is never a delivery
   address. Its containing body has one authorized address and serialized fee. -/
namespace ReplyAssertions

open ReplyContribution ReplyFrontier

structure Piece where
  words : List Nat
  cue : Cue

variable (query parent : List Nat)

def value (x : Piece) := points query parent x.words x.cue

def best : List Piece → Nat
  | [] => 0
  | x :: xs => max (value query parent x) (best xs)

theorem dominates {x : Piece} {xs : List Piece} (h : x ∈ xs) :
    value query parent x ≤ best query parent xs := by
  induction xs with
  | nil => simp at h
  | cons a rest ih =>
    rw [best]
    rcases List.mem_cons.mp h with rfl | tail
    · exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih tail) (Nat.le_max_right _ _)

theorem witness {xs : List Piece} (h : 0 < best query parent xs) :
    ∃ x ∈ xs, value query parent x = best query parent xs := by
  induction xs with
  | nil => simp [best] at h
  | cons a rest ih =>
    rw [best] at h ⊢
    by_cases top : best query parent rest ≤ value query parent a
    · exact ⟨a, by simp, by omega⟩
    · obtain ⟨x,hx,hv⟩ := ih (by omega)
      exact ⟨x,List.mem_cons_of_mem a hx,by omega⟩

theorem boundedPeak (xs : List Piece) : best query parent xs ≤ 7 := by
  by_cases pos : 0 < best query parent xs
  · obtain ⟨x,_,hv⟩ := witness query parent pos
    rw [← hv]
    exact bounded query parent x.words x.cue
  · omega

theorem noPooling (xs ys : List Piece) :
    best query parent (xs ++ ys) = max (best query parent xs) (best query parent ys) := by
  induction xs with
  | nil => simp [best]
  | cons x xs ih => simp only [List.cons_append,best,ih]; omega

theorem duplicate (xs : List Piece) :
    best query parent (xs ++ xs) = best query parent xs := by
  rw [noPooling]; omega

theorem permutation {xs ys : List Piece} (h : xs.Perm ys) :
    best query parent xs = best query parent ys := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp only [best, ih]
  | swap a b l => simp only [best]; omega
  | trans _ _ ih jh => exact ih.trans jh

structure Body where
  address : Nat
  fee : Nat
  pieces : List Piece

def propose (b : Body) (base : Nat) (evict : Nat → Prop) (refund loss : Nat) : Move :=
  ⟨b.address, evict, b.fee, refund, base + 10000000 * best query parent b.pieces, loss⟩

variable (b : Body) (base : Nat) (drop : Nat → Prop) (refund loss : Nat)
  {v f : Nat → Prop} {l : Nat → Nat → Prop} {n cap : Nat} {p q : Page}

theorem fullCharge :
    (commit p (propose query parent b base drop refund loss)).reserved = p.reserved + b.fee ∧
    (commit p (propose query parent b base drop refund loss)).bytes = p.bytes - refund + b.fee ∧
    (commit p (propose query parent b base drop refund loss)).has b.address :=
  ⟨rfl,rfl,Or.inl rfl⟩

theorem rejectOversize (over : cap < p.reserved + b.fee ∨ n < p.bytes - refund + b.fee) :
    ¬ Valid v f l n cap p (propose query parent b base drop refund loss) := by
  intro h
  rcases over with big | full
  · exact Nat.not_lt_of_ge h.budget big
  · exact Nat.not_lt_of_ge h.room full

theorem noInflation :
    (propose query parent b base drop refund loss).gain ≤ base + 70000000 := by
  have := boundedPeak query parent b.pieces
  simp only [propose]
  omega

theorem protectedWalk (w : Walk v f l n cap p q) (ok : p.bytes ≤ n ∧ p.reserved ≤ cap) :
    (q.bytes ≤ n ∧ q.reserved ≤ cap) ∧
    (∀ k, f k → p.has k → q.has k) ∧
    (∀ k, q.has k → p.has k ∨ reachable v l k) :=
  protectedBudget w ok

end ReplyAssertions
