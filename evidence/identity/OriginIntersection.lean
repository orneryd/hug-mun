import Lean
namespace OriginIntersection

structure Report where
  origin : Nat
  direct : Bool
  active : Bool
  linked : Bool
  different : Bool
  ids : List Nat
  deriving Lean.FromJson

def usePeer (base r : Report) :=
  base.direct && base.active && base.origin != 0 &&
  r.direct && r.active && r.linked && r.different &&
  r.origin != 0 && r.origin != base.origin

def consistent (base : Report) (rs : List Report) (id : Nat) :=
  rs.all fun r => !(usePeer base r) || r.ids.contains id

def pool (base : Report) (rs : List Report) :=
  base.ids.filter (consistent base rs)

def replaceOK (author owner : Nat) (earlier live : Bool) :=
  author != 0 && author == owner && earlier && live

theorem sameSource (b r : Report) (h : r.origin = b.origin) :
    usePeer b r = false := by simp [usePeer,h]

theorem relay (b r : Report) (h : r.direct = false) :
    usePeer b r = false := by simp [usePeer,h]

theorem retired (b r : Report) (h : r.active = false) :
    usePeer b r = false := by simp [usePeer,h]

theorem unrelated (b r : Report) (h : r.linked = false) :
    usePeer b r = false := by simp [usePeer,h]

theorem copied (b r : Report) (h : r.different = false) :
    usePeer b r = false := by simp [usePeer,h]

theorem ignore (b r : Report) (rs : List Report) (h : usePeer b r = false) :
    pool b (r :: rs) = pool b rs := by
  unfold pool
  congr 1
  funext i
  simp [consistent,h]

theorem noInvention (b : Report) (rs : List Report) (i : Nat) (h : i ∈ pool b rs) :
    i ∈ b.ids := (List.mem_filter.mp h).1

theorem common (b r : Report) (rs : List Report) (i : Nat) (h : i ∈ pool b rs)
    (m : r ∈ rs) (u : usePeer b r) : i ∈ r.ids := by
  have p := List.all_eq_true.mp (List.mem_filter.mp h).2 r m
  simpa [u] using p

theorem repeated (b r : Report) (rs : List Report) :
    pool b (r :: r :: rs) = pool b (r :: rs) := by
  unfold pool
  congr 1
  funext i
  simp [consistent]

theorem removal (b r : Report) (rs : List Report) (i : Nat)
    (h : i ∈ pool b (r :: rs)) : i ∈ pool b rs := by
  obtain ⟨m,p⟩ := List.mem_filter.mp h
  simp only [consistent,List.all_cons,Bool.and_eq_true] at p
  exact List.mem_filter.mpr ⟨m,p.2⟩

theorem ownerOnly (a b : Nat) (q l : Bool) (h : replaceOK a b q l) :
    a ≠ 0 ∧ a = b ∧ q ∧ l := by simpa [replaceOK,and_assoc] using h

end OriginIntersection
