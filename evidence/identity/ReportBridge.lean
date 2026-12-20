namespace ReportBridge

-- At one cutoff a feasible history assigns a vehicle to each visible report.
-- The index set of reports is fixed across all histories considered together.
abbrev World := Nat → Nat
def agrees (histories : World → Prop) (a b : Nat) : Prop :=
  (∃ w, histories w) ∧ ∀ w, histories w → w a = w b

def known (histories : World → Prop) (a v : Nat) : Prop :=
  (∃ w, histories w) ∧ ∀ w, histories w → w a = v

theorem emptyRejects (a b : Nat) : ¬ agrees (fun _ => False) a b := by
  rintro ⟨⟨_, bad⟩, _⟩
  exact bad

theorem symmetric {h : World → Prop} {a b : Nat} (ab : agrees h a b) :
    agrees h b a :=
  ⟨ab.1, fun w hw => (ab.2 w hw).symm⟩

theorem transitive {h : World → Prop} {a b c : Nat}
    (ab : agrees h a b) (bc : agrees h b c) : agrees h a c :=
  ⟨ab.1, fun w hw => (ab.2 w hw).trans (bc.2 w hw)⟩

theorem propagate {h : World → Prop} {a b v : Nat}
    (ab : agrees h a b) (av : known h a v) : known h b v :=
  ⟨ab.1, fun w hw => (ab.2 w hw).symm.trans (av.2 w hw)⟩

theorem narrowing {h g : World → Prop} {a b : Nat}
    (ab : agrees h a b) (subset : ∀ w, g w → h w) (live : ∃ w, g w) :
    agrees g a b :=
  ⟨live, fun w hw => ab.2 w (subset w hw)⟩

theorem possibleSeparation {h : World → Prop} {a b : Nat}
    (w : World) (hw : h w) (diff : w a ≠ w b) : ¬ agrees h a b :=
  fun same => diff (same.2 w hw)

-- Two possible vehicle names. The relationship is fixed across both histories.
theorem linkWithoutName :
    ∃ h : World → Prop, agrees h 0 1 ∧ ¬ ∃ v, known h 0 v := by
  refine ⟨fun w => w 0 = w 1, ⟨⟨fun _ => 0, rfl⟩, fun _ eq => eq⟩, ?_⟩
  rintro ⟨v, hv⟩
  have a : 0 = v := hv.2 (fun _ => 0) rfl
  have b : 1 = v := hv.2 (fun _ => 1) rfl
  omega

-- An admissible correction can expand the set. Re-evaluate old links.
theorem expansionCanInvalidate :
    ∃ h g : World → Prop, (∀ w, h w → g w) ∧ agrees h 0 1 ∧ ¬ agrees g 0 1 := by
  exact ⟨fun w => w 0 = w 1, fun _ => True, fun _ _ => trivial,
    ⟨⟨fun _ => 0, rfl⟩, fun _ eq => eq⟩, possibleSeparation (fun n => n) trivial (by decide)⟩

end ReportBridge
