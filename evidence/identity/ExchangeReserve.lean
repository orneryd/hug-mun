import LogicalCursor

/- The admission pair and authorized receipt view are inputs. The reservation is
   for whole missing addresses and their externally computed dispute obligations.
   The allocator observes real costs. This does not prove the pricing function,
   parent identity, semantic relevance or the implementation. -/
namespace ExchangeReserve
open ScopeEnd LogicalCursor

theorem cursorPair {b closing : Binding} {ps : List Page} {marker : Boundary}
    {a r : Entry} (ord : sorted [a,r]) (left : a.1 ≤ b.cut) (right : r.1 ≤ b.cut)
    (ok : complete b closing [a,r] ps marker) :
    (deliveredRows ps).map Prod.snd = [a.2,r.2] := by
  rw [exactCoverage ord ok]
  simp [required,left,right]

def missing (unit seen : List Nat) := unit.filter (fun x => decide (x ∉ seen))

theorem chargedOnce {unit seen : List Nat} {x : Nat} :
    x ∈ missing unit seen ↔ x ∈ unit ∧ x ∉ seen := by
  simp [missing]

def takeUnit (room cost : Nat) (unit seen : List Nat) :=
  if cost ≤ room then seen ++ missing unit seen else seen

theorem atomic {room cost a r : Nat} {obligations seen : List Nat} (fits : cost ≤ room) :
    let out := takeUnit room cost (a :: r :: obligations) seen
    a ∈ out ∧ r ∈ out ∧ ∀ x ∈ obligations, x ∈ out := by
  have covers : ∀ x ∈ a :: r :: obligations,
      x ∈ takeUnit room cost (a :: r :: obligations) seen := by
    intro x hx
    simp only [takeUnit,if_pos fits,List.mem_append,chargedOnce]
    by_cases present : x ∈ seen
    · exact Or.inl present
    · exact Or.inr ⟨hx,present⟩
  exact ⟨covers a (by simp),covers r (by simp),fun x h => covers x (by simp [h])⟩

theorem rejected {room cost : Nat} (unit seen : List Nat) (over : room < cost) :
    takeUnit room cost unit seen = seen := by
  simp [takeUnit,Nat.not_le.mpr over]

theorem keepEarlier {room cost x : Nat} {unit seen : List Nat} (old : x ∈ seen) :
    x ∈ takeUnit room cost unit seen := by
  unfold takeUnit
  split
  · exact List.mem_append.mpr (Or.inl old)
  · exact old

theorem withinPage {paid price cap header tail limit : Nat} (fit : paid + price ≤ cap)
    (allowed : header + cap ≤ limit) (slack : tail ≤ limit - header - (paid + price)) :
    header + paid + price + tail ≤ limit := by omega

-- More complete pairs can mean less complete evidence under the same size cap.
theorem displacement :
    ∃ old new : List Nat, old.length = new.length ∧
      1 ∈ old ∧ 2 ∉ old ∧ 1 ∈ new ∧ 2 ∈ new ∧ 3 ∈ old ∧ 3 ∉ new := by
  exact ⟨[1,3],[1,2],by decide⟩

end ExchangeReserve
