import Lean

namespace SourceVoice

inductive Token where
  | literal : String → Token
  | person : String → String → Token
  deriving DecidableEq

def voice (mode origin : String) : String :=
  if mode = "signed" ∨ mode = "quotation" then origin
  else if mode = "observation" ∨ mode = "correction" then "@speaker"
  else ""

def bind (mode origin word : String) : Token :=
  let speaker := voice mode origin
  if speaker = "" then .literal word else .person speaker word

theorem quotation (name word : String) (h : name ≠ "") :
    bind "quotation" name word = .person name word := by simp [bind,voice,h]

theorem indirect (name word : String) :
    bind "observation" name word = .person "@speaker" word := by
  simp [bind,voice]

theorem cannotImpersonate (s p word : String) :
    Token.literal s ≠ Token.person p word := by simp

theorem distinctSigner (name word : String) (h : name ≠ "@speaker") :
    bind "signed" name word ≠ bind "observation" name word := by
  rw [indirect]
  by_cases e : name = "" <;> simp [bind,voice,e,h]

theorem mismatch (p q : Token) (left right : List Token) (h : p ≠ q) :
    p :: left ≠ q :: right := by simp [h]

end SourceVoice
