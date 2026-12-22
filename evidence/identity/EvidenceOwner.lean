/- Model of the primary passage gate. All lexical and graph observations are
   host inputs. A positive score grants consideration, never claim authority. -/
namespace EvidenceOwner

inductive Role where
  | user | reply | both | unknown

def gate : Role → Nat → Nat → Prop
  | .user, _, _ => False
  | .reply, l, r => 2 ≤ r ∨ (1 ≤ l ∧ 1 ≤ r)
  | .both, l, r => 1 ≤ l ∧ 1 ≤ r
  | .unknown, _, r => 2 ≤ r

variable {role : Role} {l r : Nat}

theorem userHolds : ¬ gate .user l r := fun h => h

theorem sharedNeedsBoth (h : gate .both l r) : 1 ≤ l ∧ 1 ≤ r := h

theorem unknownNeedsTwo (h : gate .unknown l r) : 2 ≤ r := h

theorem noReplySignal : ¬ gate role l 0 := by
  cases role <;> simp [gate]

theorem singleReplyTerm (h : gate role l 1) : 1 ≤ l := by
  cases role <;> simp [gate] at h <;> exact h

theorem roleSubset (h : gate role l r) : gate .reply l r := by
  cases role with
  | user => exact False.elim h
  | reply => exact h
  | both => exact Or.inr h
  | unknown => exact Or.inl h

def rating (l r : Nat) := 4 * r + min 3 l

theorem strongerPassage {l' r' : Nat} (better : r < r') :
    rating l r < rating l' r' := by
  unfold rating
  omega

structure Exchange where
  allowed : Nat → Prop
  linked : Nat → Prop
  ordered : Nat → Prop
  prior : Nat → Prop
  pin : Nat → Prop
  qualifies : Nat → Prop
  added : List Nat
  removed : List Nat
  fee : Nat → Nat
  used : Nat
  cap : Nat
  budget : Nat

def cost (e : Exchange) (xs : List Nat) := (xs.map e.fee).sum

structure Valid (e : Exchange) : Prop where
  once : e.added.Nodup ∧ e.removed.Nodup
  incoming : ∀ x, x ∈ e.added → e.allowed x ∧ e.linked x ∧ e.ordered x ∧
    e.qualifies x ∧ ¬ e.prior x
  outgoing : ∀ x, x ∈ e.removed → e.prior x ∧ ¬ e.pin x ∧ ¬ e.qualifies x
  refund : cost e e.removed ≤ e.used
  payment : cost e e.added ≤ e.cap ∧ e.used + cost e e.added ≤ e.budget + cost e e.removed

def delivered (e : Exchange) (x : Nat) :=
  x ∈ e.added ∨ (e.prior x ∧ x ∉ e.removed)

variable {e : Exchange} {x : Nat}

theorem retains (v : Valid e) (old : e.prior x) (hold : e.pin x ∨ e.qualifies x) :
    delivered e x := by
  refine Or.inr ⟨old,?_⟩
  intro dropped
  have h := v.outgoing x dropped
  exact hold.elim h.2.1 h.2.2

theorem newPath (v : Valid e) (new : ¬ e.prior x) (now : delivered e x) :
    e.allowed x ∧ e.linked x ∧ e.ordered x ∧ e.qualifies x := by
  have taken := now.elim id (fun h => False.elim (new h.1))
  obtain ⟨ok,path,time,pass,_⟩ := v.incoming x taken
  exact ⟨ok,path,time,pass⟩

theorem cannotReplaceSelf (v : Valid e) (taken : x ∈ e.added) : x ∉ e.removed :=
  fun gone => (v.incoming x taken).2.2.2.2 (v.outgoing x gone).1

theorem bounded (v : Valid e) :
    cost e e.added ≤ e.cap ∧ e.used - cost e e.removed + cost e e.added ≤ e.budget := by
  obtain ⟨cap,ok⟩ := v.payment
  have safe := v.refund
  exact ⟨cap,by omega⟩

end EvidenceOwner
