import Context
open Lean HistoryContext

structure Query where
  anchor : Action
  candidates : List Action
  deriving FromJson

def resolve (q : Query) := ((pick 3 q.anchor q.candidates).reverse.map Action.id)

def main : IO Unit := do
  let input ← IO.getStdin
  let output ← IO.getStdout
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    match (Json.parse line).bind (fromJson? (α := Array Query)) with
    | .error err => throw (IO.userError err)
    | .ok queries => output.putStrLn (toJson (queries.map resolve)).compress
    output.flush
