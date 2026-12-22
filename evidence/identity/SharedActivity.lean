import Std

namespace SharedActivity

abbrev Group := List Nat

-- Keys stand for distinct, admitted descriptors, independent of their spelling.
def related (x y : Group) : Prop :=
  ∃ a b, a ≠ b ∧ a ∈ x ∧ b ∈ x ∧ a ∈ y ∧ b ∈ y

def opens (index : Nat → Group) (seeds : Group) (target : Nat) : Prop :=
  target ∈ seeds ∨ ∃ s ∈ seeds, related (index s) (index target)

def covered (need shown : Group) : Prop := ∀ k ∈ need, k ∈ shown

structure View where
  received : Group
  leads : Group
  accepted : Group
  disputes : Group

def extend (v : View) (more : Group) : View :=
  { v with leads := v.leads ++ more }

theorem distinctKeys (x y : Group) (h : related x y) :
    ∃ a b, a ≠ b ∧ a ∈ y ∧ b ∈ y := by
  obtain ⟨a,b,d,_,_,p,q⟩ := h
  exact ⟨a,b,d,p,q⟩

theorem singleKey (a : Nat) (g : Group) : ¬ related [a] g := by
  rintro ⟨x,y,d,h,k,_,_⟩
  simp at h k
  exact d (h.trans k.symm)

theorem sameWitness (index : Nat → Group) (s : Group) (k : Nat)
    (h : opens index s k) (n : k ∉ s) : ∃ i ∈ s, related (index i) (index k) :=
  h.resolve_left n

theorem directKept (index : Nat → Group) (s : Group) (k : Nat)
    (h : k ∈ s) : opens index s k := Or.inl h

theorem noTransitiveIdentity :
    related [1,2] [1,2,3,4] ∧ related [1,2,3,4] [3,4] ∧ ¬ related [1,2] [3,4] := by
  refine ⟨⟨1,2,by decide,by decide,by decide,by decide,by decide⟩,
    ⟨3,4,by decide,by decide,by decide,by decide,by decide⟩,?_⟩
  rintro ⟨a,_,_,h,_,k,_⟩
  simp at h k
  omega

theorem preserve (v : View) (more : Group) : covered v.leads (extend v more).leads :=
  fun _ h => List.mem_append_left _ h

theorem unchanged (v : View) (more : Group) :
    (extend v more).accepted = v.accepted ∧ (extend v more).disputes = v.disputes :=
  ⟨rfl,rfl⟩

theorem receiptBound (v : View) (more : Group)
    (h : covered v.leads v.received) (a : covered more v.received) :
    covered (extend v more).leads v.received := by
  intro k hk
  rcases List.mem_append.mp hk with l | r
  · exact h k l
  · exact a k r

theorem taskCoverage (g required delivery : Group) (h : covered required g)
    (a : covered g delivery) : covered required delivery :=
  fun k hk => a k (h k hk)

theorem equalCounts (base : Group) (x y : List Group)
    (h : x.map List.length = y.map List.length) :
    (base ++ x.flatten).length = (base ++ y.flatten).length := by
  simp only [List.length_append, List.length_flatten, h]

theorem missingLink : ∃ g answer : Group, covered g g ∧ ¬ covered answer g := by
  exact ⟨[1], [1,2], fun _ h => h, fun h => absurd (h 2 (by decide)) (by decide)⟩

end SharedActivity
