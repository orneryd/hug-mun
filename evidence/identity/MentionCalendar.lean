/- A timestamp is the source's claimed day. Receipt order does not refine day ties. -/
namespace MentionCalendar

structure Report where
  received : Nat
  day : Option Nat
  eligible : Bool

def before (k : Nat) (a b : Report) : Prop :=
  a.received ≤ k ∧ b.received ≤ k ∧ a.eligible = true ∧ b.eligible = true ∧
  ∃ x y, a.day = some x ∧ b.day = some y ∧ x < y

theorem noMissing {a b : Report} {k : Nat} (missing : a.day = none ∨ b.day = none) :
    ¬ before k a b := by
  rintro ⟨_,_,_,_,x,y,hx,hy,_⟩
  rcases missing with h | h
  · simp [h] at hx
  · simp [h] at hy

theorem noTieBreak {a b : Report} {k : Nat} (tie : a.day = b.day) :
    ¬ before k a b := by
  rintro ⟨_,_,_,_,x,y,hx,hy,lt⟩
  have eq := Option.some.inj (hx.symm.trans (tie.trans hy))
  exact Nat.ne_of_lt lt eq

theorem visible {a b : Report} {k : Nat} (h : before k a b) :
    a.received ≤ k ∧ b.received ≤ k := ⟨h.1,h.2.1⟩

theorem chain {a b c : Report} {k : Nat} (ab : before k a b) (bc : before k b c) :
    before k a c := by
  obtain ⟨ha,_,ea,_,x,y,hx,hy,lt⟩ := ab
  obtain ⟨_,hc,_,ec,z,w,hz,hw,gt⟩ := bc
  have eq := Option.some.inj (hy.symm.trans hz)
  subst z
  exact ⟨ha,hc,ea,ec,x,w,hx,hw,Nat.lt_trans lt gt⟩

theorem reversalPossible :
    ∃ a b : Report, a.received < b.received ∧ before 2 b a := by
  exact ⟨⟨1,some 5,true⟩,⟨2,some 4,true⟩,by decide,by decide,by decide,rfl,rfl,4,5,rfl,rfl,by decide⟩

theorem preserve {α : Type} (first extra : List α) {x : α} (h : x ∈ first) :
    x ∈ first ++ extra := List.mem_append_left extra h

end MentionCalendar
