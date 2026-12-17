import Admission
open Lean Admission

-- The host constructs this envelope. Models can only supply a vote.
structure Batch where
  pairs : Array Pair
  approved : History
  prior : History
  requests : List Request
  deriving FromJson

def process (text : String) : Except String String := do
  let input : Batch ← fromJson? (← Json.parse text)
  let decisions := input.pairs.map fun p => match decidePair p with
    | .candidate => "candidate"
    | .verified => "verified"
    | .review => "review"
    | .reject => "reject"
  let result := publish input.approved input.prior input.requests
  return (Json.mkObj [("held",toJson (decide (unstable input.approved input.prior input.requests))), ("decisions",toJson decisions), ("history",toJson result)]).compress

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match process line with
    | .error err => throw (IO.userError err)
    | .ok reply => output.putStrLn reply
    output.flush
