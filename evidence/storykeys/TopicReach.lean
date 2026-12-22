-- One primary topic per exchange. The reader expands every seeded topic.
namespace TopicReach
variable {Exchange Topic : Type} (topic : Exchange → Topic)
variable (seed guided : Exchange → Prop)

def reached (x : Exchange) : Prop :=
  ∃ y, seed y ∧ topic y = topic x

-- Adding a walk confined to already seeded topics cannot add a new topic.
theorem sameDelivery (keeps : ∀ y, seed y → guided y)
    (within : ∀ y, guided y → reached topic seed y) (x : Exchange) :
    reached topic guided x ↔ reached topic seed x := by
  constructor
  · rintro ⟨y, hy, hxy⟩
    obtain ⟨z, hz, hzy⟩ := within y hy
    exact ⟨z, hz, hzy.trans hxy⟩
  · rintro ⟨y, hy, hxy⟩
    exact ⟨y, keeps y hy, hxy⟩

theorem missed (within : ∀ y, guided y → reached topic seed y) (x : Exchange)
    (gap : ∀ y, seed y → topic y ≠ topic x) :
    ¬ reached topic guided x := by
  rintro ⟨y, hy, hxy⟩
  obtain ⟨z, hz, hzy⟩ := within y hy
  exact gap z hz (hzy.trans hxy)
end TopicReach

#print axioms TopicReach.sameDelivery
#print axioms TopicReach.missed
