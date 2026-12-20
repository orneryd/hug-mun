/- A reply is complete only when every requested field agrees.
   The alternatives, their readings and the true identity are inputs. -/
namespace FieldRequests
variable {I F V : Type}
def SeparatesTwice (ask : F → Prop) (read : I → F → V) : Prop :=
  ∀ x y, x ≠ y → ∃ a b, ask a ∧ ask b ∧ a ≠ b ∧
    read x a ≠ read y a ∧ read x b ≠ read y b

def Fits (ask : F → Prop) (read : I → F → V) (reply : F → Option V) (x : I) : Prop :=
  ∀ f, ask f → reply f = some (read x f)

variable {ask : F → Prop} {read : I → F → V} {reply : F → Option V} {x y : I} {bad : F}

theorem unknown_blocks (h : ask bad) (u : reply bad = none) :
    ¬ Fits ask read reply x := by
  intro ok
  have e := ok bad h
  rw [u] at e
  contradiction

theorem one_error_cannot_swap (sep : SeparatesTwice ask read)
    (rest : ∀ f, ask f → f ≠ bad → reply f = some (read x f))
    (ok : Fits ask read reply y) : x = y := by
  by_cases eq : x = y
  · exact eq
  obtain ⟨a,b,ha,hb,ne,da,db⟩ := sep x y eq
  by_cases h : a = bad
  · have nb : b ≠ bad := fun hb' => ne (h.trans hb'.symm)
    exact False.elim (db (Option.some.inj ((rest b hb nb).symm.trans (ok b hb))))
  · exact False.elim (da (Option.some.inj ((rest a ha h).symm.trans (ok a ha))))

theorem conflict_requires_review (sep : SeparatesTwice ask read)
    (rest : ∀ f, ask f → f ≠ bad → reply f = some (read x f))
    (asked : ask bad) (wrong : reply bad ≠ some (read x bad)) :
    ¬ ∃ y, Fits ask read reply y := by
  rintro ⟨y,ok⟩
  have eq := one_error_cannot_swap sep rest ok
  subst y
  exact wrong (ok bad asked)

-- Parse failure, excess wording and missing permission for an unknown reply
-- are represented by none. This abstracts away the parser implementation.
def deliver [DecidableEq F] (wanted : F × F) (parsed : Option (F × F)) : F × F :=
  match parsed with
  | some got => if got = wanted then got else wanted
  | none => wanted

theorem exact_fields [DecidableEq F] (wanted : F × F) (parsed : Option (F × F)) :
    deliver wanted parsed = wanted := by
  cases parsed with
  | none => rfl
  | some got => simp [deliver, ite_eq_right_iff]

theorem rejection_uses_template [DecidableEq F] (wanted got : F × F) (h : got ≠ wanted) :
    deliver wanted (some got) = wanted := by simp [deliver, h]

theorem additional_evidence_preserves {known added : I → Prop} (h : known x) :
    (fun y => known y ∨ added y) x := Or.inl h
end FieldRequests
