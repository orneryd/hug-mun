import FieldCover

/- The host supplies source-local coordinates, provisional event keys, verified
   parent references and the fixed indicator map. No claim of semantic equality. -/
namespace EventWitness
open FieldCover

structure Source where
  scope : Nat
  message : Nat
  start : Nat
  stop : Nat

structure Claim where
  event : Nat
  origin : Source
  fields : SetOf

def bind (localClaim parent : Claim) (exactUnique marked : Bool) : Claim :=
  if exactUnique then
    ⟨parent.event, if marked then parent.origin else localClaim.origin, localClaim.fields⟩
  else localClaim

theorem unresolved (a b : Claim) (marked : Bool) : bind a b false marked = a := rfl

theorem echo (a b : Claim) :
    (bind a b true false).event = b.event ∧ (bind a b true false).origin = a.origin :=
  ⟨rfl,rfl⟩

theorem copied (a b c : Claim) :
    (bind c (bind b a true true) true true).origin = a.origin := rfl

theorem ownWords (a b : Claim) (agree marked : Bool) :
    (bind a b agree marked).fields = a.fields := by
  cases agree <;> rfl

def same (a b : Claim) : Prop :=
  a.event = b.event ∧ a.origin = b.origin ∧ ∀ t, a.fields t → b.fields t

theorem differentSource {a b : Claim} (h : a.origin ≠ b.origin) : ¬ same a b :=
  fun ok => h ok.2.1

theorem separateScopes {a b : Claim} (h : a.origin.scope ≠ b.origin.scope) :
    ¬ same a b := fun ok => h (congrArg Source.scope ok.2.1)

theorem differentEvent {a b : Claim} (h : a.event ≠ b.event) : ¬ same a b :=
  fun ok => h ok.1

theorem cannotLoseQualifier {a b : Claim} {t : Nat} (had : a.fields t)
    (lost : ¬ b.fields t) : ¬ same a b := fun ok => lost (ok.2.2 t had)

abbrev Body := Claim → Prop
def substitutes (wanted offered : Body) :=
  ∀ a, wanted a → ∃ b, offered b ∧ same a b

theorem selfWitness (w : Body) : substitutes w w :=
  fun a h => ⟨a,h,rfl,rfl,fun _ ht => ht⟩

theorem transitive {a b c : Body} (x : substitutes a b) (y : substitutes b c) :
    substitutes a c := by
  intro v hv
  obtain ⟨w,hw,wv⟩ := x v hv
  obtain ⟨u,hu,uw⟩ := y w hw
  exact ⟨u,hu,wv.1.trans uw.1,wv.2.1.trans uw.2.1,fun i h => uw.2.2 i (wv.2.2 i h)⟩

-- A single required assertion cannot be reconstructed out of two partial ones.
theorem noSplit {a : Claim} {b : Body} {i j : Nat} (hi : a.fields i) (hj : a.fields j)
    (split : ∀ z, b z → ¬ (z.fields i ∧ z.fields j)) :
    ¬ substitutes (fun z => z = a) b := by
  intro ok
  obtain ⟨z,hz,h⟩ := ok a rfl
  exact split z hz ⟨h.2.2 i hi,h.2.2 j hj⟩

-- Each protected initial body has a separate, non-rewarded obligation ID.
variable {p : Policy} {a b : Page} {id old : Nat} {docs : Nat → Body}
def encoded (e : Index) (d : Nat → Body) (old id : Nat) :=
  ∀ k, e k id ↔ substitutes (d old) (d k)

theorem singleSurvivor (path : Run p a b) (start : a.delivered old)
    (code : encoded p.support docs old id) :
    ∃ k, b.delivered k ∧ substitutes (docs old) (docs k) := by
  have first : has p.support a.delivered id :=
    ⟨old,start,(code old).mpr (selfWitness _)⟩
  obtain ⟨k,present,matchId⟩ := allFields path first
  exact ⟨k,present,(code k).mp matchId⟩

theorem uniquePins (path : Run p a b) (start : a.delivered old)
    (code : encoded p.support docs old id)
    (unique : ∀ k, substitutes (docs old) (docs k) → k = old) : b.delivered old := by
  obtain ⟨k,live,ok⟩ := singleSurvivor path start code
  exact unique k ok ▸ live

theorem obligationsEarnNothing (hidden : ¬p.reward id) (k : Nat) :
    ¬gain p.support p.reward a.delivered k id := fun h => hidden h.1

theorem bounded (path : Run p a b) (start : a.paid ≤ p.limit ∧ a.used ≤ p.cap) :
    b.paid ≤ p.limit ∧ b.used ≤ p.cap := limits path start
-- Exploratory necessary condition. Reranking cannot restore a zero-gain omission.
theorem initialGain {k : Nat} (path : Run p a b) (delivered : b.delivered k) :
    a.delivered k ∨ ∃ f, gain p.support p.reward a.delivered k f := by
  induction path with
  | stop => exact Or.inl delivered
  | more ok _ ih =>
    rcases ih delivered with present | ⟨f,credit⟩
    · rcases subset ok.removes present with eq | old
      · subst k
        exact Or.inr ok.improves
      · exact Or.inl old
    · exact Or.inr ⟨f,diminishing (fun _ h => retains ok h) credit⟩
end EventWitness
