namespace ReportedClaim

-- A report exists in the log. That is not an assertion of its content.
structure Entry where
  received : Nat
  claimed : Int

def record (first : Option Entry) (incoming : Entry) (retelling : Bool) : Option Entry :=
  if retelling then first else first.or (some incoming)

theorem relayPreserves (f : Option Entry) (e : Entry) :
    record f e true = f := by simp [record]

theorem firstPreserved (f e : Entry) (retelling : Bool) :
    record (some f) e retelling = some f := by
  cases retelling <;> rfl

theorem earlierClaimStillLaterMention (f e : Entry)
    (arrived : f.received < e.received) (earlier : e.claimed < f.claimed) :
    record (some f) e false = some f ∧ e.claimed < f.claimed ∧ f.received < e.received :=
  ⟨rfl, earlier, arrived⟩

variable {H V : Type}
def Supports (possible : H → Prop) (read : H → V) (value : V) : Prop :=
  (∃ h, possible h) ∧ ∀ h, possible h → read h = value

theorem noVacuousSupport (read : H → V) (v : V) :
    ¬ Supports (fun _ => False) read v := by
  rintro ⟨⟨_,bad⟩,_⟩
  exact bad

theorem conditionalSoundness {possible : H → Prop} {read : H → V} {v : V}
    (accepted : Supports possible read v) (actual : H) (covered : possible actual) :
    read actual = v :=
  accepted.2 actual covered

theorem widerMayWithhold {small wide : H → Prop} {read : H → V} {v : V}
    (extra : H) (allowed : wide extra) (diff : read extra ≠ v)
    (original : Supports small read v) (subset : ∀ h, small h → wide h) :
    ¬ ∃ w, Supports wide read w := by
  rintro ⟨w,s⟩
  obtain ⟨h,ok⟩ := original.1
  exact diff ((s.2 extra allowed).trans ((s.2 h (subset h ok)).symm.trans (original.2 h ok)))

-- A consistent model can exclude the real history. Agreement alone then fails.
theorem consistentButWrong :
    ∃ (possible : Bool → Prop) (actual : Bool),
      Supports possible id true ∧ id actual ≠ true := by
  exact ⟨fun h => h = true, false, ⟨⟨true,rfl⟩,fun _ p => p⟩, by decide⟩

end ReportedClaim
