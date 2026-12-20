import OriginIntersection
open Lean OriginIntersection
structure Update where
  author : Nat
  owner : Nat
  earlier : Bool
  live : Bool
  deriving FromJson
structure Trial where
  pools : List (Report × List Report)
  updates : List Update
  deriving FromJson

def main : IO Unit := do
  let line ← (← IO.getStdin).getLine
  match (Json.parse line).bind (fromJson? (α := Trial)) with
  | .ok t => IO.println (toJson (t.pools.map (fun (b,rs) =>
      (rs.map (usePeer b), pool b rs)), t.updates.map fun x =>
        replaceOK x.author x.owner x.earlier x.live)).compress
  | .error err => throw (IO.userError err)
