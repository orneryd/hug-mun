-- Model of source addressing and the two independent time tests.
namespace StoryKeys

structure Row where
  id : Nat
  report : Nat
  event : Option Nat

def inWindow (lo hi : Nat) (r : Row) : Bool :=
  match r.event with
  | none => false
  | some t => decide (lo ≤ t ∧ t < hi)

def window (cut lo hi : Nat) (rows : List Row) : List Row :=
  rows.filter (fun r => decide (r.report ≤ cut) && inWindow lo hi r)

theorem cutoff (cut lo hi : Nat) (xs : List Row) (r : Row)
    (h : r ∈ window cut lo hi xs) : r.report ≤ cut := by
  exact of_decide_eq_true (Bool.and_eq_true_iff.mp (List.mem_filter.mp h).2).1

theorem unknownTime (cut lo hi : Nat) (xs : List Row) (r : Row)
    (h : r.event = none) : r ∉ window cut lo hi xs := by
  simp [window, inWindow, h]

-- Delivery of an eligible parent gives no permission to append a later reply.
def includeReply (cut : Nat) (parent reply : Row) : Bool :=
  decide (parent.report ≤ cut ∧ reply.report ≤ cut)

theorem futureReply (cut : Nat) (parent reply : Row) (h : cut < reply.report) :
    includeReply cut parent reply = false := by
  simp [includeReply, Nat.not_le.mpr h]

-- No function of a shared old key alone can invert it to two distinct rows.
theorem collision (key : Nat → Nat) (a b : Nat) (ne : a ≠ b) (same : key a = key b) :
    ¬ ∃ decode : Nat → Nat, decode (key a) = a ∧ decode (key b) = b := by
  rintro ⟨decode, ha, hb⟩
  exact ne (ha.symm.trans ((congrArg decode same).trans hb))

end StoryKeys
#print axioms StoryKeys.cutoff
#print axioms StoryKeys.unknownTime
#print axioms StoryKeys.futureReply
#print axioms StoryKeys.collision
