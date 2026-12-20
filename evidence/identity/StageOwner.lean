import Lean

namespace StageOwner

structure Mention where
  uid : Nat
  owner : Nat
  roles : List Nat
  uncertain : Bool
  deriving Lean.FromJson

structure Query where
  role : Nat
  owner : Nat
  scopeOwner : Bool
  cautious : Bool
  items : List Mention
  deriving Lean.FromJson

-- Zero means unbound. It can obstruct a choice but cannot prove a known owner.
def related (q : Query) (m : Mention) : Bool :=
  !q.scopeOwner || q.owner == 0 || m.owner == 0 || q.owner == m.owner

def competes (q : Query) (m : Mention) : Bool :=
  related q m && (m.roles.contains q.role || (q.cautious && m.uncertain))

def candidates (q : Query) := q.items.filter (competes q)

def direct (q : Query) (m : Mention) : Bool :=
  q.role != 0 && m.uid != 0 && m.roles.count q.role == 1 &&
    (!q.scopeOwner || q.owner == 0 || q.owner == m.owner)

def selectOne (q : Query) : Nat :=
  match candidates q with
  | [m] => if direct q m then m.uid else 0
  | _ => 0

theorem evidenceLocal (q : Query) (h : selectOne q ≠ 0) :
    ∃ m, candidates q = [m] ∧ direct q m = true ∧ selectOne q = m.uid := by
  unfold selectOne at *
  split at h
  · rename_i m eq
    rw [eq]
    split at h
    · rename_i ok
      exact ⟨m, rfl, ok, if_pos ok⟩
    · contradiction
  · contradiction

theorem requestedOnce (q : Query) (m : Mention) (h : direct q m = true) :
    m.roles.count q.role = 1 := by
  simp [direct] at h
  exact h.1.2

theorem ownerBound (q : Query) (m : Mention) (s : q.scopeOwner = true)
    (a : q.owner ≠ 0) (h : direct q m = true) : q.owner = m.owner := by
  simp [direct, s, a] at h
  exact h.2

theorem otherStage (q : Query) (m : Mention) (h : q.role ∉ m.roles) :
    direct q m = false := by
  simp [direct, List.count_eq_zero_of_not_mem h]

theorem unknownBlocks (q : Query) (m : Mention) (c : q.cautious = true)
    (u : m.uncertain = true) (a : m.owner = 0) : competes q m = true := by
  simp [competes, related, c, u, a]

theorem alternatives (q : Query) (a b : Mention) (rest : List Mention)
    (h : candidates q = a :: b :: rest) : selectOne q = 0 := by
  simp [selectOne, h]

theorem empty (q : Query) (h : candidates q = []) : selectOne q = 0 := by
  simp [selectOne, h]

-- A missing shared-asset link can leave two worlds observationally identical.
theorem indistinguishable {α : Type} (resolve : α → Nat) (a b : α)
    (x y : Nat) (same : a = b) (different : x ≠ y) :
    ¬ (resolve a = x ∧ resolve b = y) := by
  rintro ⟨ha, hb⟩
  exact different (ha.symm.trans ((congrArg resolve same).trans hb))

end StageOwner
