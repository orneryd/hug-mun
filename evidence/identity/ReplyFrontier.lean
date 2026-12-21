import ExchangeReserve

/- Stable authorized addresses, validated links and the same question throughout.
   Earlier reports and challenged groups are in fixed. The host computes prices
   and rank values over distinct addresses, including any fixed header. -/
namespace ReplyFrontier

def reachable (visible : Nat → Prop) (link : Nat → Nat → Prop) (reply : Nat) :=
  ∃ parent, visible parent ∧ link parent reply

theorem atEveryStart (visible pool : Nat → Prop) (link : Nat → Nat → Prop)
    (reply : Nat) :
    (∃ u, visible u ∧ link u reply ∧ pool reply) ↔
    reachable visible link reply ∧ pool reply := by
  constructor
  · rintro ⟨u,h,l,p⟩
    exact ⟨⟨u,h,l⟩,p⟩
  · rintro ⟨⟨u,h,l⟩,p⟩
    exact ⟨u,h,l,p⟩

structure Page where
  has : Nat → Prop
  bytes : Nat
  utility : Nat
  reserved : Nat

structure Move where
  candidate : Nat
  remove : Nat → Prop
  price : Nat
  refund : Nat
  gain : Nat
  loss : Nat

structure Valid (visible fixed : Nat → Prop) (link : Nat → Nat → Prop)
    (limit cap : Nat) (p : Page) (m : Move) : Prop where
  linked : reachable visible link m.candidate
  fresh : ¬p.has m.candidate
  safe : ∀ x, m.remove x → p.has x ∧ ¬fixed x
  bounded : m.refund ≤ p.bytes
  priced : m.loss ≤ p.utility
  better : m.loss < m.gain
  room : p.bytes - m.refund + m.price ≤ limit
  budget : p.reserved + m.price ≤ cap

def commit (p : Page) (m : Move) : Page :=
  ⟨fun x => x = m.candidate ∨ (p.has x ∧ ¬m.remove x),
   p.bytes - m.refund + m.price, p.utility - m.loss + m.gain,
   p.reserved + m.price⟩

variable {v f : Nat → Prop} {l : Nat → Nat → Prop} {n c : Nat}
  {p q r : Page} {m : Move}

theorem protects (ok : Valid v f l n c p m) {x : Nat} (pin : f x) (old : p.has x) :
    (commit p m).has x := Or.inr ⟨old,fun h => (ok.safe x h).2 pin⟩

theorem strictGain (ok : Valid v f l n c p m) :
    p.utility < (commit p m).utility := by
  have := ok.better
  simp only [commit]
  omega

theorem rejectTie (tie : m.gain ≤ m.loss) : ¬ Valid v f l n c p m :=
  fun h => Nat.not_lt_of_ge tie h.better

inductive Walk (v f : Nat → Prop) (l : Nat → Nat → Prop) (n c : Nat) : Page → Page → Prop
  | stop (p : Page) : Walk v f l n c p p
  | step {p q : Page} {m : Move} : Valid v f l n c p m →
      Walk v f l n c (commit p m) q → Walk v f l n c p q

theorem retain (steps : Walk v f l n c p q) {x : Nat} (pin : f x) (old : p.has x) :
    q.has x := by
  induction steps with
  | stop => exact old
  | step ok _ ih => exact ih (protects ok pin old)

theorem onlyLinked (steps : Walk v f l n c p q) {x : Nat} (now : q.has x) :
    p.has x ∨ reachable v l x := by
  induction steps with
  | stop => exact Or.inl now
  | step ok _ ih =>
    rcases ih now with prev | hit
    · rcases prev with eq | kept
      · exact Or.inr (eq.symm ▸ ok.linked)
      · exact Or.inl kept.1
    · exact Or.inr hit

theorem capped (steps : Walk v f l n c p q) (start : p.bytes ≤ n ∧ p.reserved ≤ c) :
    q.bytes ≤ n ∧ q.reserved ≤ c := by
  induction steps with
  | stop => exact start
  | step ok _ ih => exact ih ⟨ok.room,ok.budget⟩

theorem nondecreasing (steps : Walk v f l n c p q) : p.utility ≤ q.utility := by
  induction steps with
  | stop => exact Nat.le_refl _
  | step ok _ ih => exact Nat.le_trans (Nat.le_of_lt (strictGain ok)) ih

theorem keepCoverage (steps : Walk v f l n c p q) {need : Nat → Prop}
    (allPinned : ∀ k, need k → f k) (covered : ∀ k, need k → p.has k) :
    ∀ k, need k → q.has k :=
  fun k hk => retain steps (allPinned k hk) (covered k hk)

-- A higher rank cannot guarantee retrieval of a reference outside fixed.
theorem rankIsNotRelevance :
    ∃ (p : Page) (m : Move), Valid (fun _ => True) (fun k => k = 1)
        (fun u k => u = 1 ∧ k = 3) 2 1 p m ∧
        p.has 2 ∧ ¬ (commit p m).has 2 := by
  refine ⟨⟨fun k => k = 1 ∨ k = 2,2,1,0⟩,⟨3,fun k => k = 2,1,1,2,1⟩,?_,by decide,?_⟩
  · constructor
    · exact ⟨1,trivial,rfl,rfl⟩
    · decide
    · intro x h
      change x = 2 at h
      subst x
      decide
    all_goals decide
  · simp [commit]

end ReplyFrontier
