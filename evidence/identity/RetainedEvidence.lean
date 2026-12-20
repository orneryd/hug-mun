namespace RetainedEvidence

variable {Packet Passage Answer : Type}

-- Lossless serialization gives a decoder. Nothing requires a separate reader to apply it.
def RoundTrip (pack : Passage → Packet) (unpack : Packet → Passage) : Prop :=
  ∀ passage, unpack (pack passage) = passage

theorem exactThenRead (pack : Passage → Packet) (unpack : Packet → Passage)
    (exact : RoundTrip pack unpack) (reader : Passage → Answer) (x : Passage) :
    reader (unpack (pack x)) = reader x := by rw [exact]

theorem decoderDoesNotGuaranteeReader :
    ∃ pack unpack reader : Bool → Bool, RoundTrip pack unpack ∧
      reader (pack true) ≠ reader true := by
  refine ⟨Bool.not, Bool.not, id, ?_, ?_⟩
  · intro b
    cases b <;> rfl
  · decide

theorem retainedWitness (old new : Passage → Prop) (needed : Passage → Prop)
    (preserved : ∀ x, old x → new x) (witness : ∃ x, old x ∧ needed x) :
    ∃ x, new x ∧ needed x := by
  obtain ⟨x,h,k⟩ := witness
  exact ⟨x,preserved x h,k⟩

def Visible (since untilTime t : Nat) : Prop := since ≤ t ∧ t < untilTime

theorem noOverlapAtRevision (lo change hi t : Nat)
    (prior : Visible lo change t) (later : Visible change hi t) : False :=
  Nat.not_lt_of_ge later.1 prior.2

theorem correctionVisible (lo change hi : Nat) (h : change < hi) :
    ¬ Visible lo change change ∧ Visible change hi change :=
  ⟨fun prior => (Nat.lt_irrefl change) prior.2, Nat.le_refl change, h⟩

end RetainedEvidence
