import Lean
open Lean
namespace FieldHistory

structure Slot where
  scope : String
  event : String
  track : String
  field : String
  deriving DecidableEq, FromJson

structure Report where
  slot : Slot
  origin : String
  tick : Nat
  value : String
  attested : Bool
  deriving FromJson

structure Case where
  slot : Slot
  cut : Nat
  log : List Report
  deriving FromJson

def relevant (k : Slot) (cut : Nat) (r : Report) :=
  decide (r.slot = k) && r.attested && r.origin != "" && decide (r.tick ≤ cut)

def active (rs : List Report) :=
  rs.filter fun r => r.value != "" &&
    !(rs.any fun s => s.origin == r.origin && decide (r.tick < s.tick))

def resolve (live : List Report) : String × String :=
  match live with
  | [] => ("unknown","")
  | x :: xs =>
    if xs.all (fun r => r.value == x.value) then
      if xs.any (fun r => r.origin != x.origin) then ("verified",x.value)
      else ("stated",x.value)
    else ("conflict","")

def readAt (k : Slot) (cut : Nat) (rs : List Report) :=
  resolve (active (rs.filter (relevant k cut)))

theorem scopedClaim (k : Slot) (cut : Nat) (r : Report) (h : relevant k cut r = true) :
    r.slot = k ∧ r.attested = true ∧ r.origin ≠ "" ∧ r.tick ≤ cut := by
  simp [relevant] at h
  exact ⟨h.1.1.1,h.1.1.2,h.1.2,h.2⟩

theorem ignored (k : Slot) (cut : Nat) (rs : List Report) (r : Report)
    (h : relevant k cut r = false) :
    readAt k cut (rs ++ [r]) = readAt k cut rs := by
  simp [readAt,List.filter_append,h]

theorem history (k : Slot) (cut : Nat) (rs : List Report) (r : Report)
    (h : cut < r.tick) :
    readAt k cut (rs ++ [r]) = readAt k cut rs := by
  apply ignored
  simp [relevant,Nat.not_le.mpr h]

theorem separate (k : Slot) (cut : Nat) (rs : List Report) (r : Report)
    (h : r.slot ≠ k) :
    readAt k cut (rs ++ [r]) = readAt k cut rs := by
  apply ignored
  simp [relevant,h]

theorem noCopy (k : Slot) (cut : Nat) (rs : List Report) (r : Report)
    (h : r.attested = false) :
    readAt k cut (rs ++ [r]) = readAt k cut rs := by
  apply ignored
  simp [relevant,h]

theorem current (rs : List Report) (r : Report) (h : r ∈ active rs) :
    r ∈ rs ∧ r.value ≠ "" ∧ ∀ s ∈ rs, s.origin = r.origin → s.tick ≤ r.tick := by
  simp [active] at h
  exact ⟨h.1,h.2.1,h.2.2⟩

theorem replaced (rs : List Report) (r s : Report)
    (h : s ∈ rs) (same : s.origin = r.origin) (later : r.tick < s.tick) :
    r ∉ active rs := by
  intro m
  exact Nat.not_le.mpr later ((current rs r m).2.2 s h same)

theorem withdrawn (rs : List Report) (r : Report) (h : r.value = "") :
    r ∉ active rs := by
  intro m
  exact (current rs r m).2.1 h

theorem witnesses (rs : List Report) (v : String)
    (h : resolve rs = ("verified",v)) :
    (∃ a ∈ rs, ∃ b ∈ rs, b.origin ≠ a.origin) ∧ ∀ r ∈ rs, r.value = v := by
  cases rs with
  | nil => simp [resolve] at h
  | cons a tail =>
    simp only [resolve] at h
    split at h
    · rename_i same
      split at h
      · rename_i other
        simp at h
        simp [List.any_eq_true] at other
        simp [List.all_eq_true] at same
        obtain ⟨b,m,diff⟩ := other
        exact ⟨⟨a,List.mem_cons_self,b,List.mem_cons_of_mem a m,diff⟩,
          fun r p => (List.mem_cons.mp p).elim (fun e => e.symm ▸ h) (fun z => (same r z).trans h)⟩
      · simp at h
    · simp at h

theorem noDispute (rs : List Report) (a b : Report)
    (ma : a ∈ rs) (mb : b ∈ rs) (diff : a.value ≠ b.value) (v : String) :
    resolve rs ≠ ("verified",v) := by
  intro h
  have same := (witnesses rs v h).2
  exact diff ((same a ma).trans (same b mb).symm)

theorem trace (k : Slot) (cut : Nat) (rs : List Report) (v : String)
    (h : readAt k cut rs = ("verified",v)) :
    ∃ r ∈ rs, relevant k cut r = true ∧ r.value = v ∧ v ≠ "" := by
  have p := witnesses _ _ h
  obtain ⟨r,mem,_⟩ := p.1
  obtain ⟨inLog,ok⟩ := List.mem_filter.mp (current _ _ mem).1
  have value := p.2 r mem
  exact ⟨r,inLog,ok,value,value ▸ (current _ _ mem).2.1⟩

theorem promote (a : Report) (tail : List Report)
    (agree : ∀ r ∈ tail, r.value = a.value)
    (support : ∃ r ∈ tail, r.origin ≠ a.origin) :
    resolve (a :: tail) = ("verified", a.value) := by
  have h : (tail.all fun r => r.value == a.value) = true := by
    simpa [List.all_eq_true] using agree
  have i : (tail.any fun r => r.origin != a.origin) = true := by
    simpa [List.any_eq_true] using support
  simp [resolve,h,i]

end FieldHistory
